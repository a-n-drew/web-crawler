import sys
from urllib.parse import urlparse, urlsplit
import asyncio
import argparse
from datetime import datetime

import requests
import aiohttp

from crawl import extract_page_data, normalize_url
from json_report import write_json_report

def is_valid_url(url: str) -> bool:
    parsed = urlparse(url)

    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
        and "." in parsed.netloc
    )

    
def get_html(url: str) -> str:
    if not is_valid_url(url):
        return "invalid url"
    
    response = requests.get(
        url,
        headers={"User-Agent": "BootCrawler/1.0"},
        timeout=10
    )

    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")

    if "text/html" not in content_type.lower():
        raise ValueError(
            f"Error, content type is not text/html: {content_type}"
        )

    return response.text


class AsyncCrawler:
    def __init__(
        self,
        base_url: str,
        max_concurrency: int, # default 10 - see args
        max_pages: int, # default 1000 - see args
    ):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).hostname
        self.page_data = {}
        self.visited = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers={"User-Agent": "BootCrawler/1.0"})
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
        
    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if normalized_url in self.visited:
                return False
            
            if len(self.visited) >= self.max_pages:
                print("Reached maximum number of pages to crawl") 
                self.should_stop = True
                return False
            
            self.visited.add(normalized_url)
            return True
        
    async def fetch_html(self, url: str) -> str:
        if not is_valid_url(url):
            return "invalid url"
        
        async with self.session.get(url) as response:
            response.raise_for_status()

            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type.lower():
                raise ValueError(
                    f"Error, content type is not text/html: {content_type}"
                )
            return await response.text()
        
    async def crawl_page(self, current_url: str | None = None) -> dict:
        """
        base_url: root of the website being crawled
        current_url: current url being crawled
        page_data: data being stored on each call
        
        return: normalized url : extracted page data
        """
        if self.should_stop:
            return True
        
        if current_url is None:
            current_url = self.base_url
        
        # url domain match check
        base = urlsplit(self.base_url)
        current = urlsplit(current_url)
        if base.hostname != current.hostname:
            return
        
        # normalize current url
        normalized_url = normalize_url(current_url)
        
        if not await self.add_page_visit(normalized_url):
            return
        
        async with self.semaphore:
            try:
                print(f"Getting html for: {normalized_url}")
                html = await self.fetch_html(current_url)
            except Exception as e:
                print(f"Error getting html for {current_url}: {e}")
                return 
        
        async with self.lock:
            self.page_data[normalized_url] = extract_page_data(html, current_url)
        
        tasks = []

        for link in self.page_data[normalized_url]['outgoing_links']:
            task = asyncio.create_task(self.crawl_page(link))
            tasks.append(task)
            self.all_tasks.add(task)
            task.add_done_callback(self.all_tasks.discard)

        await asyncio.gather(*tasks)       
        
            
        return
    
    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(base_url: str, max_concurrency: int, max_pages: int):   
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()   


async def main():
    if len(sys.argv) < 2:
        print("Usage: uv run main.py <url> [max_concurrency] [max_pages]")
        return

    url = sys.argv[1]
    max_concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else None
    max_pages = int(sys.argv[3]) if len(sys.argv) > 3 else None
       
    # url = "https://learnwebscraping.dev/"
    # uv run main.py https://learnwebscraping.dev/
    # url = args.url 
    # max_concurrency = args.max_concurrency
    # max_pages = args.max_pages
    print(f"starting crawl of: {url}\nmax concurrency: {max_concurrency}\nmax pages: {max_pages}")
    
    data = await crawl_site_async(url, max_concurrency, max_pages) 
    
    print(f"Number of pages processed: {len(data)}")
    # for key, value in data.items():
    #     print(f"{key}: {value}")
    date = datetime.now().strftime("%Y%m%d_%H%M%S")    
    filename = f"{urlsplit(url).hostname}_{max_concurrency}_{max_pages}_{date}.json"
    write_json_report(data, "report.json")    


if __name__ == "__main__":
   asyncio.run(main())
