#!/usr/bin/env python3

import os
import pathlib
import re
import subprocess
import tempfile
import unittest

import yaml

WORKFLOW = pathlib.Path(__file__).parents[2] / "workflows" / "main.yml"

# offline stand-ins for the network calls
STUBS = f"""
git() {{ echo "{'a' * 40} ref"; }}
curl() {{ echo '{{"merge_base_commit":{{"sha":"{'b' * 40}"}}}}'; }}
"""


class ResolveSourcesTest(unittest.TestCase):
    def test_resolves_with_susfs_on_and_off(self):
        steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["resolve-sources"]["steps"]
        script = next(step["run"] for step in steps if step.get("id") == "resolve")

        for susfs, base in (("true", "b" * 40), ("false", "a" * 40)):
            with self.subTest(use_susfs=susfs), tempfile.NamedTemporaryFile("r") as output:
                # unset inputs expand to "", so the workflow's own || defaults don't apply
                rendered = script.replace("${{ inputs.use_susfs }}", susfs)
                rendered = re.sub(r"\$\{\{ inputs\.commit_mode [^}]*\}\}", "verified", rendered)
                rendered = re.sub(
                    r"\$\{\{ inputs\.root_flavor [^}]*\}\}",
                    "All (KernelSU-Next + KernelSU + BakaSU)",
                    rendered,
                )
                rendered = re.sub(r"\$\{\{[^}]*\}\}", "", rendered)

                result = subprocess.run(
                    ["bash", "-c", STUBS + rendered],
                    env={**os.environ, "GITHUB_OUTPUT": output.name},
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"next_base_commit={base}\n", output.read())


if __name__ == "__main__":
    unittest.main()
