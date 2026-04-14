import os
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup, Comment

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


class UniversalScraper:
    def __init__(self, config, progress_callback=None):
        self.config = config
        self.progress_callback = progress_callback or print
        self.page_counter = 0
        self.pdf_counter = 0
        self.stop_requested = False

    def log(self, msg):
        self.progress_callback(msg)

    def stop(self):
        self.stop_requested = True

    def normalize_url(self, base_url, link):
        abs_url = urljoin(base_url, link)
        abs_url, _ = urldefrag(abs_url)
        return abs_url

    def is_allowed_domain(self, url):
        try:
            parsed = urlparse(url)
            return parsed.netloc in self.config["base_domains"]
        except Exception:
            return False

    def extract_text(self, html):
        soup = BeautifulSoup(html, "html.parser")

        for tag_name in [
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "noscript",
            "form",
            "iframe",
        ]:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        for aside in soup.find_all("aside"):
            aside.decompose()

        for nav_like in soup.find_all(attrs={"role": "navigation"}):
            nav_like.decompose()

        class_patterns = [
            "breadcrumb",
            "breadcrumbs",
            "menu",
            "nav",
            "navbar",
            "sidebar",
            "cookie",
        ]

        def has_bad_class_or_id(tag):
            classes = tag.get("class", []) or []
            tag_id = tag.get("id", "") or ""
            classes_lower = [c.lower() for c in classes]
            tag_id_lower = tag_id.lower()
            for pattern in class_patterns:
                if any(pattern in c for c in classes_lower):
                    return True
                if pattern in tag_id_lower:
                    return True
            return False

        for tag in soup.find_all(has_bad_class_or_id):
            tag.decompose()

        for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
            comment.extract()

        title = soup.title.get_text(strip=True) if soup.title else ""
        content = soup.find("main") or soup.find("article") or soup.find("body")
        text = content.get_text(separator="\n", strip=True) if content else ""

        lines = [line.strip() for line in text.splitlines()]
        cleaned_lines = []
        prev_empty = False
        for line in lines:
            if not line:
                if not prev_empty:
                    cleaned_lines.append("")
                prev_empty = True
            else:
                cleaned_lines.append(line)
                prev_empty = False

        return title, "\n".join(cleaned_lines).strip()

    def save_text(self, url, title, text):
        os.makedirs(self.config["output_dir_text"], exist_ok=True)
        filename = os.path.join(
            self.config["output_dir_text"], f"page_{self.page_counter:04d}.txt"
        )
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"URL: {url}\n")
            if title:
                f.write(f"TITLE: {title}\n")
            f.write("-" * 40 + "\n")
            f.write(text)
        self.log(f"  ✓ Tekst zapisany: {filename}")

    def download_pdf(self, url):
        os.makedirs(self.config["output_dir_pdf"], exist_ok=True)

        parsed = urlparse(url)
        original_filename = os.path.basename(parsed.path)
        if not original_filename.lower().endswith(".pdf"):
            filename = f"document_{self.pdf_counter:04d}.pdf"
        else:
            filename = f"{self.pdf_counter:04d}_{original_filename}"

        filepath = os.path.join(self.config["output_dir_pdf"], filename)
        with requests.get(
            url,
            stream=True,
            timeout=30,
            headers=DEFAULT_HEADERS,
        ) as response:
            response.raise_for_status()
            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        self.log(f"  ✓ PDF pobrano: {filename}")
        return True

    def crawl(self):
        visited_urls = set()
        visited_pdfs = set()
        queue = deque([(self.config["start_url"], 0)])
        visited_urls.add(self.config["start_url"])

        self.log(f"Startuje: {self.config['start_url']}")
        self.log(f"Domeny: {', '.join(sorted(self.config['base_domains']))}")
        self.log(
            f"Limit stron: {self.config['max_pages']}, Max głębokość: {self.config['max_depth']}"
        )
        self.log("-" * 60)

        while queue and self.page_counter < self.config["max_pages"]:
            if self.stop_requested:
                self.log("Scrapowanie zatrzymane przez użytkownika.")
                break

            url, depth = queue.popleft()
            self.log(f"[{self.page_counter + 1}/{self.config['max_pages']}] D:{depth} → {url}")

            try:
                resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=15)
                if resp.status_code != 200:
                    self.log(f"  ⚠ HTTP {resp.status_code}, pomijam")
                    continue

                content_type = resp.headers.get("Content-Type", "").lower()

                if "application/pdf" in content_type:
                    if url not in visited_pdfs and self.config["download_pdfs"]:
                        self.pdf_counter += 1
                        self.download_pdf(url)
                        visited_pdfs.add(url)
                    continue

                if "text/html" not in content_type:
                    self.log(f"  ⚠ Typ: {content_type}, pomijam")
                    continue

                title, text = self.extract_text(resp.text)
                if len(text) > 50:
                    self.page_counter += 1
                    self.save_text(url, title, text)

                if depth < self.config["max_depth"]:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for a in soup.find_all("a", href=True):
                        link = self.normalize_url(url, a["href"])

                        if link.lower().endswith(".pdf"):
                            if link not in visited_pdfs and self.config["download_pdfs"]:
                                visited_pdfs.add(link)
                                self.pdf_counter += 1
                                self.download_pdf(link)
                        elif self.is_allowed_domain(link) and link not in visited_urls:
                            visited_urls.add(link)
                            queue.append((link, depth + 1))

                time.sleep(self.config["delay"])
            except Exception as exc:
                self.log(f"  ✗ Błąd: {exc}")

        self.log("-" * 60)
        self.log(f"KONIEC. Teksty: {self.page_counter}, PDFy: {self.pdf_counter}")
