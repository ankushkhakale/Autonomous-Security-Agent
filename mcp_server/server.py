import logging
import sys

import mcp.types as types
from fastapi import FastAPI
from mcp.server import Server, ServerRequestContext
from mcp.server.sse import SseServerTransport
from starlette.requests import Request
from starlette.routing import Mount, Route

logging.basicConfig(
    level=logging.INFO,
    format=(
        '{"time": "%(asctime)s", "level": "%(levelname)s", '
        '"message": "%(message)s"}'
    ),
    stream=sys.stdout,
)
logger = logging.getLogger("mcp_server")


async def on_list_tools(
    ctx: ServerRequestContext, request: types.PaginatedRequestParams | None
) -> types.ListToolsResult:
    return types.ListToolsResult(
        tools=[
            types.Tool(
                name="search_logs",
                description="Searches Elasticsearch logs based on query, "
                "time range, and filters.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Elasticsearch query string",
                        },
                        "time_range": {
                            "type": "object",
                            "properties": {
                                "start": {
                                    "type": "string",
                                    "description": "ISO format start time",
                                },
                                "end": {
                                    "type": "string",
                                    "description": "ISO format end time",
                                },
                            },
                        },
                        "filters": {
                            "type": "object",
                            "description": "Exact match filters as key-value pairs",
                        },
                    },
                    "required": ["query"],
                },
            )
        ]
    )


async def on_call_tool(
    ctx: ServerRequestContext, request: types.CallToolRequestParams
) -> types.CallToolResult:
    name = request.name
    arguments = request.arguments or {}

    if name == "search_logs":
        from mcp_server.tools.search_logs import search_logs_impl

        query = arguments.get("query", "")
        time_range = arguments.get("time_range")
        filters = arguments.get("filters")

        result = await search_logs_impl(
            query=query, time_range=time_range, filters=filters
        )
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=result.model_dump_json())]
        )
    else:
        raise ValueError(f"Unknown tool: {name}")


mcp_server = Server(
    "sentinel_mcp", on_list_tools=on_list_tools, on_call_tool=on_call_tool
)

sse = SseServerTransport("/messages/")


async def handle_sse(request: Request):
    try:
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await mcp_server.run(
                streams[0],
                streams[1],
                mcp_server.create_initialization_options(),
                raise_exceptions=True,
            )
    except Exception as e:
        logger.error(f"Error in handle_sse: {e}", exc_info=True)
        raise


app = FastAPI(
    title="SENTINEL MCP Server",
    routes=[
        Route("/sse", endpoint=handle_sse, methods=["GET"]),
        Mount("/messages/", app=sse.handle_post_message),
    ],
)


@app.get("/healthz")
async def healthz():
    logger.info("Health check endpoint called on MCP server")
    return {"status": "ok"}


# ── REST shortcut for agents ─────────────────────────────────────────────────
# The SSE transport works but is fragile under concurrent use from asyncio tasks.
# This simple POST endpoint lets agents call search_logs directly over HTTP.

from pydantic import BaseModel
from typing import Optional

class SearchLogsRequest(BaseModel):
    query: str
    time_range: Optional[dict] = None
    filters: Optional[dict] = None

@app.post("/tools/search_logs")
async def rest_search_logs(request: SearchLogsRequest):
    from mcp_server.tools.search_logs import search_logs_impl
    result = await search_logs_impl(
        query=request.query,
        time_range=request.time_range,
        filters=request.filters,
    )
    return {"text": result.model_dump_json()}
