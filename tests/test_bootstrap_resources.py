import io
import json
import subprocess
import sys
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from app import bootstrap_resources as resources


GIB = 1 << 30
MOUNT = "/sys/fs/cgroup"
PARENT = MOUNT + "/private"
LEAF = PARENT + "/worker"


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "/proc/meminfo": "MemTotal: 67108864 kB\nMemAvailable: 33554432 kB\n",
            "/proc/vmstat": "oom_kill 19\n",
            "/proc/self/cgroup": "0::/private/worker\n",
            "/proc/self/mountinfo": "37 26 0:32 / /sys/fs/cgroup rw - cgroup2 cgroup rw\n",
            MOUNT + "/cgroup.controllers": "cpu io memory pids\n",
        }
        for path in (PARENT, LEAF):
            self.files.update({
                path + "/memory.max": "max\n",
                path + "/memory.high": "max\n",
                path + "/memory.current": str(GIB),
                path + "/memory.events": "low 2\noom 3\noom_kill 1\n",
                path + "/cpu.max": "max 100000\n",
            })

    def read(self, path):
        if str(path) not in self.files:
            raise FileNotFoundError(str(path))
        return self.files[str(path)]

    def probe(self, cpus=12):
        return resources.probe_linux(self.read, lambda: range(cpus))

    def cli(self, *args, platform="linux"):
        with (
            patch.object(sys, "platform", platform),
            patch.object(resources.os, "sched_getaffinity", create=True, return_value=range(12)),
            patch.object(Path, "read_text", lambda p, **kw: self.read(PurePosixPath(p.as_posix()))),
            patch.object(sys, "argv", ["bootstrap_resources.py", *args]),
            patch.object(sys, "stdout", new_callable=io.StringIO) as output,
        ):
            resources.main()
            return output.getvalue()

    def test_reference_ceiling_uses_only_visible_hard_limits(self):
        self.files[PARENT + "/memory.max"] = str(14 * GIB)
        self.files[PARENT + "/memory.current"] = str(13 * GIB)
        self.files[LEAF + "/memory.max"] = str(20 * GIB)
        self.files[LEAF + "/memory.high"] = str(5 * GIB)
        self.files[LEAF + "/cpu.max"] = "50000 100000"
        advisory = json.loads(self.cli())
        self.assertEqual(advisory["status"], "insufficient")
        self.assertIsNone(advisory["suggested_jobs"])
        self.assertEqual(self.cli("--reference-ceiling"), "3\n")
        self.files[LEAF + "/memory.max"] = str(10 * GIB)
        self.assertEqual(self.cli("--reference-ceiling"), "2\n")
        del self.files[LEAF + "/memory.max"]
        self.assertEqual(self.cli("--reference-ceiling"), "3\n")

    def test_reference_ceiling_boundaries_and_no_limit(self):
        self.assertEqual(self.cli("--reference-ceiling", platform="win32"), "")
        self.files[LEAF + "/memory.high"] = str(8 * GIB)
        for limit, expected in (("max", ""), ("-1", ""), (1 << 64, ""), (0, "1\n"),
                                (10 * GIB - 1, "1\n"), (10 * GIB, "2\n"), (2**64 - 1, "9999\n")):
            with self.subTest(limit=limit):
                self.files[LEAF + "/memory.max"] = str(limit)
                self.assertEqual(self.cli("--reference-ceiling"), expected)
        del self.files["/proc/self/mountinfo"]
        self.assertEqual(self.cli("--reference-ceiling"), "")

    def test_worker_budget_for_reference_ceiling(self):
        args = ("--reference-ceiling", "--worker-gib")
        self.assertEqual(self.cli(*args, "8"), "")
        self.assertEqual(self.cli(*args, "8", platform="win32"), "")
        self.files[PARENT + "/memory.max"] = str(12 * GIB)
        for worker, expected in (("1", "2\n"), ("5", "2\n"), ("8", "1\n"), ("999999999", "1\n")):
            with self.subTest(worker=worker):
                self.assertEqual(self.cli(*args, worker), expected)
        self.files[LEAF + "/memory.max"] = str(12 * GIB - 1)
        self.assertEqual(self.cli(*args, "5"), "1\n")

    def test_worker_budget_for_advisory(self):
        default = json.loads(self.cli())
        self.assertEqual(json.loads(self.cli("--worker-gib=1")), default)
        data = json.loads(self.cli("--worker-gib", "8"))
        self.assertEqual(set(data), set(default))
        self.assertEqual((data["schema"], data["worker_bytes"], data["suggested_jobs"]), (1, 8 * GIB, 3))
        self.files[LEAF + "/memory.max"] = str(11 * GIB)
        self.assertEqual(json.loads(self.cli("--worker-gib=8"))["suggested_jobs"], 1)
        self.files[LEAF + "/memory.max"] = str(11 * GIB - 1)
        data = json.loads(self.cli("--worker-gib=8"))
        self.assertEqual(data["status"], "insufficient")
        self.assertIsNone(data["suggested_jobs"])
        self.assertIn("10 GiB", " ".join(data["issues"]))

    def test_invalid_worker_budget(self):
        invalid = ("", "0", "01", "-1", "+1", " 5", "1_0", "1.5", "５", "1000000000")
        cases = [("--worker-gib", value) for value in invalid]
        cases.append(("--worker-gib", "8", "--worker-gib=8"))
        for args in cases:
            with self.subTest(args=args), patch.object(sys, "stderr", io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    self.cli(*args)
                self.assertEqual(error.exception.code, 2)

    def test_nested_ancestor_and_non_additive_counters(self):
        self.files[PARENT + "/memory.max"] = str(20 * GIB)
        self.files[PARENT + "/memory.current"] = str(9 * GIB)
        self.files[LEAF + "/memory.max"] = str(18 * GIB)
        self.files[PARENT + "/memory.events"] = "oom_kill 5\noom 8\n"
        data = self.probe()
        self.assertEqual(data["status"], "estimate")
        self.assertEqual(data["headroom_bytes"], 11 * GIB)
        self.assertEqual(data["suggested_jobs"], 2)
        self.assertEqual(data["memory_total_bytes"], 64 * GIB)
        self.assertEqual(data["system_oom_kill"], 19)
        self.assertEqual([c["oom_kill"] for c in data["cgroups_leaf_first"]], [1, 5])
        self.assertNotIn("private", json.dumps(data))

    def test_available_affinity_and_fractional_quota(self):
        self.assertEqual(self.probe()["suggested_jobs"], 7)
        self.assertEqual(self.probe(cpus=2)["suggested_jobs"], 2)
        self.files[PARENT + "/cpu.max"] = "399999 100000"
        self.files[LEAF + "/cpu.max"] = "800000 100000"
        self.assertEqual(self.probe()["suggested_jobs"], 3)
        self.files[LEAF + "/cpu.max"] = "50000 100000"
        data = self.probe()
        self.assertEqual(data["status"], "insufficient")
        self.assertIsNone(data["suggested_jobs"])

    def test_high_threshold_and_reserve_boundaries(self):
        for headroom, jobs in [(10 * GIB, 2), (10 * GIB - 1, 1), (6 * GIB, 1),
                               (6 * GIB - 1, None), (0, None), (-1, None)]:
            with self.subTest(headroom=headroom):
                self.files[LEAF + "/memory.high"] = str(GIB + headroom)
                data = self.probe()
                self.assertEqual(data["headroom_bytes"], max(0, headroom))
                self.assertEqual(data["suggested_jobs"], jobs)
                self.assertEqual(data["status"], "estimate" if jobs else "insufficient")

    def test_malformed_or_missing_fields(self):
        for path, bad in [
            (PARENT + "/memory.max", str(1 << 64)),
            (PARENT + "/memory.max", "-1"), (PARENT + "/memory.high", "max!"),
            (LEAF + "/memory.current", "1_000"), (LEAF + "/cpu.max", "1 0"),
            (PARENT + "/cpu.max", "max"), (LEAF + "/memory.events", "oom_kill 1"),
            (PARENT + "/memory.events", "oom 1\noom 2\noom_kill 3"),
            (MOUNT + "/cgroup.controllers", ""), ("/proc/vmstat", "oom_kill -2"),
            ("/proc/meminfo", "MemTotal: 4 kB\nMemAvailable: 5 kB"),
            ("/proc/meminfo", "MemTotal: 8 GB\nMemAvailable: 1 GB"),
            ("/proc/self/cgroup", "3:memory:/private"), ("/proc/self/cgroup", "0::/../private"),
            ("/proc/self/mountinfo", "37 26 0:32 / /sys/fs/cgroup rw - cgroup cgroup rw"),
        ]:
            for value in (None, bad):
                with self.subTest(path=path, value=value), patch.dict(self.files):
                    if value is None:
                        del self.files[path]
                    else:
                        self.files[path] = value
                    data = self.probe()
                    self.assertEqual(data["status"], "partial")
                    self.assertTrue(data["issues"])
                    self.assertIsNone(data["suggested_jobs"])
                    self.assertNotIn("private", json.dumps(data))

    def test_unrelated_mount_preserves_visible_ceiling(self):
        primary = self.files["/proc/self/mountinfo"]
        # /private/work is not an ancestor of /private/worker.
        other = "38 26 0:32 /private/work /sys/fs/cgroup-other rw - cgroup2 cgroup rw\n"
        self.files[PARENT + "/memory.max"] = str(10 * GIB)
        self.files["/sys/fs/cgroup-other/memory.max"] = str(4 * GIB)
        for mounts in (primary + other, other + primary):
            with self.subTest(mounts=mounts):
                self.files["/proc/self/mountinfo"] = mounts
                self.assertEqual(self.cli("--reference-ceiling"), "2\n")
                self.assertEqual(self.cli("--reference-ceiling", "--worker-gib", "8"), "1\n")
                data = self.probe()
                self.assertEqual((data["status"], data["suggested_jobs"]), ("estimate", 1))

    def test_escaped_subtree_with_unrelated_mount(self):
        self.files["/proc/self/cgroup"] = "0::/private group/worker\n"
        self.files["/proc/self/mountinfo"] = (
            "38 26 0:32 /other /elsewhere rw - cgroup2 cgroup rw\n"
            r"37 26 0:32 /private\040group /sys/fs/group\040mount rw - cgroup2 cgroup rw"
        )
        self.files[PARENT + "/memory.max"] = str(14 * GIB)
        self.files = {k.replace(PARENT, "/sys/fs/group mount"): v for k, v in self.files.items()}
        self.assertEqual(self.cli("--reference-ceiling"), "3\n")
        data = self.probe()
        self.assertEqual(data["status"], "partial")
        self.assertIsNone(data["suggested_jobs"])

    def test_ambiguous_missing_or_malformed_mount(self):
        primary = self.files["/proc/self/mountinfo"]
        subtree = "38 26 0:32 /private /alias rw - cgroup2 cgroup rw\n"
        self.files[PARENT + "/memory.max"] = str(10 * GIB)
        self.files["/alias/memory.max"] = str(6 * GIB)
        for mounts in (primary + subtree, subtree + primary, primary + primary,
                       "38 26 0:32 /other /alias rw - cgroup2 cgroup rw\n",
                       primary + "38 26 0:32 /other relative rw - cgroup2 cgroup rw\n",
                       primary + "38 26 0:32 /other /alias rw - cgroup2\n"):
            with self.subTest(mounts=mounts):
                self.files["/proc/self/mountinfo"] = mounts
                self.assertEqual(self.cli("--reference-ceiling"), "")
                data = self.probe()
                self.assertEqual(data["status"], "partial")
                self.assertIsNone(data["suggested_jobs"])
                self.assertEqual(data["cgroups_leaf_first"], [])

    def test_overlapping_cgroup_mount_points(self):
        primary = self.files["/proc/self/mountinfo"]
        self.files[PARENT + "/memory.max"] = str(10 * GIB)
        for mount in (MOUNT, "/sys/fs", PARENT, MOUNT + "/other"):
            with self.subTest(mount=mount):
                other = f"38 26 0:32 /unrelated {mount} rw - cgroup2 cgroup rw\n"
                self.files["/proc/self/mountinfo"] = primary + other
                self.assertEqual(self.cli("--reference-ceiling"), "")
                self.assertEqual(self.probe()["status"], "partial")

    def test_mount_subtree_reports_visible_limits_only(self):
        self.files["/proc/self/mountinfo"] = (
            r"37 26 0:32 /private /sys/fs/group\040mount rw - cgroup2 cgroup rw"
        )
        self.files = {k.replace(PARENT, "/sys/fs/group mount"): v for k, v in self.files.items()}
        data = self.probe()
        self.assertEqual(data["status"], "partial")
        self.assertIsNone(data["suggested_jobs"])
        self.assertEqual([c["oom"] for c in data["cgroups_leaf_first"]], [3, 3])

    def test_namespace_root_is_a_real_limited_cgroup(self):
        self.files["/proc/self/cgroup"] = "0::/\n"
        self.files[MOUNT + "/cgroup.type"] = "domain\n"
        for path, value in list(self.files.items()):
            if path.startswith(LEAF):
                self.files[path.replace(LEAF, MOUNT)] = value
        self.files[MOUNT + "/memory.max"] = str(8 * GIB)
        data = self.probe()
        self.assertEqual(data["status"], "partial")
        self.assertIsNone(data["suggested_jobs"])
        self.assertEqual(data["cgroups_leaf_first"][0]["memory.max"], 8 * GIB)
        self.assertEqual(self.cli("--reference-ceiling"), "1\n")

    def test_root_limits_without_type_marker(self):
        self.files[MOUNT + "/memory.max"] = "0"
        data = self.probe()
        self.assertEqual(data["status"], "partial")
        self.assertEqual(data["cgroups_leaf_first"][-1]["memory.max"], 0)
        self.assertIsNone(data["suggested_jobs"])

    def test_real_root_uses_host_budget(self):
        self.files["/proc/self/cgroup"] = "0::/\n"
        data = self.probe()
        self.assertEqual(data["cgroups_leaf_first"], [])
        self.assertEqual(data["suggested_jobs"], 7)

    def test_missing_affinity_and_permission_errors(self):
        def denied():
            raise PermissionError("private")

        data = resources.probe_linux(self.read, denied)
        self.assertEqual(data["status"], "partial")
        self.assertIsNone(data["suggested_jobs"])
        self.assertNotIn("private", json.dumps(data))
        self.assertEqual(self.probe(cpus=0)["status"], "partial")

    def test_linux_entry_point_and_job_cap(self):
        self.files["/proc/meminfo"] = "MemTotal: 70000000000 kB\nMemAvailable: 65000000000 kB"
        with (
            patch.object(sys, "platform", "linux"),
            patch.object(resources.os, "sched_getaffinity", create=True, return_value=range(20000)),
            patch.object(Path, "read_text", lambda p, **kw: self.read(PurePosixPath(p.as_posix()))),
        ):
            data = resources.report()
        self.assertEqual(data["suggested_jobs"], 9999)
        self.assertEqual(data["variable"], "RATTLE_BOOTSTRAP_JOBS")
        self.assertEqual(data["worker_bytes"], 4 * GIB)
        self.assertEqual(data["reserve_bytes"], 2 * GIB)

    def test_cli_and_unsupported_host(self):
        with patch.object(sys, "platform", "win32"):
            data = resources.report()
            self.assertEqual(data["status"], "unsupported")
            self.assertIsNone(data["suggested_jobs"])
        cmd = [sys.executable, "-B", "-m", "app.bootstrap_resources"]
        run = subprocess.run(cmd, text=True, capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["limitations"])
        run = subprocess.run(cmd + ["--apply"], text=True, capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 2)
        self.assertFalse(run.stdout)


if __name__ == "__main__":
    unittest.main()
