import unittest
from datetime import datetime, timedelta, timezone
from dedup import unique_report

NOW = datetime.now(timezone.utc)


def job(**fields):
    row = dict(title="Junior C++ Developer", company="Bosch Group", location="Cluj-Napoca, Romania",
               source="SmartRecruiters", url="https://example.org/a", reported=False, created_at=NOW)
    return dict(row, **fields)


class DuplicateTests(unittest.TestCase):
    def test_across_platforms(self):
        other = job(company="Bosch Romania SRL", title="Jr. C++ Developer",
                    location="Cluj (Hybrid)", source="LinkedIn", url="https://example.org/b")
        self.assertEqual(len(unique_report([job(), other], 10)), 1)

    def test_reported_before_limit(self):
        rows = [job(reported=True), job(source="Indeed"), job(company="Endava")]
        self.assertEqual(unique_report(rows, 1)[0]["company"], "Endava")

    def test_distinct_roles(self):
        for change in (dict(location="Iasi"), dict(title="Junior C# Developer"),
                       dict(created_at=NOW - timedelta(days=46)), dict(company="Unknown"),
                       dict(location=None), dict(source="SmartRecruiters")):
            other = job(**dict({"source": "Indeed", "url": "https://example.org/b"}, **change))
            self.assertEqual(len(unique_report([job(), other], 10)), 2, change)
