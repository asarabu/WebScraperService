from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

def normalize_url(base_url: str, href: str) -> str | None:
    if not href:
        return None
    href = href.strip()
    # Skip mailto/tel/javascript
    if href.startswith(("mailto:", "tel:", "javascript:")):
        return None
    full = urljoin(base_url, href)
    return full.split("#")[0]

def is_internal_link(start_url: str, candidate_url: str) -> bool:
    a = urlparse(start_url)
    b = urlparse(candidate_url)
    return (a.scheme, a.netloc) == (b.scheme, b.netloc)

def extract_page(html: str, page_url: str, start_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else None

    meta_desc = None
    md = soup.find("meta", attrs={"name": "description"})
    if md and md.get("content"):
        meta_desc = md["content"].strip()

    # “main” content heuristic:
    main = soup.find("main")
    if main is None:
        main = soup.body

    text = None
    if main:
        text = " ".join(main.get_text(separator=" ", strip=True).split())

    links: list[dict] = []
    for a in soup.find_all("a"):
        href = a.get("href")
        full = normalize_url(page_url, href)
        if not full:
            continue

        links.append({
            "to_url": full,
            "anchor_text": a.get_text(strip=True)[:512] or None,
            "is_internal": is_internal_link(start_url, full),
        })

    return {
        "title": title,
        "meta_description": meta_desc,
        "main_text": text,
        "links": links,
    }