import hashlib
import json
import os
import re
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from native_lab import ROOT, prepare


class NativeLabTests(unittest.TestCase):
    def test_deployment_provenance(self):
        files = json.loads((ROOT / "VENDOR_MANIFEST.json").read_text())["deployment_files"]
        for name, expected in files.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)

    def test_installed_mcp_reads_actual_comparison_logs(self):
        with tempfile.TemporaryDirectory() as directory:
            lab = Path(directory) / "UCIe TB"
            prepare(lab)
            with self.assertRaises(FileExistsError):
                prepare(lab)
            assets = lab / ".gemini"
            for pattern, count in [("skills/*/SKILL.md",8),("agents/*.md",9),("commands/dv/*.toml",12)]:
                self.assertEqual(len(list(assets.glob(pattern))),count)
            servers = json.loads((assets / "settings.json").read_text())["mcpServers"]
            rules = tomllib.loads((assets / "policies/80-demo.toml").read_text())["rule"]
            parsed_tools = rules[0]["toolName"]
            self.assertIn("mcp_dv-vcs_parse_log", parsed_tools)
            self.assertIn("activate_skill", parsed_tools)
            agent_pattern = rules[2]["argsPattern"]
            self.assertIsNotNone(re.search(agent_pattern, '{"agent_name": "dv-review"}'))
            self.assertIsNone(re.search(agent_pattern, '{"agent_name": "generalist"}'))
            for name, server in servers.items():
                self.assertNotIn("PYTHONPATH", server["env"])
                req = [dict(jsonrpc="2.0", id=1, method="tools/list")]
                if name == "dv-vcs":
                    for i, case in enumerate("AB", 2):
                        req.append(dict(jsonrpc="2.0", id=i, method="tools/call", params=dict(name="parse_log", arguments=dict(log_path=case+".log"))))
                result = subprocess.run([server["command"], *server["args"]], cwd=server["cwd"],
                    input="".join(json.dumps(r)+"\n" for r in req), env={**os.environ, **server["env"]},
                    capture_output=True, text=True, encoding="utf-8", timeout=20, check=True)
                replies = [json.loads(line)["result"] for line in result.stdout.splitlines()]
                self.assertLessEqual(set(server["includeTools"]), {t["name"] for t in replies[0]["tools"]})
                if name == "dv-vcs":
                    for reply, count in zip(replies[1:], [1,0], strict=True):
                        self.assertFalse(reply["isError"])
                        self.assertIn(f'"error_count": {count}',reply["content"][0]["text"])
