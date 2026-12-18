"""
Compiled LangGraph StateGraph for CarbonFarm Multi-Agent Workflow.
"""

from __future__ import annotations

from typing import Any, Iterator

from langgraph.graph import END, START, StateGraph

from agents.orchestrator_agent import orchestrator_agent_node
from agents.policy_rag_agent import policy_rag_agent_node
from agents.satellite_agent import satellite_agent_node
from agents.soil_ml_agent import soil_ml_agent_node
from agents.state import FarmState


def _route_after_satellite(state: FarmState) -> str:
    """Conditional edge: always evaluate biophysical potential, even on burn conflict."""
    return "soil_ml_agent"


def build_carbonfarm_graph():
    """Construct and compile the 4-agent LangGraph StateGraph."""
    builder = StateGraph(FarmState)

    builder.add_node("satellite_agent", satellite_agent_node)
    builder.add_node("soil_ml_agent", soil_ml_agent_node)
    builder.add_node("policy_rag_agent", policy_rag_agent_node)
    builder.add_node("orchestrator_agent", orchestrator_agent_node)

    builder.add_edge(START, "satellite_agent")
    builder.add_conditional_edges(
        "satellite_agent",
        _route_after_satellite,
        {"soil_ml_agent": "soil_ml_agent"},
    )
    builder.add_edge("soil_ml_agent", "policy_rag_agent")
    builder.add_edge("policy_rag_agent", "orchestrator_agent")
    builder.add_edge("orchestrator_agent", END)

    return builder.compile()


carbonfarm_graph = build_carbonfarm_graph()


def run_farm_analysis(initial_state: FarmState) -> dict[str, Any]:
    """Run the compiled LangGraph workflow synchronously and return final state."""
    return carbonfarm_graph.invoke(initial_state)


def stream_farm_analysis(initial_state: FarmState) -> Iterator[dict[str, Any]]:
    """Stream per-node state updates for real-time SSE UI updates."""
    for event in carbonfarm_graph.stream(initial_state, stream_mode="updates"):
        yield event
