
from unittest.mock import AsyncMock

import pytest

from models.review import FindingCategory, ReviewFinding, ReviewResult, Severity
from services.github_review_service import GitHubReviewService


@pytest.fixture
def mock_repository():
    repository = AsyncMock()
    repository.create_pull_request_review.return_value = {
        "id": 123,
        "state": "COMMENTED",
        "html_url": "https://github.com/example/demo/pull/1",
        "commit_id": "abc123",
    }
    return repository


@pytest.fixture
def review():
    return ReviewResult(
        summary="A security issue was found.",
        findings=[
            ReviewFinding(
                file="src/auth.py",
                line=25,
                severity=Severity.HIGH,
                category=FindingCategory.SECURITY,
                title="Hardcoded password",
                description="A password is hardcoded.",
                suggestion="Use secure credential storage.",
            )
        ],
    )


@pytest.mark.asyncio
async def test_publish_review(mock_repository, review):
    service = GitHubReviewService(repository=mock_repository)

    result = await service.publish_review(
        owner="example",
        repo="demo",
        pull_number=1,
        commit_id="abc123",
        review=review,
    )

    assert result["id"] == 123
    mock_repository.create_pull_request_review.assert_awaited_once()


def test_build_review_payload(mock_repository, review):
    service = GitHubReviewService(repository=mock_repository)
    payload = service._build_review_payload("abc123", review)

    assert payload["commit_id"] == "abc123"
    assert payload["event"] == "COMMENT"
    assert payload["comments"][0]["path"] == "src/auth.py"
    assert payload["comments"][0]["line"] == 25
    assert payload["comments"][0]["side"] == "RIGHT"
    assert "[HIGH]" in payload["comments"][0]["body"]


def test_build_review_payload_without_findings(mock_repository):
    service = GitHubReviewService(repository=mock_repository)
    review = ReviewResult(summary="No issues were found.", findings=[])

    payload = service._build_review_payload("abc123", review)

    assert payload["comments"] == []
    assert "No issues were found." in payload["body"]


@pytest.mark.asyncio
async def test_publish_review_requires_commit_id(mock_repository, review):
    service = GitHubReviewService(repository=mock_repository)

    with pytest.raises(ValueError):
        await service.publish_review(
            owner="example",
            repo="demo",
            pull_number=1,
            commit_id="",
            review=review,
        )
