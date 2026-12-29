"""Four agents with independent scope and tool permissions."""
from ..tools import documents, extraction, questions, safety


class ResumeParsingAgent:
    def run(self, inputs):
        raw = documents.read_resume(inputs.get("resume_text", ""), inputs.get("filename", ""), inputs.get("encoded", ""))
        clean, count = safety.quarantine(raw)
        if not clean.strip():
            raise documents.DocumentError("No readable resume content remains after screening.")
        return extraction.extract_profile(clean), clean, count


class SkillsExtractionAgent:
    def run(self, clean_resume):
        return extraction.extract_skills(clean_resume)


class JobDescriptionAgent:
    def run(self, jd):
        clean, count = safety.quarantine(jd)
        if not clean.strip():
            raise documents.DocumentError("No usable job description remains after screening.")
        return extraction.analyze_job(clean), count


class InterviewPreparationAgent:
    def run(self, job, use_model):
        bank = questions.question_bank(job["skills"])
        fallback = questions.from_ids(questions.default_ids(job["skills"]), bank)
        if not use_model:
            return fallback, "offline", None
        try:
            selected = questions.from_ids(questions.select_with_ollama(bank), bank)
            return selected, "ollama", None
        except Exception as exc:
            # Do not store provider exception text: it could contain untrusted data.
            return fallback, "offline_fallback", type(exc).__name__
