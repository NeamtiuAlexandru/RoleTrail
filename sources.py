"""Public company boards."""
import os
from urllib.parse import urlsplit

import httpx


def listing(title, company, location, url, source, description=""):
    return dict(title=title.strip()[:255], company=company.strip()[:255] or "Unknown",
                location=location, url=url, source=source,
                raw_description=description or f"{title} at {company} ({location})")


def ashby(client):
    for job in client.get("https://api.ashbyhq.com/posting-api/job-board/linear").raise_for_status().json()["jobs"]:
        if job.get("isListed", True):
            yield listing(job["title"], "Linear", job["location"], job["jobUrl"],
                          "Ashby", job.get("descriptionPlain"))


SMART_BOARDS = ("BoschGroup", "Endava", "Continental", "ACCESA", "Eurofins",
                "Coface", "DeloitteRomania", "Ubisoft2", "Aumovio", "Evolution")


def smart_board(client, board):
    url = f"https://api.smartrecruiters.com/v1/companies/{board}/postings"
    for offset in range(0, 500, 100):
        page = client.get(url, params=dict(country="ro", limit=100, offset=offset)).raise_for_status().json()
        for job in page["content"]:
            loc = job["location"]
            if loc.get("country", "").lower() != "ro":
                continue
            location = (loc.get("city") or "") + ", Romania"
            if loc.get("remote"):
                location += " (remote)"
            yield listing(job["name"], job["company"]["name"], location,
                          f"https://jobs.smartrecruiters.com/{board}/{job['id']}", "SmartRecruiters")
        if offset + 100 >= page["totalFound"]:
            break


def smartrecruiters(client):
    for board in SMART_BOARDS:
        try:
            yield from smart_board(client, board)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            print(f"      [{board}] {exc}")


def smart_details(client, job):
    path = urlsplit(job["url"]).path.strip("/").split("/")
    endpoint = f"https://api.smartrecruiters.com/v1/companies/{path[0]}/postings/{path[1]}"
    data = client.get(endpoint).raise_for_status().json()
    sections = data["jobAd"]["sections"]
    return " ".join((sections.get(key) or {}).get("text") or ""
                    for key in ("jobDescription", "qualifications")).strip()


def garmin(client):
    url = "https://apply.workable.com/api/v1/widget/accounts/garmin-cluj"
    for job in client.get(url).raise_for_status().json()["jobs"]:
        if job["country"] == "Romania":
            yield listing(job["title"], "Garmin", (job.get("city") or "Cluj") + ", Romania",
                          job["url"], "Workable")


def amazon(client):
    url = "https://www.amazon.jobs/en/search.json"
    for offset in range(0, 500, 100):
        params = {"normalized_country_code[]": "ROU", "result_limit": 100, "offset": offset}
        data = client.get(url, params=params).raise_for_status().json()
        for job in data["jobs"]:
            if job["country_code"] == "ROU":
                yield listing(job["title"], "Amazon", (job.get("city") or "") + ", Romania",
                              "https://www.amazon.jobs" + job["job_path"], "Amazon Jobs",
                              (job.get("basic_qualifications") or "") + " " + (job.get("description") or ""))
        if offset + 100 >= data["hits"]:
            break


def workday(client):
    board = os.getenv("WORKDAY_BOARD", "").strip().rstrip("/")
    if not board:
        return
    parsed = urlsplit(board)
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".myworkdayjobs.com"):
        raise ValueError("Invalid WORKDAY_BOARD")
    tenant = parsed.hostname.split(".")[0]
    site = parsed.path.split("/")[-1]
    endpoint = f"https://{parsed.hostname}/wday/cxs/{tenant}/{site}/jobs"
    data = client.post(endpoint, json=dict(appliedFacets={}, limit=20, offset=0,
                                          searchText="Romania")).raise_for_status().json()
    for job in data["jobPostings"]:
        yield listing(job["title"], tenant, job["locationsText"], board + job["externalPath"], "Workday")
