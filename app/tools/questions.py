"""Question bank with validated IDs; the optional model is only a selector."""
import json
import urllib.request
from ..config import OLLAMA_MODEL, OLLAMA_URL

CUSTOM = {
    "Python": ("How would you structure a Python module for maintainability and testability?", "How would you diagnose and handle exceptions in a Python service?"),
    "SQL": ("How would you use joins to combine related data while avoiding duplicate rows?", "How would you investigate a slow SQL query and verify your changes?"),
    "FastAPI": ("How would you design a FastAPI endpoint with request validation and useful errors?", "How would you test a FastAPI endpoint locally?"),
    "Git": ("Explain how branches and commits support a collaborative Git workflow.", "How would you investigate and resolve a merge conflict?"),
    "Docker": ("Explain the difference between a Docker image and a running container.", "How would you debug a container that starts but cannot serve requests?"),
    "REST APIs": ("How would you design a REST API resource and select HTTP status codes?", "How would you test an API for invalid input and failure responses?"),
    "React": ("How would you separate React component state from shared application state?", "How would you diagnose unnecessary React re-renders?"),
    "Machine Learning": ("How would you prevent data leakage when training and evaluating a model?", "How would you investigate poor generalization on a held-out dataset?"),
    "LLMs": ("How would you validate a structured response from a language model?", "How would you handle an unreliable language-model response in an application?"),
    "RAG": ("Describe how retrieval and generation interact in a RAG pipeline.", "How would you test whether retrieved context actually supports an answer?"),
    "LangGraph": ("How would you represent state and conditional transitions in a LangGraph workflow?", "How would you recover a LangGraph workflow after a failed tool call?"),
}
GENERIC = [
    ("g:0", "General", "Describe a project or task relevant to this role. What was your contribution?", "Ask about responsibilities and specific examples."),
    ("g:1", "Problem solving", "Walk through how you investigate an unfamiliar technical problem.", "Ask what information and checks you would use."),
    ("g:2", "Collaboration", "How do you clarify requirements when a team has different expectations?", "Ask for a concrete communication example."),
    ("g:3", "Quality", "How would you verify that your work meets the agreed requirements?", "Ask about tests, feedback or validation."),
    ("g:4", "Learning", "Describe how you learn an unfamiliar tool or process.", "Ask about resources and practice."),
    ("g:5", "Planning", "How do you break down a complex assignment into manageable steps?", "Ask how progress is communicated."),
]


def question_bank(skills):
    bank = list(GENERIC)
    for i, skill in enumerate(skills):
        q1, q2 = CUSTOM.get(skill, (f"Explain a practical use of {skill} in a project or exercise.", f"How would you troubleshoot or validate work involving {skill}?"))
        bank.extend([
            (f"s:{i}:0", skill, q1, "Ask about the approach and relevant trade-offs."),
            (f"s:{i}:1", skill, q2, "Ask what checks, documentation or tests would help."),
        ])
    return {entry[0]: {"id": entry[0], "topic": entry[1], "question": entry[2], "follow_up": entry[3]} for entry in bank}


def default_ids(skills):
    # Consistent coverage of job topics; never compare against a candidate's skills.
    technical = [f"s:{i}:0" for i in range(min(len(skills), 6))]
    return (technical + ["g:0", "g:1", "g:2", "g:3", "g:4", "g:5"])[:8]


def select_with_ollama(bank):
    general = [
        key for key in bank if key.startswith("g:")
    ]

    technical = [
        key for key in bank
        if key.startswith("s:") and key.endswith(":0")
    ]

    troubleshooting = [
        key for key in bank
        if key.startswith("s:") and key.endswith(":1")
    ]

    def make_plan(items, limit):
        selected = items[:limit]
        return selected + general[:max(2, 6 - len(selected))]

    plans = {
        "balanced": make_plan(technical, 4),
        "technical": make_plan(technical, 6),
        "troubleshooting": make_plan(troubleshooting, 4)
    }

    schema = {
        "type": "object",
        "properties": {
            "plan": {
                "type": "string",
                "enum": list(plans)
            }
        },
        "required": ["plan"],
        "additionalProperties": False
    }

    options = {
        name: [bank[i]["question"] for i in ids]
        for name, ids in plans.items()
    }

    prompt = (
        "Select the most appropriate role-based "
        "interview question plan. "
        "Return only the plan name in JSON. "
        "Options: " + json.dumps(options)
        + "\nSchema: " + json.dumps(schema)
    )

    body = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": schema,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_predict": 64
        }
    }).encode()

    allowed_urls = {
        "http://127.0.0.1:11434",
        "http://localhost:11434",
        "http://ollama:11434"
    }

    if OLLAMA_URL not in allowed_urls:
        raise ValueError("Unapproved model endpoint.")

    request = urllib.request.Request(
        OLLAMA_URL + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"}
    )

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        NoRedirect()
    )

    with opener.open(request, timeout=90) as response:
        raw = response.read(200_001)

    if len(raw) > 200_000:
        raise ValueError("Model response too large.")

    result = json.loads(raw)
    output = json.loads(result["response"])
    choice = output.get("plan")

    if not isinstance(choice, str) or choice not in plans:
        raise ValueError("Invalid model selection.")

    ids = plans[choice]

    from_ids(ids, bank)

    return ids


def validate_questions(questions, bank):
    ids = [q.get("id") for q in questions]
    return (6 <= len(ids) <= 8 and len(set(ids)) == len(ids) and
            all(q == bank.get(q.get("id")) for q in questions) and
            sum(x.startswith("g:") for x in ids) >= 2)

def from_ids(ids, bank):
    if not isinstance(ids, list) or any(not isinstance(i, str) or i not in bank for i in ids):
        raise ValueError("Unknown question IDs.")
    questions = [bank[i] for i in ids]
    if not validate_questions(questions, bank):
        raise ValueError("Select 6–8 distinct questions, including at least two general topics.")
    return questions
