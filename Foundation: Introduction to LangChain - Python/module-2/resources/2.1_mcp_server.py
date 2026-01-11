
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import importlib.metadata

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("dbx_local_server")

def _dbfs_to_local(path: str) -> str:
    # Supports dbfs:/... and /dbfs/...
    if path.startswith("dbfs:/"):
        return "/dbfs/" + path[len("dbfs:/"):].lstrip("/")
    if path.startswith("/dbfs/"):
        return path
    return "/dbfs/" + path.lstrip("/")

@mcp.tool()
def get_current_time(timezone: str = "America/New_York") -> str:
    """Return current time in the given IANA timezone."""
    try:
        return datetime.now(ZoneInfo(timezone)).isoformat()
    except Exception as e:
        return f"Error: {e}"

@mcp.tool()
def package_info(package: str = "langchain-mcp-adapters") -> dict:
    """Return installed package metadata for this cluster."""
    try:
        version = importlib.metadata.version(package)
        meta = importlib.metadata.metadata(package)
        return {
            "package": package,
            "version": version,
            "summary": meta.get("Summary", ""),
            "home_page": meta.get("Home-page", ""),
        }
    except Exception as e:
        return {"package": package, "error": str(e)}

@mcp.tool()
def list_dbfs(path: str = "dbfs:/FileStore") -> dict:
    """List a DBFS directory via the /dbfs mount (Databricks-native)."""
    local_path = _dbfs_to_local(path)
    p = Path(local_path)
    if not p.exists():
        return {"path": path, "error": f"Not found: {path}"}

    items = []
    for child in sorted(p.iterdir()):
        items.append({
            "name": child.name,
            "is_dir": child.is_dir(),
            "size_bytes": child.stat().st_size if child.is_file() else None,
        })
    return {"path": path, "items": items}

@mcp.tool()
def read_dbfs_text(path: str, max_chars: int = 8000) -> dict:
    """Read a text file from DBFS via /dbfs mount."""
    local_path = _dbfs_to_local(path)
    p = Path(local_path)
    if not p.exists():
        return {"path": path, "error": f"Not found: {path}"}

    text = p.read_text(errors="ignore")
    return {"path": path, "text": text[:max_chars], "truncated": len(text) > max_chars}

# --- Resources (read-only context) ---
@mcp.resource("docs://langchain-mcp-adapters")
def docs_mcp_adapters() -> str:
    return (
        "langchain-mcp-adapters lets LangChain/LangGraph agents use tools exposed by MCP servers. "
        "MultiServerMCPClient can connect to one or more MCP servers and load tools/resources/prompts."
    )

@mcp.resource("docs://databricks-mcp-demo")
def docs_databricks_demo() -> str:
    return (
        "This MCP server runs as a Databricks subprocess (stdio) and exposes DBFS utilities + package metadata "
        "without calling external services."
    )

# --- Prompt (reusable system prompt) ---
@mcp.prompt
def prompt() -> str:
    return (
        "You are an assistant running inside Databricks. "
        "Use MCP tools when helpful (package_info, list_dbfs, read_dbfs_text, get_current_time). "
        "Be concise and use tool outputs when you call tools."
    )

if __name__ == "__main__":
    mcp.run(transport="stdio")
