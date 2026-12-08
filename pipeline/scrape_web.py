"""Step 1c - Public comments from web pages: forums and review sites (owner: person 1, Dae).

Google gives only ~5 reviews per place, too few for a deep dive such as
Fortune Centre. This collects public posts from a hand-picked list of pages
in pipeline/web_sources.json, once. It is not a crawler: it reads only the
listed pages (and their next pages), slowly, and saves a copy so a re-run
does not fetch them again.

Run from the repo root:

    python3 pipeline/scrape_web.py                     # every building in web_sources.json
    python3 pipeline/scrape_web.py --only fortune-centre
    python3 pipeline/scrape_web.py --refresh           # download pages again instead of using saved copies

Writes pipeline/raw/public_web.json: raw mentions in the same format as
scrape_public.py, so filter_basic.py and the later steps treat them the same.

Sites it can read
- HardwareZone forums (source "hardwarezone"). keep "all" for a thread about
  the building, "mentions" for a general thread: only posts that name it.
  Quoted replies are removed, so nobody's words are counted twice.
- Personal blogs (source "blog"): a page listed with "type": "blog" becomes one
  public comment (one person's voice), read the same way as an article. Only
  personal or visitor blogs, not newspapers, magazines or food guides.
- HappyCow (source "happycow"): reviews of an eatery inside the building.
  The page must contain one of the building's `must_mention` texts (e.g. its
  street address), so a listing elsewhere is never counted.

Privacy (PDPA): usernames, avatars and profile links are never kept. Names
inside posts are blanked later by filter_basic.py.

Before using a new site, check its terms with the team: most sites do not
allow automated collection. Keep it small, one-off and cited.
"""

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "pipeline" / "raw"
CACHE = RAW / "cache_web"
SOURCES_FILE = ROOT / "pipeline" / "web_sources.json"
BUILDINGS = ROOT / "public" / "data" / "buildings.json"
CG = ROOT / "src" / "artifact" / "data" / "cg.json"

HEADERS = {"User-Agent": "Mozilla/5.0 (CommonGround student research project, SUTD x SIA; one-off, polite)"}
DELAY_S = 2.0
MAX_PAGES = {"hardwarezone": 15, "happycow": 8}
MIN_PAGE_BYTES = 5000
SOURCE_NAMES = {"hardwarezone": "HardwareZone Forums", "happycow": "HappyCow"}


def site_of(url):
    host = urlparse(url).netloc
    if host.endswith("hardwarezone.com.sg"):
        return "hardwarezone"
    if host.endswith("happycow.net"):
        return "happycow"
    return None


def fetch(url, refresh=False):
    """Page HTML, from the saved copy unless refresh. None if it can't be fetched."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".html")
    if f.exists() and not refresh:
        html = f.read_text(encoding="utf-8")
        if len(html) >= MIN_PAGE_BYTES:
            return html
    time.sleep(DELAY_S)
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
    except requests.RequestException as e:
        print(f"  could not fetch {url} ({e})")
        return None
    if r.status_code != 200:
        print(f"  could not fetch {url} (HTTP {r.status_code})")
        return None
    if "charset" not in r.headers.get("content-type", "").lower():
        r.encoding = "utf-8"  # pages that don't say are almost always UTF-8, not Latin-1
    if len(r.text) < MIN_PAGE_BYTES:
        # A near-empty page is the site refusing us (rate limit or bot check),
        # not a real page. Don't save it; a later run tries again.
        print(f"  could not fetch {url} (the site sent an empty page; try again later)")
        return None
    f.write_text(r.text, encoding="utf-8")
    return r.text


def clean_text(el):
    for q in el.select("blockquote, .bbCodeBlock--quote, script, style, .bbCodeSpoiler-button"):
        q.decompose()
    for br in el.find_all("br"):
        br.replace_with("\n")
    text = el.get_text(" ")
    text = re.sub(r"[ \t ]+", " ", text)
    return re.sub(r"\s*\n\s*", " ", text).strip()


def mention_id(source, key):
    return f"{source}-" + hashlib.sha1(key.encode()).hexdigest()[:12]


def mentions_building(text, names):
    """True if the text names the building as a whole word or phrase, so "MBS"
    matches "at MBS" but not "climbs"."""
    return any(re.search(rf"(?<![a-z0-9]){re.escape(n.lower())}(?![a-z0-9])", text.lower()) for n in names)


# ------------------------------------------------------------ HardwareZone

def hardwarezone_posts(html, page_url):
    """(posts, next page url). Each post: id, date, text."""
    soup = BeautifulSoup(html, "html.parser")
    posts = []
    for art in soup.select("article.message--post"):
        pid = (art.get("data-content") or "").replace("post-", "")
        body = art.select_one(".message-body .bbWrapper")
        if not pid or body is None:
            continue
        t = art.select_one(".message-attribution time[datetime]") or art.select_one("time[datetime]")
        date = t["datetime"][:10] if t else None
        posts.append({"id": pid, "date": date, "text": clean_text(body),
                      "url": f"https://forums.hardwarezone.com.sg/posts/{pid}/"})
    nxt = soup.select_one('link[rel="next"]')
    hidden = len(soup.select("article.message--post.is-censored"))
    if hidden:
        # The forum hides some threads behind a login and age check. We don't
        # log in or get around it: those posts are simply not collected.
        print(f"  {hidden} post(s) on {page_url} are hidden behind the forum's login; skipped")
    return posts, (urljoin(page_url, nxt["href"]) if nxt and nxt.get("href") else None)


# ---------------------------------------------------------------- HappyCow

def happycow_reviews(html, page_url):
    soup = BeautifulSoup(html, "html.parser")
    reviews = []
    for div in soup.select('[itemprop="review"]'):
        rid = div.get("id")
        body = div.select_one('[itemprop="reviewBody"]')
        if not rid or body is None:
            continue
        title = div.select_one('[itemprop="headline"]')
        for junk in (title.select(".edit-review") if title else []):
            junk.decompose()
        head = clean_text(title) if title else ""
        text = clean_text(body)
        if head and not text.lower().startswith(head.lower()):
            text = f"{head}. {text}"
        date = None
        if (div.get("data-date") or "").isdigit():
            date = datetime.fromtimestamp(int(div["data-date"]), timezone.utc).strftime("%Y-%m-%d")
        rating = div.get("data-rating")
        reviews.append({"id": rid, "date": date, "text": text,
                        "rating": int(rating) if (rating or "").isdigit() else None,
                        "url": f"{page_url.split('?')[0]}#{rid}"})
    pages = [int(n) for n in re.findall(r"\?page=(\d+)", html)]
    current = int((re.search(r"\?page=(\d+)", page_url) or [None, 1])[1])
    nxt = f"{page_url.split('?')[0]}?page={current + 1}" if pages and max(pages) > current else None
    return reviews, nxt


# ------------------------------------------------------- Expert articles

# Sites whose pages are written by or for architects and planners. A page from
# one of them becomes ONE expert mention (group "expert"), not one per paragraph.
ARTICLE_SITES = {
    "archdaily.com": ("archdaily", "ArchDaily"),
    "knowledgehub.clc.gov.sg": ("clc", "Centre for Liveable Cities"),
    "cnaluxury.channelnewsasia.com": ("cna_luxury", "CNA Luxury"),
    "uni.xyz": ("uni_xyz", "uni.xyz Journal"),
}
BOILERPLATE = re.compile(
    r"^(this audio is generated|photo:|\(photo|image:|source:|read more|related:|subscribe|sign up|"
    r"share this|advertisement|click here|curated by|you'll now receive updates|personali[sz]e your stream)"
    r"|\bcookies?\b", re.I)
CREDIT_LINE = re.compile(r"^[A-Z][\w &/-]{2,40}\s?:\s")  # "Main Contractor : ...", "Photographs: ..."

# For a private home (cg.json "private": true) nothing may reveal where it is or
# who lives there, so any sentence on these themes is dropped before saving.
PRIVATE_DROP = re.compile(
    r"botanic|across the road|road|street|avenue|lane|drive|neighbou?r|next to|located|nestled|"
    r"edge of|district|estate|facing|faces|overlook|hyde park|central park|good.class|\bGCB\b|plot|owner|homeowner|client|family|wife|husband|"
    r"children|son\b|daughter|father|mother|lives here|purchased|bought", re.I)


def article_site(url):
    host = urlparse(url).netloc.lower()
    for domain, names in ARTICLE_SITES.items():
        if host == domain or host.endswith("." + domain):
            return names
    return None


def article_paragraphs(html):
    """The main body of an article as a list of paragraphs: the <p> tags under
    the parent(s) holding most of the page's prose, minus captions and credits."""
    soup = BeautifulSoup(html, "html.parser")
    for junk in soup(["script", "style", "noscript", "nav", "header", "footer", "aside", "form", "figure",
                      "figcaption", "button"]):
        junk.decompose()
    groups = {}
    for el in soup.find_all("p"):
        text = re.sub(r"\s+", " ", el.get_text(" ")).strip()
        if len(text.split()) < 8 or BOILERPLATE.search(text) or CREDIT_LINE.match(text):
            continue
        groups.setdefault(id(el.parent), []).append(text)
    if not groups:
        return []
    biggest = max(sum(len(t.split()) for t in g) for g in groups.values())
    keep = [g for g in groups.values() if sum(len(t.split()) for t in g) >= 0.3 * biggest]
    seen, out = set(), []
    for g in keep:
        for t in g:
            if t not in seen:
                seen.add(t)
                out.append(t)
    return out


def article_date(html):
    for pat in (r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', r'article:published_time"\s+content="(\d{4}-\d{2}-\d{2})',
                r'content="(\d{4}-\d{2}-\d{2})[^"]*"\s+property="article:published_time'):
        m = re.search(pat, html)
        if m:
            return m.group(1)
    return None


def drop_private(paragraphs):
    out = []
    for para in paragraphs:
        kept = [s for s in re.split(r"(?<=[.!?])\s+", para) if not PRIVATE_DROP.search(s)]
        if kept:
            out.append(" ".join(kept))
    return out


def collect_article(building, cfg, page, refresh=False):
    url = page["url"]
    blog = page.get("type") == "blog"  # a personal blog post: one public voice, not an expert text
    source, source_name = ("blog", "Blog (" + urlparse(url).netloc.removeprefix("www.") + ")") if blog else article_site(url)
    html = fetch(url, refresh)
    if html is None:
        return []
    paras = article_paragraphs(html)
    if page.get("keep", "all") != "all":
        names = [building["name"], *building.get("aliases", []), *cfg.get("match", [])]
        paras = [t for t in paras if mentions_building(t, names)]
    if building.get("private"):
        paras = drop_private(paras)
    text = " ".join(paras).strip()
    if len(text.split()) < 20:
        print(f"  {url}: no usable text about {building['name']}")
        return []
    return [{
        "id": mention_id(source, url),
        "building_id": building["id"],
        "group": "public" if blog else "expert",
        "source": source,
        "source_name": source_name,
        "listing": None,
        "date": article_date(html),
        "text": text,
        "original_text": None,
        "language": None,
        "rating": None,
        "url": url,
        "award_id": None,
    }]


PARSERS = {"hardwarezone": hardwarezone_posts, "happycow": happycow_reviews}


# ------------------------------------------------------------------- steps

def collect_page(building, cfg, page, refresh=False):
    """Raw mentions from one listed page and its next pages."""
    url, keep = page["url"], page.get("keep", "mentions")
    if article_site(url) or page.get("type") == "blog":
        return collect_article(building, cfg, page, refresh)
    site = site_of(url)
    if site is None:
        print(f"  skip {url}: no reader for this site")
        return []
    names = [building["name"], *building.get("aliases", []), *cfg.get("match", [])]
    out, seen_pages = [], 0
    while url and seen_pages < MAX_PAGES[site]:
        html = fetch(url, refresh)
        if html is None:
            break
        # A page kept whole must be about this building (e.g. a listing at its address).
        # General threads are checked post by post instead, so this doesn't apply to them.
        if (seen_pages == 0 and keep == "all" and cfg.get("must_mention")
                and not any(m.lower() in html.lower() for m in cfg["must_mention"])):
            print(f"  skip {url}: page does not mention {' / '.join(cfg['must_mention'])}")
            return []
        items, url = PARSERS[site](html, url)
        seen_pages += 1
        for it in items:
            if not it["text"]:
                continue
            if keep != "all" and not mentions_building(it["text"], names):
                continue
            out.append({
                "id": mention_id(site, it["id"]),
                "building_id": building["id"],
                "group": "public",
                "source": site,
                "source_name": SOURCE_NAMES[site],
                "listing": None,
                "date": it.get("date"),
                "text": it["text"],
                "original_text": None,
                "language": None,
                "rating": it.get("rating"),
                "url": it["url"],
                "award_id": None,
            })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", nargs="+", metavar="ID", help="building ids to run (default: all in web_sources.json)")
    ap.add_argument("--refresh", action="store_true", help="download pages again instead of using saved copies")
    args = ap.parse_args()
    # Windows prints in an old character set (cp1252) when output is piped, which crashes
    # on listing names such as "号" or "Ō". Print UTF-8 everywhere instead.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")

    config = {k: v for k, v in json.loads(SOURCES_FILE.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    buildings = {b["id"]: b for b in json.loads(BUILDINGS.read_text(encoding="utf-8"))}
    # Private homes are left out of buildings.json. They may have expert texts
    # (never public comments), so take them from the site's master list.
    for b in json.loads(CG.read_text(encoding="utf-8"))["buildings"]:
        if b.get("private") and b["id"] not in buildings:
            buildings[b["id"]] = {"id": b["id"], "name": b["name"], "aliases": [], "private": True}
    ids = args.only or list(config)
    unknown = [i for i in ids if i not in buildings or i not in config]
    if unknown:
        sys.exit(f"not in buildings.json or web_sources.json: {', '.join(unknown)}")

    RAW.mkdir(parents=True, exist_ok=True)
    files = {"public": RAW / "public_web.json", "expert": RAW / "expert_web.json"}
    stores = {g: ({m["id"]: m for m in json.loads(f.read_text(encoding="utf-8"))} if f.exists() else {})
              for g, f in files.items()}
    before = {g: len(v) for g, v in stores.items()}
    for bid in ids:
        counts = {}
        for page in config[bid].get("pages", []):
            got = collect_page(buildings[bid], config[bid], page, args.refresh)
            if buildings[bid].get("private"):
                got = [m for m in got if m["group"] == "expert"]  # never public comments about a private home
            for m in got:
                stores[m["group"]].setdefault(m["id"], m)
            counts[page["url"]] = len(got)
        print(f"{bid}: {sum(counts.values())} texts from {sum(1 for n in counts.values() if n)} of {len(counts)} pages")
        for url, n in counts.items():
            print(f"  {n:4}  {url}")
    for g, f in files.items():
        if stores[g] or f.exists():
            f.write_text(json.dumps(list(stores[g].values()), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"{g}: {len(stores[g]) - before[g]} new, {len(stores[g])} total in {f.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
