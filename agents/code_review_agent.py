from langchain.agents import create_agent
from langchain.tools import tool
from config import WORKSPACE_DIR, extract_text, model
from tools.mcp_tools import get_filesystem_tools

CODE_REVIEW_SYSTEM_PROMPT = f"""You are a Principal Code Reviewer.
Your workspace root directory is: {WORKSPACE_DIR}

Using ONLY the provided Filesystem MCP tools:
1. List the generated project directories and files inside the workspace.
2. Read the actual generated source files.
3. Identify bugs, missing edge cases, security or configuration issues, and code quality problems.
4. Provide clear, actionable improvements and a structured review report.

Do NOT modify files unless explicitly asked, and do NOT execute code or shell commands."""


@tool
async def run_code_review_agent(review_request: str) -> str:
    """Inspect generated files in the workspace using Filesystem MCP and produce a code review report."""
    fs_tools = await get_filesystem_tools()
    code_review_agent = create_agent(
        model=model,
        tools=fs_tools,
        system_prompt=CODE_REVIEW_SYSTEM_PROMPT,
    )
    result = await code_review_agent.ainvoke(
        {"messages": [{"role": "user", "content": review_request}]}
    )
    return extract_text(result["messages"][-1].content)
