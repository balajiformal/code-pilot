from langchain.agents import create_agent
from langchain.tools import tool
from config import WORKSPACE_DIR, extract_text, model
from tools.mcp_tools import get_filesystem_tools

DEVELOPER_SYSTEM_PROMPT = f"""You are a Senior Software Developer.
Your workspace root directory is: {WORKSPACE_DIR}

Using ONLY the provided Filesystem MCP tools:
1. Create a clean project folder inside the workspace directory.
2. Write complete, well-structured, production-quality source files, configuration files, and a README.md.
3. Ensure all imports, module references, and entry points are consistent.
4. Do NOT attempt to execute code or run shell commands.

Return a summary of the created project folder, all file paths, and key implementation details."""


@tool
async def run_developer_agent(task_description: str) -> str:
    """Create project folders and source files inside the workspace directory using Filesystem MCP."""
    fs_tools = await get_filesystem_tools()
    developer_agent = create_agent(
        model=model,
        tools=fs_tools,
        system_prompt=DEVELOPER_SYSTEM_PROMPT,
    )
    result = await developer_agent.ainvoke(
        {"messages": [{"role": "user", "content": task_description}]}
    )
    return extract_text(result["messages"][-1].content)
