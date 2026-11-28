"""Prepare an exclusive synthetic TB workspace for an interactive Gemini session."""
import argparse
import json
import shutil
import sys
from pathlib import Path

from ucie_demo.model import simulate
from ucie_demo.checker import scoreboard_failures

ROOT = Path(__file__).resolve().parent
FW = ROOT / "vendor/framework"
sys.path.insert(0, str(FW / "scripts"))
from install import FrameworkInstaller


def prepare(root):
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    FrameworkInstaller(apply=True).install_project(root)
    for directory in ("spec", "rtl", "tb"):
        shutil.copytree(ROOT / directory, root / directory)
    (root / "ucie_demo").mkdir()
    for name in ("__init__", "model", "checker"):
        shutil.copyfile(ROOT / "ucie_demo" / (name + ".py"), root / "ucie_demo" / (name + ".py"))
    for name, fault in [("A", "crc"), ("B", None)]:
        trace, _ = simulate(fault)
        trace_text = "\n".join(json.dumps(row) for row in trace)
        (root / f"{name}.jsonl").write_text(trace_text + "\n", encoding="utf-8")
        errors = scoreboard_failures(trace)
        lines = ["Synthetic Python scoreboard"] + [f"UVM_ERROR @{cycle*10}ns synthetic mismatch cycle={cycle}" for cycle in errors]
        (root / f"{name}.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    settings_file = root / ".gemini/settings.json"
    settings = json.loads(settings_file.read_text())
    for server in settings["mcpServers"].values():
        profile = server["args"][-1]
        server.update(command=sys.executable, cwd=str(root),
                      args=["-I", "-X", "utf8", str(ROOT / "native_mcp.py"), profile,
                            "--project-root", str(root)])
        server["env"].pop("PYTHONPATH", None)
        server["env"].update(DV_AGENT_DRY_RUN="true", DV_ALLOW_EXTERNAL_UPLOAD="false")
    allowed = {"dv-vcs":["parse_log","inspect_sv_context"], "dv-verdi":["suggest_window"], "dv-regression":["cluster_failures"], "dv-p4":["status"], "dv-jira":["get_issue"], "dv-ado":["get_work_item"]}
    for name, server in settings["mcpServers"].items():
        server["includeTools"] = allowed[name]
    for event, filename in [("BeforeTool","before_tool_guard"),("AfterTool","after_tool_audit")]:
        settings["hooks"][event][0]["hooks"][0]["command"] = f'python ".gemini/hooks/{filename}.py"'
    settings_file.write_text(json.dumps(settings,indent=2),encoding="utf-8")
    roles = sorted(p.stem for p in (root/".gemini/agents").glob("*.md"))
    read_tools = ["activate_skill"] + [
        f"mcp_{server}_{tool}" for server, tools in allowed.items() for tool in tools
    ]
    agent_pattern = r'"agent_name":\s*"(' + "|".join(roles) + ')"'
    policy = (
        f"[[rule]]\ntoolName = {json.dumps(roles + read_tools)}\n"
        'decision = "allow"\npriority = 600\n\n'
        '[[rule]]\ntoolName = "invoke_agent"\ndecision = "deny"\npriority = 700\n\n'
        '[[rule]]\ntoolName = "invoke_agent"\n'
        f"argsPattern = {json.dumps(agent_pattern)}\n"
        'decision = "allow"\npriority = 710\n\n'
        '[[rule]]\ntoolName = ["write_file","replace","run_shell_command","exit_plan_mode"]\n'
        'decision = "deny"\npriority = 998\n'
    )
    (root/".gemini/policies/80-demo.toml").write_text(policy,encoding="utf-8")
    (root/"dv_project.json").write_text(json.dumps(dict(project_id="ucie-lab",dry_run=True,adapter_mode="mock",allow_external_upload=False)),encoding="utf-8")
    (root/"GEMINI.md").write_text("Use only this synthetic workspace and project DV specialists. Read spec/requirements.md. A and B are separate Python runs. Each JSONL line is one cycle. RTL and SVA are illustrations. Never infer normative UCIe compliance. Do not edit, use shell, access credentials, or run EDA. Use the registered read-only DV tools and independent dv-review. Report unavailable calls explicitly.\n",encoding="utf-8")
    print(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    prepare(parser.parse_args().workspace)
