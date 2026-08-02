import asyncio
import os
import sys

# Add sentinel to python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.llm import generate_completion, check_health

async def main():
    print("Checking Ollama health...")
    is_healthy = await check_health()
    if not is_healthy:
        print("Ollama is not healthy or model is not loaded.")
        sys.exit(1)
        
    print("Ollama is healthy. Sending prompt...")
    prompt = "Why is the sky blue? Answer in one sentence."
    response = await generate_completion(prompt)
    print(f"Prompt: {prompt}")
    print(f"Response:\n{response}")

if __name__ == "__main__":
    asyncio.run(main())
