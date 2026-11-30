"""Verify built or deployed blog content without third-party dependencies."""

import argparse
import json
import mimetypes
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from email.message import Message
from html.parser import HTMLParser
from http.client import HTTPResponse
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

Reader = Callable[[str], tuple[bytes, str]]


class Page(HTMLParser):
    def __init__(self, content: bytes):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.title_count = 0
        self.h1s: list[str] = []
        self.in_h1 = False
        self.links: list[str] = []
        self.assets: list[tuple[str, str]] = []
        self.canonicals: list[str] = []
        self.meta: dict[str, str] = {}
        self.schemas: list[dict[str, object]] = []
        self.feature_image = ""
        self.has_fabric_spark_tags = False
        self.in_schema = False
        self.schema_text = ""
        self.in_title = False
        self.category_tabs: dict[str, str] = {}
        self.category_posts: dict[str, list[str]] = {}
        self.active_section: str | None = None
        self.category_chips: list[str] = []
        self.active_category: str | None = None
        self.in_category_chip = False
        self.default_category = ""
        self.feed(content.decode("utf-8"))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if category := values.get("data-default-category"):
            self.default_category = category
        if tag == "section" and "category-section" in (values.get("class") or "").split():
            self.active_section = values.get("data-category")
            if self.active_section:
                self.category_posts[self.active_section] = []
        if tag == "a":
            self.active_category = values.get("data-category")
            if self.active_category:
                self.category_tabs[self.active_category] = ""
            self.in_category_chip = bool(
                {"category", "category-chip"} & set((values.get("class") or "").split())
            )
            if self.in_category_chip:
                self.category_chips.append("")
        if tag == "title":
            self.in_title = True
            self.title_count += 1
        if tag == "h1":
            self.h1s.append("")
            self.in_h1 = True
        if tag == "a" and (href := values.get("href")):
            self.links.append(href)
            if self.active_section:
                self.category_posts[self.active_section].append(href)
            if {"tag", "post-tag"} & set((values.get("class") or "").split()):
                target = urlsplit(href)
                if (not target.scheme and not target.netloc
                        and target.path.rstrip("/") == "/tags"
                        and unquote(target.fragment) in {"microsoft-fabric", "apache-spark", "spark"}):
                    self.has_fabric_spark_tags = True
        if tag == "img" and (src := values.get("src")):
            self.assets.append((src, "image/"))
            if "feature-img" in (values.get("class") or "").split():
                self.feature_image = src
        if tag == "meta" and (name := values.get("name") or values.get("property")):
            self.meta[name] = values.get("content") or ""
        if tag == "link" and values.get("rel") == "canonical":
            self.canonicals.append(values.get("href") or "")
        if tag == "script" and values.get("type") == "application/ld+json":
            self.in_schema = True
            self.schema_text = ""
        if tag == "script" and (src := values.get("src")):
            self.assets.append((src, "javascript"))
        if tag == "link" and "stylesheet" in (values.get("rel") or "").split():
            if href := values.get("href"):
                self.assets.append((href, "text/css"))

    def handle_endtag(self, tag: str) -> None:
        if tag == "section":
            self.active_section = None
        if tag == "a":
            self.active_category = None
            self.in_category_chip = False
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False
        if tag == "script" and self.in_schema:
            schema = json.loads(self.schema_text)
            if not isinstance(schema, dict):
                raise ValueError("Structured data must be a JSON object")
            self.schemas.append(schema)
            self.in_schema = False

    def handle_data(self, data: str) -> None:
        if self.active_category:
            self.category_tabs[self.active_category] += data
        if self.in_category_chip:
            self.category_chips[-1] += data
        if self.in_title:
            self.title += data
        if self.in_h1:
            self.h1s[-1] += data
        if self.in_schema:
            self.schema_text += data


def local_path(reference: str, base: str) -> str | None:
    target = urlsplit(urljoin(base, reference))
    origin = urlsplit(base)
    if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
        return None
    return quote(target.path or "/", safe="/%")


def directory_reader(directory: Path) -> Reader:
    root = directory.resolve()

    def read(path: str) -> tuple[bytes, str]:
        target = (root / unquote(path).lstrip("/")).resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"Path escapes the build directory: {path}")
        if target.is_dir():
            target /= "index.html"
        elif not target.exists() and not target.suffix:
            target = target.with_suffix(".html")
        target = target.resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"Path escapes the build directory: {path}")
        content_type = mimetypes.guess_type(target.name)[0] or ""
        return target.read_bytes(), content_type

    return read


def http_reader(url: str) -> Reader:
    origin = urlsplit(url)
    if origin.scheme != "https" or not origin.netloc or origin.path not in ("", "/"):
        raise ValueError("The live site URL must be an HTTPS origin without a path")

    def read(path: str) -> tuple[bytes, str]:
        request = Request(
            url.rstrip("/") + path,
            headers={"Cache-Control": "no-cache", "User-Agent": "BlogDeploymentCheck"},
        )
        with urlopen(request, timeout=20) as response:
            final = urlsplit(response.geturl())
            if (final.scheme, final.netloc) != (origin.scheme, origin.netloc):
                raise ValueError(f"Unexpected cross-origin redirect for {path}")
            if unquote(final.path) != unquote(path):
                raise ValueError(f"Canonical resource redirects: {path} -> {final.path}")
            if response.headers.get_content_type() == "text/html":
                directives = response.headers.get("X-Robots-Tag", "").lower()
                if any(token in directives for token in ("noindex", "none", "nosnippet")):
                    raise ValueError(f"HTTP headers restrict indexing or snippets: {path}")
            return response.read(), response.headers.get_content_type()

    return read


def sitemap_urls(content: bytes, origin: str) -> list[str]:
    root = ET.fromstring(content)
    if root.tag != "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset":
        raise ValueError("Expected a sitemap URL set")
    urls: set[str] = set()
    for node in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
        url = (node.text or "").strip()
        target = urlsplit(url)
        path = local_path(url, origin)
        if not url.startswith(origin.rstrip("/") + "/") or path is None:
            raise ValueError(f"Sitemap URL is not on the canonical origin: {url}")
        if target.query or target.fragment or path.endswith(".html"):
            raise ValueError(f"Sitemap URL is not canonical: {url}")
        urls.add(origin.rstrip("/") + path)
    if not urls:
        raise ValueError("The sitemap has no URLs")
    return sorted(urls)


def verify_discovery(read: Reader, origin: str) -> None:
    origin = origin.rstrip("/") + "/"
    urls = sitemap_urls(read("/sitemap.xml")[0], origin)
    llms, kind = read("/llms.txt")
    if kind != "text/plain":
        raise ValueError("The LLM index is missing or returned a fallback page")
    llms_text = llms.decode("utf-8")
    robots = RobotFileParser()
    robots.parse(read("/robots.txt")[0].decode("utf-8").splitlines())
    hub = Page(read("/fabric-spark/")[0])
    hub_links = {local_path(link, origin) for link in hub.links}
    posts: set[str] = set()
    for url in urls:
        path = local_path(url, origin)
        if path is None:
            raise ValueError(f"Non-local sitemap URL: {url}")
        content, kind = read(path)
        page = Page(content)
        if kind != "text/html" or page.canonicals != [url]:
            raise ValueError(f"Canonical URL does not match the sitemap: {url}")
        if page.title_count != 1 or not page.title.strip():
            raise ValueError(f"Sitemap page must have one nonempty title: {url}")
        if len(page.h1s) != 1 or not page.h1s[0].strip():
            raise ValueError(f"Sitemap page must have one nonempty H1: {url}")
        if not page.meta.get("description"):
            raise ValueError(f"Missing page description: {url}")
        directives = page.meta.get("robots", "").lower()
        if any(token in directives for token in ("noindex", "none", "nosnippet")):
            raise ValueError(f"Sitemap page restricts indexing or snippets: {url}")
        for bot in ("Googlebot", "bingbot", "OAI-SearchBot"):
            if not robots.can_fetch(bot, url):
                raise ValueError(f"robots.txt blocks {bot}: {url}")
        schemas = [schema for schema in page.schemas if schema.get("@type") == "BlogPosting"]
        if page.meta.get("og:type") == "article" and not schemas:
            raise ValueError(f"Article structured data is missing: {url}")
        for schema in schemas:
            posts.add(url)
            if schema.get("url") != url or page.meta.get("og:url") != url:
                raise ValueError(f"Article metadata has a conflicting URL: {url}")
            if not schema.get("headline") or schema["headline"] != page.meta.get("og:title"):
                raise ValueError(f"Article metadata has a missing or conflicting headline: {url}")
            author = schema.get("author")
            if not isinstance(author, dict) or not author.get("name") or not author.get("url"):
                raise ValueError(f"Article author has no name or profile URL: {url}")
            if not schema.get("datePublished") or not schema.get("dateModified"):
                raise ValueError(f"Article dates are missing: {url}")
            if f"]({url}):" not in llms_text:
                raise ValueError(f"Article is missing from the generated LLM index: {url}")
            if page.has_fabric_spark_tags:
                if path not in hub_links:
                    raise ValueError(f"Article is missing from the Fabric/Spark hub: {url}")
            if page.feature_image:
                image = page.meta.get("og:image", "")
                schema_image = schema.get("image")
                if isinstance(schema_image, dict):
                    schema_image = schema_image.get("url")
                if (urlsplit(image).scheme != "https"
                        or page.meta.get("twitter:image") != image
                        or schema_image != image):
                    raise ValueError(f"Article banner is missing from SEO image metadata: {url}")
                image_path = local_path(image, origin)
                if image_path is not None:
                    image_bytes, image_type = read(image_path)
                    if not image_bytes or not image_type.startswith("image/"):
                        raise ValueError(f"Invalid SEO image: {image}")
    listed = set(re.findall(r"^- \[.*\]\((https://[^\s)]+)\):", llms_text, re.MULTILINE))
    if listed != posts:
        raise ValueError("The LLM index does not match the published sitemap articles")
    missing, kind = read("/404")
    if kind != "text/html" or "noindex" not in Page(missing).meta.get("robots", ""):
        raise ValueError("The custom 404 page must be HTML with noindex")


def migration_redirects(content: str) -> dict[str, str]:
    rules: dict[str, str] = {}
    for line in content.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split()
        if len(fields) != 3 or fields[2] != "301":
            raise ValueError(f"Expected an explicit permanent migration redirect: {line}")
        source, target, _ = fields
        canonical_source = source.removesuffix(".html").rstrip("/")
        if (not canonical_source.startswith("/data-engineering/2026/")
                or target != canonical_source.replace("/data-engineering/", "/microsoft-fabric/", 1)
                or source in rules or any(char in source for char in "*:?#")):
            raise ValueError(f"Invalid or duplicate migration redirect: {line}")
        rules[source] = target
    targets = set(rules.values())
    if len(targets) != 8 or len(rules) != 24:
        raise ValueError("Expected eight migrated articles with three legacy URL forms each")
    for target in targets:
        source = target.replace("/microsoft-fabric/", "/data-engineering/", 1)
        if any(rules.get(source + suffix) != target for suffix in ("", ".html", "/")):
            raise ValueError(f"Missing legacy URL variant for {target}")
    return rules


def verify_category_migration(read: Reader, origin: str, rules: dict[str, str]) -> None:
    origin = origin.rstrip("/")
    expected = {
        "microsoft-fabric": "Microsoft Fabric",
        "product-management": "Product Management",
        "general-oss-fundamentals": "General, OSS & Fundamentals",
    }
    home = Page(read("/")[0])
    categories = Page(read("/categories/")[0])
    if home.category_tabs != expected or home.default_category != "microsoft-fabric":
        raise ValueError("The homepage must default to Microsoft Fabric and offer the approved categories")
    if categories.category_chips != list(expected.values()):
        raise ValueError("The category index must offer the approved category names in order")
    if set(categories.category_posts) != set(expected):
        raise ValueError("The category index must contain exactly the approved sections")
    fabric_posts = {local_path(link, origin) for link in categories.category_posts["microsoft-fabric"]}
    locations = set(sitemap_urls(read("/sitemap.xml")[0], origin))
    search = read("/search/")[0].decode("utf-8")
    match = re.search(r"\bwindow\.store\s*=\s*(\{.*?\});\s*</script>", search, re.DOTALL)
    if not match:
        raise ValueError("The search page must include a JSON search index")
    store = json.loads(match.group(1))
    if not isinstance(store, dict) or any(
        not isinstance(item, dict) or not isinstance(item.get("url"), str)
        or not isinstance(item.get("category"), str) for item in store.values()
    ):
        raise ValueError("The search index must contain article objects")
    search_posts = {item["url"]: item for item in store.values()}
    llms = read("/llms.txt")[0].decode("utf-8")
    feed = ET.fromstring(read("/feed.xml")[0])
    for source, target in rules.items():
        if origin + source in locations or source in search or source in llms:
            raise ValueError(f"A retired URL remains in discovery indexes: {source}")
    for target in sorted(set(rules.values())):
        page = Page(read(target)[0])
        if page.canonicals != [origin + target] or target not in fabric_posts:
            raise ValueError(f"Migrated article has the wrong canonical URL or category: {target}")
        if origin + target not in locations or target not in search or target not in llms:
            raise ValueError(f"Migrated article is missing from discovery indexes: {target}")
        if search_posts.get(target, {}).get("category") != "Microsoft Fabric":
            raise ValueError(f"Migrated article has the wrong search category: {target}")
    for item in feed.findall("./channel/item"):
        link = item.findtext("link", "")
        if "/data-engineering/" in link:
            raise ValueError("RSS article links must use the new Microsoft Fabric URLs")
        if link.removeprefix(origin) in rules.values():
            if item.findtext("guid") != link.replace("/microsoft-fabric/", "/data-engineering/", 1):
                raise ValueError(f"A migrated article's RSS GUID changed: {link}")
    welcome_path = "/2026/03/26/welcome"
    welcome = Page(read(welcome_path)[0])
    welcome_categories = {
        category for category, links in categories.category_posts.items()
        if welcome_path in {local_path(link, origin) for link in links}
    }
    if (welcome.canonicals != [origin + welcome_path]
            or welcome_categories != {"general-oss-fundamentals"}):
        raise ValueError("Welcome must keep its original URL and belong only to General, OSS & Fundamentals")
    if search_posts.get(welcome_path, {}).get("category") != expected["general-oss-fundamentals"]:
        raise ValueError("Welcome must be indexed under General, OSS & Fundamentals in search")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self, req: Request, fp: HTTPResponse, code: int, msg: str,
        headers: Message, newurl: str,
    ) -> None:
        return None


def verify_live_migration(origin: str, rules: dict[str, str]) -> None:
    opener = build_opener(NoRedirect())
    for source, target in rules.items():
        request = Request(origin.rstrip("/") + source, headers={
            "Cache-Control": "no-cache", "User-Agent": "BlogDeploymentCheck",
        })
        try:
            with opener.open(request, timeout=20):
                raise ValueError(f"Legacy URL did not return a permanent redirect: {source}")
        except HTTPError as error:
            error.close()
            location = urljoin(request.full_url, error.headers.get("Location", ""))
            if error.code != 301 or location != origin.rstrip("/") + target:
                raise ValueError(f"Legacy URL must redirect directly with HTTP 301: {source}") from error


def verify_live_routes(origin: str, article: str, revision: str) -> None:
    headers = {"Cache-Control": "no-cache", "User-Agent": "BlogDeploymentCheck"}
    expected = origin.rstrip("/") + article
    with urlopen(Request(expected + ".html", headers=headers), timeout=20) as response:
        if unquote(response.geturl()) != unquote(expected):
            raise ValueError("The legacy .html article URL does not redirect to its canonical URL")
    missing = origin.rstrip("/") + f"/__missing-deployment-check-{revision}"
    try:
        with urlopen(Request(missing, headers=headers), timeout=20):
            raise ValueError("A nonexistent URL returned success instead of HTTP 404")
    except HTTPError as error:
        error.close()
        if error.code != 404:
            raise ValueError(f"A nonexistent URL returned HTTP {error.code}, not 404") from error


def verify(read: Reader, revision: str) -> tuple[str, int]:
    metadata, kind = read("/build-info.json")
    if kind != "application/json":
        raise ValueError("build-info.json is missing or returned a fallback page")
    if json.loads(metadata).get("revision") != revision:
        raise ValueError(f"The site is not serving expected revision {revision}")

    home_bytes, kind = read("/")
    if kind != "text/html":
        raise ValueError("The homepage is not HTML")
    home = Page(home_bytes)
    if not home.title.strip():
        raise ValueError("The homepage has no title")

    feed_bytes, _ = read("/feed.xml")
    feed = ET.fromstring(feed_bytes)
    origin = feed.findtext("./channel/link", "").strip()
    if urlsplit(origin).scheme not in ("http", "https") or not urlsplit(origin).netloc:
        raise ValueError("The feed has no valid canonical site URL")
    if home.title.strip() != feed.findtext("./channel/title", "").strip():
        raise ValueError("The homepage title does not match the feed's site title")
    title = feed.findtext("./channel/item/title", "").strip()
    article_url = feed.findtext("./channel/item/link", "").strip()
    article_path = local_path(article_url, origin)
    if not title or not article_url or not article_path or article_path == "/":
        raise ValueError("The feed has no valid latest article on this site")
    if article_path not in {local_path(link, origin) for link in home.links}:
        raise ValueError(f"The latest article is missing from the homepage: {article_path}")

    article_bytes, kind = read(article_path)
    article = Page(article_bytes)
    if (kind != "text/html" or article.meta.get("og:type") != "article"
            or article.meta.get("og:title") != title):
        raise ValueError(f"The article is missing or returned a fallback page: {article_path}")

    sitemap_bytes, _ = read("/sitemap.xml")
    sitemap = ET.fromstring(sitemap_bytes)
    locations = {
        local_path(node.text or "", origin)
        for node in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
    }
    if article_path not in locations:
        raise ValueError("The latest article is missing from the sitemap")
    search_bytes, _ = read("/search/")
    if unquote(article_path) not in unquote(search_bytes.decode("utf-8")):
        raise ValueError("The latest article is missing from the search index")

    checked: set[str] = set()
    for page, base in ((home, origin), (article, article_url)):
        for reference, expected_type in page.assets:
            path = local_path(reference, base)
            if path is None or path in checked:
                continue
            content, kind = read(path)
            if not content or expected_type not in kind:
                raise ValueError(f"Asset missing, empty, or returned the wrong type: {path}")
            checked.add(path)
    if not checked:
        raise ValueError("No local assets were found to verify")
    verify_discovery(read, origin)
    return article_path, len(checked)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--directory", type=Path)
    source.add_argument("--url")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--attempts", type=int, default=1)
    args = parser.parse_args()
    if args.attempts < 1:
        parser.error("--attempts must be at least 1")
    read = directory_reader(args.directory) if args.directory else http_reader(args.url)
    for attempt in range(1, args.attempts + 1):
        try:
            article, assets = verify(read, args.revision)
            rules = migration_redirects(
                (Path(__file__).resolve().parents[2] / "_redirects").read_text(encoding="utf-8")
            )
            origin = args.url or ET.fromstring(read("/feed.xml")[0]).findtext("./channel/link", "")
            verify_category_migration(read, origin, rules)
            if args.directory and migration_redirects(read("/_redirects")[0].decode("utf-8")) != rules:
                raise ValueError("The built redirects do not match the source rules")
            if args.url:
                verify_live_routes(args.url, article, args.revision)
                verify_live_migration(args.url, rules)
        except (OSError, ValueError, ET.ParseError) as error:
            print(f"Verification failed ({attempt}/{args.attempts}): {error}", file=sys.stderr)
            if attempt == args.attempts:
                return 1
            time.sleep(10)
        else:
            print(f"Verified {args.revision}: {article}, {assets} local assets.")
            return 0
    raise RuntimeError("No verification attempt was made")


if __name__ == "__main__":
    sys.exit(main())
