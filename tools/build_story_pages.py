#!/usr/bin/env python3
"""Build a static page for every story so shared links show a real preview.

Story pages normally build themselves with JavaScript from case-study/?id=...,
so LinkedIn, iMessage, Slack and search engines see no title, description or
picture. This script writes story/<slug>/index.html for each story with:
  - Open Graph and Twitter tags (title, description, picture)
  - the story text as plain HTML (headings, paragraphs, lists, pictures)
  - JSON-LD naming Amelia-Viktoria Arabe as the author
  - an instant redirect for people to the full interactive story page
and rewrites sitemap.xml to list the story pages.

Run after publishing or editing a story:
    python3 tools/build_story_pages.py            # fetch live from Supabase
    python3 tools/build_story_pages.py rows.json  # or from a saved export
Then commit story/ and sitemap.xml.
"""
import datetime
import html
import json
import os
import re
import sys
import unicodedata
import urllib.request

BASE = "https://libraryofmorenita-hub.github.io/muses-of-morenita/"
SB_URL = "https://kebmscbmfzpvcqrvvpul.supabase.co"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_IMAGE = "stories/us/bench-team-card.jpg"
AUTHOR = "Amelia-Viktoria Arabe"
FIELDS = "id,title,category,description,image_url,role,team,year,story,display_mode,sort_order,status"


def anon_key():
    s = open(os.path.join(ROOT, "shared", "app-shell.js")).read()
    return re.search(r"SB_ANON\s*=\s*'([^']+)'", s).group(1)


def fetch():
    key = anon_key()
    url = f"{SB_URL}/rest/v1/projects?select={FIELDS}&display_mode=eq.case-study&or=(status.is.null,status.neq.Draft)&order=sort_order"
    req = urllib.request.Request(url, headers={"apikey": key, "Authorization": f"Bearer {key}"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def slugify(title):
    head = title.split(":")[0] if ":" in title else title
    s = unicodedata.normalize("NFKD", head).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "story"


def inline(text):
    """Escape, then allow the two marks the story renderer uses: **bold** and [label](url)."""
    t = html.escape(text or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    return t


def absolute(src):
    if not src:
        return None
    return src if src.startswith("http") else BASE + src.lstrip("/")


def card_version(src):
    """Prefer the lighter -card.jpg copy when one exists in the repo."""
    if src and not src.startswith("http"):
        card = src[:-4] + "-card.jpg" if src.endswith(".jpg") else None
        if card and os.path.exists(os.path.join(ROOT, card)):
            return card
    return src


def body(blocks):
    out = []
    for b in blocks or []:
        t = b.get("type")
        if t == "h":
            out.append(f"<h2>{inline(b.get('text'))}</h2>")
        elif t == "h3":
            out.append(f"<h3>{inline(b.get('text'))}</h3>")
        elif t == "p":
            out.append(f"<p>{inline(b.get('text'))}</p>")
        elif t == "list":
            tag = "ol" if b.get("ordered") else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in b.get("items", [])) + f"</{tag}>")
        elif t == "img":
            cap = f"<figcaption>{inline(b.get('caption'))}</figcaption>" if b.get("caption") else ""
            out.append(f'<figure><img src="{html.escape(absolute(b["src"]))}" alt="{html.escape(b.get("alt", ""))}" loading="lazy">{cap}</figure>')
        elif t == "pair":
            for im in b.get("images", []):
                cap = f"<figcaption>{inline(im.get('caption'))}</figcaption>" if im.get("caption") else ""
                out.append(f'<figure><img src="{html.escape(absolute(im["src"]))}" alt="{html.escape(im.get("alt", ""))}" loading="lazy">{cap}</figure>')
        elif t == "table":
            head = "".join(f"<th>{inline(h)}</th>" for h in b.get("head", []))
            rows = "".join("<tr>" + "".join(f"<td>{inline(str(c))}</td>" for c in r) + "</tr>" for r in b.get("rows", []))
            out.append(f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")
        elif t == "video" and b.get("youtube"):
            out.append(f'<p><a href="https://www.youtube.com/watch?v={html.escape(b["youtube"])}">Watch: {inline(b.get("title") or "video")}</a></p>')
        elif t == "sources":
            out.append("<h2>Sources</h2><ol>" + "".join(
                f'<li><a href="{html.escape(s["url"])}">{inline(s.get("label"))}</a></li>' for s in b.get("items", [])) + "</ol>")
    return "\n".join(out)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Morenita Technology</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="Morenita Technology">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="article:author" content="{author}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{image}">
<meta name="author" content="{author}">
<script type="application/ld+json">{jsonld}</script>
<script>location.replace({target_js} + location.hash);</script>
<style>
body {{ margin: 0; background: #faf8f4; color: #1f1b17; font: 17px/1.65 Georgia, "Times New Roman", serif; }}
main {{ max-width: 680px; margin: 0 auto; padding: 48px max(20px, env(safe-area-inset-left, 0px)) 80px; }}
.cat {{ font: 12px/1.4 system-ui, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #6a5f55; }}
h1 {{ font-weight: 400; font-size: 2.1rem; line-height: 1.15; margin: .4em 0 .3em; text-wrap: balance; }}
.deck {{ font-size: 1.1rem; color: #4a423b; }}
.meta {{ font: 13px/1.5 system-ui, sans-serif; color: #6a5f55; margin-bottom: 2em; }}
img {{ max-width: 100%; height: auto; display: block; }}
figure {{ margin: 1.6em 0; }} figcaption {{ font: 13px/1.5 system-ui, sans-serif; color: #6a5f55; margin-top: .4em; }}
table {{ border-collapse: collapse; width: 100%; font: 14px/1.5 system-ui, sans-serif; display: block; overflow-x: auto; }}
th, td {{ border-bottom: 1px solid #ddd5cb; padding: 6px 10px; text-align: left; }}
.go {{ display: inline-block; margin: 1em 0 2em; font: 14px system-ui, sans-serif; }}
</style>
</head>
<body>
<main>
<div class="cat">{category}</div>
<h1>{title}</h1>
<p class="deck">{desc}</p>
<p class="meta">{author}{byline}</p>
<a class="go" href="{target}">Read the full story with photos</a>
{cover}
{body}
<p><a class="go" href="{target}">Open the full story</a> · <a href="{base}">Morenita Technology</a></p>
</main>
</body>
</html>
"""


def build(rows):
    today = datetime.date.today().isoformat()
    os.makedirs(os.path.join(ROOT, "story"), exist_ok=True)
    seen, urls = set(), [BASE, BASE + "amelia-the-engineer/", BASE + "viktoria-the-model/"]
    for r in rows:
        if not r.get("title") or not (r.get("story") or r.get("description")):
            continue
        slug = slugify(r["title"])
        while slug in seen:
            slug += "-2"
        seen.add(slug)
        url = f"{BASE}story/{slug}/"
        target = f"{BASE}case-study/?id={r['id']}"
        img_src = card_version(r.get("image_url")) or DEFAULT_IMAGE
        image = absolute(img_src)
        desc = (r.get("description") or "").strip()
        byline = "".join(f" · {html.escape(x)}" for x in (r.get("role"), r.get("year")) if x)
        cover = f'<figure><img src="{html.escape(absolute(r["image_url"]))}" alt=""></figure>' if r.get("image_url") else ""
        jsonld = json.dumps({
            "@context": "https://schema.org", "@type": "Article", "headline": r["title"],
            "description": desc, "image": image, "url": url,
            "author": {"@type": "Person", "name": AUTHOR, "url": BASE + "amelia-the-engineer/"},
            "publisher": {"@type": "Organization", "name": "Morenita Technology", "url": BASE},
        }).replace("</", "<\\/")
        page = PAGE.format(
            title=html.escape(r["title"]), desc=html.escape(desc), url=url, image=html.escape(image),
            author=AUTHOR, jsonld=jsonld, target=html.escape(target), target_js=json.dumps(target),
            category=html.escape(r.get("category") or ""), byline=byline, cover=cover,
            body=body(r.get("story")), base=BASE)
        d = os.path.join(ROOT, "story", slug)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w").write(page)
        urls.append(url)
        print(f"  story/{slug}/  <-  {r['title']}")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    print(f"{len(urls) - 3} story pages, sitemap with {len(urls)} addresses.")


if __name__ == "__main__":
    rows = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    rows = [r for r in rows if (r.get('status') or '') != 'Draft']
    build(rows)
