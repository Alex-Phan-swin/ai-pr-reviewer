
import logging
from typing import Any

from client.mcp_client import MCPClient
from models.review import ReviewResult
from services.ai_review_service import AIReviewService
from services.github_review_service import GitHubReviewService

logger = logging.getLogger(__name__)


class ReviewOrchestratorError(Exception):
    """Raised when the review workflow cannot be completed."""


class ReviewOrchestrator:
    """Coordinates GitHub data collection, AI review and publishing."""

    def __init__(self, mcp_client: MCPClient | None = None, ai_review_service: AIReviewService | None = None, github_review_service: GitHubReviewService | None = None):
        self.mcp_client = mcp_client or MCPClient()
        self.ai_review_service = ai_review_service or AIReviewService()
        self.github_review_service = github_review_service or GitHubReviewService()

    async def review_pull_request(self, owner: str, repo: str, pull_number: int, publish: bool = False) -> dict[str, Any]:
        """Collect PR data, generate an AI review and optionally publish."""

        if not owner or not repo:
            raise ValueError("Repository owner and name are required.")

        if pull_number <= 0:
            raise ValueError("Pull request number must be positive.")

        arguments = {"owner": owner, "repo": repo, "pull_number": pull_number}

        try:
            async with self.mcp_client as client:
                await client.validate_tools()

                pull_request = await client.call_tool("get_pull_request", arguments)
                changed_files_result = await client.call_tool("get_pull_request_files", arguments)
                diff_result = await client.call_tool("get_pull_request_diff", arguments)

            if isinstance(changed_files_result, list):
                changed_files = changed_files_result
            elif isinstance(changed_files_result, dict):
                changed_files = changed_files_result.get("files", [])
            else:
                changed_files = []

            if isinstance(diff_result, str):
                diff = diff_result
            elif isinstance(diff_result, dict):
                diff = diff_result.get("diff", "")
            else:
                diff = ""

            if not isinstance(changed_files, list):
                changed_files = []

            if not isinstance(diff, str):
                diff = ""

            if not isinstance(pull_request, dict):
                raise ReviewOrchestratorError("Invalid pull request response.")

            logger.info("Collected %s changed files.", len(changed_files))

            review_result: ReviewResult = await self.ai_review_service.review(
                diff=diff,
                changed_files=changed_files,
            )

            publication = None

            if publish:
                commit_id = pull_request.get("head_sha")

                if not commit_id:
                    raise ReviewOrchestratorError("Pull request response is missing the head commit SHA.")

                publication = await self.github_review_service.publish_review(
                    owner=owner,
                    repo=repo,
                    pull_number=pull_number,
                    commit_id=commit_id,
                    review=review_result,
                )

            return {
                "pull_request": pull_request,
                "changed_files": changed_files,
                "diff": diff,
                "review": review_result.model_dump(mode="json"),
                "publication": publication,
            }

        except Exception as exc:
            logger.exception("Pull request review failed.")
            raise ReviewOrchestratorError(f"Failed to review pull request: {exc}") from exc

    async def close(self) -> None:
        """Close the services owned by the orchestrator."""
        await self.ai_review_service.close()
        await self.github_review_service.close()
