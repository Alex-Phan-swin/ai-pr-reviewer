
import httpx

from config.settings import Settings


class GitHubAPIError(Exception):
    """Raised when the GitHub API returns an unsuccessful response."""


class GitHubRepository:
    """Handles communication with the GitHub REST API."""

    BASE_URL = "https://api.github.com"

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None):
        self.settings = settings
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"

        self.client = client or httpx.AsyncClient(
            base_url=self.BASE_URL, headers=headers, timeout=30.0
        )

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()

    def _validate_repository(self, owner: str, repo: str) -> None:
        """Validate repository identifiers."""
        if not owner or not repo:
            raise ValueError("Repository owner and name are required.")
        if "/" in owner or "/" in repo:
            raise ValueError("Invalid repository owner or name.")

    def _validate_pull_number(self, pull_number: int) -> None:
        """Validate the pull request number."""
        if pull_number <= 0:
            raise ValueError("Pull request number must be positive.")

    async def _get_json(self, endpoint: str, params: dict | None = None):
        """Perform a GitHub API request and return JSON."""
        try:
            response = await self.client.get(endpoint, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise GitHubAPIError(
                f"GitHub API returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.RequestError as exc:
            raise GitHubAPIError(f"Could not connect to GitHub: {exc}") from exc

    async def get_pull_request(self, owner: str, repo: str, pull_number: int) -> dict:
        """Retrieve pull request metadata."""
        self._validate_repository(owner, repo)
        self._validate_pull_number(pull_number)

        endpoint = f"/repos/{owner}/{repo}/pulls/{pull_number}"
        data = await self._get_json(endpoint)

        return {
            "number": data["number"],
            "title": data["title"],
            "body": data.get("body") or "",
            "state": data["state"],
            "html_url": data["html_url"],
            "base_branch": data["base"]["ref"],
            "head_branch": data["head"]["ref"],
            "base_sha": data["base"]["sha"],
            "head_sha": data["head"]["sha"],
            "user": data["user"]["login"],
        }

    async def get_pull_request_files(self, owner: str, repo: str, pull_number: int) -> list[dict]:
        """Retrieve files changed in a pull request."""
        self._validate_repository(owner, repo)
        self._validate_pull_number(pull_number)

        files = []
        page = 1
        max_files = self.settings.max_files_per_review

        while len(files) < max_files:
            endpoint = f"/repos/{owner}/{repo}/pulls/{pull_number}/files"
            data = await self._get_json(
                endpoint, params={"per_page": min(100, max_files), "page": page}
            )

            if not data:
                break

            for item in data:
                if len(files) >= max_files:
                    break

                files.append({
                    "filename": item["filename"],
                    "status": item["status"],
                    "additions": item["additions"],
                    "deletions": item["deletions"],
                    "changes": item["changes"],
                    "patch": item.get("patch"),
                })

            if len(data) < min(100, max_files):
                break

            page += 1

        return files

    async def get_pull_request_diff(self, owner: str, repo: str, pull_number: int) -> dict:
        """Retrieve the textual diff for a pull request."""
        self._validate_repository(owner, repo)
        self._validate_pull_number(pull_number)

        endpoint = f"/repos/{owner}/{repo}/pulls/{pull_number}"

        try:
            response = await self.client.get(
                endpoint, headers={"Accept": "application/vnd.github.diff"}
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise GitHubAPIError(
                f"GitHub API returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.RequestError as exc:
            raise GitHubAPIError(
                f"Could not retrieve pull request diff: {exc}"
            ) from exc

        diff = response.text
        max_chars = self.settings.max_diff_chars
        truncated = len(diff) > max_chars

        if truncated:
            diff = diff[:max_chars]

        return {
            "diff": diff,
            "truncated": truncated,
            "original_characters": len(response.text),
            "returned_characters": len(diff),
        }


    async def create_pull_request_review(self, owner: str, repo: str, pull_number: int, review_data: dict) -> dict:
        """Publish a review to a GitHub pull request."""

        self._validate_repository(owner, repo)
        self._validate_pull_number(pull_number)

        endpoint = f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews"

        try:
            response = await self.client.post(endpoint, json=review_data)
            response.raise_for_status()
            data = response.json()

            return {
                "id": data["id"],
                "state": data["state"],
                "html_url": data["html_url"],
                "commit_id": data["commit_id"],
            }

        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            try:
                message = exc.response.json().get("message", "Unknown error")
            except ValueError:
                message = "Unknown error"

            raise GitHubAPIError(f"Could not publish GitHub review. HTTP {status}: {message}") from exc

        except httpx.RequestError as exc:
            raise GitHubAPIError(f"Could not connect to GitHub: {exc}") from exc
