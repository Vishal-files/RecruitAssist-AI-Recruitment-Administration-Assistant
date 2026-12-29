# AG-04 — RecruitAssist AI
## Agentic AI internship project report

**Prepared for:** Vishal Bagdi · B.Tech Computer Science & Engineering, NIT Hamirpur  
**Domain:** Human Resources · Recruitment Administration

### Abstract
RecruitAssist AI is a local multi-agent administrative assistant for extracting candidate information and preparing role-based interview materials without making employment decisions. Four specialized agents cooperate through the LangGraph StateGraph. Tool invocations and outputs are recorded in a SQLite snapshot with a recoverable stage pointer. Optional local Ollama inference selects interview-question IDs from a vetted bank; strict validation and offline fallback prevent unsafe free-text generation. The Streamlit interface supports document input, named human approval, PDF/JSON export, workflow history and operational analytics.

### Problem and objective
Recruitment staff often need to organize varied resume documents and prepare interview questions. The solution automates administrative preparation, not adjudication. Objectives: isolate agent responsibilities, reliably parse common document formats, extract documented data, generate questions from role topics, retain auditable workflow state, recover from interrupted stages and require human approval before releasing reports.

### Method
- The Resume Parsing Agent reads PDF, DOCX, TXT or pasted text using bounded readers, quarantines suspicious lines, and conservatively extracts name/contact fields and section excerpts.
- The Skills Extraction Agent identifies canonical skill mentions from a controlled catalog.
- The Job Description Agent extracts titles, responsibility excerpts and topic mentions independently of candidate data.
- The Interview Preparation Agent assembles a question bank from approved templates and selects a draft. Optional Ollama selects IDs only; invalid results cause a safe fallback.
- A policy node verifies exact membership, questions count, uniqueness and general-topic coverage.
- Human review validates the draft and authorizes export. Hold/reopen operate on the draft, never an applicant's status.

### Architecture and methodology
LangGraph controls conditional routing between nodes. Before each tool invocation, the orchestrator persists a started event. After a successful node, it atomically persists new output, a success event, elapsed milliseconds and the next stage. Failure retains the previous checkpoint and records a sanitized error. Resume starts from the last uncompleted node. Persisted state survives Streamlit page changes and process restarts.

### Technical stack
Python 3.12, LangGraph, Streamlit, SQLite, PyMuPDF, Python standard XML/ZIP readers, Ollama, ReportLab, pandas, pytest, Docker Compose and GitHub Actions.

### Implementation results
The project implements a five-page interface, multiple document formats, direct role-topic questions, local model adapter, policy verification, error handling, named approval, approved PDF and administrative JSON, workflow recovery and operational analytics. Test evidence is reported separately in EVALUATION.md; tests validate software behavior rather than hiring accuracy.

### Ethical and privacy boundaries
No candidate ranking, scoring, rejection, recommendations, or candidate-to-job similarity measures. Questions depend on the role rather than candidate profile. No automated external side effects. Explicit reviewer decision applies only to the draft. Resume extracts remain unverified and may include source personal information. The app is a local prototype for synthetic data, not a production employment system.

### Limitations / future work
Extend document-layout support and skill evidence annotations; add multilingual PDF fonts, OCR, authenticated user roles, encrypted storage, authenticated review records, deletion/retention policies, model evaluation on controlled synthetic datasets, and verified deployment. Do not implement hiring scores or selection recommendations.

### Conclusion
RecruitAssist AI fulfills the required AG-04 administrative workflow with agent role separation, tool use, actual graph orchestration, logged durable state, error recovery, human oversight, demonstration and evaluation. Optional local inference complements a fully functional deterministic offline mode.
