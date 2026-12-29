# The reference's tests

Run these after a change to the reference, the grammar or the library. A change to `core` alone can make the reference miscompile, and `../check.sh` doesn't see that.

```sh
RUN_UNDER=COMMAND reference/tests/run.sh
```

The programs are unproved, so each runs under that command, such as a sandbox or just `env`.

| Folder | What its cases expect, on their `//=` lines |
|---|---|
| `programs/` | What they print and return, once stage 0 has built them. They share the modules in `helpers/`, and the default allocator. |
| `verdicts/` | The reference's verdict and its reason, without its checks of `main` and of sizes. |

## Program exits

Rattle Community added a Python 3 observer with a 60-second deadline. On timeout it terminates the runner process group and waits for the direct child. All byte values, including 124, 127 and 142, can be ordinary exits. A failed launch, timeout or signal reported for the direct child stops the suite. Keep the runner command and its arguments in RUN_UNDER. A wrapper that turns a signal into an ordinary exit hides the distinction from the observer. Use a runner that preserves termination status and enforces the isolation you need.

## Keeping a run

Rattle Community added an optional directory for inspecting a failed checker call or comparing generated programs. Normally the driver removes its temporary directory on exit. To keep one run, choose a new path outside the checkout. For example, from rattle/ with a trusted runner set in RUN_UNDER, run

```sh
RATTLE_REFERENCE_WORK="$HOME/rattle-run-1" reference/tests/run.sh
```

The parent must exist. The driver creates the directory with mode 700 and refuses an empty path or an existing entry. A relative path starts at the caller's working directory. The driver never resumes from the directory. Choose a new one for each invocation.

The directory retains what the run produced before it stopped. Look for cases/, crates, the Stage 0 project in work/, the unproved program and the comparison results in failures. When the verdict checker exits nonzero, its Case files ending in .out and .err are retained. When it exits zero, the driver removes those files and records any difference from the expected answer in failures. The driver still reports failures and returns a nonzero status. Keep generated source, binaries and diagnostics local. A complete run may consume several GiB.

## Limiting checker memory

Rattle Community added `RATTLE_REFERENCE_ANTT_MIB` for this suite. Set it to a positive decimal number of MiB from 1 to 999999 without leading zeros. For example, with AnTT on PATH and a suitable runner in `RUN_UNDER`, run the following from `rattle/` in a fresh workspace.

```sh
JOBS=1 RATTLE_REFERENCE_ANTT_MIB=2304 \
RATTLE_BOOTSTRAP_SPLIT_NAMES=fixed-rounds RATTLE_BOOTSTRAP_SPLIT_MIR=1 \
reference/tests/run.sh
```

This sets one worker per AnTT process and supplies an explicit process limit, including for the serial attempts and verdicts. A smaller explicit worker limit is preserved. An explicit limit replaces AnTT's automatic allowance. Choose it to fit your host. The checker polls memory usage and can exceed the number briefly. A refusal stops that attempt. The process count is a separate setting. Use `JOBS=1` to avoid simultaneous checker processes.

Leave the option unset to retain the existing invocation. Use an absolute path if selecting an executable with `ANTT`. This setting does not control an independent invocation of Stage 0 or the compiler bootstrap. The [worker tests](../../../audits/F198.md) exercise both paths. The example does not guarantee a complete suite at this size.
