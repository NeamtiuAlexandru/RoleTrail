from playwright.sync_api import Locator


def highlight(node: Locator) -> None:
    node.evaluate("""el => {
        el.style.setProperty('outline','3px solid #c78819','important');
        el.title = 'AI draft — verify before submitting';
        el.dataset.aiDraft = 'true';
    }""")
