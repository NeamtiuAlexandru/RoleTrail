from urllib.parse import urlsplit
from prefill.adapters.base import Portal


class Lever(Portal):
    hosts = ("jobs.lever.co", "jobs.eu.lever.co")
    selector = 'form#application-form, form:has(input[name="resume"])'

    def destination(self, url: str) -> str:
        parts = urlsplit(url)
        path = parts.path.rstrip("/")
        return parts._replace(path=path if path.endswith("/apply") else path + "/apply").geturl()
