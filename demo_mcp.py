"""A tiny MCP client: starts the server, lists its tools and calls one."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(command=sys.executable, args=["-m", "helpdesk.mcp_server"])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])
            args = {"employee": "asha", "system": "design-server", "reason": "new project"}
            for _ in range(2):  # the second call is a duplicate
                result = await session.call_tool("create_ticket", args)
                print(result.content[0].text)


asyncio.run(main())
