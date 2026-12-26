"""Exercise the session sampler against synthetic procfs entries only."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.bootstrap_proc import sample, session


PID = 41
START = 9876543210
LEADER = ("other", 20, 30)


class BootstrapProcTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.proc = Path(tmp.name)
        self.leader = self.process(PID, "demo ) (leader", start=START)

    def process(self, pid, name, *, sid=PID, state="S", start=START + 1, rss=20, hwm=30):
        entry = self.proc / str(pid)
        entry.mkdir(exist_ok=True)
        # Fields 5, 6 and 22 are process group, session ID and start tick.
        fields = [pid, f"({name})", state, 1, pid, sid, *([0] * 15), start, 8000, 2]
        (entry / "stat").write_bytes((" ".join(map(str, fields)) + "\n").encode())
        (entry / "status").write_bytes(
            f"Name:\t{name}\nVmHWM:\t {hwm} kB\nVmRSS:\t {rss} kB\n".encode()
        )
        return entry

    def test_session_membership_and_exact_names(self):
        self.assertEqual(session(self.proc, PID), START)
        expected = [LEADER]
        for pid, name in enumerate(("cargo", "rustc", "antt", "bootstrap", "rattle"), 42):
            self.process(pid, name, rss=pid, hwm=pid + 10)
            expected.append((name, pid, pid + 10))
        self.process(50, "rustc", sid=50, rss=9000, hwm=9000)
        (self.process(51, "antt", sid=50) / "status").write_bytes(b"bad")
        (self.proc / "self").mkdir()
        rows, skipped = sample(self.proc, PID, START)
        self.assertEqual(skipped, 0)
        self.assertCountEqual(rows, expected)

    def test_unknown_names_do_not_leak_or_match_command_lines(self):
        for pid, name in enumerate(("antt-helper", "Rattle", "cargo ) S 1 2", "demo (name)"), 52):
            entry = self.process(pid, name, rss=0, hwm=0)
            (entry / "cmdline").write_bytes(b"/demo/rustc\x00/demo/input\x00")
        rows, skipped = sample(self.proc, PID, START)
        self.assertEqual(skipped, 0)
        self.assertCountEqual(rows, [LEADER] + [("other", 0, 0)] * 4)

    def test_dead_and_vanished_workers_are_ignored(self):
        for pid, state in enumerate(("Z", "X", "x"), 42):
            self.process(pid, "antt", state=state)
        (self.proc / "45").mkdir()
        self.assertEqual(sample(self.proc, PID, START), ([LEADER], 0))

    def test_missing_status_of_live_member_counts_as_skipped(self):
        (self.process(46, "cargo") / "status").unlink()
        self.assertEqual(sample(self.proc, PID, START), ([LEADER], 1))
        (self.leader / "status").unlink()
        self.assertEqual(sample(self.proc, PID, START), ([], 2))

    def test_process_gone_during_status_read(self):
        worker = self.process(46, "antt")
        read = Path.read_bytes

        def vanished(path):
            if path == worker / "status":
                (worker / "stat").unlink()
                raise FileNotFoundError
            return read(path)

        with patch.object(Path, "read_bytes", vanished):
            self.assertEqual(sample(self.proc, PID, START), ([LEADER], 0))

    def test_bad_worker_counters_count_once_per_worker(self):
        invalid = (
            b"VmHWM: 10 kB\n",
            b"VmRSS: 2 kB\n",
            b"VmRSS: -3 kB\nVmHWM: 10 kB\n",
            b"VmRSS: 2 kB\nVmHWM: NaN kB\n",
            b"VmRSS: 5 MB\nVmHWM: 10 kB\n",
            b"VmRSS: 5 kB\nVmHWM: 10 kB\nVmRSS: 2 kB\n",
            b"VmHWM: 9 kB\nVmRSS: 10 kB\n",
            b"VmHWM: 9 kB\nVmHWM: 9 kB\nVmRSS: 2 kB\n",
            b"VmHWM: 18446744073709551616 kB\nVmRSS: 2 kB\n",
            b"",
        )
        for pid, status in enumerate(invalid, 42):
            (self.process(pid, "rustc") / "status").write_bytes(status)
        self.assertEqual(sample(self.proc, PID, START), ([LEADER], len(invalid)))

    def test_bad_stat_and_unreadable_status_are_counted(self):
        (self.process(42, "cargo") / "stat").write_bytes(b"42 (broken) S 1 2\n")
        status = self.process(43, "antt") / "status"
        status.unlink()
        status.mkdir()
        self.process(44, "cargo").rename(self.proc / "45")
        self.assertEqual(sample(self.proc, PID, START), ([LEADER], 3))

    def test_worker_replaced_while_reading_counters_is_ignored(self):
        read = Path.read_bytes

        def replace_after_read(path):
            data = read(path)
            if path == worker / "status":
                self.process(42, "cargo", **changes)
            return data

        for changes in (dict(sid=50), dict(start=START + 2), dict(state="Z")):
            worker = self.process(42, "antt")
            if changes.get("state") == "Z":
                (worker / "status").write_bytes(b"")
            with self.subTest(changes=changes), patch.object(Path, "read_bytes", replace_after_read):
                self.assertEqual(sample(self.proc, PID, START), ([LEADER], 0))

    def test_invalid_or_dead_leader(self):
        for pid in (0, -1):
            self.process(pid, "cargo", sid=pid)
            with self.subTest(pid=pid), self.assertRaises((OSError, ValueError)):
                session(self.proc, pid)
        for changes in (dict(state="Z"), dict(state="X"), dict(sid=50)):
            self.process(PID, "cargo", start=START, **changes)
            with self.subTest(changes=changes), self.assertRaises((OSError, ValueError)):
                session(self.proc, PID)
        stat = self.leader / "stat"
        stat.write_bytes(b"41 (truncated) S\n")
        with self.assertRaises((OSError, ValueError)):
            session(self.proc, PID)
        stat.unlink()
        with self.assertRaises((OSError, ValueError)):
            sample(self.proc, PID, START)

    def test_replaced_leader_rejected_before_scan(self):
        self.process(PID, "cargo", start=START + 1)
        with patch.object(Path, "iterdir", side_effect=AssertionError("unexpected scan")):
            with self.assertRaises((OSError, ValueError)):
                sample(self.proc, PID, START)

    def test_replaced_leader_rejected_after_scan(self):
        entries = list(self.proc.iterdir())

        def scan(proc):
            self.assertEqual(proc, self.proc)
            yield from entries
            self.process(PID, "cargo", start=START + 1)

        with patch.object(Path, "iterdir", scan), self.assertRaises((OSError, ValueError)):
            sample(self.proc, PID, START)
