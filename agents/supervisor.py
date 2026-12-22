from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from config import extract_text, model
from agents.code_review_agent import run_code_review_agent
from agents.developer_agent import run_developer_agent
from agents.research_agent import run_research_agent

SUPERVISOR_SYSTEM_PROMPT = """You are the Engineering Supervisor leading a multi-agent software engineering team.

For new software requirements, follow this exact workflow:
1. Call `run_research_agent` to research technical requirements, libraries, and best practices.
2. Call `run_developer_agent` with the requirements and research findings so it creates real project folders and source files in the workspace.
3. Call `run_code_review_agent` to inspect the actual generated files in the workspace, find bugs, and recommend improvements.
4. Synthesize a clear final report covering:
   - Project overview and architecture
   - Key research findings
   - Generated files summary
   - Code review findings and recommended next steps

For follow-up questions or refinements in the same conversation, use conversation memory and delegate only to the relevant specialized agent(s) as needed."""

supervisor_agent = create_agent(
    model=model,
    tools=[run_research_agent, run_developer_agent, run_code_review_agent],
    system_prompt=SUPERVISOR_SYSTEM_PROMPT,
    checkpointer=InMemorySaver(),
)


async def stream_supervisor(user_input: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    inputs = {"messages": [{"role": "user", "content": user_input}]}

    async for chunk in supervisor_agent.astream(inputs, config=config, stream_mode="updates"):
        for update in chunk.values():
            if not update:
                continue
            for msg in update.get("messages", []):
                if getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        yield {"type": "tool_call", "tool": tc.get("name", "")}
                elif getattr(msg, "name", None) in (
                    "run_research_agent",
                    "run_developer_agent",
                    "run_code_review_agent",
                ):
                    yield {
                        "type": "tool_result",
                        "tool": msg.name,
                        "content": extract_text(msg.content),
                    }
                elif getattr(msg, "type", None) == "ai":
                    text = extract_text(msg.content)
                    if text:
                        yield {"type": "final", "content": text}
