# Copyright 2026 Enterprise Architect
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import ast
import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestVibeSwarmCleanRoomAndConfig(unittest.TestCase):
    def test_python_files_parse_cleanly(self):
        for rel in ("agent.py", "main.py"):
            src = (REPO_ROOT / rel).read_text(encoding="utf-8")
            ast.parse(src, filename=rel)

    def test_no_hardcoded_project_ids_or_retired_models(self):
        retired_re = re.compile(
            r"(?:firsttestproject-\d+|gemini-[123]\.[016]|claude-(?:opus|sonnet|haiku)-[34]-|vibe2026)",
            re.I,
        )
        for rel in ("agent.py", "main.py", "README.md"):
            txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIsNone(
                retired_re.search(txt),
                f"Prohibited legacy token found in {rel}",
            )

    def test_active_ga_models_configured(self):
        agent_src = (REPO_ROOT / "agent.py").read_text(encoding="utf-8")
        for model in (
            "gemini-4-neon",
            "gemini-4-hydrogen",
            "gemini-3.5-flash-lite",
            "claude-opus-5-5",
            "claude-sonnet-5-5",
        ):
            self.assertIn(model, agent_src)

    def test_fail_closed_basic_auth_and_env_setdefault(self):
        main_src = (REPO_ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn("hmac.compare_digest", main_src)
        self.assertIn("setdefault", main_src)
        self.assertNotRegex(
            main_src, r'os\.environ\["GOOGLE_CLOUD_PROJECT"\]\s*='
        )


if __name__ == "__main__":
    unittest.main()
