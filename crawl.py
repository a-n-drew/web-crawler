
from urllib.parse import urljoin, urlsplit
from typing import TypedDict

from bs4 import BeautifulSoup, Tag

class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

def normalize_url(url: str) -> str:
    """
    Parses url and normalizes to handle:
    - http v https
    - trailing /
    This will support url checking to see if we are on the same page (literally)
    """
    # boot_dev_path: str = "www.boot.dev"
    valid_protocols: list[str] = ["http", "https"]
    seperator: str = "://"
    split = urlsplit(url)
    
    if not isinstance(url, str):
        # fail noisily here perhaps
        return None
    
    # ensure valid url
    if seperator not in url:
        return None

    clean_url = f"{split.hostname}{split.path}"
    
    if split.scheme not in valid_protocols:
        return None
    
    clean_url = clean_url.removesuffix("/")    

    # ensure correct path
    # if boot_dev_path not in clean_url:
    #     return None
    
    return clean_url

def get_heading_from_html(html: str) -> str | None:
    # h1, fallback h2, default None
    if not isinstance(html, str):
        return None
    
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find('h1')
    if h1:
        return h1.get_text()
    h2 = soup.find('h2')
    if h2:
        return h2.get_text()
    return ""

def get_first_paragraph_from_html(html: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    if main:
        paragraph = main.find("p")
        if paragraph:
            return paragraph.get_text(strip=True)
    paragraph = soup.find("p")
    if paragraph:
        return paragraph.get_text(strip=True)
    return ""

def get_urls_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    url_list = []
    for link in soup.find_all("a"):
        url = urljoin(base_url, link.get("href"))
        url_list.append(url)
    return url_list

def get_images_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    image_list = []
    for link in soup.find_all("img"):
        img = urljoin(base_url, link.get("src"))
        image_list.append(img)
    return image_list

def extract_page_data(html: str, page_url: str) -> PageData:
    return {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url)
    }