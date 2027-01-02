#!/usr/bin/env python3
"""Build the site into docs/. Standard library only. Run: python3 build.py

Resizing a new or changed image uses macOS sips; everything else runs anywhere.
"""
import datetime
import hashlib
import html
import json
import re
import runpy
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = ROOT / "docs"
AVATAR = ROOT / "avatar"
FONTS = ROOT / "fonts"
GOATCOUNTER = ROOT / "goatcounter"
WIDTHS = (800, 1280, 1600)
RESERVED = {"about", "assets"}
WORDS_PER_MINUTE = 225
IMAGE = re.compile(r"^\[Image (\d+): .*\]$")
PHOTO = re.compile(r"^!\[([^\]]*)\]\(images/([^)\s]+)\)$")
ITALIC_LINE = re.compile(r"^\*([^*]+)\*$")
CJK = re.compile(r"[\u3400-\u9fff]")
CJK_PER_MINUTE = 400

SITE = json.loads((ROOT / "site.json").read_text("utf-8"))
SITE_URL = SITE["url"].rstrip("/") + "/" if SITE["url"] else ""
COUNTER = SITE.get("goatcounter", "")  # the CODE in CODE.goatcounter.com; empty turns counting off
esc = html.escape


def fail(message):
    sys.exit("Build stopped: " + message)


if COUNTER and not re.fullmatch(r"[a-z0-9-]+", COUNTER):
    fail("goatcounter in site.json must be only the code, for example mycode for mycode.goatcounter.com")
if COUNTER and not SITE_URL:
    fail("goatcounter in site.json needs url to be set too")


# ---------- Markdown ----------

def curly(text):
    """Straight quotes to curly ones, leaving code and link addresses alone."""
    keep = re.compile(r"(```.*?```|`[^`\n]+`|\]\([^)\n]*\)|https?://\S+)", re.S)

    def swap(m):
        before, after = text[m.start() - 1:m.start()], text[m.end():m.end() + 1]
        opens = (not before or before in " \n\t([{*\"'\u2014") and after.strip() != ""
        return ("\u201c" if opens else "\u201d") if m[0] == '"' else ("\u2018" if opens else "\u2019")

    kept = [m.span() for m in keep.finditer(text)]
    return re.sub("[\"']", lambda m: m[0] if any(a <= m.start() < b for a, b in kept) else swap(m), text)


def resolve_references(text):
    """[text][ref] and [^note], with '[ref]: address' lines, become plain links."""
    definition = re.compile(r"^ {0,3}\[([^\]\n]+)\]:[ \t]+(\S+)[ \t]*$", re.M)
    refs = dict(definition.findall(text))
    text = definition.sub("", text)
    text = re.sub(r"\[([^\]\n]+)\]\[([^\]\n]+)\]", lambda m: "[%s](%s)" % (m[1], refs[m[2]]) if m[2] in refs else m[0], text)
    return re.sub(r"\[(\^([^\]\n]+))\]", lambda m: "[%s](%s)" % (m[2], refs[m[1]]) if m[1] in refs else m[0], text)


def table(rows):
    """A pipe table: header, alignment row, body."""
    cells = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
    align = ["center" if c[0] == c[-1] == ":" else "right" if c[-1] == ":" else "left" for c in cells[1]]
    line = lambda tag, row: "<tr>%s</tr>" % "".join('<%s class="%s">%s</%s>' % (tag, a, inline(c), tag) for a, c in zip(align, row))
    return '<div class="table"><table>\n<thead>%s</thead>\n<tbody>%s</tbody>\n</table></div>' % (
        line("th", cells[0]), "\n".join(line("td", row) for row in cells[2:]))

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
    starts = re.compile(r"^(#{1,3} |\[Image \d+:|-{3,}$|!\[|```|> |[-*] |\d+\. )")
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
        elif re.fullmatch(r"-{3,}", line):
            out.append("<hr>")
            i += 1
        elif IMAGE.match(line):
            out.append(figure(IMAGE.match(line)[1]))
            i += 1
        elif PHOTO.match(line):
            name, caption = PHOTO.match(line)[2], PHOTO.match(line)[1]
            i += 1
            # An italic line of its own under a picture is the caption.
            after = next((n for n in range(i, len(lines)) if lines[n].strip()), None)
            if after is not None and ITALIC_LINE.match(lines[after].strip()):
                caption, i = ITALIC_LINE.match(lines[after].strip())[1], after + 1
            out.append(figure(name, caption))
        elif line.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"[|:\- ]+", lines[i + 1]):
            end = next((n for n in range(i, len(lines)) if not lines[n].startswith("|")), len(lines))
            out.append(table(lines[i:end]))
            i = end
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
        elif line.startswith(">"):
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


def image_size(data, name):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        if b"Exif\0" in data[:4096]:
            fail("%s still has camera data (it can include the location); strip it first" % name)
        at = 2
        while at < len(data) - 9:
            marker, length = data[at + 1], struct.unpack(">H", data[at + 2:at + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return struct.unpack(">HH", data[at + 5:at + 9])[::-1]
            at += 2 + length
    fail("%s is not a PNG or JPEG" % name)


def prepare_image(source, folder, alt, untouched=False):
    """Write AVIF sizes plus the original file, or with untouched only the original. The hash in the name means an
    unchanged image is never converted twice and a changed one is never stale."""
    data = source.read_bytes()
    width, height = image_size(data, source.name)
    stem = "%s.%s" % (source.stem, hashlib.sha256(data).hexdigest()[:8])
    folder.mkdir(parents=True, exist_ok=True)
    full = folder / (stem + source.suffix)
    if not full.exists():
        full.write_bytes(data)
    sizes = []
    if untouched:
        return {"full": full.name, "sizes": sizes, "width": width, "height": height, "alt": alt, "source": source, "stem": stem}
    quality = "70" if source.suffix == ".png" else "45"  # drawings show artefacts sooner than photos
    for w in WIDTHS:
        if w <= width:
            target = folder / ("%s-%d.avif" % (stem, w))
            # Browsers draw nothing for a sips AVIF with an odd height, so keep it even.
            h = round(w * height / width / 2) * 2
            sips(source, target, "-z", str(h), str(w), "-s", "format", "avif", "-s", "formatOptions", quality)
            sizes.append((target.name, w))
    return {"full": full.name, "sizes": sizes, "width": width, "height": height, "alt": alt, "source": source, "stem": stem}


def picture(image, base, sizes, eager=False):
    srcset = ", ".join("%s%s %dw" % (base, name, w) for name, w in image["sizes"])
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    if image.get("focus"):
        load += ' style="object-position: %s"' % esc(image["focus"])
    img = '<img src="%s%s" width="%d" height="%d" alt="%s" %s>' % (
        base, esc(image["full"]), image["width"], image["height"], esc(image["alt"]), load)
    if not image["sizes"]:
        return img
    return '<picture><source type="image/avif" srcset="%s" sizes="%s">%s</picture>' % (esc(srcset), sizes, img)


# ---------- Articles ----------

def load_article(folder):
    slug = folder.name
    if not re.fullmatch(r"[a-z0-9-]+", slug) or slug in RESERVED:
        fail("folder name '%s' can't be used in a web address; use a-z, 0-9 and hyphens" % slug)
    for needed in ("article.md", "meta.json"):
        if not (folder / needed).exists():
            fail("content/%s/%s is missing" % (slug, needed))
    text = resolve_references((folder / "article.md").read_text("utf-8"))
    meta = json.loads((folder / "meta.json").read_text("utf-8"))
    lang = meta.get("lang", "en")
    if lang == "en":
        text = curly(text)
    title, _, body = text.partition("\n")
    if not title.startswith("# "):
        fail("content/%s/article.md must start with '# Title'" % slug)
    try:
        date = datetime.date.fromisoformat(meta["date"])
    except (KeyError, ValueError):
        fail("content/%s/meta.json needs a date like 2026-01-31" % slug)
    earlier = meta.get("earlier", False)
    if not earlier and not meta.get("summary"):
        fail("content/%s/meta.json needs a summary" % slug)
    path = meta.get("path", slug).strip("/") + "/"

    def prepare(source, key):
        alt = meta.get("alt", {}).get(key)
        if not source.exists():
            fail("content/%s/images/%s is missing" % (slug, source.name))
        if not alt:
            fail("content/%s/meta.json has no alt text for image %s" % (slug, key))
        return prepare_image(source, OUT / path / "images", alt, meta.get("untouched", False))

    # Images drawn as real text in the page instead of a picture file.
    drawn = runpy.run_path(str(folder / "figures.py"))["FIGURES"] if (folder / "figures.py").exists() else {}

    images, share_source, prose = {}, None, []
    for line in body.split("\n"):
        numbered, photo = IMAGE.match(line.rstrip()), PHOTO.match(line.rstrip())
        if numbered:
            number = numbered[1]
            if number in drawn:
                if not images:
                    fail("content/%s: image %s is the cover, so it must be a PNG" % (slug, number))
                if not meta.get("alt", {}).get(number):
                    fail("content/%s/meta.json has no alt text for image %s" % (slug, number))
                continue
            found = list((folder / "images").glob(number + "-*.png"))
            if len(found) != 1:
                fail("content/%s/images needs exactly one %s-*.png, found %d" % (slug, number, len(found)))
            shown = found[0]
            if not images:
                share_source = found[0]
                if meta.get("cover"):
                    shown = folder / "images" / meta["cover"]
            images[number] = prepare(shown, number)
        elif photo:
            images[photo[2]] = prepare(folder / "images" / photo[2], photo[2])
            share_source = share_source or folder / "images" / photo[2]
        else:
            prose.append(line)
    if not images and not earlier:
        fail("content/%s needs at least one image; the first is the cover" % slug)

    share = None
    if share_source and meta.get("untouched"):
        share = next(iter(images.values()))["full"]
    elif share_source:
        digest = hashlib.sha256(share_source.read_bytes()).hexdigest()[:8]
        share = "%s.%s-share.jpg" % (share_source.stem, digest)
        sips(share_source, OUT / path / "images" / share, "--resampleWidth", "1200", "-s", "format", "jpeg", "-s", "formatOptions", "88")

    # An italic line right under the title is the standfirst.
    body = body.lstrip("\n")
    opening = ITALIC_LINE.match(body.split("\n", 1)[0].strip())
    if opening:
        body = body.split("\n", 1)[1]

    # An earlier post may have no summary; its first paragraph describes it to search engines.
    summary = curly(meta["summary"]) if meta.get("summary") else re.sub(r"[*`]", "", next(l for l in prose if l.strip()))
    prose = re.split(r"\n---\n", "\n".join(prose))[0]
    minutes = len(CJK.sub(" ", prose).split()) / WORDS_PER_MINUTE + len(CJK.findall(prose)) / CJK_PER_MINUTE
    return {
        "slug": slug, "path": path, "root": "../" * path.count("/"), "lang": lang, "earlier": earlier,
        "title": title[2:].strip(), "body": body.lstrip("\n"), "standfirst": opening and opening[1], "date": date, "summary": summary,
        "images": images, "drawn": drawn, "alt": meta.get("alt", {}), "cover": next(iter(images.values()), None), "share": share and path + "images/" + share,
        "focus": meta.get("focus"),
        "minutes": max(1, round(minutes)),
    }


def date_html(date):
    return '<time datetime="%s">%s %d, %d</time>' % (date.isoformat(), date.strftime("%B"), date.day, date.year)


# ---------- Pages ----------

def page(path, title, description, main, root="", here="", share=None, article=None, missing=False):
    """path is the page's address below the site root: '' or 'stop/'.
    missing marks 404.html, which has no address of its own."""
    share = share if share and share["share"] else None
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
    if SITE_URL and not missing:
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
    css = hashlib.sha256(stylesheet()).hexdigest()[:8]
    if missing:
        canonical = '<meta name="robots" content="noindex">\n'
    target = OUT / "404.html" if missing else OUT / path / "index.html"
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
<link rel="preload" href="{root}assets/fonts/IBMPlexSans-Regular-Latin1.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/IBMPlexSans-Bold-Latin1.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/style.css?v={css}">
{counter_scripts(root, article)}</head>
<body>
<header class="top wrap{" wide" if here == "home" else ""}">{brand}<nav aria-label="Site">{links}</nav></header>
{main}
</body>
</html>
""", "utf-8")


def stylesheet():
    return (ROOT / "style.css").read_bytes() + ((GOATCOUNTER / "like.css").read_bytes() if COUNTER else b"")


def counter_scripts(root, article):
    """GoatCounter's own script, served from this site, and the like button's."""
    if not COUNTER:
        return ""
    version = lambda name: hashlib.sha256((GOATCOUNTER / name).read_bytes()).hexdigest()[:8]
    scripts = '<script defer src="%sassets/count.js?v=%s" data-goatcounter="https://%s.goatcounter.com/count"></script>\n' % (
        root, version("count.js"), COUNTER)
    if article:
        scripts += '<script defer src="%sassets/like.js?v=%s"></script>\n' % (root, version("like.js"))
    return scripts


def click_event(name, a, label):
    """Attributes that make GoatCounter count a click as the event name/article."""
    if not COUNTER:
        return ""
    return ' data-goatcounter-click="%s" data-goatcounter-title="%s"' % (esc(name + "/" + a["path"].strip("/")), esc(label + ": " + a["title"]))


def like_button(a):
    """Hidden until like.js runs."""
    if not COUNTER:
        return ""
    path = "like/" + a["path"].strip("/")
    return """<div class="like" data-path="%s" data-title="%s" data-counter="https://%s.goatcounter.com/counter/%s.json" hidden>
<button class="action" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5 C5 15.5 2.5 12 2.5 8.5 A4.75 4.75 0 0 1 12 6.5 A4.75 4.75 0 0 1 21.5 8.5 C21.5 12 19 15.5 12 20.5 Z"/></svg><span class="like-label">Like</span> <span class="like-number"></span></button><span class="unseen" role="status"></span>
</div>
""" % (esc(path), esc("Like: " + a["title"]), COUNTER, quote(path, safe=""))


def social_links():
    return "".join('<a href="%s" rel="me">%s</a>' % (esc(url), esc(label)) for label, url in SITE["links"].items() if url)


def asset(name):
    """Copy an avatar file into docs/assets and return its versioned address."""
    data = (AVATAR / name).read_bytes()
    (OUT / "assets" / name).write_bytes(data)
    return "assets/%s?v=%s" % (name, hashlib.sha256(data).hexdigest()[:8])


def moving_avatar():
    """An animated picture with a transparent ground, so the page itself is the
    background. Readers who ask for reduced motion, and browsers that cannot show
    it, get its first frame."""
    still, moving = asset("still.webp"), asset("avatar.avif")
    return (
        '<picture><source media="(prefers-reduced-motion: reduce)" srcset="%s"><source type="image/avif" srcset="%s">'
        '<img class="portrait" src="%s" width="360" height="360" alt="%s"></picture>' % (still, moving, still, esc(SITE["avatar"]))
    )


def build_home(articles, earlier):
    items = []
    for n, a in enumerate(articles):
        # A photo cover is shown in the same wide shape as the drawn ones, cropped
        # by the browser around "focus"; the file itself is not changed.
        photo = bool(a["focus"])
        cover = picture({**a["cover"], "focus": a["focus"]}, a["path"] + "images/", "(min-width: 72rem) 840px, (min-width: 60rem) 70vw, 100vw", eager=n == 0)
        items.append(f"""<li>
<div class="{"cover" if photo else "figure"}"><a href="{a["path"]}index.html" tabindex="-1" aria-hidden="true">{cover}</a></div>
<h2><a href="{a["path"]}index.html">{inline(a["title"])}</a></h2>
<p>{inline(a["summary"])}</p>
<p class="meta">{date_html(a["date"])}</p>
</li>""")
    old = ""
    if earlier:
        rows = "\n".join(
            '<li><a href="%sindex.html">%s</a> <span class="meta">%s</span></li>' % (e["path"], inline(e["title"]), date_html(e["date"]))
            for e in earlier
        )
        old = f"""<section class="earlier">
<h2>Earlier writing</h2>
<p>These posts are in Chinese.</p>
<ul>
{rows}
</ul>
</section>"""
    main = f"""<main class="home wrap wide">
<div class="identity">
{moving_avatar()}
<div><h1 class="name" lang="zh-Hans">{esc(SITE["name"])}</h1>
<p class="tagline">{esc(SITE["tagline"])}</p></div>
</div>
<div class="writing"><ul class="list">
{"".join(items)}
</ul>
{old}</div>
</main>"""
    page("", SITE["name"], SITE["tagline"], main, here="home", share=articles[0])


def drawing(parts, alt):
    """A figure made of text and inline SVG. Screen readers get the title, the alt
    text in place of the drawing, and the source line."""
    title, note, body, source = parts
    return (
        '<figure class="drawn"><figcaption>%s</figcaption>%s\n<div class="drawing" role="img" aria-label="%s">%s</div>%s</figure>'
        % (title, '<p class="note">%s</p>' % note if note else "", esc(alt), body, '\n<p class="source">%s</p>' % source if source else "")
    )


def share_button(a):
    """One button that opens a menu. Nothing is loaded from X or LinkedIn. Without
    JavaScript the two links show as they are and the button stays hidden."""
    if not SITE_URL:
        return ""
    url = SITE_URL + a["path"]
    x = "https://x.com/intent/post?text=%s&url=%s" % (quote(a["title"], safe=""), quote(url, safe=""))
    linkedin = "https://www.linkedin.com/sharing/share-offsite/?url=%s" % quote(url, safe="")
    event = lambda name, label: click_event(name, a, label)
    return f"""<div class="share" data-url="{esc(url)}" data-title="{esc(a["title"])}">
<button class="action" type="button" aria-label="Share" aria-haspopup="menu" aria-expanded="false" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.5 V3.5 M7 8.5 L12 3.5 L17 8.5 M4 14 V18.5 A2 2 0 0 0 6 20.5 H18 A2 2 0 0 0 20 18.5 V14"/></svg></button>
<div class="menu">
<button class="copy" type="button"{event("copy-link", "Copy link")} hidden>Copy link</button>
<a href="{esc(x)}"{event("share-x", "Share to X")}>Share to X</a>
<a href="{esc(linkedin)}"{event("share-linkedin", "Share to LinkedIn")}>Share to LinkedIn</a>
<button class="system" type="button"{event("share-system", "System share")} hidden>More…</button>
</div>
<span class="done" role="status"></span>
</div>
<script>
{(ROOT / "share.js").read_text("utf-8").rstrip()}
</script>
"""


def actions(a):
    row = like_button(a) + share_button(a)
    return '<div class="actions">\n%s</div>\n' % row if row else ""


def build_article(a, articles):
    first = [True]

    def figure(number, caption=None):
        if caption is None and number in a["drawn"]:
            return drawing(a["drawn"][number], a["alt"][number])
        image = a["images"][number]
        eager, first[0] = first[0], False
        shown = picture(image, "images/", "(min-width: 46rem) 820px, 100vw", eager)
        kind, text = "figure", ""
        if caption is not None:
            kind, text = "photo", "<figcaption>%s</figcaption>" % inline(caption)
        return '<figure class="%s"><a href="images/%s">%s</a>%s</figure>' % (kind, esc(image["full"]), shown, text)

    root = a["root"]
    body = markdown(a["body"], figure)
    if "<h2>" not in body:  # keep the outline in order when a post starts at ###
        body = body.replace("<h3>", "<h2>").replace("</h3>", "</h2>")
    if a["lang"] != "en":
        body = '<div lang="%s">\n%s\n</div>' % (esc(a["lang"]), body)

    others = [o for o in articles if o is not a][:3]
    more = ""
    if others:
        rows = "".join(
            '<li><h3><a href="%s%sindex.html">%s</a></h3><p>%s</p></li>' % (root, o["path"], inline(o["title"]), inline(o["summary"]))
            for o in others
        )
        more = '<section class="more"><h2>More articles</h2><ul class="list">%s</ul></section>' % rows
    standfirst = '<p class="standfirst">%s</p>\n' % inline(a["standfirst"]) if a["standfirst"] else ""
    main = f"""<main class="wrap">
<article class="article">
<h1>{inline(a["title"])}</h1>
{standfirst}<p class="byline"><a href="{root}about/index.html" rel="author">{name_span()}</a><br><span>{date_html(a["date"])}</span><span>{a["minutes"]} min read</span></p>
{body}
</article>
{actions(a)}</main>
<footer class="author wrap">
<p class="who">{name_span()}</p>
<p>{esc(SITE["tagline"])}</p>
<div class="links"><a href="{root}about/index.html">About</a><a href="{root}index.html">All articles</a></div>
{more}
</footer>"""
    page(a["path"], a["title"], a["summary"], main, root=root, share=a, article=a)


def build_about():
    text = curly((CONTENT / "about.md").read_text("utf-8"))
    social = social_links()
    full = '<img src="../%s" width="1080" height="1080" alt="%s">' % (
        asset("full.webp"), esc(SITE["avatar"] + " with a cat asleep at its feet"))
    main = f"""<main class="about wrap">
<div class="full">{full}</div>
<div><h1 class="name" lang="zh-Hans">{esc(SITE["name"])}</h1>
<p class="tagline">{esc(SITE["tagline"])}</p>
<div class="bio">{markdown(text)}</div>
{'<div class="links">%s</div>' % social if social else ""}</div>
</main>"""
    page("about/", "About " + SITE["name"], " ".join(text.split()), main, root="../", here="about")


def build_missing():
    # GitHub Pages serves this file at whatever address was asked for, so its links start at /.
    main = """<main class="lost wrap">
<h1>Page not found</h1>
<div class="bio"><p>There is no page at this address. It may have been part of an older version of this site.</p></div>
<div class="links"><a href="/index.html">All articles</a></div>
</main>"""
    page("", "Page not found", "There is no page at this address.", main, root="/", missing=True)


ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#1d4ed8"/>'
        '<text x="32" y="47" font-size="42" font-weight="600" text-anchor="middle" fill="#fff" '
        'font-family="PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif">鱼</text></svg>\n')


def remove_stale(articles):
    """Drop output for articles and images that no longer exist."""
    current = {OUT / "about/index.html", OUT / "assets/icon.svg", OUT / "assets/style.css"}
    for name in ("still.webp", "avatar.avif", "full.webp"):
        current.add(OUT / "assets" / name)
    current.update(OUT / "assets/fonts" / f.name for f in FONTS.iterdir())
    if COUNTER:
        current.update({OUT / "assets/count.js", OUT / "assets/like.js"})
    for a in articles:
        current.add(OUT / a["path"] / "index.html")
        if a["share"]:
            current.add(OUT / a["share"])
        for image in a["images"].values():
            for name in [image["full"], *(name for name, _ in image["sizes"])]:
                current.add(OUT / a["path"] / "images" / name)
    for item in sorted(OUT.rglob("*"), reverse=True):  # files before their folders
        if item.is_dir():
            if not any(item.iterdir()):
                item.rmdir()
        elif item.parent != OUT and item not in current:
            item.unlink()


def main():
    folders = sorted(f for f in CONTENT.iterdir() if f.is_dir())
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    everything = sorted((load_article(f) for f in folders), key=lambda a: a["date"], reverse=True)
    articles = [a for a in everything if not a["earlier"]]
    if not articles:
        fail("no articles in content/")
    (OUT / ".nojekyll").touch()
    (OUT / "assets" / "icon.svg").write_text(ICON, "utf-8")
    (OUT / "assets" / "style.css").write_bytes(stylesheet())
    if COUNTER:
        for name in ("count.js", "like.js"):
            shutil.copyfile(GOATCOUNTER / name, OUT / "assets" / name)
    shutil.copyfile(ROOT / "sw.js", OUT / "sw.js")
    (OUT / "assets/fonts").mkdir(exist_ok=True)
    for font in FONTS.iterdir():
        shutil.copyfile(font, OUT / "assets/fonts" / font.name)
    build_home(articles, [a for a in everything if a["earlier"]])
    build_about()
    build_missing()
    for a in everything:
        build_article(a, articles)
    remove_stale(everything)
    print("Built %d article(s) into docs/" % len(everything))


main()
