# Internship demonstration (5–7 minutes)

1. Launch the app with `python -m streamlit run Home.py`. Explain the four roles and the StateGraph.
2. On New Workflow load the fictional example, stay offline and confirm. Run the graph.
3. Inspect structured candidate fields and role topics. Emphasize that skill mentions are not proficiency and questions depend only on the JD.
4. Show tool execution events and the saved awaiting-review checkpoint. Reload the page to demonstrate persistence.
5. Review & Export: show that exports do not appear until approval. Select six to eight allowed questions, enter reviewer name and confirm. Download PDF and JSON.
6. Open History; point out stage, mode and audit events. On a separate run, upload an invalid text/PDF file, show failure and retry capability. Start a corrected run if the document itself is invalid.
7. Open Analytics: workflow states, failed/completed calls, mean tool latency, model fallbacks. These are operational metrics, never candidate scores.
8. If Ollama is installed: repeat in Local Ollama mode. Check the mode_used value and logs. If offline fallback appears, report that explicitly. Do not claim a live model result from the offline demo.
9. Show tests with `python -m pytest -q`, Docker files and CI configuration. Explain remaining validation limits.

### Resume bullets (use after reviewing and running the project yourself)
- Built a four-agent recruitment administration assistant using LangGraph, Streamlit and SQLite, with durable workflow checkpoints, structured tool logs and stage-level recovery.
- Integrated optional local Ollama question selection with a strict allowlisted output contract, injection safeguards and deterministic offline fallback; implemented human-gated PDF/JSON exports.
- Evaluated document parsing, orchestration, recovery, approval controls and multipage interactions with automated tests; packaged Docker and GitHub Actions configuration.

### Viva questions
- Why use LangGraph? Explicit stages, typed state and conditional routing.
- What is agentic here? Distinct tool-using agent roles, controlled transitions, state persistence, fallback and human checkpoints, with a bounded local LLM planning component.
- Why not send resumes to Ollama? Data minimization and injection isolation.
- How is recovery performed? The latest committed stage snapshot is read and graph START conditionally routes to that stage.
- Why no candidate score? AG-04 is administrative support, not selection or rejection.
