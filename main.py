import os
import uuid
from pathlib import Path
import anyio
import streamlit as st
from agents.supervisor import stream_supervisor
from config import WORKSPACE_DIR

AGENTS = [
    ("supervisor", "Supervisor", "Coordinates workflow"),
    ("run_research_agent", "Research", "Researches requirements"),
    ("run_developer_agent", "Developer", "Builds project files"),
    ("run_code_review_agent", "Code Review", "Reviews generated code"),
]

TOOL_TO_AGENT = {
    "run_research_agent": "Research Agent",
    "run_developer_agent": "Developer Agent",
    "run_code_review_agent": "Code Review Agent",
}

STICKY_CSS = """
<style>
div[data-testid="stVerticalBlock"]:has(#code-pilot-header) {
    position: sticky;
    top: 2.8rem;
    z-index: 99;
    backdrop-filter: blur(12px);
    padding-top: 0.4rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid rgba(128, 128, 128, 0.2);
}
</style>
"""


def build_workspace_tree(root: Path) -> str:
    if not root.exists():
        return "workspace/ (empty)"

    lines = [f"{root.name}/"]

    def _walk(directory: Path, prefix: str = "") -> None:
        entries = sorted(
            [p for p in directory.iterdir() if p.name != ".gitkeep"],
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
        for index, entry in enumerate(entries):
            is_last = index == len(entries) - 1
            connector = "└── " if is_last else "├── "
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                _walk(entry, prefix + extension)

    _walk(root)
    return "\n".join(lines) if len(lines) > 1 else "workspace/ (no generated files yet)"


def list_workspace_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(
        [p for p in root.rglob("*") if p.is_file() and p.name != ".gitkeep"],
        key=lambda p: str(p).lower(),
    )


def init_session_state() -> None:
    defaults = {
        "page": "chat",
        "thread_id": str(uuid.uuid4()),
        "chat_history": [],
        "agent_states": {key: "Ready" for key, _, _ in AGENTS},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_agent_strip(placeholder, states: dict[str, str]) -> None:
    with placeholder.container():
        cols = st.columns(len(AGENTS))
        for col, (key, title, subtitle) in zip(cols, AGENTS):
            state = states.get(key, "Ready")
            badge = {"Ready": "⚪ Ready", "Running": "🔵 Running", "Done": "🟢 Done"}.get(state, state)
            with col:
                st.markdown(
                    f"""
                    <div style="border:1px solid rgba(128,128,128,0.25);border-radius:10px;padding:10px 12px;">
                        <div style="font-size:0.78rem;opacity:0.7;">{badge}</div>
                        <div style="font-weight:600;font-size:0.95rem;margin-top:2px;">{title}</div>
                        <div style="font-size:0.75rem;opacity:0.65;">{subtitle}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


async def run_team_stream(
    prompt: str,
    thread_id: str,
    strip_placeholder,
    status_box,
    activity_placeholder,
    final_placeholder,
) -> dict:
    states = {key: "Ready" for key, _, _ in AGENTS}
    states["supervisor"] = "Running"
    render_agent_strip(strip_placeholder, states)

    activities = ["**Supervisor** analyzing requirements..."]
    activity_placeholder.markdown("\n".join(f"- {a}" for a in activities))

    final_response = ""

    async for event in stream_supervisor(prompt, thread_id):
        event_type = event.get("type")
        tool_name = event.get("tool", "")

        if event_type == "tool_call":
            if tool_name in states:
                states[tool_name] = "Running"
                render_agent_strip(strip_placeholder, states)
            label = TOOL_TO_AGENT.get(tool_name, tool_name)
            status_box.update(label=f"{label} working...", state="running")
            activities.append(f"Delegated to **{label}**")
            activity_placeholder.markdown("\n".join(f"- {a}" for a in activities))

        elif event_type == "tool_result":
            if tool_name in states:
                states[tool_name] = "Done"
                render_agent_strip(strip_placeholder, states)
            label = TOOL_TO_AGENT.get(tool_name, tool_name)
            activities.append(f"**{label}** finished")
            activity_placeholder.markdown("\n".join(f"- {a}" for a in activities))

        elif event_type == "final":
            final_response = event.get("content", "")
            final_placeholder.markdown(final_response)

    states["supervisor"] = "Done"
    render_agent_strip(strip_placeholder, states)
    status_box.update(label="Completed", state="complete")

    return {"final_response": final_response, "states": states}


def render_sidebar() -> None:
    with st.sidebar:
        st.subheader("Session")
        st.caption(f"Thread: `{st.session_state.thread_id[:8]}...`")
        if st.button("New Session", use_container_width=True):
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.chat_history = []
            st.session_state.agent_states = {key: "Ready" for key, _, _ in AGENTS}
            st.session_state.page = "chat"
            st.rerun()

        st.divider()
        st.subheader("Environment")
        has_google = bool(os.getenv("GOOGLE_API_KEY", "").strip())
        has_tavily = bool(os.getenv("TAVILY_API_KEY", "").strip())
        st.write(f"{'🟢' if has_google else '🔴'} `GOOGLE_API_KEY`")
        st.write(f"{'🟢' if has_tavily else '🔴'} `TAVILY_API_KEY`")


def render_workspace_page() -> None:
    with st.container():
        st.markdown('<div id="code-pilot-header"></div>', unsafe_allow_html=True)
        col_title, col_btn = st.columns([6, 1.5])
        with col_title:
            st.title("Code Pilot — Workspace")
        with col_btn:
            st.write("")
            if st.button("← Back to Chat", use_container_width=True):
                st.session_state.page = "chat"
                st.rerun()

    st.write("")
    col_tree, col_preview = st.columns([1, 2])
    with col_tree:
        st.subheader("Project Structure")
        st.code(build_workspace_tree(WORKSPACE_DIR), language="text")
    with col_preview:
        st.subheader("File Viewer")
        files = list_workspace_files(WORKSPACE_DIR)
        if files:
            selected = st.selectbox(
                "Select a file",
                files,
                format_func=lambda p: str(p.relative_to(WORKSPACE_DIR)),
            )
            if selected:
                st.code(selected.read_text(encoding="utf-8", errors="replace"))
        else:
            st.info("No generated files in workspace yet.")


def render_chat_page() -> None:
    with st.container():
        st.markdown('<div id="code-pilot-header"></div>', unsafe_allow_html=True)
        col_title, col_btn = st.columns([6, 1.5])
        with col_title:
            st.title("Code Pilot")
        with col_btn:
            st.write("")
            if st.button("📁 Workspace", use_container_width=True):
                st.session_state.page = "workspace"
                st.rerun()

        strip_placeholder = st.empty()
        render_agent_strip(strip_placeholder, st.session_state.agent_states)

    st.write("")
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Describe what to build or ask a follow-up...")
    if prompt:
        if not os.getenv("GOOGLE_API_KEY", "").strip() or not os.getenv("TAVILY_API_KEY", "").strip():
            st.error("Please set GOOGLE_API_KEY and TAVILY_API_KEY in your .env file before running.")
            return

        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.status("Running engineering team...", expanded=True) as status_box:
                activity_placeholder = st.empty()
            final_placeholder = st.empty()

            result = anyio.run(
                run_team_stream,
                prompt,
                st.session_state.thread_id,
                strip_placeholder,
                status_box,
                activity_placeholder,
                final_placeholder,
            )

        st.session_state.agent_states = result["states"]
        if result["final_response"]:
            st.session_state.chat_history.append(
                {"role": "assistant", "content": result["final_response"]}
            )


def main() -> None:
    st.set_page_config(
        page_title="Code Pilot",
        page_icon="⚡",
        layout="wide",
    )
    st.markdown(STICKY_CSS, unsafe_allow_html=True)
    init_session_state()
    render_sidebar()

    if st.session_state.page == "workspace":
        render_workspace_page()
    else:
        render_chat_page()


if __name__ == "__main__":
    main()
