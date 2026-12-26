import re
from pathlib import Path
from playwright.sync_api import Locator, Error
from prefill.extractor import extract, Field
from prefill.highlighter import highlight
from prefill.rate_limiter import delay


def apply_value(field: Field, value: str) -> bool:
    node = field.node
    if field.kind in {"radio", "checkbox"}:
        if node.is_checked() or value.casefold() != field.choice.strip().casefold():
            return False
        node.check()
    elif field.kind.startswith("select"):
        options = [opt for opt in field.options if opt.casefold() == value.casefold()]
        if not options:
            return False
        node.select_option(label=options[0])
    else:
        if node.input_value() or not node.is_editable():
            return False
        node.fill(value)
    return True


def fill(form: Locator, pdf: Path, resolver, check_origin) -> dict:
    answers = {}
    uploaded = False
    fields = extract(form)
    for i, field in enumerate(fields):
        check_origin()
        key = f"{i}:{field.question}"
        answers[key] = {"source": "manual"}
        try:
            if field.kind == "file":
                if not uploaded and re.search(r"resume|résumé|\bcv\b|curriculum", field.name + " " + field.question, re.I):
                    field.node.set_input_files(pdf)
                    uploaded = True
                    answers[key] = {"source": "cv", "value": pdf.name}
                continue
            value, source = resolver(field)
            check_origin()
            if value and apply_value(field, value):
                if source == "gemini":
                    highlight(field.node)
                answers[key] = {"source": source, "value": value}
                delay()
        except Error:
            answers[key] = {"source": "manual"}
    if not uploaded:
        raise ValueError("No accessible resume upload found. Application state unchanged.")
    return answers
