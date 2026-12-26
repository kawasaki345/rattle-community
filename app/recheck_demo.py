"""Recheck a reviewed response to the bundled synthetic task with a trusted AnTT."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from integration.adapters.diagnostics import normalize, read_report
from integration.adapters.exchange import review

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "integration/examples"
_DEMO_TRUST = {"assumed", "clean", "native_extensions", "on_trust", "on_trust_elsewhere"}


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


def check(binary, template, term):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / "src"
        src.mkdir()
        # Only the standalone demo is supported. Never load mounts from a reply.
        (root / "antt-project.json").write_text('{"name":"flagdemo"}\n', encoding="utf-8")
        source = src / "Lib.antt"
        data = template.replace(b"{{PROOF}}", b"(" + term.encode("ascii") + b")")
        source.write_bytes(data)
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


def recheck(reply, binary):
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
    return "demo_checked", 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reply", type=Path)
    parser.add_argument("--antt", type=Path, default=ROOT / "antt/target/release/antt",
                        help="trusted local AnTT executable")
    args = parser.parse_args(argv)
    try:
        status, code = recheck(args.reply, args.antt)
    except (ValueError, OSError, RecursionError, OverflowError, subprocess.TimeoutExpired):
        status, code = "unverified", 2
    print(json.dumps({"demo_status": status}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
