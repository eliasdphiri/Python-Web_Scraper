"""Scrape listing cards from a web page into a CSV file.

The page is described by CSS selectors: one selector that matches each listing
card, and one selector per field inside a card. The defaults match the bundled
sample page, so the script runs out of the box:

    python scraper.py sample_listings.html

For a live site, pass its URL and the selectors that fit its markup:

    python scraper.py https://example.com/rentals --card "div.result" \
        --field title=h2 --field rent=.price --output rentals.csv

The scraper identifies itself, obeys robots.txt and makes a single request.
Check a site's terms of use before scraping it.
"""
import argparse
import csv
import sys
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "python-web-scraper/2.0 (educational project)"
TIMEOUT_SECONDS = 15

DEFAULT_CARD_SELECTOR = "article.listing"
DEFAULT_FIELDS = {
    "title": ".listing-title",
    "details": ".listing-details",
    "location": ".location-text",
    "rent": ".total-val",
    "contact": ".listing-contact",
}


def is_url(source):
    return urlparse(source).scheme in ("http", "https")


def is_allowed(url, user_agent=USER_AGENT):
    """Return True when the site's robots.txt lets this scraper fetch the URL."""
    parts = urlparse(url)
    robots = RobotFileParser()
    robots.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
    try:
        robots.read()
    except OSError:
        # No reachable robots.txt: nothing is disallowed.
        return True
    return robots.can_fetch(user_agent, url)


def fetch_html(source):
    """Return the HTML of a URL or of a local file."""
    if not is_url(source):
        with open(source, encoding="utf-8") as handle:
            return handle.read()

    if not is_allowed(source):
        raise PermissionError(f"robots.txt does not allow fetching {source}")
    response = requests.get(source, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text


def parse_listings(html, base_url="", card_selector=DEFAULT_CARD_SELECTOR, fields=None):
    """Extract one dictionary per listing card found in the HTML."""
    fields = DEFAULT_FIELDS if fields is None else fields
    soup = BeautifulSoup(html, "html.parser")

    listings = []
    for card in soup.select(card_selector):
        listing = {}
        for name, selector in fields.items():
            element = card.select_one(selector)
            # Handle missing elements with an empty string
            listing[name] = element.get_text(" ", strip=True) if element else ""

        link = card.select_one("a[href]")
        listing["link"] = urljoin(base_url, link["href"]) if link else ""
        listings.append(listing)
    return listings


def write_to_csv(data_list, path="property_data.csv", header=None):
    if header is None:
        header = list(DEFAULT_FIELDS) + ["link"]
    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)
        for data in data_list:
            writer.writerow([data.get(key, "") for key in header])


def parse_field_options(options):
    """Turn ["title=h2", "rent=.price"] into {"title": "h2", "rent": ".price"}."""
    fields = {}
    for option in options:
        name, separator, selector = option.partition("=")
        if not separator or not name.strip() or not selector.strip():
            raise ValueError(f"expected name=selector, got {option!r}")
        fields[name.strip()] = selector.strip()
    return fields


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scrape listing cards from a web page into a CSV file.")
    parser.add_argument("source", help="URL or local HTML file to scrape")
    parser.add_argument("--card", default=DEFAULT_CARD_SELECTOR, help="CSS selector for one listing card")
    parser.add_argument("--field", action="append", default=[], metavar="NAME=SELECTOR",
                        help="field to extract from each card (repeat for more fields)")
    parser.add_argument("--output", default="property_data.csv", help="CSV file to write")
    args = parser.parse_args(argv)

    try:
        fields = parse_field_options(args.field) if args.field else DEFAULT_FIELDS
        html = fetch_html(args.source)
    except (OSError, ValueError, requests.RequestException) as error:
        print(f"Could not scrape {args.source}: {error}", file=sys.stderr)
        return 1

    base_url = args.source if is_url(args.source) else ""
    data_list = parse_listings(html, base_url, args.card, fields)
    if not data_list:
        print(f"No listings matched the selector {args.card!r}. Check the selectors against the page.",
              file=sys.stderr)
        return 1

    write_to_csv(data_list, args.output, list(fields) + ["link"])
    print(f"Saved {len(data_list)} listing(s) to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
