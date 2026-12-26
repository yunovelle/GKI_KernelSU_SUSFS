import os
import re
import subprocess
import unittest
import uuid
from pathlib import Path

import yaml

ACTION = Path(__file__).resolve().parents[2] / "actions" / "build-metadata" / "action.yml"

# artifacts API stand-in, only the NoMount lookup reaches it
STUBS = f"""
curl() {{
  while [ $# -gt 0 ]; do [ "$1" = --output ] && body="$2"; shift; done
  echo '{{"artifacts":[{{"name":"NoMount-Metamodule","expired":false,"archive_download_url":"https://x","digest":"sha256:{'c' * 64}"}}]}}' > "$body"
  printf 200
}}
"""


class BuildMetadataTest(unittest.TestCase):
    def test_validates_with_nomount_on_and_off(self):
        script = yaml.safe_load(ACTION.read_text())["runs"]["steps"][0]["run"]

        for enabled in ("true", "false"):
            with self.subTest(nomount=enabled):
                rendered = re.sub(r"\$\{\{ contains\(inputs\.feature_set[^}]*\}\}", enabled, script)
                rendered = rendered.replace("${{ inputs.nomount_commit }}", "b" * 40)
                rendered = re.sub(r"\$\{\{[^}]*\}\}", "", rendered)
                base = f"metadatatest{uuid.uuid4().hex}"

                for path in (f"/tmp/{base}-metadata.json", f"/tmp/build-summary-{base}.md"):
                    self.addCleanup(Path(path).unlink, missing_ok=True)

                result = subprocess.run(
                    ["bash", "-c", STUBS + rendered],
                    env={
                        **os.environ,
                        "SUMMARY_BASE": base,
                        "ARTIFACT_URL": "https://x",
                        "ARTIFACT_DIGEST": "d" * 64,
                        "KERNEL_SOURCE_COMMIT": "a" * 40,
                        "SUSFS_COMMIT": "e" * 40,
                        "GITHUB_API_URL": "https://api",
                        "GITHUB_REPOSITORY": "owner/repo",
                        "GITHUB_RUN_ID": "1",
                        "GH_TOKEN": "stub",
                    },
                    capture_output=True,
                    text=True,
                )

                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
