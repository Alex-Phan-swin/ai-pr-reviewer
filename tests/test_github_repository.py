import httpx
import pytest
import respx

from config.settings import Settings
from repositories.github_repository import (
    GitHubAPIError,
    GitHubRepository,
)


BASE_URL = "https://api.github.com"


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        app_env="testing",
        github_token="test-token",
        max_files_per_review=50,
        max_diff_chars=30_000,
    )


@pytest.fixture
async def repository(settings):

    repo = GitHubRepository(settings)

    yield repo

    await repo.close()

@pytest.mark.asyncio
@respx.mock
async def test_get_pull_request(repository):

    respx.get(
        f"{BASE_URL}/repos/example/demo/pulls/12"
    ).mock(
        return_value=httpx.Response(
            200,
            json={
                "number": 12,
                "title": "Add authentication",
                "body": "Authentication implementation",
                "state": "open",
                "html_url": "https://github.com/example/demo/pull/12",
                "base": {
                    "ref": "main",
                    "sha": "base123",
                },
                "head": {
                    "ref": "feature/auth",
                    "sha": "head456",
                },
                "user": {
                    "login": "developer",
                },
            },
        )
    )

    result = await repository.get_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["number"] == 12
    assert result["title"] == "Add authentication"
    assert result["base_sha"] == "base123"
    assert result["head_sha"] == "head456"


@pytest.mark.asyncio
@respx.mock
async def test_get_pull_request_files(repository):

    respx.get(
        f"{BASE_URL}/repos/example/demo/pulls/12/files"
    ).mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "filename": "src/auth.py",
                    "status": "modified",
                    "additions": 10,
                    "deletions": 2,
                    "changes": 12,
                    "patch": "@@ -1,2 +1,10 @@",
                }
            ],
        )
    )

    result = await repository.get_pull_request_files(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert len(result) == 1
    assert result[0]["filename"] == "src/auth.py"
    assert result[0]["additions"] == 10


@pytest.mark.asyncio
@respx.mock
async def test_get_pull_request_diff(repository):

    diff = """diff --git a/src/auth.py b/src/auth.py
+def authenticate():
+    return True
"""

    respx.get(
        f"{BASE_URL}/repos/example/demo/pulls/12"
    ).mock(
        return_value=httpx.Response(
            200,
            text=diff,
        )
    )

    result = await repository.get_pull_request_diff(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert "+def authenticate():" in result["diff"]
    assert result["truncated"] is False


@pytest.mark.asyncio
async def test_invalid_pull_number_is_rejected(repository):

    with pytest.raises(ValueError):

        await repository.get_pull_request(
            owner="example",
            repo="demo",
            pull_number=0,
        )


@pytest.mark.asyncio
@respx.mock
async def test_github_api_error(repository):

    respx.get(
        f"{BASE_URL}/repos/example/demo/pulls/12"
    ).mock(
        return_value=httpx.Response(404)
    )

    with pytest.raises(GitHubAPIError):

        await repository.get_pull_request(
            owner="example",
            repo="demo",
            pull_number=12,
        )


@respx.mock
@pytest.mark.asyncio
async def test_create_pull_request_review(repository):
    route = respx.post(
        "https://api.github.com/repos/example/demo/pulls/12/reviews"
    ).mock(
        return_value=httpx.Response(
            200,
            json={
                "id": 123,
                "state": "COMMENTED",
                "html_url": "https://github.com/example/demo/pull/12",
                "commit_id": "abc123",
            },
        )
    )

    result = await repository.create_pull_request_review(
        owner="example",
        repo="demo",
        pull_number=12,
        review_data={
            "commit_id": "abc123",
            "body": "AI code review",
            "event": "COMMENT",
            "comments": [],
        },
    )

    assert result["id"] == 123
    assert result["state"] == "COMMENTED"
    assert route.called


@respx.mock
@pytest.mark.asyncio
async def test_create_pull_request_review_handles_api_error(repository):
    respx.post(
        "https://api.github.com/repos/example/demo/pulls/12/reviews"
    ).mock(
        return_value=httpx.Response(
            403,
            json={"message": "Resource not accessible by personal access token"},
        )
    )

    with pytest.raises(GitHubAPIError):
        await repository.create_pull_request_review(
            owner="example",
            repo="demo",
            pull_number=12,
            review_data={
                "commit_id": "abc123",
                "body": "AI code review",
                "event": "COMMENT",
                "comments": [],
            },
        )