import logging
import sys

from mcp.server.fastmcp import FastMCP

from config.settings import get_settings
from repositories.github_repository import GitHubRepository
from server.tools.github_tools import create_github_tool_handlers

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

def create_mcp_server():
    settings = get_settings()
    repository = GitHubRepository(settings)
    mcp = FastMCP("AI Pull Request Reviewer")

    handlers = create_github_tool_handlers(repository)

    mcp.tool()(handlers["get_pull_request"])
    mcp.tool()(handlers["get_pull_request_files"])
    mcp.tool()(handlers["get_pull_request_diff"])

    return mcp, repository


def main():
    mcp, repository = create_mcp_server()

    try:
        logger.info("Starting AI Pull Request Reviewer MCP server")
        mcp.run(transport="stdio")
    finally:
        import asyncio
        asyncio.run(repository.close())


if __name__ == "__main__":
    main()