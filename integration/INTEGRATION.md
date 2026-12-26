# Local proof exchange v1

The adapter exports a trusted task, wraps a proof-only reply, and checks a returned result against the original task and template. It prints JSON on stdout. A successful command confirms file compatibility only. Invalid exchange data exits 2 with a generic error on stderr.

## Try the synthetic round trip

Use Python 3.10+ in an isolated environment from the repository root. Install the validator once. The exchange runs offline, using local schemas and the referencing package installed with jsonschema.

```sh
python -m pip install jsonschema==4.25.1
python -B -m integration.adapters.exchange export integration/examples/task.json
python -B -m integration.adapters.exchange wrap integration/examples/task.json integration/examples/proposal.json
python -B -m integration.adapters.exchange review integration/examples/task.json integration/examples/result.json
python -B -X utf8 -m unittest discover -s integration/tests -v
```

The first command after installation prints a native manifest. The next two print the same example result, with candidate `flag` and validation result `unverified`. The examples use invented pins and a hole diagnostic. No checker produced these files.

## Pair a reply with a task (optional)

Pairing catches swapped replies even when two tasks differ only in their diagnostic. From the repository root, run

```sh
python -B -m integration.adapters.exchange request integration/examples/task.json
```

The request contains `version`, `request_sha256` and `manifest`. Pass only the `manifest` value to a legacy consumer. It matches `export`. This local option leaves v1 schemas unchanged and assumes no external support for pairing.

Compute `request_sha256` as the lowercase SHA-256 hex digest of the complete validated task, including its diagnostic and template digest. Hash exactly `json.dumps(task, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")` without a trailing newline.

Copy the version and digest from the original request. For the synthetic example, save exactly these three fields in a new UTF-8 file outside the checkout, then supply its path to `receive`.

```json
{
  "version": "paired-v1",
  "request_sha256": "2f3d0f4ed78c7b35a48bf3120dfb3f16f8e493501ff46698c6dfc4358fc08f36",
  "proof": "flag"
}
```

```sh
python -B -m integration.adapters.exchange receive integration/examples/task.json /path/to/reply.json
```

`receive` recomputes the digest and rejects a mismatch. Anyone can copy the digest. It provides no authentication or proof verdict. The output is the same `unverified` result as `wrap`.

## Exchange files

- [Task](schemas/TASK_SCHEMA.json) carries a project, task, family, source commit, three tool versions, goal, context, one authorized edit and a [diagnostic](schemas/DIAGNOSTIC_SCHEMA.json). Diagnostic locations use one-based line and column numbers. Send only a category and position.
- [Result](schemas/RESULT_SCHEMA.json) echoes the whole task. An exact match with the local task is required. The permitted input to `wrap` has exactly one field, a nonempty `proof` string. Use the original task paired with that proposal by the trusted caller. Bare proposals contain no identity evidence.
- Execution time is elapsed milliseconds, tokens are the total input and output count, and cost is in USD. Record measured zero as zero. Use JSON null for each unknown value. Wrapping leaves all three unknown.
- Validate all three schemas together with Draft 2020-12. Register their local `$id` values before resolving references as in [exchange.py](adapters/exchange.py). Schema checks alone omit the adapter's sensitive-text filter, expression checks, file checks and task comparison.

## Trust boundary

Use only operator-selected local files in stable, trusted directories. The adapter reads UTF-8 files up to 64 KiB each. It rejects duplicate keys, nonfinite numbers, extra fields and linked inputs. Commands and output paths cannot be configured by the exchanged data. Store the exported manifest alongside the task so that its fixed project path resolves correctly. Keep generated files outside the public checkout.

Review every field before sharing. The restricted text syntax and checks for common credential patterns can miss sensitive text or reject harmless names. Never include private inputs, logs, prompts, credentials or database contents. Do not use these checks as a sandbox or trust a digest supplied by a stranger.

The adapter never runs a checker, edits a project, applies a patch or writes proof memory. See [compatibility and independent review](COMPATIBILITY.md) before using any candidate.
