from typing import Any

from app.agents.provider import generate_optional_summary
from app.agents.state import InvestigationState
from app.agents.specialists import (
    alert_agent,
    deployment_agent,
    log_agent,
    metrics_agent,
    rca_agent,
    recommendation_agent,
)


def _merge(state: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    result = dict(state)
    for key, value in update.items():
        if key in {"agent_results", "evidence", "hypotheses", "recommendations"}:
            result[key] = list(result.get(key, [])) + list(value)
        else:
            result[key] = value
    return result


def run_rule_workflow(initial_state: dict[str, Any]) -> dict[str, Any]:
    state = dict(initial_state)
    state.setdefault("agent_results", [])
    state.setdefault("evidence", [])
    state.setdefault("hypotheses", [])
    state.setdefault("recommendations", [])

    for node in (alert_agent, log_agent, metrics_agent, deployment_agent):
        state = _merge(state, node(state))
    state = _merge(state, rca_agent(state))
    state = _merge(state, recommendation_agent(state))

    prompt = (
        f"Summarize this incident using only supplied evidence. Incident: {state['incident'].get('title')}. "
        f"Alerts: {[item.get('title') for item in state.get('alerts', [])]}. "
        f"Do not claim actions were executed."
    )
    optional_summary = generate_optional_summary(prompt)
    state["summary"] = optional_summary or (
        f"Rule-based investigation completed for {state['incident'].get('title')}. "
        f"{len(state['hypotheses'])} hypothesis/hypotheses and "
        f"{len(state['recommendations'])} recommendation(s) were produced."
    )
    state["provider_mode"] = "ollama" if optional_summary else "rule-based"
    return state


def run_langgraph_workflow(initial_state: dict[str, Any]) -> dict[str, Any]:
    try:
        from langgraph.graph import END, StateGraph
    except ImportError:
        return run_rule_workflow(initial_state)

    def alert_node(state: dict[str, Any]) -> dict[str, Any]:
        update = alert_agent(state)
        return {
            "agent_results": list(state.get("agent_results", [])) + update["agent_results"],
            "evidence": list(state.get("evidence", [])) + update["evidence"],
        }

    def log_node(state: dict[str, Any]) -> dict[str, Any]:
        update = log_agent(state)
        return {
            "agent_results": list(state.get("agent_results", [])) + update["agent_results"],
            "evidence": list(state.get("evidence", [])) + update["evidence"],
        }

    def metrics_node(state: dict[str, Any]) -> dict[str, Any]:
        update = metrics_agent(state)
        return {"agent_results": list(state.get("agent_results", [])) + update["agent_results"]}

    def deployment_node(state: dict[str, Any]) -> dict[str, Any]:
        update = deployment_agent(state)
        return {"agent_results": list(state.get("agent_results", [])) + update["agent_results"]}

    def rca_node(state: dict[str, Any]) -> dict[str, Any]:
        update = rca_agent(state)
        return {
            "hypotheses": update["hypotheses"],
            "agent_results": list(state.get("agent_results", [])) + update["agent_results"],
        }

    def recommendation_node(state: dict[str, Any]) -> dict[str, Any]:
        update = recommendation_agent(state)
        return {
            "recommendations": update["recommendations"],
            "agent_results": list(state.get("agent_results", [])) + update["agent_results"],
        }

    def summarize_node(state: dict[str, Any]) -> dict[str, Any]:
        prompt = (
            f"Summarize using only supplied evidence. Incident: {state['incident'].get('title')}. "
            f"Do not claim an action was executed."
        )
        optional_summary = generate_optional_summary(prompt)
        return {
            "summary": optional_summary or (
                f"LangGraph rule-based investigation completed for {state['incident'].get('title')}."
            ),
            "provider_mode": "ollama" if optional_summary else "rule-based",
        }

    graph = StateGraph(InvestigationState)
    graph.add_node("alert", alert_node)
    graph.add_node("log", log_node)
    graph.add_node("metrics", metrics_node)
    graph.add_node("deployment", deployment_node)
    graph.add_node("rca", rca_node)
    graph.add_node("recommendation", recommendation_node)
    graph.add_node("summarize", summarize_node)
    graph.set_entry_point("alert")
    graph.add_edge("alert", "log")
    graph.add_edge("log", "metrics")
    graph.add_edge("metrics", "deployment")
    graph.add_edge("deployment", "rca")
    graph.add_edge("rca", "recommendation")
    graph.add_edge("recommendation", "summarize")
    graph.add_edge("summarize", END)
    app = graph.compile()
    return app.invoke(initial_state)
