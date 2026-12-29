# Evaluation and verification

## Executed results
**43 pytest test cases passed** on Python 3.12.16, Streamlit 1.69.0, LangGraph 1.3.6, PyMuPDF 1.26.6 and ReportLab 4.4.10. UI refresh validation: 43 tests passed, including new-session isolation, clear-form preservation, and per-workflow analytics for completed and failed runs. The warning originated in the installed anyio pytest plugin's deprecated alias, not in the application. The test suite uses genuine LangGraph execution and temporary SQLite databases. It does not require an LLM, credentials or Docker.

| Representative scenario | Verification | Result |
|---|---|---|
| Compiled graph nodes | Inspect real StateGraph | Pass |
| End-to-end offline demo | Candidate, job topics, questions, review status | Pass |
| Invalid inputs | Blank/short/oversized JD, missing/oversized/duplicate resume input | Pass |
| Invalid documents | Wrong format, malformed PDF/DOCX, blank file, invalid UTF-8/base64 | Pass |
| TXT resume upload | Parse synthetic text | Pass |
| PDF resume upload | Generate an actual PDF, parse its text | Pass |
| DOCX resume upload | Read actual ZIP/XML document | Pass |
| Image-only PDF | Reject with OCR guidance | Pass |
| Suspicious instruction lines | Quarantine and warning | Pass |
| Candidate independence | Same JD, different resumes, identical offline questions | Pass |
| Valid model selection | Simulated valid IDs, no candidate input | Pass |
| Invalid model selections | Duplicate, invalid, insufficient and malformed IDs | Pass |
| Timeout | Simulated provider failure and logged fallback | Pass |
| HTTP adapter | Mock request/response and check URL/JSON contract | Pass |
| Endpoint restriction | Reject arbitrary external endpoint | Pass |
| Approval gate | Preapproval PDF/JSON blocked; named confirmation required | Pass |
| Hold and reopen | Draft transitions and blocked export while held | Pass |
| Invalid review selection | Reject invalid IDs without changing persisted review | Pass |
| PDF and JSON export | Open PDF in PyMuPDF and extract text; check JSON, contact omission | Pass |
| Process restart persistence | New Workflow instance reads the same saved data | Pass |
| Interrupted workflow | Resume at next stage; no repeated completed parsing | Pass |
| Failure recovery | Simulate node failure then retry saved stage | Pass |
| Analytics and deletion | Operational aggregate and deletion verification | Pass |
| Generic role | Generate neutral questions without recognized catalog skills | Pass |
| Log minimization | No candidate name or email in tool events | Pass |
| Fresh session and current-session dashboard | Existing saved workflow remains, home metrics reset, new inputs empty, review and analytics require selection | Pass |
| Clear workflow | Reset entered data and selection without deleting saved workflow | Pass |
| Individual analytics | Completed and failed stage explanations, attempts, recorded times | Pass |
| Multipage dashboard | Streamlit AppTest: Home → demo → approval → exports → History → Analytics | Pass |

The Streamlit server was also launched on a temporary loopback port and its health endpoint returned HTTP 200 (ok). The Docker Compose and GitHub Actions YAML files were parsed successfully.

The PDF sample was generated from fictional data with a simulated approval and inspected as a rendered single-page document. It is included as an illustrative sample, not a real HR record.

## Verification boundaries
- Live Llama/Ollama inference: not executed because the daemon/model are not installed in this environment. Model adapter, timeout, invalid response and fallback exercised using mocks; test on your Mac using a locally downloaded model.
- Docker: Dockerfile and Compose are provided, but no Docker binary/daemon was available to build/run containers locally. The included CI job builds and checks the health endpoint after GitHub upload.
- GitHub Actions: configuration included, not remotely executed; no repository was created or modified.
- Browser: Streamlit script-level multipage interactions were verified using AppTest. A real browser rendering test could not run because Chromium was missing and its download was blocked; visual appearance and mobile behavior are unverified.
- macOS: the commands target a Python 3.12 virtual environment, but the actual execution environment was Linux. No hardware-specific Ollama speed or model-quality claims are made.
- The test suite establishes behavior on representative inputs, not real-world extraction accuracy, bias elimination or production security certification.

## Reproduce
```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.demo
python -m streamlit run Home.py
```

Use the supplied fictional records. To reproduce the demo report after reading the displayed questions, run `python -m scripts.demo --approve --reviewer "Your Name"`. Verify live Ollama separately using Local Ollama mode and check that the resulting event/record mode is `ollama`, not `offline_fallback`.
