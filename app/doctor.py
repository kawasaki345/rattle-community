"""Report local prerequisites without executing toolchain shims or starting builds."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("bash", "gcc", "rustup", "rustc", "cargo", "bazel", "antt", "rattle")


def git(*args):
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL, text=True, timeout=10
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def linux_info():
    try:
        cpu = Path("/proc/cpuinfo").read_text()
        memory = Path("/proc/meminfo").read_text()
        size = int(re.search(r"MemTotal:\s+(\d+)", memory)[1])
        return "avx2" in cpu.split(), round(size / 2**20, 2)
    except (OSError, TypeError, ValueError):
        return None, None


def report():
    system = platform.system()
    machine = platform.machine().lower()
    avx2, ram = linux_info() if system == "Linux" else (None, None)
    tools = {name: bool(shutil.which(name)) for name in TOOLS}
    for name, path in (("rattle", "rattle/build/rattle"), ("antt", "antt/target/release/antt")):
        local = ROOT / path
        tools[name] |= local.is_file() and os.access(local, os.X_OK)
    rust = (ROOT / "antt/rust-toolchain.toml").read_text(encoding="utf-8")
    missing = [name for name, available in tools.items() if not available]
    if system != "Linux" or machine not in ("x86_64", "amd64") or not avx2:
        missing.append("x86-64 Linux with AVX2")
    if not (ROOT / "antt/bench/cross/gen.py").is_symlink():
        missing.append("source symlinks")
    if not (ROOT / "antt/crates/antt-refiner/src/con.rs").is_file():
        missing.append("AnTT refiner source")
    if git("config", "--bool", "core.sparseCheckout") == "true":
        missing.append("full checkout")
    head = git("rev-parse", "--verify", "HEAD")
    if not head:
        missing.append("Git revision")
    return {
        "schema": 1, "revision": head, "python": platform.python_version(),
        "system": system, "machine": machine, "avx2": avx2, "memory_gib": ram,
        "free_disk_gib": round(shutil.disk_usage(ROOT).free / 2**30, 2),
        "pins": {
            "rust": re.search(r'^channel\s*=\s*"([^"]+)"', rust, re.M)[1],
            "bazel": (ROOT / "rattle/.bazelversion").read_text().strip(),
        },
        "tools_found": tools, "missing": missing,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="exit 1 for missing tools, platform or checkout prerequisites")
    args = parser.parse_args()
    data = report()
    print(json.dumps(data, indent=2, sort_keys=True))
    return int(args.strict and bool(data["missing"]))


if __name__ == "__main__":
    raise SystemExit(main())
