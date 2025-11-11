# MetaGPT Observability with AgentOps

Comprehensive observability implementation for MetaGPT framework using AgentOps.

## Features

This observability module tracks:

- **Agent Operations**: `run()`, `observe()`, `think()`, `act()`, `react()`
- **Action Executions**: All Action classes and their methods
- **LLM Calls**: Token usage, costs, prompts, and completions
- **Tool Executions**: All registered tools and their invocations
- **HTTP Requests**: Tracking via httpx instrumentation
- **Shell Commands**: subprocess and shell execution tracking
- **Sessions**: Full session lifecycle management

## Installation

Ensure you have AgentOps installed:

```bash
pip install agentops
```

Set your AgentOps API key in your environment:

```bash
export AGENTOPS_API_KEY="your-api-key-here"
```

Or create a `.env` file:

```
AGENTOPS_API_KEY=your-api-key-here
```

## Quick Start

### Method 1: Simple Initialization

```python
import os
from observability import init_observability, end_session

# Initialize observability before using MetaGPT
init_observability(
    api_key=os.getenv("AGENTOPS_API_KEY"),
    tags=["my-experiment", "production"]
)

# Use MetaGPT normally
from metagpt.software_company import generate_repo
result = generate_repo("Create a 2048 game")

# End session
end_session("Success")
```

### Method 2: Using Decorator

```python
from observability import observe_session

@observe_session(name="Build Project", tags=["production"])
def build_project(prompt: str):
    from metagpt.software_company import generate_repo
    return generate_repo(prompt)

# The session will be automatically tracked
result = build_project("Create a 2048 game")
```

### Method 3: Quick Init

```python
from observability import quick_init

# Uses AGENTOPS_API_KEY from environment
quick_init(tags=["my-experiment"])

# Use MetaGPT...
```

## Running the Example

Use the provided script:

```bash
python run_metagpt_with_agentops.py
```

## What Gets Tracked

### 1. Agent/Role Operations

Every role execution is tracked with detailed context:

- Agent name and role type
- Observation of messages
- Thinking/decision making processes
- Action execution
- Reaction strategies

### 2. Action Executions

All actions are instrumented:

- Action name and class
- Associated agent
- LLM interactions within actions
- Action node execution

### 3. LLM Calls

Comprehensive LLM tracking:

- Model name
- Prompt length and content
- Token counts (prompt, completion, total)
- Costs (via AgentOps + MetaGPT CostManager)
- Associated agent and action context

### 4. Tool Executions

All tool calls are tracked:

- Tool name and parameters
- Execution time
- Success/failure status
- HTTP requests made by tools
- Shell commands executed by tools

### 5. I/O Operations

Low-level operations tracked:

- HTTP requests (method, URL, status)
- Shell commands (command, exit code)

## Advanced Usage

### Custom Context Tracking

```python
from observability import AgentContext, ActionContext, ToolContext

# Manually track contexts if needed
with AgentContext(agent_name="CustomAgent", agent_role="Researcher"):
    with ActionContext(action_name="CustomAction"):
        # Your code here
        pass
```

### Getting Current Context

```python
from observability import get_current_context

context = get_current_context()
print(f"Agent: {context['agent']}")
print(f"Action: {context['action']}")
print(f"Tool: {context['tool']}")
```

### Checking Initialization Status

```python
from observability import is_initialized

if not is_initialized():
    print("Observability not initialized yet")
```

## Configuration Options

`init_observability()` accepts the following parameters:

- `api_key` (str): AgentOps API key (defaults to `AGENTOPS_API_KEY` env var)
- `tags` (List[str]): Tags for the session
- `auto_start_session` (bool): Auto-start session (default: True)
- `skip_auto_end_session` (bool): Skip auto-ending session (default: False)
- `instrument_llm_calls` (bool): Instrument LLM calls (default: True)
- Additional kwargs are passed to `agentops.init()`

## Viewing Analytics

After running your MetaGPT code with observability enabled:

1. Go to [AgentOps Dashboard](https://app.agentops.ai)
2. Find your session by tags or timestamp
3. View detailed analytics including:
   - Agent execution traces
   - LLM call details and costs
   - Tool execution timeline
   - Error traces
   - Performance metrics

## Architecture

The observability system consists of:

- **trackers.py**: Context managers and context variables for tracking execution state
- **agentops_utils.py**: Utilities for AgentOps integration
- **role_wrappers.py**: Instrumentation for Role classes
- **action_wrappers.py**: Instrumentation for Action classes
- **llm_wrappers.py**: Instrumentation for LLM calls
- **tool_wrappers.py**: Instrumentation for tools, HTTP, and shell
- **init_observability.py**: Main initialization and session management

## Troubleshooting

### AgentOps not installed

```bash
pip install agentops
```

### API key not found

Make sure `AGENTOPS_API_KEY` is set in your environment or pass it explicitly:

```python
init_observability(api_key="your-key-here")
```

### Double initialization warning

The system prevents double-initialization. If you see this warning, it's safe to ignore.

To force re-initialization:

```python
from observability import reset_initialization
reset_initialization()
init_observability()
```

### Import errors

Make sure all imports happen AFTER `init_observability()`:

```python
# Good
init_observability()
from metagpt.software_company import generate_repo

# Bad - may miss some instrumentation
from metagpt.software_company import generate_repo
init_observability()
```

## Contributing

To add custom instrumentation:

1. Create a new wrapper file in `observability/`
2. Use the `@operation` decorator from `agentops_utils`
3. Import and call your patch function in `init_observability.py`

Example:

```python
# my_wrapper.py
from .agentops_utils import operation

def patch_my_class():
    from some.module import MyClass

    orig_method = MyClass.some_method

    @operation(name="my_operation", tags=["custom"])
    def wrapped_method(self, *args, **kwargs):
        return orig_method(self, *args, **kwargs)

    MyClass.some_method = wrapped_method
```

Then add to `init_observability.py`:

```python
from .my_wrapper import patch_my_class

def init_observability(...):
    # ... existing code ...
    patch_my_class()
```

## License

Same as MetaGPT.
