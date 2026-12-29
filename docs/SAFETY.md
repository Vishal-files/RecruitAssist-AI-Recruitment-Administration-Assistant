# Safety and privacy

**Scope:** single-user local, synthetic-data educational prototype. This is not a hiring decision system.

| Risk | Implemented control | Residual limitation |
|---|---|---|
| Prompt injection | suspicious-line quarantine, role separation, no raw text sent to model, strict allowlist of question IDs | Pattern detection cannot catch every wording; source excerpts may still include misleading content |
| Model hallucination | model can select ID only; all displayed wording comes from bank | Topic mentions can be ambiguous; humans must verify role relevance |
| Discriminatory questions | curated job-specific and general question bank, no candidate characteristics used | Human reviewer must assess fairness and relevance |
| Unauthorized report release | persisted named human approval and explicit confirmation, revalidate before export | Local reviewer name is self-entered; no authenticated identity |
| Privacy | local data, no cloud API, no raw text in logs, contact fields omitted from export, deletion control | SQLite is unencrypted; excerpts can still include PII; deletion is not forensic erasure |
| Malformed uploads | bounded decoded size, accepted extensions, PDF page/password checks, DOCX XML size and entity limits | No malware sandbox, OCR or full document-layout understanding |
| Unexpected model failure | timeout, strict structured response, offline fallback, sanitized logs | Real local hardware performance depends on model and device |
| External side effects | no ATS, email, application status or shell tools | Export is a local action; sharing exported files is the user's responsibility |

Use only authorized documents; use fictional samples for internship demonstrations. Keep the default loopback binding and never expose this unauthenticated interface to the public internet. Review and securely delete locally stored records when no longer needed. The app does not provide ranking, scoring, matching, classification of applicants, rejection, shortlisting or hiring recommendations.
