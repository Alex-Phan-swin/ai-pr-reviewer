from unittest.mock import AsyncMock

import pytest

from client.mcp_client import MCPClient
from client.review_orchestrator import ReviewOrchestrator, ReviewOrchestratorError
from models.review import ReviewResult
from services.ai_review_service import AIReviewService

@pytest.fixture
def mock_ai_review_service():
    service = AsyncMock(spec=AIReviewService)

    service.review.return_value = ReviewResult(
        summary="Review completed.",
        findings=[],
    )

    return service

@pytest.fixture
def mock_mcp_client():
    client = AsyncMock(spec=MCPClient)

    client.__aenter__.return_value = client
    client.__aexit__.return_value = False

    client.call_tool.side_effect = [
        {
            "number": 12,
            "head_sha": "abc123",
        },
        {
            "total_files": 1,
            "files": [{"filename": "src/auth.py"}],
        },
        {"diff": "+return True"},
    ]

    return client

@pytest.fixture
def mock_github_review_service():

    service = AsyncMock()

    service.publish_review.return_value = {
        "id": 123,
        "state": "COMMENTED",
        "html_url": "https://github.com/example/demo/pull/12",
        "commit_id": "abc123",
    }

    return service


@pytest.mark.asyncio
async def test_review_does_not_publish_by_default(
    mock_mcp_client,
    mock_ai_review_service,
    mock_github_review_service,
):

    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
        github_review_service=mock_github_review_service,
    )

    result = await orchestrator.review_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["publication"] is None

    mock_github_review_service.publish_review.assert_not_awaited()


@pytest.mark.asyncio
async def test_review_publishes_when_enabled(
    mock_mcp_client,
    mock_ai_review_service,
    mock_github_review_service,
):

    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
        github_review_service=mock_github_review_service,
    )

    result = await orchestrator.review_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
        publish=True,
    )

    assert result["publication"]["id"] == 123

    mock_github_review_service.publish_review.assert_awaited_once()


@pytest.mark.asyncio
async def test_review_pull_request_collects_all_data(mock_mcp_client, mock_ai_review_service):
    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
    )

    result = await orchestrator.review_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["pull_request"]["number"] == 12
    assert len(result["changed_files"]) == 1
    assert result["changed_files"][0]["filename"] == "src/auth.py"
    assert result["diff"] == "+return True"
    assert mock_mcp_client.validate_tools.await_count == 1
    assert mock_mcp_client.call_tool.await_count == 3
    mock_ai_review_service.review.assert_awaited_once()


@pytest.mark.asyncio
async def test_review_pull_request_calls_tools_in_order(mock_mcp_client, mock_ai_review_service):
    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
    )

    await orchestrator.review_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    calls = [
        call.args[0]
        for call in mock_mcp_client.call_tool.await_args_list
    ]

    assert calls == [
        "get_pull_request",
        "get_pull_request_files",
        "get_pull_request_diff",
    ]


@pytest.mark.asyncio
async def test_review_pull_request_rejects_invalid_number(mock_mcp_client, mock_ai_review_service):
    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
    )

    with pytest.raises(ValueError):
        await orchestrator.review_pull_request(
            owner="example",
            repo="demo",
            pull_number=0,
        )


@pytest.mark.asyncio
async def test_review_pull_request_wraps_client_errors(mock_mcp_client, mock_ai_review_service):
    mock_mcp_client.call_tool.side_effect = RuntimeError(
        "MCP connection failed"
    )

    orchestrator = ReviewOrchestrator(
        mcp_client=mock_mcp_client,
        ai_review_service=mock_ai_review_service,
    )

    with pytest.raises(ReviewOrchestratorError):
        await orchestrator.review_pull_request(
            owner="example",
            repo="demo",
            pull_number=12,
        )


