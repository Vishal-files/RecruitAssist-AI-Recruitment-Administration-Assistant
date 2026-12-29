# Architecture and engineering notes

## State graph
```mermaid
stateDiagram-v2
    [*] --> parse
    parse --> skills
    skills --> job
    job --> interview
    interview --> validate
    validate --> awaiting_review
    awaiting_review --> held: hold draft
    held --> awaiting_review: reopen
    awaiting_review --> approved: named confirmation + validated IDs
    approved --> [*]
    parse --> failed: tool failure
    skills --> failed: tool failure
    job --> failed: tool failure
    interview --> failed: unrecoverable failure
    validate --> failed: policy failure
    failed --> parse: resume if last stage was parse
```
The failure node returns END for that invocation. A stored stage pointer routes a new graph invocation to the incomplete stage, not always parse. Ollama errors are handled inside the Interview Planner with explicit fallback.

## Agent/tool contracts
| Node | Input scope | Output | Tools |
|---|---|---|---|
| parse | Untrusted resume bytes/text | Candidate profile and quarantined text | TXT/PDF/DOCX reader, line guard, profile extractor |
| skills | Screened resume text | Canonical mentioned skills | Regex catalog |
| job | Untrusted JD text | Title, responsibilities, role topics | Line guard and JD extractor |
| interview | Controlled job topics only | Vetted question IDs and source mode | Question bank, optional localhost Ollama |
| validate | Draft + canonical bank | Validated draft or failure | Exact-membership validation |
| human review | Persisted validated draft | Approval/hold/reopen | Review gate with named confirmation |
| export | Approved persisted state | PDF/JSON bytes | ReportLab / JSON |

## Storage
SQLite `runs(id, created, payload)` stores JSON snapshots with ID, timestamps, status, stage, mode, current inputs, extracted profile/job, question draft, warnings, events, error and review. Each node records a started event then a success or failure checkpoint. Recovery is stage-level, not token-level or LangGraph native checkpoint storage. Raw inputs are cleared as soon as their stage no longer needs them; failed checkpoints retain data until resumed or deleted. The app serializes execution and review operations using a cached single-process Workflow service and reentrant lock. Multiple server processes sharing the database are not supported.

Events contain sequence, UTC time, agent, tool, outcome, sanitized result summary and duration in milliseconds. Logs omit resume content and provider error strings. Analytics aggregate workflow states and tool execution only. No candidate-centric measures.

## Decision boundaries
The workflow has no tools for external communication or applicant status modification. Export retrieves the current persisted state, checks approval and revalidates the bank. A reviewer may modify the question selection, but cannot inject free-text questions. Holding a draft has no employment meaning. The report identifies the approval and workflow, and is not an account-authenticated signature.
