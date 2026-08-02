import asyncio
import json

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client


async def main():
    print("Connecting to MCP Server via SSE...")
    async with sse_client("http://localhost:8100/sse") as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            print("Initializing session...")
            await session.initialize()

            print("\nCalling tool 'search_logs' with query 'action:login_failed'...")
            result = await session.call_tool(
                "search_logs", {"query": "action:login_failed"}
            )

            print("\nResult:")
            print(json.dumps(json.loads(result.content[0].text), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
