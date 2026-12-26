from urllib.parse import urlsplit
from playwright.sync_api import Page, Locator


class Portal:
    hosts: tuple[str, ...] = ()
    selector: str

    def destination(self, url: str) -> str:
        return url

    def form(self, page: Page) -> Locator:
        url = urlsplit(page.url)
        if url.scheme != "https" or url.netloc not in self.hosts:
            raise ValueError("Unexpected portal redirect")
        form = page.locator(self.selector).first
        form.wait_for(state="visible", timeout=15000)
        return form
