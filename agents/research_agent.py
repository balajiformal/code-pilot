from langchain.agents import create_agent
from langchain.tools import tool
from config import extract_text, model
from tools.search_tools import tavily_search_tool

RESEARCH_SYSTEM_PROMPT = """You are a Senior Software Research Engineer.
Given software requirements, use Tavily Search to research:
1. Recommended architecture, libraries, and current best practices.
2. Relevant APIs, patterns, and potential pitfalls.
3. Practical project structure and dependencies.

Provide concise, actionable technical findings for the Developer Agent."""

research_agent = create_agent(
    model=model,
    tools=[tavily_search_tool],
    system_prompt=RESEARCH_SYSTEM_PROMPT,
)


@tool
async def run_research_agent(requirements: str) -> str:
    """Research software requirements, libraries, and best practices using Tavily Search."""
    result = await research_agent.ainvoke(
        {"messages": [{"role": "user", "content": requirements}]}
    )
    return extract_text(result["messages"][-1].content)
