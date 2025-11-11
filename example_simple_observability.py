#!/usr/bin/env python3
"""
Simple example of using MetaGPT with AgentOps observability.

This is a minimal example showing the easiest way to enable observability.
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Method 1: Using quick_init (simplest)
print("Example 1: Quick Init")
print("-" * 50)

from observability import quick_init

quick_init(tags=["simple-example", "test"])

print("✅ Observability initialized with quick_init()\n")

# Now use MetaGPT normally
from metagpt.roles import ProductManager
from metagpt.logs import logger

async def run_simple_example():
    """Simple example with a single role."""
    logger.info("Creating ProductManager...")

    pm = ProductManager(name="Alice")

    # This interaction will be tracked
    msg = await pm.run("Write a PRD for a simple todo app")

    logger.info(f"ProductManager response: {msg}")
    return msg


# Method 2: Using decorator (for functions)
print("\nExample 2: Using Decorator")
print("-" * 50)

from observability import observe_session, end_session
import asyncio

@observe_session(name="Simple PM Task", tags=["decorator-example"])
async def run_with_decorator():
    """Example using the session decorator."""
    from metagpt.roles import ProductManager

    pm = ProductManager(name="Bob")
    msg = await pm.run("Write a PRD for a calculator app")
    return msg


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("Running Simple Observability Examples")
    print("=" * 50 + "\n")

    # Run Example 1
    try:
        result = asyncio.run(run_simple_example())
        print(f"\n✅ Example 1 completed: {result}\n")
    except Exception as e:
        print(f"❌ Example 1 failed: {e}\n")

    # For Example 2, uncomment below:
    # try:
    #     result = asyncio.run(run_with_decorator())
    #     print(f"\n✅ Example 2 completed: {result}\n")
    # except Exception as e:
    #     print(f"❌ Example 2 failed: {e}\n")

    # End the session
    end_session("Success")

    print("\n" + "=" * 50)
    print("Check your AgentOps dashboard for analytics!")
    print("=" * 50)
