# Python Web Scraper

Followed along Boot.dev.

This script accepts an argument for a URL and crawls all pages in that domain until the limits are reached.

Running

uv run main.py <url> [max_concurrency] [max_pages]

Example:

uv run main.py https://learnwebscraping.dev/ 10 500

Reports

Crawl results are exported to JSON files in the reports/ directory, sorted by URL. Each report includes the crawl data and a timestamped filename.

Potential Future Work:
- Make the script run on a timer and deploy it to a server. Have it email you every so often with the JSON report.
- Feed to LLM to summarise content.
- Make report more digestible.
- Add more robust error checking so that you can crawl larger sites without issues.
