from unittest.mock import AsyncMock

import pytest

from server.tools.github_tools import create_github_tool_handlers


@pytest.fixture
def mock_repository():

    repository = AsyncMock()

    repository.get_pull_request.return_value = {
        "number": 12,
        "title": "Add authentication",
    }

    repository.get_pull_request_files.return_value = [
        {
            "filename": "src/auth.py",
            "status": "modified",
            "additions": 10,
            "deletions": 2,
            "changes": 12,
            "patch": "example diff",
        }
    ]

    repository.get_pull_request_diff.return_value = {
        "diff": "+return True",
        "truncated": False,
        "original_characters": 11,
        "returned_characters": 11,
    }

    return repository


@pytest.mark.asyncio
async def test_get_pull_request_tool(mock_repository):

    handlers = create_github_tool_handlers(mock_repository)

    result = await handlers["get_pull_request"](
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["number"] == 12

    mock_repository.get_pull_request.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_pull_request_files_tool(mock_repository):

    handlers = create_github_tool_handlers(mock_repository)

    result = await handlers["get_pull_request_files"](
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["total_files"] == 1

    assert result["files"][0]["filename"] == "src/auth.py"


@pytest.mark.asyncio
async def test_get_pull_request_diff_tool(mock_repository):

    handlers = create_github_tool_handlers(mock_repository)

    result = await handlers["get_pull_request_diff"](
        owner="example",
        repo="demo",
        pull_number=12,
    )

    assert result["diff"] == "+return True"

    assert result["truncated"] is False