# Code Pilot

Code Pilot turns a plain-English software requirement into a working project folder. It researches the stack, writes the source files into `workspace/`, and reviews the generated code before returning a summary.

![Code Pilot Workflow](assets/workflow.jpg)

## How It Works

1. **Supervisor** receives your prompt and coordinates the run while keeping session history in memory for follow-ups.
2. **Research** searches the web via Tavily for up-to-date libraries, patterns, and structure.
3. **Developer** creates folders and writes source files inside `workspace/` using the Filesystem MCP server.
4. **Code Review** reads the generated files and flags bugs, edge cases, and improvements.

## Project Structure

```text
.
├── main.py                  # Streamlit UI (chat + workspace viewer)
├── config.py                # Env loading and shared Gemini model config
├── requirements.txt
├── .env                     # API keys (git-ignored)
├── .gitignore
├── assets/
│   └── workflow.jpg
├── agents/
│   ├── supervisor.py
│   ├── research_agent.py
│   ├── developer_agent.py
│   └── code_review_agent.py
├── tools/
│   ├── mcp_tools.py         # Filesystem MCP client scoped to workspace/
│   └── search_tools.py      # Tavily search tool
└── workspace/               # Generated project output
```

## Setup

### Prerequisites

- Python 3.10+
- Node.js and `npx` (required for `@modelcontextprotocol/server-filesystem`)

### Installation

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### Environment Variables

Add your keys to `.env`:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
```

### Run

```bash
streamlit run main.py
```

Open the **Workspace** view from the top-right button in the app to browse the generated folder tree and inspect individual files.
