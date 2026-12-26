from pathlib import Path
from unittest.mock import Mock
import pytest
from playwright.sync_api import sync_playwright
from config import ROOT
from cv_engine.profile_loader import load_profile
from prefill.adapters import portal
from prefill.browser import fill
from prefill.rate_limiter import reserve
from prefill.resolver import resolve
from applications.models import Answer


def test_url_and_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("PREFILL_DAILY_LIMIT", "1")
    reserve(tmp_path)
    with pytest.raises(RuntimeError):
        reserve(tmp_path)
    with pytest.raises(ValueError):
        portal("https://jobs.lever.co.example.org/acme/1")


@pytest.mark.parametrize("url", ["https://jobs.lever.co/acme/1",
                                 "https://job-boards.greenhouse.io/acme/jobs/1"])
def test_local_portals(url, tmp_path, monkeypatch):
    monkeypatch.setattr("prefill.browser.delay", lambda: None)
    monkeypatch.setattr("prefill.resolver.draft", lambda *_: "Example draft")
    adapter = portal(url)
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    profile = load_profile(ROOT / "master_profile.example.yaml")
    lookup = Mock(return_value=[Answer(question_text="Availability", answer_text="June",
                                       category="availability")])
    html = """<form id="application-form" onsubmit="window.sent=true;return false">
    <label>Email<input type=email></label>
    <input type=file name=resume hidden>
    <label for="start">Availability</label><select id="start"><option>May</option><option>June</option></select>
    <textarea placeholder="Why this role?"></textarea>
    <fieldset><legend>Availability</legend>
    <label><input type=radio name=start>June</label><label><input type=radio name=start>July</label></fieldset>
    <label><input type=checkbox>I consent</label>
    <button type=submit>Submit</button></form>"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=html))
        page.goto(adapter.destination(url))
        form = adapter.form(page)
        def answer(field):
            return resolve(field, profile, {}, lookup if field.question == "Availability" else lambda *_: [])
        fill(form, pdf, answer, lambda: None)
        assert page.locator("[type=email]").input_value() == profile.contact.email
        assert page.locator("[type=file]").evaluate("el=>el.files[0].name") == pdf.name
        assert page.locator("select").input_value() == "June"
        assert page.locator("[type=radio]").first.is_checked()
        assert page.locator("textarea[data-ai-draft]").input_value() == "Example draft"
        assert not page.locator("[type=checkbox]").is_checked()
        assert not page.evaluate("window.sent")
        browser.close()


def test_review_and_post_submit(conn, tmp_path, monkeypatch):
    from contextlib import nullcontext
    from playwright.sync_api import BrowserType, Page
    from applications.models import Status
    from applications.service import transition
    from cv_engine.renderer import compile_cv
    from prefill import service
    import pipeline_tools

    conn.execute("ALTER TABLE jobs ADD COLUMN url text")
    conn.execute("UPDATE jobs SET url='https://jobs.lever.co/fixture/1'")
    for module in (service, pipeline_tools):
        monkeypatch.setattr(module, "get_connection", lambda: nullcontext(conn))
    monkeypatch.setattr(service, "ROOT", tmp_path)
    monkeypatch.setattr("prefill.browser.delay", lambda: None)
    pipeline_tools.update_application_status(1, "SHORTLISTED")
    profile = load_profile(ROOT / "master_profile.example.yaml")
    pdf, snapshot = compile_cv(profile, tmp_path)
    transition(conn, 1, Status.CV_GENERATED, snapshot=snapshot.model_dump(), pdf=pdf)
    launch = BrowserType.launch_persistent_context

    def intercepted(browser, folder, **kwargs):
        assert kwargs["headless"] is False
        kwargs["headless"] = True
        context = launch(browser, folder, **kwargs)
        context.route("**/*", lambda route: route.fulfill(content_type="text/html", body="""
            <form id="application-form" onsubmit="window.sent=true;return false">
            <label>Email<input type=email></label>
            <input type=file name=resume><button>Submit</button></form>"""))
        return context

    monkeypatch.setattr(BrowserType, "launch_persistent_context", intercepted)
    wait = Page.wait_for_event
    reviewed = []

    def close_after_review(page, event, **kwargs):
        assert event == "close" and kwargs["timeout"] == 0
        assert service.repository.active(conn, 1)["status"] == "READY_TO_APPLY"
        assert not page.evaluate("window.sent")
        assert "Submit manually" in page.locator("body").inner_text()
        reviewed.append(True)
        page.on("console", lambda msg: page.close() if msg.text == "fixture-done" else None)
        page.evaluate("setTimeout(()=>console.log('fixture-done'), 100)")
        return wait(page, event, timeout=5000)

    monkeypatch.setattr(Page, "wait_for_event", close_after_review)
    assert service.prefill_application(1)["status"] == "READY_TO_APPLY"
    assert reviewed
    with pytest.raises(ValueError):
        pipeline_tools.update_application_status(1, "APPLIED")
    monkeypatch.setattr("applications.qa_bank.encode", lambda q: [1.] + [0.]*383)
    result = pipeline_tools.update_application_status(1, "APPLIED", confirmed=True,
        approved_answers=[Answer(question_text="Start date?", answer_text="June", category="availability")])
    assert result["status"] == "APPLIED" and len(result["approved_answer_ids"]) == 1
