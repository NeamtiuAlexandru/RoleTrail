import os
from cv_engine.models import Profile, Selection


def check(values: list[str], allowed: set[str]) -> None:
    if len(set(values)) != len(values) or set(values) - allowed:
        raise ValueError("Duplicate or unknown profile reference")


def resolve(profile: Profile, selection: Selection) -> Profile:
    projects = selection.selected_projects
    if len(projects) > int(os.getenv("CV_MAX_PROJECTS", "4")):
        raise ValueError("Too many projects")
    check([p.project_id for p in projects], set(profile.projects))
    key = selection.summary_variant_id
    check([key], set(profile.summaries))
    result = profile.model_copy(deep=True)
    result.summaries = {key: profile.summaries[key]}
    result.projects = {}
    for pick in projects:
        project = profile.projects[pick.project_id]
        check(pick.bullet_ids, set(project.bullets))
        bullets = {i: project.bullets[i] for i in pick.bullet_ids}
        result.projects[pick.project_id] = project.model_copy(update={"bullets": bullets})
    order = selection.ordered_skills
    check(order, {s for group in profile.skills.values() for s in group})
    result.skills = {}
    for skill in order:
        for category, group in profile.skills.items():
            if skill in group:
                result.skills.setdefault(category, []).append(skill)
                break
    limit = int(os.getenv("CV_MAX_BULLET_CHARS", "170"))
    for entry in [*result.projects.values(), *result.education, *result.experience]:
        if any(len(s) > limit for s in entry.bullets.values()):
            raise ValueError("Bullet exceeds configured limit")
    return result
