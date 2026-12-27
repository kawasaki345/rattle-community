"""Recheck a reviewed response to the bundled synthetic task with a trusted AnTT."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from integration.adapters.diagnostics import normalize, read_report
from integration.adapters.exchange import review

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "integration/examples"
_DEMO_TRUST = {"assumed", "clean", "native_extensions", "on_trust", "on_trust_elsewhere"}
_PROJECT = b'{"name":"flagdemo"}\n'
# The pinned core CLI has no JSON mode. Require its complete clean transcript
# for this single module. A changed format needs a fresh review.
_MODULE = ('"objects": 1 module checked; not checked: 0 files with statements alone, '
           '0 second files with the same items; not read: 0 other files')
_BOTH = f"""kernel: new
{_MODULE}
kernel: proved
{_MODULE}
checked: 3 items
native extensions enabled: none; items that took an answer from native code: 0

"flagdemo.chooseFlag" : (Item : Type 0) → Item → Item → Item
-- it rests on 2 other items; items that took an answer from native code: 0; axioms: none
passed
""".encode("utf-8")


def _count(value, expected):
    return type(value) is int and value == expected


def _verify_report(report, exit_code, control):
    """Require evidence about the one declaration in the fixed demo."""
    diagnostics = normalize(report)
    trust = report.get("trust")
    holes = report.get("holes")
    if (report["file"] != "src/Lib.antt" or report.get("module") != "flagdemo"
            or report.get("origin") != "elaborated this run" or report["stopped"] is not None
            or any(k in report for k in ("axioms", "axioms_reached", "axioms_not_accepted"))
            or report.get("caught") != [] or report.get("elaborated_this_run") is not True
            or not _count(report.get("reused_declarations"), 0)
            or not isinstance(trust, dict) or set(trust) != _DEMO_TRUST or trust["clean"] is not True
            or any(trust.get(k) != [] for k in ("assumed", "native_extensions", "on_trust"))
            or not _count(trust.get("on_trust_elsewhere"), 0)
            or not isinstance(holes, dict)
            or not all(_count(holes.get(k), int(control)) for k in ("declarations", "goals"))
            or len(report["declarations"]) != 1):
        raise ValueError("unexpected demo report")
    decl = report["declarations"][0]
    if (decl.get("name") != "chooseFlag" or decl.get("kind") != "definition"
            or "depends_on_axioms" in decl or "depends_on_refused" in decl
            or decl.get("assumed") is not False or decl.get("reused") is not False
            or decl.get("depends_on_holes") != [] or decl.get("depends_on_unadmitted") != []
            or decl.get("clauses_unconfirmed") is not control
            or decl.get("kernel_checked") is not (exit_code == 0)):
        raise ValueError("unexpected demo declaration")
    if exit_code == 0:
        kernel = decl.get("kernel")
        if (control or report.get("verdict") != "accepted" or diagnostics
                or decl.get("signature") != "admitted"
                or decl.get("status") != "admitted" or not isinstance(kernel, dict)
                or kernel.get("name") != "flagdemo.chooseFlag"):
            raise ValueError("missing kernel admission")
        return
    if (report.get("verdict") != "rejected:user" or "kernel" not in decl
            or decl["kernel"] is not None or not diagnostics):
        raise ValueError("missing user diagnostic")
    if control:
        # The parenthesized hole occupies one byte immediately after the open paren.
        if (decl.get("status") != "has-holes" or decl.get("signature") != "admitted"
                or len(decl["goals"]) != 1 or decl["goals"][0].get("probe", True) is not None
                or len(diagnostics) != 1 or decl["goals"][0]["span"] != {
                    "file": "src/Lib.antt", "start": [2, 29], "end": [2, 30], "bytes": [84, 85],
                }):
            raise ValueError("wrong control diagnostic")
    elif (decl.get("status") != "rejected" or decl["goals"]
            or any(d["category"] not in ("parse", "scope", "type") for d in diagnostics)):
        raise ValueError("unexpected rejection")


def _project(root, template, term):
    # Only the standalone demo is supported. Never load mounts from a reply.
    (root / "src").mkdir()
    (root / "antt-project.json").write_bytes(_PROJECT)
    source = root / "src/Lib.antt"
    data = template.replace(b"{{PROOF}}", b"(" + term.encode("ascii") + b")")
    source.write_bytes(data)
    return source, data


def check(binary, template, term):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source, data = _project(root, template, term)
        run = subprocess.run(
            [str(binary), "check", "--no-cache", "src"], cwd=root, timeout=60,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if source.read_bytes() != data:
            raise ValueError("checker changed input")
        if run.returncode not in (0, 1):
            return run.returncode
        path = root / "report.json"
        with path.open("xb") as stream:
            result = subprocess.run(
                [str(binary), "report", "--no-cache", "src/Lib.antt"], cwd=root, timeout=60,
                stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.DEVNULL,
            )
        if result.returncode != run.returncode or source.read_bytes() != data:
            raise ValueError("inconsistent checker results")
        _verify_report(read_report(path), run.returncode, term == "?")
        return run.returncode


def _check_both(binary, core, template, term):
    # The no-cache checks produce no object. Generate one again from the
    # reviewed term, without reading from the caller's cache.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        source, data = _project(root, template, term)
        cache = root / "cache"
        env = {**os.environ, "ANTT_CACHE_DIR": str(cache)}
        built = subprocess.run(
            [str(binary), "check", "src"], cwd=root, env=env, timeout=60,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        obj = cache / "flagdemo.oantt"
        if (built.returncode != 0 or cache.is_symlink() or obj.is_symlink()
                or not obj.is_file() or not obj.stat().st_size
                or source.read_bytes() != data or (root / "antt-project.json").read_bytes() != _PROJECT):
            raise ValueError("missing or inconsistent demo object")

        # Exclude the separate declaration records and local cache metadata.
        objects = root / "objects"
        objects.mkdir()
        module = objects / obj.name
        content = obj.read_bytes()
        module.write_bytes(content)
        checked = subprocess.run(
            [str(core), "--kernel", "both", "--show", "flagdemo.chooseFlag", "objects"],
            cwd=root, env=env, timeout=60, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if (checked.returncode != 0 or checked.stderr != b"" or checked.stdout != _BOTH
                or source.read_bytes() != data or (root / "antt-project.json").read_bytes() != _PROJECT
                or module.is_symlink() or module.read_bytes() != content):
            raise ValueError("inconsistent dual-kernel result")


def recheck(reply, binary, core=None):
    response = review(DEMO / "task.json", reply)
    template = (DEMO / "project/src/Lib.antt").read_bytes()
    region = response["task"]["allowed_edit_region"]
    if hashlib.sha256(template).hexdigest() != region["template_sha256"]:
        raise ValueError("template changed")
    binary = binary.resolve(strict=True)
    candidate = check(binary, template, response["candidate_proof"])
    if candidate == 1:
        return "refused", 1
    if candidate != 0:
        return "checker_error", 2
    if check(binary, template, "?") != 1:
        return "control_failed", 2
    if core is not None:
        _check_both(binary, core.resolve(strict=True), template, response["candidate_proof"])
        return "demo_checked_both", 0
    return "demo_checked", 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reply", type=Path)
    parser.add_argument("--antt", type=Path, default=ROOT / "antt/target/release/antt",
                        help="trusted local AnTT executable")
    parser.add_argument("--antt-core", type=Path,
                        help="also require both kernels of this trusted local antt-core")
    args = parser.parse_args(argv)
    try:
        status, code = recheck(args.reply, args.antt, args.antt_core)
    except (ValueError, OSError, RecursionError, OverflowError, subprocess.TimeoutExpired):
        status, code = "unverified", 2
    print(json.dumps({"demo_status": status}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
