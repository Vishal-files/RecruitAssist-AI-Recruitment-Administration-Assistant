"""Operational metrics only; never calculate candidate ratings or comparisons."""
from collections import defaultdict

def summarize(runs):
    statuses = defaultdict(int)
    agents = defaultdict(list)
    fallback = 0
    for state in runs:
        statuses[state["status"]] += 1
        fallback += int(state["mode_used"] == "offline_fallback")
        for event in state["events"]:
            if event["outcome"] in ("success", "failed") and event["agent"] not in ("Orchestrator", "Human Reviewer"):
                agents[event["agent"]].append(event)
    rows = []
    for name, events in agents.items():
        rows.append({"Agent": name, "Completed calls": len(events), "Failed calls": sum(e["outcome"] == "failed" for e in events), "Mean latency (ms)": round(sum(e["duration_ms"] for e in events)/len(events), 2)})
    return {"total": len(runs), "status": dict(statuses), "fallbacks": fallback, "agents": rows}


STAGE_ORDER = ("Resume Parser", "Skills Extractor", "Job Analyst", "Interview Planner", "Policy Gate")
STAGE_PURPOSE = {
    "Resume Parser": "Read the document and extract an administrative profile.",
    "Skills Extractor": "Find explicitly mentioned catalog skills.",
    "Job Analyst": "Extract role topics and responsibility excerpts.",
    "Interview Planner": "Prepare role-based interview questions; optionally select IDs with Ollama.",
    "Policy Gate": "Validate the question selection before human review.",
}


def describe_run(state):
    """Explain one workflow's recorded execution. No candidate evaluation."""
    events = state.get("events", [])
    rows = []
    for agent in STAGE_ORDER:
        relevant = [e for e in events if e["agent"] == agent]
        starts = [e for e in relevant if e["outcome"] == "started"]
        terminals = [e for e in relevant if e["outcome"] in ("success", "failed")]
        latest = relevant[-1] if relevant else None
        if not latest:
            status = "Not started"
        elif len(starts) > len(terminals) and latest["outcome"] == "started":
            status = "In progress / interrupted"
        elif latest["outcome"] == "success":
            status = "Completed"
        elif latest["outcome"] == "failed":
            status = "Failed"
        else:
            status = "In progress / interrupted"
        rows.append({
            "Stage": agent, "Purpose": STAGE_PURPOSE[agent], "Status": status,
            "Attempts": len(starts),
            "Failures": sum(e["outcome"] == "failed" for e in terminals),
            "Recorded time (ms)": round(sum(e.get("duration_ms", 0) for e in terminals), 2),
            "Result": (terminals[-1]["detail"] if terminals else "No completed result"),
        })
    return {
        "stages": rows,
        "completed_stages": sum(r["Status"] == "Completed" for r in rows),
        "attempts": sum(r["Attempts"] for r in rows),
        "failures": sum(r["Failures"] for r in rows),
        "elapsed_ms": round(sum(r["Recorded time (ms)"] for r in rows), 2),
        "fallbacks": sum(e["outcome"] == "fallback" for e in events),
        "questions": len(state.get("questions", [])),
    }
