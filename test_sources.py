import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import scraper


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        state = patch.object(scraper, "LINKEDIN_STATE", Path(tmp.name) / "state")
        state.start()
        self.addCleanup(state.stop)
        env = patch.dict("os.environ", LINKEDIN_DIRECT="1")
        env.start()
        self.addCleanup(env.stop)

    @patch("scraper.scrape_jobs")
    def test_logged_429(self, scrape):
        def blocked(**kwargs):
            logging.getLogger("jobspy.linkedin").error("response status code 429")
        scrape.side_effect = blocked
        with patch("time.time", return_value=100):
            scraper.fetch_linkedin([])
        with patch("time.time", return_value=86499):
            scraper.fetch_linkedin(["python"])
            self.assertEqual(scrape.call_count, 1)
        with patch("time.time", return_value=86500):
            scraper.fetch_linkedin([])
            self.assertEqual(scrape.call_count, 2)

    @patch("scraper.scrape_jobs", return_value=None)
    def test_empty_success(self, scrape):
        with patch("time.time", return_value=100):
            scraper.fetch_linkedin([])
            scraper.fetch_linkedin([])
            self.assertEqual(scrape.call_count, 1)
        with patch("time.time", return_value=21700):
            scraper.fetch_linkedin([])
            self.assertEqual(scrape.call_count, 2)

    def test_workday(self):
        with patch.dict("os.environ", WORKDAY_BOARD="https://example.wd5.myworkdayjobs.com/Careers"):
            from unittest.mock import Mock
            client = Mock()
            client.post.return_value.raise_for_status.return_value.json.return_value = {
                "jobPostings": [dict(title="Software Intern", locationsText="Romania", externalPath="/job/1")]}
            self.assertTrue(next(scraper.sources.workday(client))["url"].endswith("/Careers/job/1"))
