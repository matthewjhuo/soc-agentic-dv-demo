"""Start the pinned framework MCP server without a PYTHONPATH override."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor/framework/src"))
from dv_agent_platform.mcp_servers.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
