"""Conservative evidence extraction: no assessment or inferred attributes."""
import re

# Explicit technical skills, with aliases. Short ambiguous aliases need exact case.
CATALOG = {
    "Python": ["python"], "Java": ["java"], "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"], "C++": ["c++"], "C#": ["c#"],
    "Go": ["Go", "Golang"], "Rust": ["rust"], "SQL": ["sql"], "HTML": ["html", "html5"],
    "CSS": ["css", "css3"], "React": ["react", "react.js", "reactjs"], "Node.js": ["node.js", "nodejs"],
    "Express.js": ["express.js", "expressjs"], "MongoDB": ["mongodb", "mongo db"],
    "PostgreSQL": ["postgresql", "postgres"], "MySQL": ["mysql"], "SQLite": ["sqlite"],
    "FastAPI": ["fastapi"], "Flask": ["flask"], "Django": ["django"],
    "Git": ["git", "github"], "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"],
    "Linux": ["linux"], "AWS": ["aws", "amazon web services"], "Azure": ["azure"],
    "GCP": ["gcp", "google cloud"], "REST APIs": ["rest api", "rest apis", "restful"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn"],
    "Deep Learning": ["deep learning"], "PyTorch": ["pytorch"], "TensorFlow": ["tensorflow"],
    "Pandas": ["pandas"], "NumPy": ["numpy"], "Data Analysis": ["data analysis", "data analytics"],
    "LLMs": ["llm", "llms", "large language models", "large language model"],
    "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "LangGraph": ["langgraph"], "CrewAI": ["crewai"], "LangChain": ["langchain"],
    "CI/CD": ["ci/cd", "continuous integration"], "Testing": ["unit testing", "pytest", "test automation"],
    "Agile": ["agile", "scrum"], "Excel": ["excel"], "Power BI": ["power bi"],
    "Tableau": ["tableau"], "Figma": ["figma"], "Communication": ["communication"],
    "Project Management": ["project management"],
}
CONTACT_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
CONTACT_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{7,17}\d)(?!\w)")
HEADINGS = {
    "education": {"education", "academic background", "qualifications"},
    "experience": {"experience", "work experience", "professional experience", "internships"},
    "projects": {"projects", "personal projects", "academic projects"},
    "other": {"skills", "technical skills", "summary", "profile", "certifications", "contact", "languages", "achievements", "objective"},
}


def extract_skills(text):
    hits = []
    for skill, aliases in CATALOG.items():
        for alias in aliases:
            flags = 0 if alias in {"Go"} else re.IGNORECASE
            pat = r"(?<![\w+#])" + re.escape(alias) + r"(?![\w+#])"
            if re.search(pat, text, flags):
                hits.append(skill)
                break
    return sorted(hits, key=str.casefold)


def extract_profile(text):
    lines = [line.strip(" •\t") for line in text.splitlines() if line.strip()]
    email = CONTACT_EMAIL.search(text)
    phone = CONTACT_PHONE.search(text)
    name = ""
    for line in lines[:6]:
        m = re.match(r"(?i)^name\s*:\s*(.{2,80})$", line)
        if m:
            name = m.group(1).strip()
            break
    if not name and lines:
        guess = lines[0]
        parts = guess.split()
        if 2 <= len(parts) <= 5 and all(re.fullmatch(r"[\w.'’-]+", p) and not any(c.isdigit() for c in p) and p[0].isupper() for p in parts) and not any(p.lower() in {"resume", "cv", "curriculum", "vitae", "profile", "developer", "engineer", "student", "summary"} for p in parts):
            name = guess[:80]
    sections = {"education": [], "experience": [], "projects": []}
    section = None
    for line in lines:
        normalized = line.rstrip(":").strip().casefold()
        found = next((k for k, aliases in HEADINGS.items() if normalized in aliases), None)
        if found:
            section = found if found != "other" else None
        elif section and len(sections[section]) < 8:
            sections[section].append(line[:240])
    return {"name": name, "email": email.group(0) if email else "", "phone": phone.group(0).strip() if phone else "", **sections}


def analyze_job(text):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    title = lines[0][:100] if lines else "Role"
    title = re.sub(r"(?i)^(job title|position|role|title)\s*:\s*", "", title)
    responsibilities = []
    for line in lines[1:]:
        if re.search(r"(?i)^(?:[-•*]\s*)?(?:responsibilities?|duties|develop|build|design|maintain|test|support|implement|collaborate|analy[sz]e|manage|create|write|assist)\b", line):
            responsibilities.append(line[:240])
    return {"title": title or "Role", "skills": extract_skills(text), "responsibilities": responsibilities[:8]}
