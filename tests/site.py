"""Run from the public Community checkout. With --live, also compare the deployed files."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://the-apple-den.github.io/community/"
ART_ID = "wishing-you-an-amazing-27"
ART_FILE = f"assets/contributions/1274640856074424393/{ART_ID}.png"
ART_SHA256 = "b4d419e78f1060f2fafb8a1ac5b1af70e0675cf647fa7bb1cb84c74679a75f0d"
ARTIST = "https://discord.com/users/1274640856074424393"
PAGES = {
    "": "main brandon-butch channels levels premium staff get-involved",
    "rules/": "main rule-1 rule-2 rule-3 rule-4 rule-5 rule-6 rule-7 rule-8 rule-9 disclaimer enforcement",
    "xp/": "main milestones levels " + " ".join(f"level-{n}" for n in range(1, 126)),
    "contributions/": f"main {ART_ID}",
}
DOWNLOADS = {"": "pdf/information.pdf", "rules/": "pdf/rules.pdf", "xp/": "assets/data/xp-by-level.txt"}
BANNERS = {"assets/images/banners/information.png", "assets/images/banners/rules.png"}
MIME_TYPES = {".html": "text/html", ".pdf": "application/pdf", ".png": "image/png"}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids, self.refs, self.resources = set(), set(), set()
        self.links, self.nav_links = set(), []
        self.in_nav = self.in_art = self.in_credit = False
        self.credit = []
        self.art_link = self.art_image = False
        self.h1 = self.current = 0
        self.canonical = None
        self.feed(local_file(path).read_text(encoding="utf-8-sig"))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            require(a["id"] not in self.ids, f"{self.path} duplicate ID {a['id']}")
            self.ids.add(a["id"])
        for attr in ("aria-describedby", "aria-labelledby", "aria-controls", "for"):
            self.refs.update(a.get(attr, "").split())
        if tag == "h1":
            self.h1 += 1
        if tag == "nav":
            self.in_nav = a.get("aria-label") == "Main"
        if tag == "article":
            self.in_art = a.get("id") == ART_ID
        if tag == "img":
            require("alt" in a, f"{self.path} image without alt")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        if a.get("aria-current") == "page":
            self.current += 1
            require(self.in_nav and tag == "a" and a.get("href")
                    and urljoin(BASE + self.path, a["href"]) == BASE + self.path,
                    f"{self.path} incorrect current page")
        for attr in ("href", "src"):
            if attr not in a:
                continue
            url = urljoin(BASE + self.path, a[attr])
            if self.in_art and tag == "img" and attr == "src" and url == BASE + ART_FILE:
                require(a["alt"] and a["alt"].strip(), f"{ART_ID} needs a description")
                require(a.get("width") == a.get("height") == "1254", f"{ART_ID} incorrect dimensions")
                self.art_image = True
            if tag == "a" and attr == "href":
                self.links.add(url)
                if self.in_nav:
                    self.nav_links.append(url)
                if self.in_art:
                    self.in_credit = url == ARTIST
                    if url == BASE + ART_FILE:
                        self.art_link = True
            if urlsplit(url).netloc == urlsplit(BASE).netloc:
                require(url.startswith(BASE), f"{self.path} URL outside project path")
                self.resources.add(url[len(BASE):])

    def handle_data(self, data):
        if self.in_credit:
            self.credit.append(data)

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False
        if tag == "article":
            self.in_art = False
        if tag == "a":
            self.in_credit = False

def local_file(route):
    path = unquote(urlsplit(route).path)
    if not path or path.endswith("/"):
        path += "index.html"
    f = (ROOT / path).resolve()
    require(f.is_relative_to(ROOT) and f.is_file(), f"Missing file for {route}")
    return f

def check_site():
    pages = {route: Page(route) for route in PAGES}
    files = set(pages) | BANNERS
    for route, page in pages.items():
        wanted = (page.refs | set(PAGES[route].split())) - page.ids
        require(not wanted, f"{route} missing IDs {sorted(wanted)}")
        require(page.canonical == BASE + route, f"{route} incorrect canonical")
        require(page.h1 == page.current == 1, f"{route} heading or active navigation")
        require(sorted(page.nav_links) == sorted(BASE + p for p in PAGES), f"{route} incorrect main navigation")
        if route in DOWNLOADS:
            require(BASE + DOWNLOADS[route] in page.links, f"{route} missing download")
        for resource in page.resources:
            dest = urlsplit(resource)
            if dest.fragment:
                require(dest.path in pages and unquote(dest.fragment) in pages[dest.path].ids,
                        f"{route} broken fragment {resource}")
            files.add(resource.split("#")[0])
    gallery = pages["contributions/"]
    credit = " ".join("".join(gallery.credit).split())
    require("P L A I D" in credit and "@plaid_xenon" in credit, f"{ART_ID} missing artist credit or profile link")
    require(gallery.art_link and gallery.art_image, f"{ART_ID} missing artwork or full-size link")
    require(sha256(local_file(ART_FILE).read_bytes()).hexdigest() == ART_SHA256, f"Changed original {ART_FILE}")
    for route in sorted(files):
        f = local_file(route)
        if f.suffix == ".css":
            for ref in re.findall(r"""url\(['"]?([^'")]+)""", f.read_text(encoding="utf-8")):
                if ref.startswith(("#", "data:")):
                    continue
                url = urljoin(BASE + route, ref)
                require(url.startswith(BASE), "Unexpected external CSS asset")
                files.add(url[len(BASE):])
    for route in sorted(files):
        f = local_file(route)
        require(f.stat().st_size > 0, f"Empty file {route}")
        if f.suffix == ".pdf":
            data = f.read_bytes()
            require(data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:], f"Damaged PDF {route}")
    print(f"Local checks passed for {len(pages)} pages and {len(files)} public URLs.")
    return files

def compare_live(route):
    try:
        expected = local_file(route)
        with urlopen(Request(BASE + route, headers={"User-Agent":"AppleDenPagesCheck/1.0"}), timeout=18) as r:
            require(r.status == 200 and r.url == BASE + route, f"Unexpected status or redirect {route}")
            content = r.read(expected.stat().st_size + 4096)
            mime = r.headers.get_content_type()
        if expected.suffix in MIME_TYPES:
            require(mime == MIME_TYPES[expected.suffix],
                    f"{route} unexpected type {mime}")
        local = expected.read_bytes()
        if expected.suffix in {".html", ".css", ".js", ".svg", ".txt"}:
            local, content = (v.replace(b"\r\n", b"\n") for v in (local, content))
        require(local == content, f"Different content {route or '/'}")
        return True, f"OK {route or '/'} {mime} {sha256(content).hexdigest()[:12]}"
    except Exception as err:
        return False, f"FAIL {route or '/'} {err}"

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    urls = check_site()
    if args.live:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(compare_live, sorted(urls)))
        for _, message in results:
            print(message)
        raise SystemExit(0 if all(ok for ok, _ in results) else 1)
