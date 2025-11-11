#!/usr/bin/env python3
"""
MetaGPT with AgentOps Observability

This script demonstrates how to run MetaGPT with comprehensive observability
using AgentOps to track agents, actions, LLM calls, tools, and more.

The new observability implementation tracks:
- Agent operations (run, observe, think, act, react)
- Action executions
- LLM calls with token and cost tracking
- Tool executions
- HTTP requests (via httpx)
- Shell commands

Usage:
    python run_metagpt_with_agentops.py
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure console for better readability
os.environ.setdefault("COLUMNS", "160")
os.environ.setdefault("RICH_WIDTH", "160")
os.environ.setdefault("RICH_DISABLE_WIDTH_DETECTION", "1")
os.environ.setdefault("PYTHONUNBUFFERED", "1")

# Initialize observability BEFORE importing MetaGPT
# This ensures all components are properly instrumented
from observability import init_observability, end_session

print("=" * 80)
print("Initializing MetaGPT with AgentOps Observability")
print("=" * 80)

# Initialize observability with your custom tags
success = init_observability(
    api_key=os.getenv("AGENTOPS_API_KEY"),
    tags=["MetaGPT", "software_company", "test_run"],
    auto_start_session=True,
    skip_auto_end_session=False,
)

if not success:
    print("ERROR: Failed to initialize observability")
    print("Please check:")
    print("  1. AgentOps is installed: pip install agentops")
    print("  2. AGENTOPS_API_KEY is set in your .env file")
    sys.exit(1)

print("\nObservability initialized successfully!")
print("All MetaGPT components are now instrumented for tracking.")
print("=" * 80)

# Now import and use MetaGPT
from metagpt.software_company import generate_repo


def main():
    """Main function to run MetaGPT with observability."""

    # Define your project prompt
    prompt = "Create a 2048 game"

    print(f"\nStarting MetaGPT project generation...")
    print(f"Prompt: {prompt}")
    print("=" * 80)
    print()

    try:
        # Generate the repository
        # All operations will be tracked by AgentOps
        repo = generate_repo(prompt)

        print()
        print("=" * 80)
        print("Project generation completed successfully!")
        print(f"Repository: {repo}")
        print("=" * 80)

        # End session with success
        end_session(end_state="Success")

        return repo

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        end_session(end_state="Indeterminate")
        sys.exit(0)

    except Exception as e:
        print(f"\n\nERROR: Project generation failed: {e}")
        import traceback
        traceback.print_exc()

        # End session with failure
        end_session(end_state="Fail")
        sys.exit(1)


if __name__ == "__main__":
    result = main()
    print("\n✅ Script completed. Check your AgentOps dashboard for detailed analytics!")
