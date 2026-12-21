
from unittest.mock import AsyncMock

import pytest

from client.review_orchestrator import (
    ReviewOrchestrator,
    ReviewOrchestratorError,
)


@pytest.fixture
def mock_mcp_client():
    client = AsyncMock()
    client.__aenter__.return_value = client
    client.validate_tools.return_value = None

    client.call_tool.side_effect = [
        {"number": 12, "title": "Add authentication"},
        {
            "files": [
                {"filename": "src/auth.py", "status": "modified"}
            ],
            "total_files": 1,
        },
        {"diff": "+return True", "truncated": False},
    ]

    return client


@pytest.mark.asyncio
async def test_review_pull_request_collects_all_data(mock_mcp_client):
    orchestrator = ReviewOrchestrator(mcp_client=mock_mcp_client)

    result = await orchestrator.review_pull_request(
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["pull_request"]["number"] == 12
    assert result["changed_files"]["total_files"] == 1
    assert result["diff"]["diff"] == "+return True"
    assert mock_mcp_client.validate_tools.await_count == 1
    assert mock_mcp_client.call_tool.await_count == 3


@pytest.mark.asyncio
async def test_review_pull_request_calls_tools_in_order(mock_mcp_client):
    orchestrator = ReviewOrchestrator(mcp_client=mock_mcp_client)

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
async def test_review_pull_request_rejects_invalid_number(mock_mcp_client):
    orchestrator = ReviewOrchestrator(mcp_client=mock_mcp_client)

    with pytest.raises(ValueError):
        await orchestrator.review_pull_request(
            owner="example",
            repo="demo",
            pull_number=0,
        )


@pytest.mark.asyncio
async def test_review_pull_request_wraps_client_errors(mock_mcp_client):
    mock_mcp_client.call_tool.side_effect = RuntimeError(
        "MCP connection failed"
    )

    orchestrator = ReviewOrchestrator(mcp_client=mock_mcp_client)

    with pytest.raises(ReviewOrchestratorError):
        await orchestrator.review_pull_request(
            owner="example",
            repo="demo",
            pull_number=12,
        )
