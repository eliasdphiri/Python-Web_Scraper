# Python Web Scraper

[![tests](https://github.com/eliasdphiri/Python-Web_Scrapper/actions/workflows/tests.yml/badge.svg)](https://github.com/eliasdphiri/Python-Web_Scrapper/actions/workflows/tests.yml)

Scrapes listing cards from a web page into a CSV file, using `requests` and Beautiful Soup. The page layout is described with CSS selectors, so the same script works on any site that shows a list of similar items.

## Setup

```bash
pip install -r requirements.txt
```

## Run

| Goal | Command |
| --- | --- |
| Try it on the bundled sample page | `python scraper.py sample_listings.html` |
| Scrape a live page | `python scraper.py https://example.com/rentals --card "div.result" --field title=h2 --field rent=.price` |
| Choose the output file | add `--output rentals.csv` |

| Option | Meaning | Default |
| --- | --- | --- |
| `source` | URL or local HTML file | required |
| `--card` | CSS selector that matches one listing | `article.listing` |
| `--field NAME=SELECTOR` | A column to extract from each listing; repeat for more | the five fields of the sample page |
| `--output` | CSV file to write | `property_data.csv` |

Every row also gets a `link` column holding the first link found in the listing, as an absolute URL. A field that is missing from a listing is left empty.

## Responsible Use

- The scraper sends a clear User-Agent and reads `robots.txt` before fetching; a disallowed page is not requested.
- It makes one request per run, with a timeout.
- Read a site's terms of use before scraping it, and do not collect personal data you have no right to hold.

## Test

```bash
python -m unittest
```

The tests use the sample page and mocked requests, so they need no network.

## License

MIT. See [LICENSE](LICENSE).
