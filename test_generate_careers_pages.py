#!/usr/bin/env python3
"""Tests for office/location handling in generate_careers_pages.py

Run with: python -m unittest test_generate_careers_pages
"""

import json
import tempfile
import unittest
from pathlib import Path

import generate_careers_pages as g


def jobs_from_feed(feed):
    """Run fetch_jobs() against an in-memory feed written to a temp file"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "jobs.json"
        path.write_text(json.dumps(feed), encoding="utf-8")
        original = g.FEED_URL
        g.FEED_URL = str(path)
        try:
            return g.fetch_jobs()
        finally:
            g.FEED_URL = original


def scraped(title, location="Remote"):
    """A job entry shaped like the scraper's feeds/jobs.json output"""
    return {
        "title": title,
        "url": "https://jobs.deel.com/zonos/job-details/27fffb66-b52a-4dd9-8de9-358a5c020ce4/overview",
        "location": location,
        "job_type": "Full-time",
        "date_posted": "2026-10-27",
        "description": "<p>Role description</p>",
    }


def schema_for(job):
    return json.loads(g.generate_job_schema(job, "https://www.zonos.com/careers/x.html"))


class CleanJobTitleTest(unittest.TestCase):
    def test_strips_st_george_suffix(self):
        self.assertEqual(g.clean_job_title("Senior Data ScientistSt.George UTFull-timeOn-site"), "Senior Data Scientist")

    def test_strips_gold_coast_suffix(self):
        self.assertEqual(g.clean_job_title("Senior/Staff Backend EngineerGold CoastFull-timeOn-site"), "Senior/Staff Backend Engineer")

    def test_strips_utrecht_suffix(self):
        self.assertEqual(g.clean_job_title("Solutions ArchitectUtrechtFull-timeOn-site"), "Solutions Architect")

    def test_strips_job_type_followed_by_workplace(self):
        self.assertEqual(g.clean_job_title("Data AnalystFull-timeOn-site"), "Data Analyst")
        self.assertEqual(g.clean_job_title("Data AnalystPart-timeHybrid"), "Data Analyst")

    def test_strips_glued_workplace_suffix(self):
        self.assertEqual(g.clean_job_title("Data AnalystOn-site"), "Data Analyst")

    def test_leaves_clean_titles_alone(self):
        self.assertEqual(g.clean_job_title("Customs Entry Writer/Auditor"), "Customs Entry Writer/Auditor")
        self.assertEqual(g.clean_job_title("Software Engineer (Backend)"), "Software Engineer (Backend)")


class OnSiteLocationTest(unittest.TestCase):
    def test_st_george_on_site_role_gets_office_address(self):
        [job] = jobs_from_feed([scraped("Senior Data ScientistSt.George UTFull-timeOn-site")])
        schema = schema_for(job)
        self.assertEqual(job["title"], "Senior Data Scientist")
        self.assertEqual(schema["jobLocation"]["address"], {
            "@type": "PostalAddress",
            "addressLocality": "St. George",
            "addressRegion": "UT",
            "addressCountry": "US",
        })
        self.assertNotIn("applicantLocationRequirements", schema)
        self.assertEqual(g.format_location_display(g.extract_location_parts(job)), "St. George, UT")

    def test_utrecht_on_site_role_gets_office_address(self):
        [job] = jobs_from_feed([scraped("Solutions ArchitectUtrechtFull-timeOn-site")])
        schema = schema_for(job)
        self.assertEqual(job["title"], "Solutions Architect")
        self.assertEqual(schema["jobLocation"]["address"], {
            "@type": "PostalAddress",
            "addressLocality": "Utrecht",
            "addressCountry": "NL",
        })
        self.assertNotIn("applicantLocationRequirements", schema)
        self.assertEqual(g.format_location_display(g.extract_location_parts(job)), "Utrecht, Netherlands")

    def test_utrecht_role_gets_clean_page_filename(self):
        [job] = jobs_from_feed([scraped("Solutions ArchitectUtrechtFull-timeOn-site")])
        filename, html = g.generate_job_page(job)
        self.assertTrue(filename.startswith("solutions-architect-"), filename)
        self.assertIn("Utrecht, Netherlands", html)

    def test_gold_coast_role_unchanged(self):
        [job] = jobs_from_feed([scraped("Senior/Staff Backend EngineerGold CoastFull-timeOn-site")])
        schema = schema_for(job)
        self.assertEqual(schema["jobLocation"]["address"], {
            "@type": "PostalAddress",
            "addressLocality": "Gold Coast",
            "addressRegion": "QLD",
            "addressCountry": "AU",
        })
        self.assertEqual(g.format_location_display(g.extract_location_parts(job)), "Gold Coast, QLD")


class RemoteLocationTest(unittest.TestCase):
    def test_remote_role_at_an_office_stays_remote(self):
        [job] = jobs_from_feed([scraped("Support EngineerSt.George UTFull-timeRemote")])
        schema = schema_for(job)
        self.assertEqual(job["title"], "Support Engineer")
        self.assertEqual(schema["jobLocation"]["address"], {"@type": "PostalAddress", "addressCountry": "US"})
        self.assertEqual(schema["applicantLocationRequirements"], {"@type": "Country", "name": "US"})

    def test_title_without_location_stays_remote(self):
        [job] = jobs_from_feed([scraped("DevOps Engineer")])
        schema = schema_for(job)
        self.assertIn("applicantLocationRequirements", schema)
        self.assertEqual(g.format_location_display(g.extract_location_parts(job)), "St. George, UT")

    def test_explicit_feed_location_is_kept(self):
        [job] = jobs_from_feed([scraped("Account Executive", location="Lehi")])
        schema = schema_for(job)
        self.assertEqual(schema["jobLocation"]["address"]["addressLocality"], "Lehi")
        self.assertEqual(g.format_location_display(g.extract_location_parts(job)), "Lehi")


if __name__ == "__main__":
    unittest.main()
