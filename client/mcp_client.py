
import logging
import sys
from pathlib import Path
import json
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger(__name__)


class MCPClientError(Exception):
    """Raised when an MCP client operation fails."""


class MCPClient:
    """Connects to the AI PR Reviewer MCP server."""

    REQUIRED_TOOLS = {
        "get_pull_request",
        "get_pull_request_files",
        "get_pull_request_diff",
    }

    def __init__(self, project_root: Path | None = None):
        self.project_root = (
            project_root or Path(__file__).resolve().parents[1]
        ).resolve()

        self.session: ClientSession | None = None
        self._stdio_context = None
        self._session_context = None

    async def connect(self) -> None:
        """Start the MCP server and initialise the client session."""

        if self.session is not None:
            return

        server_parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "server.mcp_server"],
            cwd=str(self.project_root),
        )

        try:
            self._stdio_context = stdio_client(server_parameters)
            read_stream, write_stream = await self._stdio_context.__aenter__()

            self._session_context = ClientSession(read_stream, write_stream)
            self.session = await self._session_context.__aenter__()

            await self.session.initialize()
            logger.info("Connected to the MCP server.")

        except Exception as exc:
            await self.disconnect()
            raise MCPClientError(f"Could not connect to MCP server: {exc}") from exc

    async def disconnect(self) -> None:
        """Close the MCP session and server subprocess."""

        if self._session_context is not None:
            try:
                await self._session_context.__aexit__(None, None, None)
            finally:
                self._session_context = None
                self.session = None

        if self._stdio_context is not None:
            try:
                await self._stdio_context.__aexit__(None, None, None)
            finally:
                self._stdio_context = None

        logger.info("Disconnected from the MCP server.")

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover the tools exposed by the MCP server."""

        if self.session is None:
            raise MCPClientError("MCP client is not connected.")

        try:
            response = await self.session.list_tools()

            return [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": getattr(
                                        tool,
                                        "inputSchema",
                                        getattr(tool, "input_schema", {}),
                                    ),
                }
                for tool in response.tools
            ]

        except Exception as exc:
            raise MCPClientError(f"Could not discover MCP tools: {exc}") from exc

    async def validate_tools(self) -> None:
        """Check that all required GitHub tools are available."""

        tools = await self.list_tools()
        available_tools = {tool["name"] for tool in tools}
        missing_tools = self.REQUIRED_TOOLS - available_tools

        if missing_tools:
            raise MCPClientError(
                f"MCP server is missing required tools: {sorted(missing_tools)}"
            )


    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Call an MCP tool and return its parsed result."""

        if self.session is None:
            raise MCPClientError("MCP client is not connected.")

        try:
            result = await self.session.call_tool(name, arguments=arguments)

            if result.isError:
                error_text = "\n".join(
                    item.text for item in result.content if hasattr(item, "text")
                )
                raise MCPClientError(f"MCP tool '{name}' failed: {error_text}")

            structured_content = getattr(
                result,
                "structuredContent",
                getattr(result, "structured_content", None),
            )

            if structured_content is not None:
                return structured_content

            # Extract text from MCP TextContent objects.
            text_content = [
                item.text
                for item in result.content
                if hasattr(item, "text")
            ]

            # Parse JSON responses into Python objects.
            if len(text_content) == 1:
                try:
                    return json.loads(text_content[0])
                except json.JSONDecodeError:
                    return text_content[0]

            parsed_content = []
            for item in text_content:
                try:
                    parsed_content.append(json.loads(item))
                except json.JSONDecodeError:
                    parsed_content.append(item)

            return parsed_content

        except MCPClientError:
            raise
        except Exception as exc:
            raise MCPClientError(
                f"Could not call MCP tool '{name}': {exc}"
            ) from exc


    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.disconnect()
