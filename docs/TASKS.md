# F1 task register · revision 1

All owners read the eight project documents before acting. Each writer owns its files and runs its numbered checks. Use Python 3.10+ and unittest from the repository root. No checker, spec, axiom, compiler or language changes.

| P0 task and owner | Scope and acceptance checks |
| --- | --- |
| F1-B · bench | antt/bench/cross/summarize.py and tests/test_summary.py. B1 reproduce #1716 with failed and absent controls. B2 valid, zero and partially failed controls subtract correctly. B3 isolate systems and families across TSVs. B4 preserve failed case details, RSS, baseline rows and real.sh whole-process cases. Run CLI through unittest. |
| F1-X · exchange | integration/ only. X1 validate synthetic v1 task, diagnostic and result with JSON Schema. X2 reject mismatched identity, invalid versions, paths, edit regions and sensitive data. X3 convert to a native manifest and test actual Lab parser locally. X4 keep returned candidates unverified and reject invalid input without editing sources. Run unittest and report external dependencies. |
| F1-H · lead | Host and CI. H1 record versions and missing prerequisites in machine-readable form with explicit nonzero strict mode. H2 test CLI, missing tools and malformed arguments. H3 run combined suites, check upstream diff, attribution, privacy and remote SHA. |
| F1-A · acceptance and risk | Independent read-only audits of the same integrated tree, tests, public contents and limitations. Record findings under audits/. |
| F1-G · lead | rattle/bootstrap.sh, rattle/bootstrap/steps.sh, tests/bootstrap_graph.py. G1 fail before cleanup for missing transitive BUILD files and cycles in either target. G2 preserve shared dependencies and named labels. G3 compare both real traversal orders to upstream. Run in Linux, never launch a full build in these tests. |
| F1-R · lead | app/recheck_demo.py and tests/test_recheck_demo.py. R1 check one synthetic term and a hole in separate temporary projects. R2 fail closed on refusal, timeout, absent checker, accepted hole or invalid response. Test doubles cover process behavior only. |
