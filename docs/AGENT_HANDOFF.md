# F1 handoff · 2026-12-23

Unreleased community/foundation on upstream 3237c1496bb7566637d2bacf51c67d8c984d4e56. Run `git log -1 --oneline` for the current commit and `git diff --stat upstream/main...HEAD` for the full file list. No releases or upstream submissions.

- F1-G changes rattle/bootstrap.sh and bootstrap/steps.sh. The old dependency walker returned success for a missing manifest and cycles. Three of five cases failed before the fix. The new preflight stops before cleanup. Both original order digests still match (76 and 209 labels).
- F1-B changes antt/bench/cross/summarize.py. Four of six tests failed before the fix. A failed or absent baseline cannot support a difference. Zero controls remain valid. RSS and raw real cases are separate.
- F1-H adds app/doctor.py and .github/workflows/community.yml. The host check reported missing tools as expected (strict exit 1). No compiler performance measurement is available. Added traversal time is unmeasured.
- F1-X adds integration/ and a synthetic task. A local consumer parsed the export, bound the template and queried empty in-memory storage. No private source, memory or raw trial was imported. F1-R adds app/recheck_demo.py. Its process tests are simulations. The actual invocation returned unverified (2) without AnTT.
- See tests/, integration/tests/, [progress](PROGRESS.md), [upstream tracking](UPSTREAM_TRACKING.md), [learning notes](learning/COMPILER_INTERNALS.md) and [test instructions](REGRESSION_TESTS.md). AI-assisted implementation and regression checks are community work. The original toolchain and formal results are upstream work.

## Resume

From an isolated Python environment with jsonschema 4.25.1 run

```sh
python -B app/doctor.py
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s integration/tests -v
python3 -B tests/bootstrap_graph.py -v  # Linux
```

Host and exchange tests passed on Windows (12 + 11) and Linux (12 + 11). Five additional Linux graph tests and the upstream parallel test runner self-test passed. The Linux cross-install initially lacked typing-extensions. Adding 4.15.0 to the temporary environment resolved the import failure.

Next, use a full Linux checkout and build AnTT per the test guide. Run the demo with the real checker and capture the control result. The observed Linux guest has 15.32 GiB RAM and lacks the native toolchain. Provision a suitable host before a full bootstrap. Do not infer compiler, performance or formal guarantees from these tests. No paid model calls. Token use unknown.

## Revision 2

Both public refs received the first increment at 10fe0b809. The CI syntax correction in .github/workflows/community.yml passed local YAML validation and both test suites. See [F1 review](../audits/F1.md) and check the latest push in GitHub Actions. No native proof job is configured.
