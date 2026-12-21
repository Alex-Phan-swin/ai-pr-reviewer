from unittest.mock import AsyncMock, MagicMock

import pytest

from client.mcp_client import MCPClient, MCPClientError


@pytest.fixture
def client():
    return MCPClient()


@pytest.mark.asyncio
async def test_list_tools(client):

    client.session = AsyncMock()

    tool = MagicMock()
    tool.name = "get_pull_request"
    tool.description = "Retrieve pull request metadata."
    tool.inputSchema = {"type": "object"}

    response = MagicMock()
    response.tools = [tool]

    client.session.list_tools.return_value = response

    result = await client.list_tools()

    assert len(result) == 1
    assert result[0]["name"] == "get_pull_request"


@pytest.mark.asyncio
async def test_validate_tools_accepts_required_tools(client):

    client.list_tools = AsyncMock(
        return_value=[
            {"name": "get_pull_request"},
            {"name": "get_pull_request_files"},
            {"name": "get_pull_request_diff"},
        ]
    )

    await client.validate_tools()


@pytest.mark.asyncio
async def test_validate_tools_rejects_missing_tools(client):

    client.list_tools = AsyncMock(
        return_value=[
            {"name": "get_pull_request"},
        ]
    )

    with pytest.raises(MCPClientError):
        await client.validate_tools()


@pytest.mark.asyncio
async def test_call_tool_returns_structured_content(client):

    client.session = AsyncMock()

    response = MagicMock()
    response.isError = False
    response.structuredContent = {
        "number": 12,
        "title": "Add authentication",
    }

    client.session.call_tool.return_value = response

    result = await client.call_tool(
        "get_pull_request",
        {
            "owner": "example",
            "repo": "demo",
            "pull_number": 12,
        },
    )

    assert result["number"] == 12
    assert result["title"] == "Add authentication"


@pytest.mark.asyncio
async def test_call_tool_rejects_error_response(client):

    client.session = AsyncMock()

    error_content = MagicMock()
    error_content.text = "GitHub repository not found."

    response = MagicMock()
    response.isError = True
    response.content = [error_content]

    client.session.call_tool.return_value = response

    with pytest.raises(MCPClientError):

        await client.call_tool(
            "get_pull_request",
            {
                "owner": "example",
                "repo": "demo",
                "pull_number": 12,
            },
        )


@pytest.mark.asyncio
async def test_call_tool_requires_connection(client):

    with pytest.raises(MCPClientError):

        await client.call_tool(
            "get_pull_request",
            {},
        )