from pathlib import Path
import yaml
from rendercv.renderer.typst import generate_typst
from rendercv.renderer.pdf_png import generate_pdf
from rendercv.schema.models.rendercv_model import RenderCVModel

from cv_engine.models import Profile
from cv_engine.pdf_validator import verify, Overflow


def render(profile: Profile, directory: Path) -> Path:
    c = profile.contact
    cv = c.model_dump(exclude={"github", "linkedin", "given_name", "family_name"}, exclude_none=True)
    cv["custom_connections"] = [
        {"fontawesome_icon": "link", "placeholder": network, "url": url}
        for network, url in [("GitHub", c.github), ("LinkedIn", c.linkedin)] if url
    ]
    sections = {"Summary": [next(iter(profile.summaries.values()))]}
    for heading, entries in [("Education", profile.education), ("Experience", profile.experience)]:
        if entries:
            sections[heading] = [
                {"name": f"{e.name} | {e.date}", "summary": e.details,
                 "highlights": list(e.bullets.values())} for e in entries]
    sections["Projects"] = [
        {"name": f"{p.name} ({p.date})", "summary": ", ".join(p.tags),
         "highlights": list(p.bullets.values())} for p in profile.projects.values()]
    sections["Technical Skills"] = [{"label": k, "details": ", ".join(v)}
                                    for k, v in profile.skills.items()]
    if profile.languages:
        sections["Languages"] = [", ".join(f"{k} ({v})" for k, v in profile.languages.items())]
    cv["sections"] = sections
    design = yaml.safe_load(Path(__file__).with_name("templates").joinpath("ats.yaml").read_text())
    settings = {"render_command": {"pdf_path": str(directory / "cv.pdf"),
                                   "typst_path": str(directory / "cv.typ")}}
    model = RenderCVModel.model_validate({"cv": cv, "design": design, "settings": settings})
    path = generate_pdf(model, generate_typst(model))
    if not path:
        raise RuntimeError("RenderCV did not produce a PDF")
    verify(path, c.email)
    return path


def compile_cv(profile: Profile, directory: Path) -> tuple[Path, Profile]:
    try:
        return render(profile, directory), profile
    except Overflow:
        short = profile.model_copy(deep=True)
        for i, project in enumerate(short.projects.values()):
            project.bullets = dict(list(project.bullets.items())[:2 if i < 2 else 1])
        return render(short, directory), short
