# ◆ RecruitAssist AI · AG-04

**Multi-agent recruitment administration assistant** for an Agentic AI internship project.

RecruitAssist extracts an administrative candidate record, identifies explicit skill mentions and role topics, then drafts standardized role-based interview questions. It never scores, ranks, rejects, shortlists or recommends applicants. An explicit human review is required before exporting PDF or JSON.

## Quick start — macOS / Linux

Use Python 3.12 (the tested version). On your Mac, open the extracted folder in VS Code, then run these commands in its terminal:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m streamlit run Home.py
```

Open http://localhost:8501. If the port is occupied, follow the URL printed by Streamlit or add `--server.port 8502`. On Windows PowerShell activate with `.venv\Scripts\Activate.ps1` (or use the virtual environment Python directly).

**No API key, subscription, model or internet connection is required for the offline demo after dependencies are installed.** The offline mode is a deterministic LangGraph workflow, not an LLM inference run.

### Demo walkthrough

1. Select **New Workflow** and click **Load synthetic demo**.
2. Keep Offline question bank selected, confirm local data handling and run the agents.
3. Open **Review & Export**. Compare the extracted record and JD topics against the synthetic input.
4. Optionally choose another 6–8 questions from the validated bank, including at least two general topics.
5. Enter your reviewer name, check the review confirmation and approve.
6. Download the role-only PDF interview packet or administrative JSON (contact fields omitted).
7. Explore **History** (checkpoints, logs, retry, deletion) and **Analytics** (select a saved workflow for individual stage explanations, attempts, timing, outputs, review and fallback details). The Home statistics and sidebar recent activity cover only the current browser session. A new session starts empty without deleting saved history. Use Clear / new workflow to reset input and active status while keeping saved records.

### Optional genuine local LLM inference (Ollama)

Install and launch [Ollama](https://ollama.com/download). Download a local model:

```bash
ollama pull llama3.2:3b
ollama list
```

If necessary, run `ollama serve` in another terminal. In the dashboard select **Local Ollama** before running. The Interview Planner gives Ollama a restricted bank of vetted role-topic questions and asks it to select IDs in JSON. Only strictly validated IDs are accepted; the app constructs the actual question wording from its own bank. It does not send raw resumes, candidate data, or free-form JD text to the model. An unavailable model, timeout or invalid output produces an explicit logged offline fallback, not a silent claim of LLM success.

Use `export RECRUIT_OLLAMA_MODEL="your-locally-installed-model"` before launching to choose another local model. Do not use cloud-backed model tags. The default endpoint is http://127.0.0.1:11434. The only alternate allowed endpoints are localhost and the Docker Compose service `http://ollama:11434`.

### CLI demonstration

```bash
python -m scripts.demo
# Review the displayed questions first, then explicitly approve a fictional demo:
python -m scripts.demo --approve --reviewer "Your Name"
# Optional: add --ollama to either command
```

The CLI uses a temporary database and writes approved exports to ignored `exports/`. The web UI uses persistent `data/workflows.sqlite3`.

## Architecture

```mermaid
flowchart TD
    A[Resume + Job Description] --> P[Resume Parsing Agent]
    P --> S[Skills Extraction Agent]
    S --> J[Job Description Agent]
    J --> I[Interview Preparation Agent]
    I --> V[Question Policy Validation]
    I -. local model optional .-> O[Ollama: select vetted IDs]
    O -. invalid or unavailable .-> F[Offline fallback]
    F --> V
    V --> H{Human review}
    H -->|Approve packet| E[PDF / JSON export]
    H -->|Hold draft| R[Reopen review]
    R --> H
    P -. checkpoint .-> D[(SQLite state and audit events)]
    S -. checkpoint .-> D
    J -. checkpoint .-> D
    I -. checkpoint .-> D
    V -. checkpoint .-> D
```

All stages run using a compiled **LangGraph StateGraph** and conditional routing; SQLite snapshots store the next stage and outputs. A restart can resume the last committed checkpoint, including a failed stage. The graph receives a run ID and stage only; the service persists the full state separately. Human approval is a separate persisted state transition, so restarting the app cannot bypass the gate.

| Mandatory AG-04 requirement | Implementation |
|---|---|
| At least two meaningful agents | Four specialized agents |
| At least two functional tools | PDF/DOCX/TXT reader; profile, skill and JD extraction; question bank; Ollama selector; PDF/JSON export |
| Controlled orchestration | Actual LangGraph StateGraph with conditional routes |
| State and tool logs | SQLite checkpoints, invocation start/result, latency, errors, fallback and review events |
| Error handling | File validation, per-node failure capture, retry from checkpoint, model fallback |
| Human oversight | No export without named reviewer and explicit confirmation; hold/reopen draft |
| Evaluation | Automated representative tests, including UI flow |
| Demonstration | Five-page Streamlit dashboard plus CLI and synthetic sample |
| No ranking/rejection | Role-only questions; no candidate comparison, scoring, rejection or recommendation |

## Project layout

```text
RecruitAssist_AI_Advanced/
├── Home.py                     # Streamlit entry point
├── pages/                      # New workflow, review, history, analytics
├── app/
│   ├── agents/roles.py         # Four scoped agents
│   ├── tools/                  # Documents, extraction, safety, questions, reports
│   ├── workflow.py             # LangGraph and review gate
│   ├── storage.py              # Transactional SQLite snapshots
│   ├── analytics.py            # Operational metrics only
│   ├── config.py
│   └── ui.py
├── examples/                   # Fictional resume and job description
├── tests/                      # Unit, integration and multipage AppTest
├── scripts/demo.py             # Synthetic CLI demo
├── docs/                       # Report, architecture, evaluation and safety guide
├── data/.gitkeep                # Runtime database ignored by Git
├── .streamlit/config.toml
├── .github/workflows/ci.yml
├── Dockerfile
├── compose.yaml
├── requirements.txt
├── requirements-dev.txt
└── .gitignore
```

## Docker (optional)

Install Docker Desktop. Offline mode:

```bash
docker compose up --build
```

Then open http://localhost:8501. To enable an internal Ollama service:

```bash
docker compose --profile ai up -d --build
docker compose --profile ai exec ollama ollama pull llama3.2:3b
docker compose --profile ai logs -f recruitassist
```

Select Local Ollama in the dashboard. Compose binds the UI only to host loopback; Ollama has no published host port. The named data volume persists records across container restarts. Stop with `docker compose --profile ai down`. Removing volumes with `down -v` permanently removes local records and downloaded models; use only if intended.

## GitHub upload

Create a new empty GitHub repository (e.g. `RecruitAssist-AI`), then from this folder:

```bash
git init
git add .
git commit -m "Build AG-04 multi-agent recruitment administration assistant"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/RecruitAssist-AI.git
git push -u origin main
```

The Actions workflow runs Python tests and builds/health-checks a Docker image on push or pull request. It has not yet run on your GitHub account. Do not commit real resumes, databases, or exported records. Review dependency licensing and select your preferred repository license before publishing.

## Safety, limitations and testing

- This is a single-user local internship prototype, **not a production HR platform**. No authentication, multi-user authorization, encryption at rest, or live recruitment integrations are provided. Use synthetic data for demonstrations.
- The skill catalog and profile parser are heuristic. Skill mentions do not establish proficiency; negated mentions or unusual layouts may be misinterpreted. Scanned PDFs need external OCR. Review extraction against the original.
- The injection detector is heuristic and cannot catch all variants. Model isolation and strict question-ID allowlisting provide independent protection. The model cannot execute arbitrary tools; no email sending or ATS changes exist.
- Raw input is temporarily persisted to enable recovery and removed from current snapshots as stages finish. Failed runs may retain inputs until manually deleted. SQLite deletion is not a guarantee of forensic erasure or backup removal. Extracted records persist until deletion.
- The PDF contains role questions only, and uses standard Latin PDF fonts; unsupported scripts may render poorly. JSON retains Unicode. Administrative JSON contains unverified source excerpts and no explicit email/phone fields; excerpts may still contain personal information.
- Ollama changes question selection, not applicant evaluation; use the same reviewed question packet across applicants for a role where consistency is required.
- Offline mode, graph execution, parsing, recovery, approval, PDF/JSON generation and Streamlit script interactions are tested. Real Ollama inference, Docker container execution, browser pixel rendering, GitHub Actions execution and macOS setup are not verified here; see docs/EVALUATION.md.

See [project report](docs/PROJECT_REPORT.md), [architecture](docs/ARCHITECTURE.md), [evaluation](docs/EVALUATION.md), [safety](docs/SAFETY.md), and [demo](docs/DEMO.md).
