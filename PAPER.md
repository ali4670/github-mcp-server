# MCP GitHub Server — A to Z (How It Works)

This paper explains the **GitHub MCP server** in this folder from the ground up: what MCP is, why this server exists, how it connects to GitHub, how each tool works, and how to run/demo it safely.

It is written to be understandable even if you are new to MCP.

---

## 1) What problem this solves

An AI assistant is good at reasoning and generating text, but it cannot safely "just access GitHub" by itself. It needs a controlled interface.

This project provides that interface as an **MCP server**:

- The AI can call specific tools (like `list_repos` or `get_file`)
- The server executes the real API calls
- The server returns results in a structured way
- Secrets (GitHub token) stay in local environment config, not in prompts

This is safer and more reliable than asking the model to guess API calls or paste tokens into chat.

---

## 2) What MCP is (simple explanation)

**MCP (Model Context Protocol)** is a standard way for an AI client to connect to external tools and data sources.

Think of MCP like a USB-C port for AI tools:

- **Client** (OpenCode, Claude Desktop, etc.) = the device using tools
- **Server** (this project) = the adapter exposing tools
- **Tools** = named functions the client can call

### MCP roles in this project

- **MCP Client:** OpenCode
- **MCP Server:** `server.py` in this folder (`Github-MCP-Server`)
- **Transport:** `stdio` (standard input/output)
- **External system:** GitHub REST API

### Why stdio?

`stdio` means the client starts your server as a local process and talks to it through stdin/stdout.

- Simple for local development
- No web server/port required
- Great for personal tools

**Important rule:** in stdio MCP servers, do **not** print debug text to stdout. stdout is reserved for MCP protocol messages.

---

## 3) Project goal

Build a real MCP server that can:

1. Prove it is connected (`ping`)
2. Prove GitHub authentication works (`github_whoami`)
3. Read GitHub data (`list_repos`, `get_file`)
4. Write GitHub data (`upload_file`)

This is a strong "real tool integration" project for a CV/portfolio because it uses a real API, real auth, and real side effects.

---

## 4) Tech stack and dependencies

### Core stack

- **Python**: implementation language
- **uv**: project/dependency manager and runner
- **MCP Python SDK (`mcp[cli]`)**: defines the MCP server and tools
- **httpx**: sends HTTP requests to GitHub API
- **python-dotenv**: loads `.env` variables

### From `pyproject.toml`

- `httpx>=0.29.0`
- `mcp[cli]>=2.3.0`
- `python-dotenv>=1.2.4`

---

## 5) Folder walkthrough

```text
Mcp-Github/
├── server.py          # Actual MCP server entry point (tools live here)
├── README.md          # Setup and usage summary
├── PAPER.md           # This detailed explanation
├── pyproject.toml     # Dependencies and project metadata
├── uv.lock            # Locked dependency versions
├── .env               # Local secret config (GITHUB_TOKEN) - do not commit
├── .gitignore         # Protects secrets and local env files
└── src/mcp_github/    # Package scaffold (default uv project structure)
```

### Which file actually runs?

OpenCode runs this command (from config):

```bash
uv run --directory E:\AI\Mcp-Github python server.py
```

So `server.py` is the real runtime entry point.

---

## 6) The server code, explained step by step

This section explains `server.py` in the same order as the code.

### 6.1 Imports

```python
import os
from pathlib import Path
import httpx
import base64
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer
```

What each import is for:

- `os` → read environment variables (`GITHUB_TOKEN`)
- `Path` → build a reliable path to `.env`
- `httpx` → call GitHub REST API endpoints
- `base64` → encode/decode file content for GitHub Contents API
- `load_dotenv` → load `.env` into environment variables
- `MCPServer` → create the MCP server and register tools

### 6.2 Load environment variables

```python
load_dotenv(Path(__file__).parent / ".env")
```

This loads the `.env` file next to `server.py`.

Why this is good:

- token is not hardcoded in code
- token is not committed (because `.gitignore` ignores `.env`)
- config can change without editing code

### 6.3 Configure GitHub API constants

```python
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
BASE_URL = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
```

- `GITHUB_TOKEN`: your PAT (secret)
- `BASE_URL`: GitHub REST API root
- `HEADERS`:
  - `Authorization` proves who you are
  - `Accept` requests GitHub's recommended JSON media type
  - `X-GitHub-Api-Version` pins the API version for stable behavior

### 6.4 Create the MCP server

```python
mcp = MCPServer("Github-MCP-Server")
```

This creates a server instance named `Github-MCP-Server`. OpenCode will display/use this server identity.

### 6.5 Start the server (stdio)

```python
if __name__ == "__main__":
    mcp.run(transport='stdio')
```

This starts the MCP server and listens for tool calls over stdio.

---

## 7) The tools (what each one does)

## 7.1 `ping()` — connectivity test

**Purpose:** confirm the server process is alive and MCP tool calls work.

**Input:** none  
**Output:** `"Pong!"`

Why it matters: when debugging MCP setup, this is the fastest smoke test.

---

## 7.2 `github_whoami()` — authentication test (first real GitHub call)

**Purpose:** confirm the token works and identify the authenticated account.

### What happens internally

1. Checks if `GITHUB_TOKEN` exists
2. Sends `GET /user` to GitHub API
3. Reads `login` and `name` from JSON response
4. Returns a friendly string like:
   - `Authenticated as Ali ahmed sabry El-hawashy (ali4670)`

### Why this is the best "first step"

If `github_whoami` works, you know:

- the server is running
- `.env` was loaded
- the token is valid
- network access to GitHub API works
- your MCP client can call tools successfully

If it fails, the error usually tells you what to fix (401 bad token, 403 permission, etc.).

---

## 7.3 `list_repos()` — read account repositories

**Purpose:** list repos visible to the authenticated user.

### API call

`GET /user/repos?per_page=100&sort=updated`

### What it returns

A text list like:

```text
ali4670/Jocker-version-2 - Public
ali4670/Vercal-St - Public
...
```

### Notes

- Includes public/private visibility label
- Uses the authenticated endpoint (`/user/repos`), so it reflects your account/token access
- Currently returns up to 100 repos (first page only)

---

## 7.4 `get_file()` — read a file from a GitHub repo

**Purpose:** fetch a file from a repository and return its contents.

### Inputs

- `owner` (repo owner/org or username)
- `repo` (repository name)
- `path` (file path inside repo)
- `branch` (default: `main`)

### API call

`GET /repos/{owner}/{repo}/contents/{path}?ref={branch}`

### Important detail: GitHub returns Base64

GitHub Contents API usually returns file content as Base64 (not plain text).  
The tool decodes it:

```python
base64.b64decode(content).decode("utf-8")
```

Then returns readable text to the MCP client.

### Why this tool is useful

- Read READMEs for audits
- Inspect project files remotely
- Let the AI analyze repo content before proposing edits

---

## 7.5 `upload_file()` — create or update a file

**Purpose:** create a new file or update an existing file in a repo.

### Inputs

- `owner`, `repo`, `path`, `branch`
- `message` (commit message)
- `content` (new file content as plain text)

### API call

`PUT /repos/{owner}/{repo}/contents/{path}`

### The key GitHub rule (SHA)

GitHub requires a file `sha` when **updating** an existing file.

So the tool does this:

1. **Check if file exists** with `GET /contents/...`
2. If it exists (`200`) → capture `sha`
3. If it does not exist (`404`) → continue (new file)
4. Base64-encode the new content
5. Send `PUT` request with:
   - `message`
   - `content` (Base64)
   - `branch`
   - `sha` (only if updating)
6. Return the commit SHA on success

This is why the same tool can handle both "create" and "update".

---

## 8) How the GitHub connection works (auth, step by step)

This is the part many people miss, so here is the exact flow.

## Step 1 — You create a token in GitHub

You generate a **Fine-grained Personal Access Token (PAT)** in GitHub settings.

That token represents:

- *who* is calling (your GitHub identity)
- *what* they can access (selected repos)
- *which actions* they can perform (permissions)

## Step 2 — You store the token locally in `.env`

```env
GITHUB_TOKEN=github_pat_...
```

The server reads it at startup using `dotenv` + `os.getenv()`.

## Step 3 — The server attaches the token to every request

For each GitHub API call, the server sends headers:

```python
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    ...
}
```

GitHub checks this token on every request.

## Step 4 — GitHub authorizes (or rejects) the request

Examples:

- `200 OK` → token valid and allowed
- `401 Unauthorized` → token missing/invalid
- `403 Forbidden` → token valid but missing permission
- `404 Not Found` → repo/file not found (or no access)

## Step 5 — The server returns a useful result to the AI

Instead of raw HTTP complexity, the tool returns a clear message (or file content / commit SHA).

---

## 9) OpenCode configuration (how the client launches this server)

Your global OpenCode config registers this server under `mcp.servers.github`:

```jsonc
{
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

### What this means

- `type: "local"` → OpenCode starts a local process
- `command` → exactly how to start the server
- `uv run --directory ...` → run in the correct project folder/environment
- `python server.py` → launch the MCP server entry point

When OpenCode starts, it can launch this process and talk MCP over stdio.

---

## 10) End-to-end demo flow (A to Z)

This is a good demo script for a README video or live presentation.

### Demo A — Prove the server works
1. Call `ping`
2. Expect `Pong!`

### Demo B — Prove GitHub auth works
1. Call `github_whoami`
2. Expect your GitHub name + username

### Demo C — Read data from GitHub
1. Call `list_repos`
2. Pick one repo
3. Call `get_file` on its `README.md`

### Demo D — Write data to GitHub
1. Call `upload_file` with a test path (e.g. `mcp-upload-test.txt`)
2. Expect a success message with commit SHA
3. Call `get_file` on that same path to verify content

That sequence proves the full loop: **MCP client -> MCP server -> GitHub API -> back to client**.

---

## 11) Error handling and debugging

The server catches two main classes of errors:

- `httpx.HTTPStatusError` → GitHub responded, but with an error status (401/403/404/etc.)
- `httpx.RequestError` → network/connection/timeout issue

It also checks for a missing token before making requests.

### Common issues

- **Missing token**: `GITHUB_TOKEN environment variable is not set`
- **401 Unauthorized**: token invalid/expired/revoked
- **403 Forbidden**: token lacks required repo permissions (e.g., Contents R/W for upload)
- **404 Not Found**: wrong owner/repo/path/branch, or token cannot access that repo
- **MCP not showing in OpenCode**: config path/JSON issue, wrong command path, or server crashed on startup

### Debug checklist

1. `uv run python server.py` (does it start?)
2. Check `.env` exists and has `GITHUB_TOKEN`
3. Check OpenCode config path and JSON syntax
4. Restart/reload OpenCode after config changes
5. Test `ping`, then `github_whoami`

---

## 12) Security and good practices

- Never commit `.env`
- Use least-privilege PAT permissions
- Prefer fine-grained tokens scoped to selected repos
- Rotate tokens if leaked
- Avoid printing secrets in logs
- Keep stdio clean (no `print()` debugging)

### Production-minded improvements (next steps)

- Return structured JSON errors (code + message + hint)
- Add logging to stderr/file (not stdout)
- Add tests/mocks for GitHub API responses
- Add support for binary files and larger file workflows
- Add tools for branches, PRs, issues, and commits

---

## 13) What this project proves (CV angle)

This project is more than a script. It shows you can:

- design an AI tool interface (MCP tools)
- integrate with a real third-party API
- handle authentication securely
- reason about protocol constraints (stdio)
- implement real read/write workflows (including SHA update logic)
- debug configuration and permissions issues end-to-end

That is exactly the kind of practical engineering signal recruiters look for in AI/backend/tooling projects.