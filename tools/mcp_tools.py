import shutil
from langchain_mcp_adapters.client import MultiServerMCPClient
from config import WORKSPACE_DIR

_NPX_CMD = shutil.which("npx") or "npx"

MCP_FILESYSTEM_CONFIG = {
    "filesystem": {
        "command": _NPX_CMD,
        "args": [
            "-y",
            "@modelcontextprotocol/server-filesystem",
            str(WORKSPACE_DIR),
        ],
        "transport": "stdio",
    }
}


async def get_filesystem_tools():
    client = MultiServerMCPClient(MCP_FILESYSTEM_CONFIG)
    return await client.get_tools()
