from datetime import datetime
from typing import Any


def alert_agent(state: dict[str, Any]) -> dict[str, Any]:
    alerts = state.get("alerts", [])
    services = sorted({alert.get("service", "Unknown") for alert in alerts})
    evidence = [
        f"{alert.get('timestamp')}: {alert.get('title')} ({alert.get('severity')})"
        for alert in alerts
    ]
    finding = {
        "agent": "Alert Analysis",
        "status": "completed",
        "summary": (
            f"{len(alerts)} related alert(s) affect {', '.join(services) if services else 'no identified service'}."
            if alerts
            else "No related alerts were available."
        ),
        "evidence": evidence,
    }
    return {"agent_results": [finding], "evidence": [
        {"source": "alerts", "fact": item, "timestamp": None} for item in evidence
    ]}


def log_agent(state: dict[str, Any]) -> dict[str, Any]:
    logs = state.get("logs", [])
    errors = [log for log in logs if str(log.get("level", "")).upper() in {"ERROR", "CRITICAL"}]
    messages = [
        f"{log.get('timestamp')}: {log.get('service')} - {log.get('message')}"
        for log in errors[:8]
    ]
    finding = {
        "agent": "Log Investigation",
        "status": "completed",
        "summary": (
            f"Found {len(errors)} error-level log entries among {len(logs)} recent entries."
            if logs
            else "No log evidence was available."
        ),
        "evidence": messages,
    }
    return {"agent_results": [finding], "evidence": [
        {"source": "logs", "fact": item, "timestamp": None} for item in messages
    ]}


def metrics_agent(state: dict[str, Any]) -> dict[str, Any]:
    finding = {
        "agent": "Metrics Investigation",
        "status": "completed",
        "summary": "No metrics snapshot or baseline was supplied. Metric abnormalities cannot be confirmed.",
        "evidence": [],
    }
    return {"agent_results": [finding]}


def deployment_agent(state: dict[str, Any]) -> dict[str, Any]:
    finding = {
        "agent": "Deployment Investigation",
        "status": "completed",
        "summary": "No deployment event data was supplied. Deployment timing is not evidence of this incident.",
        "evidence": [],
    }
    return {"agent_results": [finding]}


def rca_agent(state: dict[str, Any]) -> dict[str, Any]:
    evidence = state.get("evidence", [])
    alert_text = " ".join(
        str(item.get("fact", "")).lower()
        for item in evidence
    )
    hypotheses = []

    if "database" in alert_text or "connection" in alert_text:
        hypotheses.append({
            "title": "Database or connection-pool failure",
            "evidence_strength": "Moderate",
            "explanation": "Database and connection failure terms appear in available alert or log evidence.",
            "supporting_evidence": [
                item["fact"] for item in evidence
                if "database" in str(item.get("fact", "")).lower()
                or "connection" in str(item.get("fact", "")).lower()
            ],
            "missing_evidence": ["Database health metrics", "Pool saturation metrics", "Connection dependency status"],
        })
    if "latency" in alert_text or "slow" in alert_text:
        hypotheses.append({
            "title": "Upstream latency or resource saturation",
            "evidence_strength": "Moderate",
            "explanation": "Latency terms are present in the available evidence.",
            "supporting_evidence": [
                item["fact"] for item in evidence
                if "latency" in str(item.get("fact", "")).lower()
                or "slow" in str(item.get("fact", "")).lower()
            ],
            "missing_evidence": ["Baseline latency", "CPU and memory metrics", "Downstream service status"],
        })
    if not hypotheses:
        hypotheses.append({
            "title": "Root cause not established",
            "evidence_strength": "Insufficient",
            "explanation": "Available evidence is insufficient to select a specific root cause.",
            "supporting_evidence": [],
            "missing_evidence": ["Relevant logs", "Metrics and baselines", "Deployment events", "Dependency health"],
        })

    finding = {
        "agent": "Root Cause Analysis",
        "status": "completed",
        "summary": f"Generated {len(hypotheses)} evidence-based hypothesis/hypotheses.",
        "evidence": [
            hypothesis["title"] for hypothesis in hypotheses
        ],
    }
    return {"hypotheses": hypotheses, "agent_results": [finding]}


def recommendation_agent(state: dict[str, Any]) -> dict[str, Any]:
    recommendations = []
    for hypothesis in state.get("hypotheses", []):
        title = hypothesis["title"].lower()
        if "database" in title or "connection" in title:
            recommendations.append({
                "action": "Review database connectivity, pool utilization and recent configuration changes.",
                "expected_impact": "May identify whether connection saturation or database availability caused failures.",
                "risk": "Low",
                "verification": "Compare connection and database health before and after review.",
                "approval_required": True,
            })
        if "latency" in title or "resource" in title:
            recommendations.append({
                "action": "Inspect service latency, CPU, memory and upstream dependency health.",
                "expected_impact": "May identify the source or amplifier of elevated latency.",
                "risk": "Low",
                "verification": "Confirm latency and resource metrics return toward baseline.",
                "approval_required": True,
            })
    if not recommendations:
        recommendations.append({
            "action": "Collect missing logs, metrics and deployment evidence before remediation.",
            "expected_impact": "Improves the confidence and safety of subsequent diagnosis.",
            "risk": "Low",
            "verification": "Review whether the evidence gaps are addressed.",
            "approval_required": True,
        })
    finding = {
        "agent": "Recommendation",
        "status": "completed",
        "summary": f"Produced {len(recommendations)} human-approved recommendation(s); no operations were executed.",
        "evidence": [item["action"] for item in recommendations],
    }
    return {"recommendations": recommendations, "agent_results": [finding]}
