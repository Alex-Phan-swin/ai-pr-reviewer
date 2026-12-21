
import logging
from typing import Any

from client.mcp_client import MCPClient

logger = logging.getLogger(__name__)


class ReviewOrchestratorError(Exception):
    """Raised when the review workflow cannot be completed."""


class ReviewOrchestrator:
    """Coordinates the GitHub pull request data collection workflow."""

    def __init__(self, mcp_client: MCPClient | None = None):
        self.mcp_client = mcp_client or MCPClient()

    async def review_pull_request(
        self, owner: str, repo: str, pull_number: int
    ) -> dict[str, Any]:
        """Collect PR metadata, changed files and code diff."""

        if not owner or not repo:
            raise ValueError("Repository owner and name are required.")
        if pull_number <= 0:
            raise ValueError("Pull request number must be positive.")

        arguments = {
            "owner": owner,
            "repo": repo,
            "pull_number": pull_number,
        }

        try:
            async with self.mcp_client as client:
                await client.validate_tools()

                logger.info(
                    "Collecting data for PR #%s in %s/%s",
                    pull_number, owner, repo,
                )

                pull_request = await client.call_tool("get_pull_request", arguments)
                changed_files = await client.call_tool("get_pull_request_files", arguments)
                diff = await client.call_tool("get_pull_request_diff", arguments)

                review_context = {
                    "pull_request": pull_request,
                    "changed_files": changed_files,
                    "diff": diff,
                }

                logger.info("Successfully collected PR data for #%s", pull_number)
                return review_context

        except Exception as exc:
            raise ReviewOrchestratorError(
                f"Failed to collect pull request data: {exc}"
            ) from exc
