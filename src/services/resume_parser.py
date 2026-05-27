"""Extract structured info (text, skills, titles, seniority, YoE) from a resume."""
from __future__ import annotations

import re
from pathlib import Path

from src.utils.logging import get_logger

logger = get_logger(__name__)


# Curated tech / role taxonomy. Lowercased; order-insensitive substring match.
_SKILL_TAXONOMY = {
    # languages
    "python", "javascript", "typescript", "java", "kotlin", "swift", "rust", "go",
    "golang", "c++", "c#", "ruby", "php", "scala", "r", "matlab", "bash", "shell",
    # web
    "react", "next.js", "nextjs", "vue", "svelte", "angular", "node.js", "nodejs",
    "django", "flask", "fastapi", "spring", "spring boot", "express", "rails",
    "graphql", "rest", "grpc", "websocket",
    # data / ml
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras", "spark",
    "hadoop", "kafka", "airflow", "dbt", "snowflake", "bigquery", "redshift",
    "nlp", "computer vision", "llm", "rag", "langchain", "transformers",
    "machine learning", "deep learning", "data science", "data engineering",
    # cloud / infra
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s",
    "terraform", "ansible", "helm", "jenkins", "github actions", "gitlab ci",
    "circleci", "argocd", "istio", "prometheus", "grafana", "datadog",
    # databases
    "postgres", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
    "cassandra", "dynamodb", "cosmos db", "cockroachdb", "neo4j", "pinecone",
    # mobile
    "ios", "android", "react native", "flutter",
    # product / pm
    "product management", "product strategy", "roadmap", "agile", "scrum",
    "jira", "okrs", "stakeholder management", "user research",
    "a/b testing", "experimentation", "growth", "go-to-market",
    # design
    "figma", "sketch", "design systems", "user research", "prototyping",
    # general
    "microservices", "distributed systems", "system design", "ci/cd",
    "observability", "sre", "devops", "security", "oauth", "saml",
}


# Common role title keywords for adjacent-role discovery
_ROLE_TITLES = {
    "software engineer", "senior software engineer", "staff engineer",
    "principal engineer", "backend engineer", "frontend engineer",
    "fullstack engineer", "full stack engineer", "platform engineer",
    "infrastructure engineer", "site reliability engineer", "sre",
    "devops engineer", "data engineer", "data scientist", "ml engineer",
    "machine learning engineer", "ai engineer", "research engineer",
    "engineering manager", "tech lead", "technical lead",
    "product manager", "senior product manager", "principal product manager",
    "group product manager", "product lead", "product owner",
    "program manager", "technical program manager", "tpm",
    "product designer", "ux designer", "ui designer",
    "solutions architect", "cloud architect", "security engineer",
    "mobile engineer", "ios engineer", "android engineer",
}


_BULLET_RE = re.compile(r"[\u2022\u2023\u25E6\u2043\u2219\*\-]\s+")
_YOE_RES = [
    re.compile(r"(\d{1,2})\+?\s*(?:years|yrs)\s+(?:of\s+)?(?:experience|exp|professional)", re.I),
    re.compile(r"over\s+(\d{1,2})\s+years", re.I),
]


def extract_text(path: str | Path, content_type: str | None = None) -> str:
    """Best-effort text extraction from PDF / DOCX / TXT."""
    p = Path(path)
    ext = p.suffix.lower()
    try:
        if ext == ".pdf" or (content_type and "pdf" in content_type):
            return _extract_pdf(p)
        if ext == ".docx" or (content_type and "word" in content_type):
            return _extract_docx(p)
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        logger.warning("resume_text_extract_failed", error=str(e), path=str(p))
        return ""


def _extract_pdf(p: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(p))
    chunks: list[str] = []
    for page in reader.pages:
        try:
            chunks.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n".join(chunks)


def _extract_docx(p: Path) -> str:
    from docx import Document

    doc = Document(str(p))
    return "\n".join(para.text for para in doc.paragraphs if para.text)


def parse_resume(text: str) -> dict:
    """Return a structured summary of a resume text.

    Best-effort heuristic parsing — no LLM call. Used to drive smart
    candidate-job matching and adjacent-role discovery.
    """
    text_clean = (text or "").strip()
    if not text_clean:
        return {
            "text": "",
            "skills": [],
            "titles": [],
            "yoe": None,
            "seniority": None,
            "summary": "",
            "is_empty": True,
        }

    lower = text_clean.lower()

    # Skills: substring match against taxonomy
    skills: list[str] = []
    for skill in _SKILL_TAXONOMY:
        # word-boundary-ish: require non-alnum before/after for short tokens
        if len(skill) <= 3:
            pattern = rf"(?<![a-z0-9]){re.escape(skill)}(?![a-z0-9])"
            if re.search(pattern, lower):
                skills.append(skill)
        else:
            if skill in lower:
                skills.append(skill)
    # Dedupe & cap
    skills = sorted(set(skills))[:60]

    # Titles
    titles: list[str] = []
    for t in _ROLE_TITLES:
        if t in lower:
            titles.append(t)
    titles = sorted(set(titles), key=lambda s: -len(s))[:15]

    # YoE
    yoe: int | None = None
    for rx in _YOE_RES:
        m = rx.search(text_clean)
        if m:
            try:
                yoe = max(yoe or 0, int(m.group(1)))
            except ValueError:
                pass

    # Seniority heuristic
    seniority = None
    if yoe is not None:
        if yoe >= 10:
            seniority = "principal"
        elif yoe >= 7:
            seniority = "staff"
        elif yoe >= 5:
            seniority = "senior"
        elif yoe >= 2:
            seniority = "mid"
        else:
            seniority = "junior"
    else:
        for kw, lvl in (
            ("principal", "principal"),
            ("staff engineer", "staff"),
            ("senior ", "senior"),
            ("lead ", "senior"),
            ("intern", "junior"),
            ("junior", "junior"),
        ):
            if kw in lower:
                seniority = lvl
                break

    # Short summary = first non-empty 350 chars
    summary = " ".join(text_clean.split())[:350]

    return {
        "text": text_clean[:20000],  # cap so we don't blow JSONB up
        "skills": skills,
        "titles": titles,
        "yoe": yoe,
        "seniority": seniority,
        "summary": summary,
        "is_empty": False,
    }


def derive_search_queries(parsed: dict, max_queries: int = 6) -> list[str]:
    """Pick the best job-title search queries given a parsed resume.

    Prefer explicit titles found in the resume; expand with adjacent roles
    based on the dominant track (engineering / product / data).
    """
    titles = parsed.get("titles") or []
    skills = set(parsed.get("skills") or [])
    seniority = parsed.get("seniority")

    queries: list[str] = []

    # Strip the seniority prefix when present so we hit junior/senior matches
    def _normalize(t: str) -> str:
        for prefix in ("senior ", "staff ", "principal ", "lead ", "junior "):
            if t.startswith(prefix):
                return t[len(prefix):]
        return t

    for t in titles[:4]:
        queries.append(t)
        nt = _normalize(t)
        if nt != t and nt not in queries:
            queries.append(nt)

    # Adjacent-role expansion based on signals in the resume
    is_eng = any(s in skills for s in ("python", "java", "go", "rust", "kubernetes", "react"))
    is_pm = any(s in skills for s in ("product management", "roadmap", "okrs", "stakeholder management"))
    is_data = any(s in skills for s in ("machine learning", "pytorch", "tensorflow", "pandas", "spark"))

    if is_eng:
        for t in ("backend engineer", "platform engineer", "fullstack engineer"):
            if t not in queries:
                queries.append(t)
    if is_data:
        for t in ("data engineer", "machine learning engineer", "data scientist"):
            if t not in queries:
                queries.append(t)
    if is_pm or (is_eng and (seniority in ("senior", "staff", "principal"))):
        # Technical PM is a natural adjacent role for senior engineers
        for t in ("technical product manager", "product manager"):
            if t not in queries:
                queries.append(t)

    if not queries:
        # Worst-case fallback: top skills
        queries = sorted(skills)[:max_queries] or ["software engineer"]

    return queries[:max_queries]
