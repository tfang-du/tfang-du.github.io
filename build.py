#!/usr/bin/env python3
"""Build the site into docs/. Standard library only. Run: python3 build.py

Resizing a new or changed image uses macOS sips; everything else runs anywhere.
"""
import datetime
import hashlib
import html
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
WIDTHS = (800, 1280, 1600)
RESERVED = {"about", "assets"}
WORDS_PER_MINUTE = 225
IMAGE = re.compile(r"^\[Image (\d+): .*\]$")

SITE = json.loads((ROOT / "site.json").read_text("utf-8"))
SITE_URL = SITE["url"].rstrip("/") + "/" if SITE["url"] else ""
esc = html.escape


def fail(message):
    sys.exit("Build stopped: " + message)


# ---------- Markdown ----------

def inline(text):
    """Bold, italic, code, [text](url) and bare links. Everything else is literal."""
    token = re.compile(
        r"`(?P<code>[^`]+)`"
        r"|\[(?P<label>[^\]]+)\]\((?P<href>[^)\s]+)\)"
        r"|(?P<url>https?://[^\s<>]*[^\s<>.,;:!?)\"'])"
        r"|\*\*(?P<bold>.+?)\*\*"
        r"|\*(?P<em>[^*\s](?:[^*]*[^*\s])?)\*"
    )
    out, at = [], 0
    for m in token.finditer(text):
        out.append(esc(text[at:m.start()], quote=False))
        at = m.end()
        if m["code"]:
            out.append("<code>%s</code>" % esc(m["code"], quote=False))
        elif m["label"]:
            out.append('<a href="%s">%s</a>' % (esc(m["href"]), inline(m["label"])))
        elif m["url"]:
            out.append('<a href="%s">%s</a>' % (esc(m["url"]), esc(m["url"])))
        elif m["bold"]:
            out.append("<strong>%s</strong>" % inline(m["bold"]))
        else:
            out.append("<em>%s</em>" % inline(m["em"]))
    out.append(esc(text[at:], quote=False))
    return mark_name("".join(out))


def mark_name(markup):
    return markup.replace(SITE["name"], name_span()) if SITE["name"] in markup else markup


def name_span():
    return '<span lang="zh-Hans">%s</span>' % esc(SITE["name"])


def markdown(source, figure=None):
    """Turn the Markdown used in articles into HTML."""
    out, lines, i = [], source.split("\n"), 0
    starts = re.compile(r"^(#{1,3} |\[Image \d+:|---$|```|> |[-*] |\d+\. )")
    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
        elif line.startswith("```"):
            end = next((n for n in range(i + 1, len(lines)) if lines[n].startswith("```")), None)
            if end is None:
                fail("a ``` code block is never closed")
            out.append("<pre><code>%s</code></pre>" % esc("\n".join(lines[i + 1:end]), quote=False))
            i = end + 1
        elif line == "---":
            out.append("<hr>")
            i += 1
        elif IMAGE.match(line):
            out.append(figure(IMAGE.match(line)[1]))
            i += 1
        elif re.match(r"#{1,3} ", line):
            marks, text = line.split(" ", 1)
            out.append("<h%d>%s</h%d>" % (len(marks), inline(text), len(marks)))
            i += 1
        elif re.match(r"([-*]|\d+\.) ", line):
            ordered = line[0].isdigit()
            item = re.compile(r"\d+\. +(.*)" if ordered else r"[-*] +(.*)")
            items = []
            while i < len(lines) and item.match(lines[i]):
                items.append("<li>%s</li>" % inline(item.match(lines[i])[1].rstrip()))
                i += 1
            tag = "ol" if ordered else "ul"
            out.append("<%s>\n%s\n</%s>" % (tag, "\n".join(items), tag))
        elif line.startswith("> "):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(lines[i][1:].strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % markdown("\n".join(quoted), figure))
        else:
            text = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts.match(lines[i]):
                text.append(lines[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(text)))
    return "\n".join(out)


# ---------- Images ----------

def sips(source, target, *options):
    if target.exists():
        return
    if not shutil.which("sips"):
        fail("resizing %s needs macOS (sips)" % source.name)
    done = subprocess.run(["sips", *options, str(source), "--out", str(target)], capture_output=True, text=True)
    if done.returncode or not target.exists():
        fail("sips could not convert %s: %s" % (source.name, done.stderr.strip()))


def prepare_image(source, folder, alt):
    """Write AVIF sizes plus the original PNG. The hash in the name means an
    unchanged image is never converted twice and a changed one is never stale."""
    data = source.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("%s is not a PNG" % source.name)
    width, height = struct.unpack(">II", data[16:24])
    stem = "%s.%s" % (source.stem, hashlib.sha256(data).hexdigest()[:8])
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / (stem + ".png")
    if not png.exists():
        png.write_bytes(data)
    sizes = []
    for w in WIDTHS:
        if w <= width:
            target = folder / ("%s-%d.avif" % (stem, w))
            # Browsers draw nothing for a sips AVIF with an odd height, so keep it even.
            h = round(w * height / width / 2) * 2
            sips(source, target, "-z", str(h), str(w), "-s", "format", "avif", "-s", "formatOptions", "70")
            sizes.append((target.name, w))
    return {"png": png.name, "sizes": sizes, "width": width, "height": height, "alt": alt, "source": source, "stem": stem}


def picture(image, base, sizes, eager=False):
    srcset = ", ".join("%s%s %dw" % (base, name, w) for name, w in image["sizes"])
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (
        '<picture><source type="image/avif" srcset="%s" sizes="%s">'
        '<img src="%s%s" width="%d" height="%d" alt="%s" %s></picture>'
        % (esc(srcset), sizes, base, esc(image["png"]), image["width"], image["height"], esc(image["alt"]), load)
    )


# ---------- Articles ----------

def load_article(folder):
    slug = folder.name
    if not re.fullmatch(r"[a-z0-9-]+", slug) or slug in RESERVED:
        fail("folder name '%s' can't be used in a web address; use a-z, 0-9 and hyphens" % slug)
    for needed in ("article.md", "meta.json"):
        if not (folder / needed).exists():
            fail("content/%s/%s is missing" % (slug, needed))
    text = (folder / "article.md").read_text("utf-8")
    meta = json.loads((folder / "meta.json").read_text("utf-8"))
    title, _, body = text.partition("\n")
    if not title.startswith("# "):
        fail("content/%s/article.md must start with '# Title'" % slug)
    try:
        date = datetime.date.fromisoformat(meta["date"])
        summary = meta["summary"]
    except (KeyError, ValueError):
        fail("content/%s/meta.json needs a summary and a date like 2026-01-31" % slug)

    images = {}
    for line in body.split("\n"):
        match = IMAGE.match(line.rstrip())
        if not match:
            continue
        number = match[1]
        found = list((folder / "images").glob(number + "-*.png"))
        if len(found) != 1:
            fail("content/%s/images needs exactly one %s-*.png, found %d" % (slug, number, len(found)))
        alt = meta.get("alt", {}).get(number)
        if not alt:
            fail("content/%s/meta.json has no alt text for image %s" % (slug, number))
        images[number] = prepare_image(found[0], OUT / slug / "images", alt)
    if not images:
        fail("content/%s needs at least one image; the first is the cover" % slug)
    cover = next(iter(images.values()))
    share = "%s-share.jpg" % cover["stem"]
    sips(cover["source"], OUT / slug / "images" / share, "--resampleWidth", "1200", "-s", "format", "jpeg", "-s", "formatOptions", "88")

    prose = "\n".join(l for l in body.split("\n---\n")[0].split("\n") if not IMAGE.match(l))
    return {
        "slug": slug, "title": title[2:].strip(), "body": body.lstrip("\n"), "date": date, "summary": summary,
        "images": images, "cover": cover, "share": "%s/images/%s" % (slug, share),
        "minutes": max(1, round(len(prose.split()) / WORDS_PER_MINUTE)),
    }


def date_html(date):
    return '<time datetime="%s">%s %d, %d</time>' % (date.isoformat(), date.strftime("%B"), date.day, date.year)


# ---------- Pages ----------

def page(path, title, description, main, root="", here="", share=None, article=None):
    """path is the page's address below the site root: '' or 'stop/'."""
    tags = [
        ("property", "og:type", "article" if article else "website"),
        ("property", "og:site_name", SITE["name"]),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("name", "twitter:title", title),
        ("name", "twitter:description", description),
    ]
    if article:
        tags.append(("property", "article:published_time", article["date"].isoformat()))
    canonical = ""
    if SITE_URL:
        canonical = '<link rel="canonical" href="%s">\n' % esc(SITE_URL + path)
        tags.append(("property", "og:url", SITE_URL + path))
        tags.append(("name", "twitter:card", "summary_large_image" if share else "summary"))
        if share:
            image = SITE_URL + share["share"]
            tags += [
                ("property", "og:image", image),
                ("property", "og:image:alt", share["cover"]["alt"]),
                ("name", "twitter:image", image),
                ("name", "twitter:image:alt", share["cover"]["alt"]),
            ]
    meta = "\n".join('<meta %s="%s" content="%s">' % (k, n, esc(v)) for k, n, v in tags)
    brand = "" if here == "home" else '<a class="brand" href="%sindex.html">%s</a>' % (root, name_span())
    nav = [("home", "index.html", "Articles"), ("about", "about/index.html", "About")]
    links = "".join(
        '<a href="%s%s"%s>%s</a>' % (root, href, ' aria-current="page"' if here == key else "", label)
        for key, href, label in nav
    )
    full_title = title if SITE["name"] in title else "%s | %s" % (title, SITE["name"])
    css = hashlib.sha256((ROOT / "style.css").read_bytes()).hexdigest()[:8]
    target = OUT / path / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(SITE["name"])}">
<meta name="theme-color" content="#fff8ef">
{canonical}{meta}
<link rel="icon" href="{root}assets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/style.css?v={css}">
</head>
<body>
<header class="top wrap{" wide" if here == "home" else ""}">{brand}<nav aria-label="Site">{links}</nav></header>
{main}
</body>
</html>
""", "utf-8")


def social_links():
    return "".join('<a href="%s" rel="me">%s</a>' % (esc(url), esc(label)) for label, url in SITE["links"].items() if url)


def build_home(articles):
    items = []
    for n, a in enumerate(articles):
        cover = picture(a["cover"], a["slug"] + "/images/", "(min-width: 72rem) 840px, (min-width: 60rem) 70vw, 100vw", eager=n == 0)
        items.append(f"""<li>
<div class="figure"><a href="{a["slug"]}/index.html" tabindex="-1" aria-hidden="true">{cover}</a></div>
<h2><a href="{a["slug"]}/index.html">{inline(a["title"])}</a></h2>
<p>{inline(a["summary"])}</p>
<p class="meta">{date_html(a["date"])}</p>
</li>""")
    main = f"""<main class="home wrap wide">
<div><h1 class="name" lang="zh-Hans">{esc(SITE["name"])}</h1>
<p class="tagline">{esc(SITE["tagline"])}</p></div>
<ul class="list">
{"".join(items)}
</ul>
</main>"""
    page("", SITE["name"], SITE["tagline"], main, here="home", share=articles[0])


def build_article(a, articles):
    first = [True]

    def figure(number):
        image = a["images"][number]
        eager, first[0] = first[0], False
        shown = picture(image, "images/", "(min-width: 46rem) 820px, 100vw", eager)
        return '<figure class="figure"><a href="images/%s">%s</a></figure>' % (esc(image["png"]), shown)

    others = [o for o in articles if o is not a][:3]
    more = ""
    if others:
        rows = "".join(
            '<li><h3><a href="../%s/index.html">%s</a></h3><p>%s</p></li>' % (o["slug"], inline(o["title"]), inline(o["summary"]))
            for o in others
        )
        more = '<section class="more"><h2>More articles</h2><ul class="list">%s</ul></section>' % rows
    main = f"""<main class="wrap">
<article class="article">
<h1>{inline(a["title"])}</h1>
<p class="byline"><a href="../about/index.html" rel="author">{name_span()}</a><br><span>{date_html(a["date"])}</span><span>{a["minutes"]} min read</span></p>
{markdown(a["body"], figure)}
</article>
</main>
<footer class="author wrap">
<p class="who">{name_span()}</p>
<p>{esc(SITE["tagline"])}</p>
<div class="links"><a href="../about/index.html">About</a><a href="../index.html">All articles</a>{social_links()}</div>
{more}
</footer>"""
    page(a["slug"] + "/", a["title"], a["summary"], main, root="../", share=a, article=a)


def build_about():
    text = (CONTENT / "about.md").read_text("utf-8")
    social = social_links()
    main = f"""<main class="about wrap">
<h1 class="name" lang="zh-Hans">{esc(SITE["name"])}</h1>
<div class="bio">{markdown(text)}</div>
{'<div class="links">%s</div>' % social if social else ""}
</main>"""
    page("about/", "About " + SITE["name"], " ".join(text.split()), main, root="../", here="about")


ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#1d4ed8"/>'
        '<text x="32" y="47" font-size="42" font-weight="600" text-anchor="middle" fill="#fff" '
        'font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif">鱼</text></svg>\n')


def remove_stale(articles):
    """Drop output for articles and images that no longer exist."""
    keep = RESERVED | {a["slug"] for a in articles}
    for folder in OUT.iterdir():
        if folder.is_dir() and folder.name not in keep:
            shutil.rmtree(folder)
    for a in articles:
        current = {Path(a["share"]).name}
        for image in a["images"].values():
            current |= {image["png"], *(name for name, _ in image["sizes"])}
        for file in (OUT / a["slug"] / "images").iterdir():
            if file.name not in current:
                file.unlink()


def main():
    folders = sorted(f for f in CONTENT.iterdir() if f.is_dir())
    if not folders:
        fail("no article folders in content/")
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    articles = sorted((load_article(f) for f in folders), key=lambda a: a["date"], reverse=True)
    remove_stale(articles)
    (OUT / ".nojekyll").touch()
    (OUT / "assets" / "icon.svg").write_text(ICON, "utf-8")
    shutil.copyfile(ROOT / "style.css", OUT / "assets" / "style.css")
    shutil.copyfile(ROOT / "sw.js", OUT / "sw.js")
    build_home(articles)
    build_about()
    for a in articles:
        build_article(a, articles)
    print("Built %d article(s) into docs/" % len(articles))


main()
