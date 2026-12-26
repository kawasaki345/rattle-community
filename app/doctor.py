"""Report local prerequisites without executing toolchain shims or starting builds."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("bash", "gcc", "rustup", "rustc", "cargo", "bazel", "antt", "rattle")


def git(*args):
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL, text=True, timeout=10
        ).strip()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return None


def linux_info():
    try:
        cpu = Path("/proc/cpuinfo").read_text()
        memory = Path("/proc/meminfo").read_text()
        size = int(re.search(r"MemTotal:\s+(\d+)", memory)[1])
        return "avx2" in cpu.split(), round(size / 2**20, 2)
    except (OSError, TypeError, ValueError):
        return None, None


def read_pin(path):
    try:
        return (ROOT / path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return ""


def rust_pin():
    # Recognize this tree's dated nightly format on Python 3.10 without a TOML dependency.
    lines = [line.partition("#")[0].strip()
             for line in read_pin("antt/rust-toolchain.toml").splitlines()]
    if [line for line in lines if line.startswith("[")] != ["[toolchain]"]:
        return None
    channels = [line for line in lines if line.startswith("channel")]
    if len(channels) != 1 or lines.index(channels[0]) < lines.index("[toolchain]"):
        return None
    match = re.fullmatch(r'channel\s*=\s*"(nightly-([0-9]{4}-[0-9]{2}-[0-9]{2}))"', channels[0])
    if not match:
        return None
    try:
        date.fromisoformat(match[2])
    except ValueError:
        return None
    return match[1]


def source_file(path, *, symlink=False):
    try:
        return (not symlink or path.is_symlink()) and path.is_file()
    except OSError:
        return False


def antt_build(data, linux_x64):
    data["profile"] = "antt-build"
    data["limitations"] = (
        "Checks representative sources, links and PATH only. Installed versions, Rust "
        "toolchain availability, dependencies, resources and build success are unverified."
    )
    rust_tools = ("rustup", "rustc", "cargo")
    compilers = ("cc", "gcc", "clang")
    tools = {name: bool(shutil.which(name)) for name in rust_tools + compilers}
    data["tools_found"] = tools
    missing = data["missing"]
    missing.extend(name for name in rust_tools if not tools[name])
    if not any(tools[name] for name in compilers):
        missing.append("C compiler (cc, gcc or clang)")
    if not linux_x64:
        missing.append("x86-64 Linux")
    for source in (
        "Cargo.toml", "Cargo.lock", "crates/antt/Cargo.toml", "crates/antt/src/main.rs",
        "crates/antt-core/Cargo.toml", "crates/antt-core/src/main.rs",
        "crates/antt-refiner/src/con.rs", "crates/antt-elab/build.rs",
    ):
        if not source_file(ROOT / "antt" / source):
            missing.append(f"antt/{source}")
    for link in ("crates/antt-bytes/src/hash.rs", "crates/antt-elab/src/nearest.rs"):
        path = ROOT / "antt" / link
        if not source_file(path, symlink=True):
            missing.append(f"resolved symlink antt/{link}")


def report(profile="inventory"):
    system = platform.system()
    machine = platform.machine().lower()
    avx2, ram = linux_info() if system == "Linux" else (None, None)
    linux_x64 = system == "Linux" and machine in ("x86_64", "amd64")
    head = git("rev-parse", "--verify", "HEAD")
    rust = rust_pin()
    missing = [] if rust else ["Rust pin (antt/rust-toolchain.toml)"]
    data = {
        "schema": 1, "revision": head, "python": platform.python_version(),
        "system": system, "machine": machine, "avx2": avx2, "memory_gib": ram,
        "free_disk_gib": round(shutil.disk_usage(ROOT).free / 2**30, 2),
        "pins": {"rust": rust}, "missing": missing,
    }
    if profile == "antt-build":
        antt_build(data, linux_x64)
        return data

    bazel = read_pin("rattle/.bazelversion")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", bazel):
        missing.append("Bazel pin (rattle/.bazelversion)")
        bazel = None
    data["pins"]["bazel"] = bazel
    tools = {name: bool(shutil.which(name)) for name in TOOLS}
    path = "rattle/build/rattle"
    local = ROOT / path
    present = source_file(local)
    executable = present and os.access(local, os.X_OK)
    data["bazel_default_compiler"] = {
        "on_path": tools["rattle"], "path": path, "input_file": present, "executable": executable,
        "note": "Bazel's default compiler target copies this file without searching PATH.",
    }
    tools["rattle"] |= executable
    antt = ROOT / "antt/target/release/antt"
    tools["antt"] |= source_file(antt) and os.access(antt, os.X_OK)
    data["tools_found"] = tools
    missing.extend(name for name, available in tools.items() if not available)
    if not linux_x64 or not avx2:
        missing.append("x86-64 Linux with AVX2")
    if not (ROOT / "antt/bench/cross/gen.py").is_symlink():
        missing.append("source symlinks")
    if not source_file(ROOT / "antt/crates/antt-refiner/src/con.rs"):
        missing.append("AnTT refiner source")
    if git("config", "--bool", "core.sparseCheckout") == "true":
        missing.append("full checkout")
    if not head:
        missing.append("Git revision")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="exit 1 for missing tools, platform or checkout prerequisites")
    parser.add_argument("--profile", choices=("inventory", "antt-build"), default="inventory",
                        help="select installed tools (default) or AnTT build prerequisites")
    args = parser.parse_args()
    data = report(args.profile)
    print(json.dumps(data, indent=2, sort_keys=True))
    return int(args.strict and bool(data["missing"]))


if __name__ == "__main__":
    raise SystemExit(main())
