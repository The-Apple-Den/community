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
PAGES = {
    "": "main brandon-butch channels levels premium staff get-involved",
    "rules/": "main rule-1 rule-2 rule-3 rule-4 rule-5 rule-6 rule-7 rule-8 rule-9 disclaimer enforcement",
    "xp/": "main milestones levels " + " ".join(f"level-{n}" for n in range(1, 126)),
}
DOWNLOADS = {"": "pdf/information.pdf", "rules/": "pdf/rules.pdf", "xp/": "assets/data/xp-by-level.txt"}
BANNERS = {"assets/images/banners/information.png", "assets/images/banners/rules.png"}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids, self.refs, self.resources = set(), set(), set()
        self.links = set()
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
        if tag == "img":
            require("alt" in a, f"{self.path} image without alt")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        if a.get("aria-current") == "page":
            self.current += 1
            require(urljoin(BASE + self.path, a["href"]) == BASE + self.path,
                    f"{self.path} incorrect current page")
        for attr in ("href", "src"):
            if attr not in a:
                continue
            url = urljoin(BASE + self.path, a[attr])
            if tag == "a":
                self.links.add(url)
            if urlsplit(url).netloc == urlsplit(BASE).netloc:
                require(url.startswith(BASE), f"{self.path} URL outside project path")
                self.resources.add(url[len(BASE):])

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
        require(all(BASE + p in page.links for p in PAGES), f"{route} missing guide link")
        require(BASE + DOWNLOADS[route] in page.links, f"{route} missing download")
        for resource in page.resources:
            dest = urlsplit(resource)
            if dest.fragment:
                require(dest.path in pages and unquote(dest.fragment) in pages[dest.path].ids,
                        f"{route} broken fragment {resource}")
            files.add(resource.split("#")[0])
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
        if expected.suffix in {".html", ".pdf"}:
            require(mime == {".html":"text/html", ".pdf":"application/pdf"}[expected.suffix],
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
