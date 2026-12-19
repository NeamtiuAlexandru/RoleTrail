import unittest
from ranking import skills, compatibility


class RankingTests(unittest.TestCase):
    def score(self, **overrides):
        job = dict(title="Python Developer Intern", location="Cluj", age_days=0,
                   raw_description="Python and SQL")
        job.update(overrides)
        return compatibility(job, {"python", "sql"}, .5)

    def test_languages(self):
        self.assertEqual(skills("C++ C# ASP.NET JavaScript"), {"c++", "c#", ".net", "javascript"})

    def test_location(self):
        self.assertGreater(self.score(), self.score(location="Iasi, Romania"))
        self.assertEqual(self.score(), self.score(location="Remote Romania"))

    def test_skills(self):
        self.assertGreater(self.score(), self.score(title="Java Developer Intern", raw_description="Java"))

    def test_industrial(self):
        self.assertLess(self.score(title="Working Student Industrial Engineering", raw_description="Tires"), .35)

    def test_age(self):
        self.assertAlmostEqual(self.score() - self.score(age_days=14), .05)

    def test_level(self):
        self.assertGreater(self.score(), self.score(raw_description="Python SQL, 2 years of experience"))
