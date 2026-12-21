
import logging
from typing import Any

from client.mcp_client import MCPClient
from models.review import ReviewResult
from services.ai_review_service import AIReviewService

logger = logging.getLogger(__name__)


class ReviewOrchestratorError(Exception):
    """Raised when the review workflow cannot be completed."""


class ReviewOrchestrator:
    """Coordinates GitHub data collection and AI code review."""

    def __init__(self, mcp_client: MCPClient | None = None, ai_review_service: AIReviewService | None = None):
        self.mcp_client = mcp_client or MCPClient()
        self.ai_review_service = ai_review_service or AIReviewService()

    async def review_pull_request(self, owner: str, repo: str, pull_number: int) -> dict[str, Any]:
        """Collect GitHub data and generate an AI code review."""

        if not owner or not repo:
            raise ValueError("Repository owner and name are required.")
        if pull_number <= 0:
            raise ValueError("Pull request number must be positive.")

        arguments = {"owner": owner, "repo": repo, "pull_number": pull_number}

        try:
            async with self.mcp_client as client:
                await client.validate_tools()
                logger.info("Collecting data for PR #%s in %s/%s", pull_number, owner, repo)

                pull_request = await client.call_tool("get_pull_request", arguments)
                changed_files_result = await client.call_tool("get_pull_request_files", arguments)
                diff_result = await client.call_tool("get_pull_request_diff", arguments)

            if isinstance(changed_files_result, list):
                changed_files = changed_files_result
            elif isinstance(changed_files_result, dict):
                changed_files = changed_files_result.get("files", [])
            else:
                raise TypeError(
                    f"Expected list or dict for changed files, "
                    f"got {type(changed_files_result).__name__}"
                )

            if isinstance(diff_result, list):
                diff = "\n".join(str(item) for item in diff_result)
            elif isinstance(diff_result, dict):
                diff = diff_result.get("diff", "")
            else:
                raise TypeError(
                    f"Expected list or dict for diff, "
                    f"got {type(diff_result).__name__}"
                )

            logger.info("Collected %s changed files.", len(changed_files))

            review_result: ReviewResult = await self.ai_review_service.review(
                diff=diff, changed_files=changed_files
            )

            return {
                "pull_request": pull_request,
                "changed_files": changed_files_result,
                "diff": diff_result,
                "review": review_result.model_dump(mode="json"),
            }

        except Exception as exc:
            logger.exception("Pull request review failed.")
            raise ReviewOrchestratorError(f"Failed to review pull request: {exc}") from exc
