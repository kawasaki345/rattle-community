"""Inspect proof actions with a local Bazel and cached dependencies, without building.

RATTLE_ROOT selects the rattle/ module. BAZEL can name a trusted Bazel executable.
"""

import json
import os
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(os.environ.get("RATTLE_ROOT", Path(__file__).resolve().parents[1] / "rattle"))
BAZEL = os.environ.get("BAZEL", "bazel")
STEPS = ("Logic", "Contracts", "Theorem", "Typing", "Verdict")
QUERY = f'mnemonic("Rattle({"|".join(STEPS)})", deps(//tests/runner/stack:stack_test))'


def aquery(ceiling):
    options = [] if ceiling is None else ["--define", f"rattle_proof_threads={ceiling}"]
    return subprocess.run(
        [BAZEL, "--batch", "--host_jvm_args=-Xmx800m", "--host_jvm_args=-XX:ActiveProcessorCount=2",
         "aquery", "--repository_disable_download", "--nokeep_going", "--define", "checked=off",
         "--output=jsonproto", "--include_artifacts=false", *options, QUERY],
        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=180,
    )


class ProofThreadTests(unittest.TestCase):
    def proof_actions(self, ceiling, expected_threads):
        result = aquery(ceiling)
        self.assertEqual(result.returncode, 0, result.stderr)
        actions = {}
        for action in json.loads(result.stdout)["actions"]:
            # --define can change the configuration directory in generated paths.
            args = [re.sub(r"bazel-out/[^/]+/bin/", "bazel-out/CONFIG/bin/", arg)
                    for arg in action["arguments"]]
            self.assertEqual(args.count("--output"), 1)
            output = args[args.index("--output") + 1]
            self.assertNotIn(output, actions)
            self.assertEqual(args.count("--threads"), 1, output)
            index = args.index("--threads") + 1
            self.assertEqual(args[index], str(expected_threads), output)
            args[index] = "<threads>"

            info = sorted((item["key"], item.get("value", "")) for item in action["executionInfo"])
            for prefix in ("cpu:", "resources:memory:"):
                keys = [key for key, _ in info if key.startswith(prefix)]
                self.assertEqual(len(keys), 1, output)
                self.assertRegex(keys[0], rf"^{prefix}[1-9][0-9]*$", output)
            actions[output] = (action["mnemonic"], args, info)

        self.assertEqual({entry[0] for entry in actions.values()}, {"Rattle" + s for s in STEPS})
        # Pin both a large library and an ordinary crate independently of the comparison.
        for path, memory in (("library/core/core.theorem", 10665),
                             ("tests/runner/stack/stack.tests.theorem", 3520)):
            mnemonic, _, info = actions["bazel-out/CONFIG/bin/" + path]
            self.assertEqual(mnemonic, "RattleTheorem")
            self.assertIn(("cpu:1", ""), info)
            self.assertIn((f"resources:memory:{memory}", ""), info)
        return actions

    def test_proof_actions(self):
        default = self.proof_actions(None, 12)
        for ceiling, threads in ((1, 1), (2, 2), (32, 12)):
            with self.subTest(ceiling=ceiling):
                actual = self.proof_actions(ceiling, threads)
                self.assertEqual(actual.keys(), default.keys())
                for output, action in actual.items():
                    self.assertEqual(action, default[output], output)

    def test_invalid_ceiling(self):
        for value in ("", "0", "01", "-1", "x"):
            with self.subTest(value=value):
                result = aquery(value)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(
                    "--define rattle_proof_threads must be a positive decimal integer without leading zeros",
                    result.stderr,
                )


if __name__ == "__main__":
    unittest.main()
