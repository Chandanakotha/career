"""Skill / keyword taxonomy and evidence extraction (Stage 8).

Pure, deterministic helpers used by both JD parsing and resume matching. There is
**no inference here** — a skill is only reported when a known alias for it appears
literally in the text. This keeps matching explainable and evidence-based: every
matched skill can be pointed back to a token in the source.

The taxonomy is intentionally finite and curated. Unknown/novel skills simply
won't be recognised (we prefer precision over guessing).
"""

from __future__ import annotations

import re
from collections import Counter

# ---------------------------------------------------------------------------
# Taxonomy: category -> {canonical skill: [aliases...]}
# ---------------------------------------------------------------------------

SKILL_DB: dict[str, dict[str, list[str]]] = {
    "languages": {
        "Python": ["python"],
        "JavaScript": ["javascript", "js"],
        "TypeScript": ["typescript", "ts"],
        "Java": ["java"],
        "C++": ["c++", "cpp"],
        "C#": ["c#", "c sharp", "csharp"],
        "C": ["c language", "c programming"],
        "Go": ["golang", "go lang"],
        "Rust": ["rust"],
        "Ruby": ["ruby"],
        "PHP": ["php"],
        "Swift": ["swift"],
        "Kotlin": ["kotlin"],
        "Scala": ["scala"],
        "R": ["r language", "r programming"],
        "SQL": ["sql"],
        "Bash": ["bash", "shell scripting", "shell"],
        "Dart": ["dart"],
    },
    "frameworks": {
        "React": ["react", "react.js", "reactjs"],
        "Angular": ["angular", "angular.js", "angularjs"],
        "Vue": ["vue", "vue.js", "vuejs"],
        "Svelte": ["svelte"],
        "Next.js": ["next.js", "nextjs"],
        "Node.js": ["node.js", "nodejs", "node"],
        "Express": ["express", "express.js"],
        "Django": ["django"],
        "Flask": ["flask"],
        "FastAPI": ["fastapi", "fast api"],
        "Spring Boot": ["spring boot", "spring"],
        "Rails": ["rails", "ruby on rails"],
        "Laravel": ["laravel"],
        ".NET": [".net", "asp.net", "dotnet"],
        "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    },
    "ai_ml": {
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning"],
        "NLP": ["nlp", "natural language processing"],
        "Computer Vision": ["computer vision", "cv"],
        "TensorFlow": ["tensorflow"],
        "PyTorch": ["pytorch", "torch"],
        "Keras": ["keras"],
        "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "OpenCV": ["opencv"],
        "Hugging Face": ["hugging face", "huggingface", "transformers"],
        "LLM": ["llm", "large language model", "large language models"],
        "Generative AI": ["generative ai", "genai", "gen ai"],
        "Data Science": ["data science"],
        "MLOps": ["mlops"],
    },
    "databases": {
        "PostgreSQL": ["postgresql", "postgres", "psql"],
        "MySQL": ["mysql"],
        "MongoDB": ["mongodb", "mongo"],
        "Redis": ["redis"],
        "SQLite": ["sqlite"],
        "Oracle": ["oracle db", "oracle database"],
        "SQL Server": ["sql server", "mssql"],
        "Cassandra": ["cassandra"],
        "DynamoDB": ["dynamodb"],
        "Elasticsearch": ["elasticsearch", "elastic search"],
        "Snowflake": ["snowflake"],
        "BigQuery": ["bigquery", "big query"],
    },
    "cloud": {
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "GCP": ["gcp", "google cloud", "google cloud platform"],
        "Firebase": ["firebase"],
        "Heroku": ["heroku"],
        "Vercel": ["vercel"],
        "Netlify": ["netlify"],
        "Lambda": ["aws lambda"],
        "S3": ["amazon s3", "aws s3"],
        "EC2": ["ec2"],
    },
    "tools": {
        "Git": ["git"],
        "Docker": ["docker"],
        "Kubernetes": ["kubernetes", "k8s"],
        "Jenkins": ["jenkins"],
        "Terraform": ["terraform"],
        "Ansible": ["ansible"],
        "GitHub Actions": ["github actions"],
        "GitLab CI": ["gitlab ci", "gitlab-ci"],
        "CI/CD": ["ci/cd", "cicd", "continuous integration", "continuous delivery"],
        "Jira": ["jira"],
        "Kafka": ["kafka"],
        "RabbitMQ": ["rabbitmq"],
        "GraphQL": ["graphql"],
        "REST": ["rest", "rest api", "restful"],
        "gRPC": ["grpc"],
        "Linux": ["linux", "unix"],
        "Nginx": ["nginx"],
        "Vite": ["vite"],
        "Webpack": ["webpack"],
        "Figma": ["figma"],
        "Postman": ["postman"],
    },
}

# Soft skills are only counted when a JD clearly states them.
SOFT_SKILLS: dict[str, list[str]] = {
    "Communication": ["communication", "communicate"],
    "Leadership": ["leadership", "lead teams", "team lead"],
    "Teamwork": ["teamwork", "team player", "collaborative"],
    "Collaboration": ["collaboration", "collaborate", "cross-functional"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Adaptability": ["adaptability", "adaptable"],
    "Time Management": ["time management"],
    "Critical Thinking": ["critical thinking"],
    "Mentoring": ["mentoring", "mentorship", "mentor"],
    "Stakeholder Management": ["stakeholder management", "stakeholders"],
}

# Certifications: only recognised when explicitly present in the JD.
CERTIFICATIONS: dict[str, list[str]] = {
    "AWS Certified": ["aws certified", "aws certification"],
    "Azure Certified": ["azure certified", "az-900", "az-104"],
    "GCP Certified": ["google cloud certified", "gcp certified"],
    "PMP": ["pmp"],
    "Scrum Master": ["scrum master", "csm", "psm"],
    "CKA": ["cka", "certified kubernetes administrator"],
    "CISSP": ["cissp"],
    "CompTIA": ["comptia", "security+", "network+"],
}

# Education levels ranked so "meets or exceeds" can be evaluated.
EDUCATION_LEVELS = {
    "phd": 4, "doctorate": 4, "ph.d": 4,
    "master": 3, "masters": 3, "m.s": 3, "msc": 3, "m.tech": 3, "mba": 3, "ms ": 3,
    "bachelor": 2, "bachelors": 2, "b.s": 2, "bsc": 2, "b.tech": 2, "be ": 2, "b.e": 2, "undergraduate": 2,
    "associate": 1, "diploma": 1,
}
EDUCATION_LABELS = {4: "Doctorate", 3: "Master's", 2: "Bachelor's", 1: "Associate/Diploma", 0: "None"}

# Section headers used to split a JD into required vs preferred context.
_PREFERRED_MARKERS = ("preferred", "nice to have", "nice-to-have", "bonus", "plus",
                      "good to have", "desirable", "optional")
_REQUIRED_MARKERS = ("required", "requirement", "must have", "must-have",
                     "qualifications", "what you", "responsibilities", "you will",
                     "we are looking", "minimum")

_STOPWORDS = set("""a an the and or of to in for with on at by from as is are be
will you your our we they it this that these those have has had can may should
must able strong experience work working team teams role position job company
looking candidate candidates who what which their them using use used across
into over under about within without etc year years plus new both etc.
responsibilities responsibility requirements requirement required preferred
qualifications qualification build building built maintain maintaining develop
developing development collaborate collaborating collaboration degree bachelor
bachelors master masters phd ability including related field nice knowledge
understanding familiarity proficiency proficient experienced seeking join help
ensure implement implementing write writing code software engineer engineering
developer technologies technology solutions opportunity benefits remote hybrid
onsite responsible passionate excellent good great ideal preferred desirable
minimum required must-have well including etc day days week weeks month months""".split())


# ---------------------------------------------------------------------------
# Matching primitives
# ---------------------------------------------------------------------------


def _contains(text: str, alias: str) -> bool:
    """True if ``alias`` appears in ``text`` as a standalone token.

    Boundaries treat alphanumerics and the symbols +, # as "word" characters so
    that ``c++`` / ``c#`` match precisely and short aliases don't leak (e.g. ``go``
    won't match inside ``google``). ``.`` is deliberately *not* a boundary char, so
    a skill at the end of a sentence (``AWS.``) still matches, while dotted skills
    (``node.js``) match via the ``.`` inside the alias pattern itself.
    """
    pattern = r"(?<![a-z0-9+#])" + re.escape(alias) + r"(?![a-z0-9+#])"
    return re.search(pattern, text) is not None


def extract_skills(text: str) -> dict[str, list[str]]:
    """Return the recognised skills present in ``text``, grouped by category."""
    low = text.lower()
    found: dict[str, list[str]] = {}
    for category, skills in SKILL_DB.items():
        hits = [canon for canon, aliases in skills.items()
                if any(_contains(low, a) for a in aliases)]
        if hits:
            found[category] = hits
    return found


def flatten_skills(grouped: dict[str, list[str]]) -> set[str]:
    """Flatten a category->skills map into a single set of canonical skills."""
    return {skill for skills in grouped.values() for skill in skills}


def extract_named(text: str, table: dict[str, list[str]]) -> list[str]:
    """Return canonical names from ``table`` (soft skills / certs) present in text."""
    low = text.lower()
    return [canon for canon, aliases in table.items()
            if any(_contains(low, a) for a in aliases)]


def detect_experience_years(text: str) -> int | None:
    """Return the largest 'N+ years' requirement/claim found, or None if absent."""
    matches = re.findall(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", text.lower())
    years = [int(m) for m in matches if int(m) <= 40]
    return max(years) if years else None


def detect_education_level(text: str) -> int:
    """Return the highest education level referenced (0 if none detected)."""
    low = text.lower()
    best = 0
    for keyword, level in EDUCATION_LEVELS.items():
        if keyword in low:
            best = max(best, level)
    return best


def extract_keywords(text: str, limit: int = 25) -> list[str]:
    """Return the most frequent meaningful single-word keywords in the text.

    Tokens are stripped of surrounding punctuation (so ``docker.`` becomes
    ``docker``) while internal dots/pluses are preserved for dotted/symbol skills
    (``node.js``, ``c++``).
    """
    raw = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.\-]*", text.lower())
    words = [w.strip(".-") for w in raw]
    counts = Counter(w for w in words if w and w not in _STOPWORDS and len(w) >= 3)
    return [w for w, _ in counts.most_common(limit)]


def split_required_preferred(text: str) -> tuple[str, str]:
    """Split JD text into (required_context, preferred_context).

    Everything from the first "preferred/nice-to-have" marker onward is treated as
    preferred context; the rest is required context. If no preferred marker exists,
    the whole JD is required context and preferred is empty.
    """
    low = text.lower()
    idx = None
    for marker in _PREFERRED_MARKERS:
        pos = low.find(marker)
        if pos != -1:
            idx = pos if idx is None else min(idx, pos)
    if idx is None:
        return text, ""
    return text[:idx], text[idx:]
