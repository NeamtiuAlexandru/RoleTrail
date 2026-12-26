from prefill.adapters.base import Portal


class Greenhouse(Portal):
    hosts = ("boards.greenhouse.io", "job-boards.greenhouse.io",
             "job-boards.eu.greenhouse.io", "boards.eu.greenhouse.io")
    selector = 'form#application_form, form#application-form, form:has(input#first_name)'
