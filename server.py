import os
from pathlib import Path
import httpx
import base64
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv(Path(__file__).parent / ".env")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
BASE_URL = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


mcp = MCPServer("Github-MCP-Server")

@mcp.tool()
def ping() -> str:
    """Ping the server to check if it's alive."""
    return "Pong!"

@mcp.tool()
def github_whoami () -> str:
    """Get the authenticated user's information from GitHub."""
    if not GITHUB_TOKEN:
        return "The GITHUB_TOKEN environment variable is not set."

    try:
        r=httpx.get(f"{BASE_URL}/user", headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        login = data.get("login", "")
        name = data.get("name", "")
        if login and name:
            return f"Authenticated as {name} ({login})"
        return f"Authenticated as {login}" if login else "Authenticated user information not available."
    except httpx.HTTPStatusError as e:
        return f"HTTP error occurred: {e.response.status_code} - {e.response.text}"
    except httpx.RequestError as e:
        return f"Request error occurred: {str(e)}"

@mcp.tool()
def list_repos() -> str:
    """List the authenticated user's repositories from GitHub."""
    if not GITHUB_TOKEN:
        return "The GITHUB_TOKEN environment variable is not set."

    try:
        r=httpx.get(
            f"{BASE_URL}/user/repos",
            headers=HEADERS,
            timeout=20,
            params={"per_page": 100, "sort": "updated"},
        )
        r.raise_for_status()
        repos = r.json()
        if not repos:
            return "No repositories found."
        lines = []
        for repo in repos:
            name = repo.get("full_name", "")
            private = "Private" if repo.get("private") else "Public"
            lines.append(f"{name} - {private}")
        return "\n".join(lines)
    except httpx.HTTPStatusError as e:
        return f"HTTP error occurred: {e.response.status_code} - {e.response.text}"
    except httpx.RequestError as e:
        return f"Request error occurred: {str(e)}"

@mcp.tool()
def get_file(owner: str, repo: str, path: str, branch: str = "main") -> str:
    if not GITHUB_TOKEN:
        return "The GITHUB_TOKEN environment variable is not set."

    try:
        r = httpx.get(
            f"{BASE_URL}/repos/{owner}/{repo}/contents/{path}",
            headers=HEADERS,
            timeout=20,
            params={"ref": branch} if branch else None
        )
        r.raise_for_status()
        data = r.json()
        content = data.get("content", "")
        encoding = data.get("encoding", "")
        if encoding == "base64":
            return base64.b64decode(content).decode("utf-8")
        return str(content)
    except httpx.HTTPStatusError as e:
        return f"HTTP error occurred: {e.response.status_code} - {e.response.text}"
    except httpx.RequestError as e:
        return f"Request error occurred: {str(e)}"

@mcp.tool() 
def upload_file(owner: str, repo: str, path: str,message: str , content: str, branch: str = "main") -> str:
    if not GITHUB_TOKEN:
        return "The GITHUB_TOKEN environment variable is not set."

    try:
        sha = None
        # Check if the file already exists to get its SHA
        get_r = httpx.get(
            f"{BASE_URL}/repos/{owner}/{repo}/contents/{path}",
            headers=HEADERS,
            timeout=20,
            params={"ref": branch} if branch else None
        )
        if get_r.status_code == 200:
            sha = get_r.json().get("sha")
        elif get_r.status_code != 404:
            return f"HTTP error occurred while checking file existence: {get_r.status_code} - {get_r.text}"

        payload = {
            "message": message,
            "content": base64.b64encode(content.encode("utf-8")).decode("utf-8"),
            "branch": branch
        }
        if sha:
            payload["sha"] = sha  # Include SHA if updating an existing file
        r = httpx.put(
            f"{BASE_URL}/repos/{owner}/{repo}/contents/{path}",
            headers=HEADERS,
            timeout=20,
            json=payload
        )    
        r.raise_for_status()
        data = r.json()
        commit_sha = data.get("commit", {}).get("sha", "")
        return f"File uploaded successfully. Commit SHA: {commit_sha}"
    except httpx.HTTPStatusError as e:
        return f"HTTP error occurred: {e.response.status_code} - {e.response.text}"
    except httpx.RequestError as e:
        return f"Request error occurred: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport='stdio')