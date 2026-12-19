"""Profile-based ranking for entry-level software roles."""
import re

SKILLS = ("python", "c++", "c#", "angular", ".net", "typescript", "javascript", "java",
          "fastapi", "sql", "postgresql", "docker", "linux", "rxjs", "sqlite", "git")
SOFTWARE = re.compile(r"\b(software|developer|programmer|backend|frontend|full[ -]?stack|devops|web|qa|embedded|(?-i:IT))\b", re.I)


def skills(text):
    text = text.lower().replace("asp.net", ".net").replace("dotnet", ".net")
    return {s for s in SKILLS if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", text)}


def compatibility(job, profile_skills, semantic):
    title = job["title"]
    text = title + " " + job["raw_description"]
    found = skills(text)
    matched = profile_skills & found
    if found:
        tech = .6 * len(matched) / len(found) + .4 * min(len(matched) / 3, 1)
    else:
        tech = .45 if SOFTWARE.search(title) else 0
    if not SOFTWARE.search(title) and not skills(title) and not SOFTWARE.search(text):
        tech *= .4
    student = re.search(r"\b(interns?|internships?|student|stagiar|stagiu|trainee)\b", title, re.I)
    level = 1 if student else .8
    if re.search(r"\b(?:2\+?|two) years? (?:of )?(?:professional |relevant )?experience", text, re.I):
        level = .35
    loc = (job.get("location") or "").lower()
    location = 1 if re.search(r"\bcluj\b|\bremote\b|worldwide|anywhere", loc) else (
        .65 if re.search(r"rom[aâ]nia|bucharest|iasi|timisoara|brasov|sibiu", loc) else .25)
    # First seen is a proxy, not the employer's publication date.
    fresh = 2 ** (-max(0, job["age_days"]) / 14)
    parts = dict(skills=.35 * tech, level=.25 * level, semantic=.20 * max(0, min(1, semantic)),
                 location=.10 * location, freshness=.10 * fresh)
    if not SOFTWARE.search(title) and not matched and not SOFTWARE.search(text):
        return round(sum(parts.values()) * .45, 4)
    return round(sum(parts.values()), 4)
