# observability/init_observability.py
"""
Main initialization module for MetaGPT observability with AgentOps.

This module provides a simple interface to enable comprehensive observability
for MetaGPT, tracking:
- Agent/Role operations (run, think, act, observe, react)
- Action executions
- LLM calls (with token and cost tracking)
- Tool executions
- HTTP requests (httpx)
- Shell commands

Usage:
    import os
    from observability.init_observability import init_observability

    # Initialize observability before running MetaGPT
    init_observability(
        api_key=os.getenv("AGENTOPS_API_KEY"),
        tags=["MetaGPT", "experiment-1"]
    )

    # Then run your MetaGPT code normally
    from metagpt.software_company import generate_repo
    repo = generate_repo("Create a 2048 game")
"""
from __future__ import annotations
import os
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

# Global flag to prevent double initialization
_OBSERVABILITY_INITIALIZED = False


def init_observability(
    api_key: Optional[str] = None,
    tags: Optional[List[str]] = None,
    auto_start_session: bool = True,
    skip_auto_end_session: bool = False,
    instrument_llm_calls: bool = True,
    disable_stdout_capture: bool = True,
    **agentops_kwargs
) -> bool:
    """
    Initialize observability for MetaGPT with AgentOps.

    This function:
    1. Initializes AgentOps with the provided configuration
    2. Patches MetaGPT components for comprehensive tracking:
       - Roles (agents)
       - Actions
       - LLM calls
       - Tools
       - Commands (Editor, Terminal, Plan, etc.)
       - HTTP requests
       - Shell commands

    Args:
        api_key: AgentOps API key. If None, reads from AGENTOPS_API_KEY env var
        tags: List of tags to apply to the session
        auto_start_session: Whether to automatically start a session
        skip_auto_end_session: Whether to skip auto-ending the session
        instrument_llm_calls: Whether to instrument LLM calls (default: True)
        disable_stdout_capture: Whether to disable stdout/stderr capture (default: True, recommended)
        **agentops_kwargs: Additional keyword arguments to pass to agentops.init()

    Returns:
        bool: True if initialization succeeded, False otherwise

    Example:
        >>> init_observability(tags=["production", "team-alpha"])
        >>> # Now run your MetaGPT code
    """
    global _OBSERVABILITY_INITIALIZED

    if _OBSERVABILITY_INITIALIZED:
        logger.warning("Observability already initialized. Skipping re-initialization.")
        return True

    # STRATEGY: Import all MetaGPT modules BEFORE initializing AgentOps
    # This prevents AgentOps' import monitor from interfering with MetaGPT class definitions
    try:
        logger.info("Pre-importing MetaGPT modules to avoid conflicts...")

        # Import core MetaGPT modules that will be patched
        # This forces them to load before AgentOps can intercept
        try:
            from metagpt.provider.base_llm import BaseLLM
            from metagpt.actions.action import Action
            from metagpt.roles.role import Role
            logger.info("  - Core MetaGPT modules imported successfully")
        except Exception as e:
            logger.warning(f"  - Some MetaGPT modules failed to import: {e}")
            # Continue anyway - might still work

    except Exception as e:
        logger.warning(f"Failed to pre-import MetaGPT modules: {e}")
        # Continue anyway

    # Now import and initialize AgentOps
    try:
        import agentops
        import builtins
    except ImportError:
        logger.error("AgentOps not installed. Install with: pip install agentops")
        return False

    # Save the original import before AgentOps modifies it
    _original_import = builtins.__import__

    # Get API key from environment if not provided
    if api_key is None:
        api_key = os.getenv("AGENTOPS_API_KEY")

    if not api_key:
        logger.error("AGENTOPS_API_KEY not found. Set it as an environment variable or pass it to init_observability()")
        return False

    # Prepare AgentOps initialization kwargs
    agentops_init_kwargs = {
        "api_key": api_key,
        "auto_start_session": auto_start_session,
        "skip_auto_end_session": skip_auto_end_session,
        "instrument_llm_calls": instrument_llm_calls,
        **agentops_kwargs
    }

    if tags:
        agentops_init_kwargs["default_tags"] = tags

    # Disable stdout capture if requested (recommended for MetaGPT)
    # This prevents AgentOps from breaking terminal output formatting
    if disable_stdout_capture:
        # Try to disable stdout/stderr capture
        try:
            import sys
            import os

            # Save original stdout/stderr
            _original_stdout = sys.stdout
            _original_stderr = sys.stderr

            # Set environment variable to disable capture
            os.environ["AGENTOPS_DISABLE_STDOUT_CAPTURE"] = "1"

            logger.info("Stdout capture disabled (prevents output formatting issues)")
        except Exception as e:
            logger.warning(f"Could not disable stdout capture: {e}")

    # Initialize AgentOps
    try:
        logger.info("Initializing AgentOps...")
        agentops.init(**agentops_init_kwargs)
        logger.info("AgentOps initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize AgentOps: {e}")
        return False

    # CRITICAL: Restore original import and disable AgentOps import monitoring
    # This prevents AgentOps from interfering with our patching process
    try:
        builtins.__import__ = _original_import

        # Also try to disable via agentops internals
        try:
            import agentops.instrumentation as ao_instr
            if hasattr(ao_instr, '_instrument_imports'):
                ao_instr._instrument_imports = False
            if hasattr(ao_instr, 'uninstall'):
                ao_instr.uninstall()
        except Exception:
            pass

        logger.info("AgentOps import instrumentor disabled")
    except Exception as e:
        logger.warning(f"Could not fully disable AgentOps import instrumentor: {e}")

    # Restore stdout/stderr if they were saved
    if disable_stdout_capture:
        try:
            import sys
            if '_original_stdout' in locals() and _original_stdout:
                sys.stdout = _original_stdout
            if '_original_stderr' in locals() and _original_stderr:
                sys.stderr = _original_stderr
            logger.info("Stdout/stderr restored to original")
        except Exception:
            pass

    # Apply MetaGPT patches
    try:
        logger.info("Applying observability patches to MetaGPT components...")

        # Import and apply patches (MetaGPT is already imported, so this is safe)
        from .role_wrappers import patch_role_class, patch_all_role_subclasses
        from .action_wrappers import patch_action_class, patch_specific_actions
        from .llm_wrappers import patch_llm_class, patch_openai_provider
        from .tool_wrappers import patch_all_tools
        from .command_wrappers import patch_all_commands

        # Patch in order of dependency
        logger.info("  - Patching Tools...")
        patch_all_tools()

        logger.info("  - Patching Commands (Editor, Terminal, Plan, etc.)...")
        patch_all_commands()

        logger.info("  - Patching LLM classes...")
        patch_llm_class()
        patch_openai_provider()

        logger.info("  - Patching Action classes...")
        patch_action_class()
        patch_specific_actions()

        logger.info("  - Patching Role classes...")
        patch_role_class()
        patch_all_role_subclasses()

        logger.info("All patches applied successfully")

    except Exception as e:
        logger.error(f"Failed to apply observability patches: {e}")
        logger.exception(e)
        return False

    _OBSERVABILITY_INITIALIZED = True
    logger.info("MetaGPT observability fully initialized")
    return True


def end_session(end_state: str = "Success", **kwargs):
    """
    End the current AgentOps session.

    Args:
        end_state: State to end the session with ("Success", "Fail", "Indeterminate")
        **kwargs: Additional kwargs to pass to agentops.end_session()

    Example:
        >>> end_session(end_state="Success")
    """
    try:
        import agentops
        agentops.end_session(end_state=end_state, **kwargs)
        logger.info(f"AgentOps session ended with state: {end_state}")
    except Exception as e:
        logger.error(f"Failed to end session: {e}")


def is_initialized() -> bool:
    """Check if observability has been initialized."""
    return _OBSERVABILITY_INITIALIZED


def reset_initialization():
    """
    Reset the initialization flag.
    Useful for testing or re-initialization scenarios.
    """
    global _OBSERVABILITY_INITIALIZED
    _OBSERVABILITY_INITIALIZED = False
    logger.info("Observability initialization reset")


# Convenience function for quick setup
def quick_init(tags: Optional[List[str]] = None) -> bool:
    """
    Quick initialization with sensible defaults.
    Reads AGENTOPS_API_KEY from environment.

    Args:
        tags: Optional list of tags

    Returns:
        bool: True if successful

    Example:
        >>> from observability.init_observability import quick_init
        >>> quick_init(tags=["my-experiment"])
    """
    return init_observability(tags=tags)


# Session decorator for wrapping functions
def observe_session(name: str = "MetaGPT Session", tags: Optional[List[str]] = None):
    """
    Decorator to wrap a function with AgentOps session tracking.

    Args:
        name: Name of the session
        tags: Tags for the session

    Example:
        >>> @observe_session(name="Build Project", tags=["production"])
        >>> def build_project(prompt: str):
        >>>     from metagpt.software_company import generate_repo
        >>>     return generate_repo(prompt)
    """
    def decorator(func):
        from functools import wraps

        @wraps(func)
        def wrapper(*args, **kwargs):
            # Ensure observability is initialized
            if not is_initialized():
                init_observability(tags=tags)

            # Use AgentOps session decorator
            try:
                from agentops import record_session

                @record_session(name=name, tags=tags or [])
                def _execute():
                    return func(*args, **kwargs)

                return _execute()
            except ImportError:
                # Fallback if session decorator not available
                return func(*args, **kwargs)

        return wrapper

    return decorator
