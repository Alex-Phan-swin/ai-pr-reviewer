
from repositories.github_repository import GitHubRepository


def create_github_tool_handlers(repository: GitHubRepository):
    """Create MCP tool handlers using the supplied repository."""

    async def get_pull_request(owner: str, repo: str, pull_number: int) -> dict:
        """Retrieve pull request metadata from GitHub."""
        return await repository.get_pull_request(
            owner=owner, repo=repo, pull_number=pull_number
        )

    async def get_pull_request_files(owner: str, repo: str, pull_number: int) -> dict:
        """Retrieve the files changed in a GitHub pull request."""
        files = await repository.get_pull_request_files(
            owner=owner, repo=repo, pull_number=pull_number
        )
        return {"files": files, "total_files": len(files)}

    async def get_pull_request_diff(owner: str, repo: str, pull_number: int) -> dict:
        """Retrieve the code diff for a GitHub pull request."""
        return await repository.get_pull_request_diff(
            owner=owner, repo=repo, pull_number=pull_number
        )

    return {
        "get_pull_request": get_pull_request,
        "get_pull_request_files": get_pull_request_files,
        "get_pull_request_diff": get_pull_request_diff,
    }