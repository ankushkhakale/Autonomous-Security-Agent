import asyncio
from google.antigravity import Agent, LocalAgentConfig

async def run():
    async with Agent(LocalAgentConfig(system_instructions="test")) as a:
        print("started")

asyncio.run(run())
