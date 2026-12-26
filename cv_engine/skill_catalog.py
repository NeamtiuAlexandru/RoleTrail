import re
from ranking import SKILLS

CATALOG = set(SKILLS) | set("azure aws gcp kubernetes react vue node.js next.js go rust spring django flask redis mysql mongodb terraform kafka jenkins jira bash html css kotlin swift linux gitlab ci/cd microservices graphql".split())
ALIASES = {"dotnet": ".net", "asp.net": ".net", "postgres": "postgresql",
           "k8s": "kubernetes", "nodejs": "node.js", "html5": "html",
           "rest api": "rest apis", "linux/unix": "linux"}


def normalize(skill: str) -> str:
    return ALIASES.get(skill.lower(), skill.lower())


def extract(text: str, known: set[str]) -> set[str]:
    return {normalize(skill) for skill in CATALOG | known | set(ALIASES)
            if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", text, re.I)}
