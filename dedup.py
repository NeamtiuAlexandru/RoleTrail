"""Conservative cross-board identity for listings with different URLs."""
from datetime import timedelta
import re
import unicodedata

WINDOW = timedelta(days=45)


def normalize(value):
    text = unicodedata.normalize("NFKD", (value or "").casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"\.net\b|\w+(?:\+\+|#)?", text))


def identity(job):
    company = re.sub(r"(?: (?:srl|s r l|sa|s a|inc|ltd|llc|gmbh|romania))+$", "",
                     normalize(job["company"]))
    company = {"bosch group": "bosch", "robert bosch": "bosch"}.get(company, company)
    title = re.sub(r"\bjr\b", "junior", normalize(job["title"]))
    location = normalize(job.get("location"))
    location = location.replace("cluj napoca", "cluj").replace("bucuresti", "bucharest")
    if location in {"romania", "ro"}:
        location = "countrywide"
    location = re.sub(r"\b(?:ro|romania|hybrid|on site|onsite)\b", "", location)
    location = " ".join(location.split())
    if (company in {"", "unknown", "nan", "none", "confidential"} or not title
            or location in {"", "nan", "unknown", "remote unspecified", "europe", "emea"}):
        return None
    return company, title, location


class SeenJobs:
    """Track occurrences per platform, including previously reported rows."""
    def __init__(self):
        self.by_key = {}

    def duplicate(self, job, *, remember=False):
        key = identity(job)
        if key is None:
            return False
        source = job["source"].casefold()
        dates = self.by_key.setdefault(key, {})
        if not remember and any(other != source and abs(job["created_at"] - date) <= WINDOW
               for other, values in dates.items() for date in values):
            return True
        if remember:
            dates.setdefault(source, set()).add(job["created_at"])
        return False


def unique_report(rows, limit):
    seen = SeenJobs()
    result = []
    for job in rows:
        if len(result) >= limit:
            break
        if job["reported"]:
            seen.duplicate(job, remember=True)
        elif not seen.duplicate(job):
            seen.duplicate(job, remember=True)
            result.append({k: v for k, v in job.items() if k != "reported"})
    return result
