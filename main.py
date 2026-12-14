import sys
from urllib.parse import urlparse, urlsplit
import asyncio

import requests
import aiohttp

from crawl import extract_page_data, normalize_url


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
    ):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).hostname
        self.page_data = {}
        self.visited = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = 10
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers={"User-Agent": "BootCrawler/1.0"})
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
        
    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if normalized_url in self.visited:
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
            
        await asyncio.gather(*tasks)
            
        return
    
    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(base_url: str):   
    async with AsyncCrawler(base_url) as crawler:
        return await crawler.crawl()   


async def main():
    if len(sys.argv) < 2:
        print("no website provided")
        sys.exit(1)
    elif len(sys.argv) > 2:
        print("too many arguments provided")
        sys.exit(1)
        
    # url = "https://learnwebscraping.dev/"
    # uv run main.py https://learnwebscraping.dev/
    url = sys.argv[1]    
    print("starting crawl of:", url)
    
    data = await crawl_site_async(url) 
    
    print(f"Number of pages processed: {len(data)}")
    # print(data)


if __name__ == "__main__":
   asyncio.run(main())
