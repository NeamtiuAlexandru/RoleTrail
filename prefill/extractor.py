from dataclasses import dataclass
from playwright.sync_api import Locator


@dataclass
class Field:
    node: Locator
    question: str
    kind: str
    options: list[str]
    choice: str
    name: str


def extract(form: Locator) -> list[Field]:
    fields = []
    for node in form.locator("input,textarea,select").all():
        data = node.evaluate("""el => {
          const label = [...(el.labels || [])].map(x => x.innerText).join(' ').trim()
            || el.getAttribute('aria-label') || el.placeholder || '';
          const group = el.closest('fieldset,[role=radiogroup],.application-question');
          const heading = group?.querySelector('legend,.application-label')?.innerText;
          const kind = el.type;
          const choice = ['radio','checkbox'].includes(kind);
          return {kind, name:el.name || el.id, choice:choice ? label || el.value : '',
            question:(choice && heading || label || heading || el.name || el.id).trim(),
            options: Array.from(el.options || [], o => o.label)};
        }""")
        if data["kind"] not in {"file","email","text","url","tel","textarea","number",
                                "radio","checkbox","select-one","select-multiple"}:
            continue
        if not node.is_enabled() or (data["kind"] != "file" and not node.is_visible()):
            continue
        if data["question"]:
            fields.append(Field(node=node, **data))
    return fields
