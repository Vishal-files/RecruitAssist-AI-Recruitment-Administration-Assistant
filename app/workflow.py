"""Actual LangGraph StateGraph with conditional routing and durable SQLite checkpoints.

The graph transports only a run ID and next stage. Each completed node updates
the persisted snapshot atomically, allowing idempotent resume from the last
committed checkpoint. Review is a separate, explicit human operation.
"""
from typing import TypedDict
from time import perf_counter
from copy import deepcopy
from .config import MAX_TEXT_CHARS, MAX_JD_CHARS, MAX_FILE_BYTES
from .storage import Store, now
from .agents.roles import ResumeParsingAgent, SkillsExtractionAgent, JobDescriptionAgent, InterviewPreparationAgent
from .tools import questions, documents
from langgraph.graph import StateGraph, START, END


class GraphState(TypedDict):
    run_id: str
    stage: str


STAGES = ["parse", "skills", "job", "interview", "validate"]
AGENT_TOOLS = {
    "parse": ("Resume Parser", "document_reader + quarantine + profile_extractor"),
    "skills": ("Skills Extractor", "skill_catalog"),
    "job": ("Job Analyst", "quarantine + job_extractor"),
    "interview": ("Interview Planner", "question_bank + optional_ollama"),
    "validate": ("Policy Gate", "validate_question_bank"),
}


class Workflow:
    def __init__(self, path):
        self.store = Store(path)
        self.agents = {
            "parse": ResumeParsingAgent(), "skills": SkillsExtractionAgent(),
            "job": JobDescriptionAgent(), "interview": InterviewPreparationAgent(),
        }
        graph = StateGraph(GraphState)
        for stage in STAGES:
            graph.add_node(stage, self._node(stage))
        routing = {s: s for s in STAGES}
        routing["done"] = END
        graph.add_conditional_edges(START, lambda state: state["stage"], routing)
        for stage in STAGES:
            graph.add_conditional_edges(stage, lambda state: state["stage"], routing)
        self.graph = graph.compile()

    def start(self, resume_text="", filename="", encoded="", jd="", use_model=False):
        if not isinstance(jd, str) or not 10 <= len(jd.strip()) <= MAX_JD_CHARS:
            raise ValueError("Enter a job description of 10–20,000 characters.")
        if bool(resume_text.strip()) == bool(encoded):
            raise ValueError("Provide either pasted resume text or one file.")
        if len(resume_text) > MAX_TEXT_CHARS or len(encoded) > (MAX_FILE_BYTES * 4 // 3 + 8):
            raise ValueError("Resume exceeds the size limit.")
        with self.store.lock:
            state = self.store.create({"resume_text": resume_text, "filename": filename[:255], "encoded": encoded, "jd": jd}, "ollama" if use_model else "offline")
            return self.resume(state["id"])

    def resume(self, run_id):
        with self.store.lock:
            state = self.store.get(run_id)
            if state["status"] not in ("running", "failed"):
                raise ValueError("Only interrupted or failed workflows can be resumed.")
            state["status"] = "running"
            state["error"] = None
            self.store.event(state, "Orchestrator", "dispatch", "success", "Starting or resuming at " + state["stage"])
            self.graph.invoke({"run_id": run_id, "stage": state["stage"]})
            return self.store.get(run_id)

    def _node(self, stage):
        def execute(graph_state):
            state = self.store.get(graph_state["run_id"])
            if state["status"] != "running" or state["stage"] != stage:
                raise RuntimeError("Invalid persisted workflow transition.")
            agent, tool = AGENT_TOOLS[stage]
            self.store.event(state, agent, tool, "started", "Tool invocation started")
            checkpoint = deepcopy(state)
            start = perf_counter()
            try:
                detail = self._perform(stage, state)
                elapsed = round((perf_counter() - start) * 1000, 2)
                next_stage = STAGES[STAGES.index(stage) + 1] if stage != "validate" else "done"
                state["stage"] = next_stage
                if next_stage == "done":
                    state["status"] = "awaiting_review"
                    state["inputs"] = {}
                self.store.event(state, agent, tool, "success", detail, elapsed)
                return {"stage": next_stage}
            except Exception as exc:
                # Roll back partial node mutations; resume retries exactly this stage.
                checkpoint["status"] = "failed"
                checkpoint["error"] = str(exc) if isinstance(exc, documents.DocumentError) else "Stage failed: " + type(exc).__name__
                self.store.event(checkpoint, agent, tool, "failed", checkpoint["error"], round((perf_counter() - start) * 1000, 2))
                return {"stage": "done"}
        return execute

    def _perform(self, stage, state):
        inputs = state["inputs"]
        if stage == "parse":
            profile, clean, flagged = self.agents[stage].run(inputs)
            state["candidate"] = profile
            inputs["clean_resume"] = clean
            inputs.pop("resume_text", None); inputs.pop("encoded", None); inputs.pop("filename", None)
            if flagged:
                state["warnings"].append(f"Resume: {flagged} suspicious line(s) quarantined. Check source manually.")
            return f"Profile extracted; {flagged} suspicious lines quarantined"
        if stage == "skills":
            state["candidate"]["skills"] = self.agents[stage].run(inputs["clean_resume"])
            inputs.pop("clean_resume", None)
            return f"Extracted {len(state['candidate']['skills'])} explicit catalog skills"
        if stage == "job":
            state["job"], flagged = self.agents[stage].run(inputs["jd"])
            inputs.pop("jd", None)
            if flagged:
                state["warnings"].append(f"Job description: {flagged} suspicious line(s) quarantined. Verify role requirements.")
            return f"Identified {len(state['job']['skills'])} role topics; {flagged} suspicious lines quarantined"
        if stage == "interview":
            state["questions"], state["mode_used"], failure = self.agents[stage].run(state["job"], state["mode"] == "ollama")
            if failure:
                state["warnings"].append("Ollama unavailable or invalid response. Used validated offline question bank.")
                # Keep fallback event in the same checkpoint (no partial commit).
                state["events"].append({"sequence": len(state["events"])+1, "at":now(), "agent":"Interview Planner", "tool":"ollama_select", "outcome":"fallback", "detail":failure, "duration_ms":0})
            return f"Prepared {len(state['questions'])} role-only questions via {state['mode_used']}"
        if stage == "validate":
            if not questions.validate_questions(state["questions"], questions.question_bank(state["job"]["skills"])):
                raise ValueError("Question policy validation failed.")
            return "Validated approved question IDs; paused for human review"
        raise ValueError("Unknown stage")

    def review(self, run_id, action, reviewer, ids=None, confirmed=False):
        with self.store.lock:
            state = self.store.get(run_id)
            reviewer = reviewer.strip()
            if not reviewer or len(reviewer) > 80:
                raise ValueError("Enter a reviewer name (1–80 characters).")
            if action == "reopen" and state["status"] == "held":
                state["status"] = "awaiting_review"
                state["review"] = None
            elif state["status"] == "awaiting_review" and action == "hold":
                state["status"] = "held"
                state["review"] = {"reviewer": reviewer, "at": now(), "action": "hold"}
            elif state["status"] == "awaiting_review" and action == "approve":
                if not confirmed:
                    raise ValueError("Explicit human confirmation required.")
                bank = questions.question_bank(state["job"]["skills"])
                state["questions"] = questions.from_ids(ids if ids is not None else [q["id"] for q in state["questions"]], bank)
                state["review"] = {"reviewer": reviewer, "at": now(), "action": "approve"}
                state["status"] = "approved"
            else:
                raise ValueError("Invalid review transition.")
            self.store.event(state, "Human Reviewer", "review_gate", "success", "Draft action: " + action)
            return state

    def approved(self, run_id):
        state = self.store.get(run_id)
        if state["status"] != "approved" or not state["review"] or state["review"]["action"] != "approve":
            raise PermissionError("An approved draft is required for export.")
        if not questions.validate_questions(state["questions"], questions.question_bank(state["job"]["skills"])):
            raise PermissionError("Question validation failed.")
        return state

    def delete(self, run_id):
        with self.store.lock:
            self.store.delete(run_id)
