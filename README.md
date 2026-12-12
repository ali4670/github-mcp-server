# GitHub MCP Server

![Project banner](./assets/banner.svg)

A real, working **Model Context Protocol (MCP)** server that connects an AI client (OpenCode) to the **GitHub REST API**.  
It lets an AI assistant authenticate as a GitHub user, list repositories, read files, and create/update files in GitHub repos — through safe, structured MCP tools.

> Built with Python, `uv`, `mcp` (Python MCP SDK v2), `httpx`, and a GitHub Personal Access Token (PAT).

---

## Why this project matters

This project demonstrates practical AI/tooling engineering skills:

- Building an MCP server from scratch (tool design + stdio transport)
- Integrating a real external API (GitHub REST API)
- Secure credential handling with environment variables (`.env`)
- Reading/writing remote repository content (Base64 encoding/decoding, SHA-aware updates)
- Debugging real-world auth/permission issues (fine-grained PAT scopes)

---

## Features (MCP Tools)

| Tool | What it does |
|---|---|
| `ping` | Health check to confirm the MCP server is running |
| `github_whoami` | Returns the authenticated GitHub user (name + login) |
| `list_repos` | Lists repositories visible to the authenticated user (public/private) |
| `get_file(owner, repo, path, branch="main")` | Reads a file from a GitHub repo and decodes its content |
| `upload_file(owner, repo, path, message, content, branch="main")` | Creates or updates a file (handles existing-file SHA automatically) |

---

## How it works (high level)

1. **OpenCode (MCP client)** starts this server as a local process using the command from `opencode.jsonc`.
2. The server runs over **stdio** (standard input/output) using MCP.
3. OpenCode discovers the available tools (`ping`, `github_whoami`, etc.).
4. When a tool is called, the server makes an HTTPS request to the **GitHub REST API** (`https://api.github.com`) using your PAT.
5. GitHub returns JSON; the server formats a clean result and returns it to the client.

For the full A-to-Z explanation, see **[PAPER.md](./PAPER.md)**.

---

## Architecture

```text
User prompt
   |
   v
OpenCode (MCP Client)
   |  MCP over stdio (JSON-RPC messages)
   v
GitHub MCP Server (this project, Python)
   |  HTTPS + Bearer token (GitHub PAT)
   v
GitHub REST API (api.github.com)
   |
   v
GitHub repositories / files / user data
```

---

## Project structure

```text
Mcp-Github/
├── server.py          # MCP server + GitHub tools (main entry point)
├── PAPER.md           # A-to-Z paper: how MCP and this server work
├── README.md          # Project overview and setup
├── pyproject.toml     # Project metadata + dependencies (uv)
├── uv.lock            # Locked dependencies
├── .env               # Local secrets (NOT committed)
├── .env.example       # Example env vars (safe to commit)
├── .gitignore         # Ignores .env, .venv, caches, etc.
└── src/mcp_github/    # Package scaffold (not used by server.py entry)
```

---

## Requirements

- Python 3.13+ (project currently uses Python 3.13)
- [`uv`](https://docs.astral.sh/uv/) installed
- A GitHub account
- A GitHub **Fine-grained Personal Access Token (PAT)**
- OpenCode (or another MCP-compatible client)

---

## Setup (A to Z)

### 1) Clone the repository

```bash
git clone <your-repo-url>
cd Mcp-Github
```

### 2) Install dependencies

```bash
uv sync
```

This creates/uses a virtual environment and installs dependencies from `pyproject.toml` / `uv.lock`.

### 3) Create a GitHub Fine-grained PAT

1. Go to GitHub → **Settings**
2. **Developer settings** → **Personal access tokens** → **Fine-grained tokens**
3. Click **Generate new token**
4. Choose a name and expiration
5. Repository access: select the repos you want (or all repos, if needed)
6. Permissions (minimum recommended):
   - **Metadata**: Read (usually required)
   - **Contents**: Read (for `get_file`, listing/reading repo content)
   - **Contents**: Read and Write (required for `upload_file`)
7. Generate and copy the token

> Important: GitHub shows the token only once. Save it securely.

### 4) Create your `.env` file

Create a `.env` file in the project root:

```env
GITHUB_TOKEN=github_pat_your_token_here
```

You can also copy from `.env.example` and fill in the real value.

### 5) Run the server manually (optional smoke test)

```bash
uv run python server.py
```

The server will start and wait for MCP stdio messages (this is normal).  
If you run it directly in a terminal, it may look like it is "hanging" because it is waiting for an MCP client.

### 6) Configure OpenCode MCP (global config)

Add this to your global OpenCode config (`C:\Users\DK\.config\opencode\opencode.jsonc`):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "github": {
        "type": "local",
        "command": ["uv", "run", "--directory", "E:\\AI\\Mcp-Github", "python", "server.py"]
      }
    }
  }
}
```

### 7) Restart / reload MCP in OpenCode

After changing config or server code, reload OpenCode Desktop or restart the MCP connection so it launches the updated server.

### 8) Verify the connection

In OpenCode, ask the agent to use the GitHub MCP tools:

- `ping` → should return `Pong!`
- `github_whoami` → should return your GitHub identity
- `list_repos` → should list your repos

---

## Demo (example tool calls)

### Health check
- Tool: `ping`
- Result: `Pong!`

### Who am I?
- Tool: `github_whoami`
- Result: `Authenticated as Ali ahmed sabry El-hawashy (ali4670)`

### List repos
- Tool: `list_repos`
- Result: lines like `ali4670/SomeRepo - Public`

### Read a file
- Tool: `get_file`
- Args:
  - `owner="ali4670"`
  - `repo="Vercal-St"`
  - `path="README.md"`
  - `branch="main"`

### Create/update a file
- Tool: `upload_file`
- Args:
  - `owner="ali4670"`
  - `repo="Vercal-St"`
  - `path="mcp-upload-test.txt"`
  - `message="Test MCP upload_file tool"`
  - `content="Hello from MCP GitHub server"`
  - `branch="main"`
- Result: returns the commit SHA on success

---

## Security notes

- **Never commit `.env`** (it contains your PAT).
- Use a **fine-grained PAT** with the minimum permissions needed.
- Prefer repository-scoped access instead of "all repositories" when possible.
- Rotate/revoke tokens if exposed.
- This server currently returns API error text directly for debugging; for production, sanitize error output.

---

## Known limitations / next improvements

- `get_file` assumes UTF-8 text content (binary files will not decode nicely).
- No pagination beyond the first 100 repos in `list_repos`.
- No tool yet for creating repos, branches, PRs, or issues (easy next steps).
- The `src/mcp_github` package scaffold is not the active runtime entrypoint (the server runs from `server.py`).
- Error handling can be standardized into structured JSON responses.

---

## Related docs

- [PAPER.md](./PAPER.md) — Full A-to-Z explanation of MCP and this server
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [GitHub REST API docs](https://docs.github.com/en/rest)
- [OpenCode MCP docs](https://opencode.ai/docs/mcp/) (configuration reference)