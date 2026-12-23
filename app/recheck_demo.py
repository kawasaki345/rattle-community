"""Recheck a reviewed response to the bundled synthetic task with a trusted AnTT."""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from integration.adapters.exchange import review

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "integration/examples"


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
