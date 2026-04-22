"""Workflows module for LangGraph orchestration."""

from ai_orchestrator_core.workflows.search_graph import (
    create_search_graph,
    run_search,
)
from ai_orchestrator_core.workflows.tagging_graph import (
    create_tagging_graph,
    run_batch_tagging,
)

__all__ = [
    "create_search_graph",
    "run_search",
    "create_tagging_graph",
    "run_batch_tagging",
]
