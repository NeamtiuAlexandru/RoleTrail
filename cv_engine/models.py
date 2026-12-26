from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Bullet = Annotated[Text, StringConstraints(max_length=170)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Contact(Strict):
    given_name: Text | None = None
    family_name: Text | None = None
    name: Text
    location: Text
    email: Text
    phone: Text | None = None
    github: Text | None = None
    linkedin: Text | None = None


class Entry(Strict):
    name: Text
    date: Text
    details: Text
    bullets: dict[Text, Bullet] = Field(default_factory=dict)


class Project(Strict):
    name: Text
    date: Text
    tags: list[Text] = Field(min_length=1)
    bullets: dict[Text, Bullet] = Field(min_length=1)


class Profile(Strict):
    contact: Contact
    summaries: dict[Text, Text] = Field(min_length=1)
    education: list[Entry] = Field(min_length=1)
    experience: list[Entry]
    projects: dict[Text, Project] = Field(min_length=3)
    skills: dict[Text, list[Text]] = Field(min_length=1)
    languages: dict[Text, Text]


class Pick(Strict):
    project_id: Text
    bullet_ids: list[Text] = Field(min_length=1, max_length=3)


class Selection(Strict):
    summary_variant_id: Text
    selected_projects: list[Pick] = Field(min_length=3, max_length=4)
    ordered_skills: list[Text] = Field(min_length=1)
