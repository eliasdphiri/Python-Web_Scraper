import csv
import os
import tempfile
import unittest
from unittest import mock

import scraper

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample_listings.html")


class ParseListingsTests(unittest.TestCase):
    def setUp(self):
        with open(SAMPLE, encoding="utf-8") as handle:
            self.html = handle.read()

    def test_every_card_becomes_a_row(self):
        listings = scraper.parse_listings(self.html, "https://example.com/rentals")
        self.assertEqual(len(listings), 3)
        self.assertEqual(listings[0]["title"], "3 Bedroom House to Rent")
        self.assertEqual(listings[1]["location"], "Rosebank, Johannesburg")
        self.assertEqual(listings[1]["rent"], "$950 per month")

    def test_links_are_made_absolute(self):
        listings = scraper.parse_listings(self.html, "https://example.com/rentals")
        self.assertEqual(listings[2]["link"], "https://example.com/listings/103")

    def test_missing_field_is_empty(self):
        listings = scraper.parse_listings(self.html)
        self.assertEqual(listings[2]["rent"], "")

    def test_custom_selectors(self):
        html = '<div class="result"><h3>Flat</h3><b class="p">$5</b></div>'
        listings = scraper.parse_listings(html, "", "div.result", {"name": "h3", "price": ".p"})
        self.assertEqual(listings, [{"name": "Flat", "price": "$5", "link": ""}])


class CsvTests(unittest.TestCase):
    def test_round_trip(self):
        rows = [{"title": "A, with comma", "rent": "$1"}, {"title": "B"}]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.csv")
            scraper.write_to_csv(rows, path, ["title", "rent"])
            with open(path, newline="", encoding="utf-8") as handle:
                written = list(csv.reader(handle))
        self.assertEqual(written, [["title", "rent"], ["A, with comma", "$1"], ["B", ""]])


class FetchTests(unittest.TestCase):
    def test_robots_refusal_stops_the_request(self):
        with mock.patch.object(scraper, "is_allowed", return_value=False):
            with mock.patch.object(scraper.requests, "get") as get:
                with self.assertRaises(PermissionError):
                    scraper.fetch_html("https://example.com/private")
        get.assert_not_called()

    def test_request_identifies_itself_and_has_a_timeout(self):
        response = mock.Mock(text="<html></html>")
        with mock.patch.object(scraper, "is_allowed", return_value=True):
            with mock.patch.object(scraper.requests, "get", return_value=response) as get:
                scraper.fetch_html("https://example.com/rentals")
        _args, kwargs = get.call_args
        self.assertEqual(kwargs["headers"]["User-Agent"], scraper.USER_AGENT)
        self.assertEqual(kwargs["timeout"], scraper.TIMEOUT_SECONDS)
        response.raise_for_status.assert_called_once()


class CommandLineTests(unittest.TestCase):
    def test_sample_page_end_to_end(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.csv")
            with mock.patch("builtins.print"):
                code = scraper.main([SAMPLE, "--output", path])
            with open(path, newline="", encoding="utf-8") as handle:
                written = list(csv.reader(handle))
        self.assertEqual(code, 0)
        self.assertEqual(written[0], ["title", "details", "location", "rent", "contact", "link"])
        self.assertEqual(len(written), 4)

    def test_no_match_is_an_error(self):
        with mock.patch("sys.stderr"):
            code = scraper.main([SAMPLE, "--card", "div.nothing"])
        self.assertEqual(code, 1)

    def test_bad_field_option_is_an_error(self):
        with mock.patch("sys.stderr"):
            code = scraper.main([SAMPLE, "--field", "title"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
