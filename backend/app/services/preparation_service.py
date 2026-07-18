"""Preparation Service (Stage 9).

Generates a concise, evidence-based preparation guide and JD-specific resume
improvement suggestions. Every item is tied to a skill/keyword that is explicitly
present in (or missing from) the JD — it never invents topics, and never suggests
adding fake experience or projects.
"""

from __future__ import annotations

# Nicer phrasing for common skills; anything else falls back to "Review <skill>".
_PREP_TEMPLATES = {
    "SQL": "Practice SQL joins and query optimisation",
    "Python": "Revise Python OOP and core language concepts",
    "Docker": "Learn Docker basics (images, containers, compose)",
    "Kubernetes": "Learn Kubernetes fundamentals (pods, deployments)",
    "FastAPI": "Review FastAPI routing and dependency injection",
    "Django": "Review Django models, views and ORM",
    "Flask": "Review Flask routing and blueprints",
    "React": "Review React components, hooks and state management",
    "REST": "Study REST API design concepts",
    "GraphQL": "Study GraphQL schemas and resolvers",
    "AWS": "Review core AWS services (EC2, S3, IAM)",
    "PostgreSQL": "Practice PostgreSQL queries and indexing",
    "MongoDB": "Review MongoDB documents and aggregation",
    "TensorFlow": "Review TensorFlow model building basics",
    "PyTorch": "Review PyTorch tensors and training loops",
    "Machine Learning": "Revise core machine learning concepts",
    "CI/CD": "Study CI/CD pipeline concepts",
    "Git": "Review Git branching and collaboration workflows",
}


class PreparationService:
    def preparation(self, missing_required: list[str],
                    missing_preferred: list[str] | None = None,
                    limit: int = 6) -> list[str]:
        """Build a short prep list from missing required (then preferred) skills."""
        items: list[str] = []
        seen: set[str] = set()
        for skill in list(missing_required) + list(missing_preferred or []):
            if skill in seen:
                continue
            seen.add(skill)
            items.append(_PREP_TEMPLATES.get(skill, f"Review {skill} fundamentals"))
            if len(items) >= limit:
                break
        return items

    def resume_improvements(self, matched_skills: list[str], factors: dict) -> list[str]:
        """JD-specific, evidence-based resume improvement tips (no fake content)."""
        tips: list[str] = []

        if matched_skills:
            top = ", ".join(matched_skills[:4])
            tips.append(f"Highlight your experience with {top} — these are key requirements for this role.")
            tips.append("Move your Skills section near the top so these matches are immediately visible to ATS and recruiters.")

        exp = factors.get("experience", {})
        if exp.get("applicable") and not exp.get("determined", True):
            tips.append("State your years of relevant experience clearly (the JD specifies a requirement).")

        edu = factors.get("education", {})
        if edu.get("applicable") and not edu.get("determined", True):
            tips.append("Add your education/degree so it can be matched against the requirement.")

        tips.append("Add measurable achievements (numbers, impact) to your experience bullet points.")

        # De-duplicate while preserving order, cap the list.
        seen, out = set(), []
        for t in tips:
            if t not in seen:
                seen.add(t)
                out.append(t)
        return out[:5]
