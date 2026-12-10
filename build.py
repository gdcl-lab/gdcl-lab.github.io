#!/usr/bin/env python3
"""
Builds the GDCL website.

You normally never run or edit this file: GitHub runs it automatically every time you
save a change (see .github/workflows/deploy.yml). It
  1. reads the text files in the  data/  folder (news, team, publications, research, site settings),
  2. fills them into the page templates (index.html, news.html, ...),
  3. shrinks large photos so the site stays fast,
  4. writes the finished website into the  _site  folder, which is what visitors see.

If you made a typing mistake in a data file, this script stops and prints a plain-English message
saying which file and which entry to fix. You can read it on GitHub under the "Actions" tab.

To preview on your own computer (optional):  pip install -r requirements.txt  then  python build.py
"""
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
DATA = ROOT / "data"
DRIVE_CACHE = ROOT / ".drive-cache"      # photos and rows pulled from Google Drive / Sheets by sync_drive.py
MAX_PHOTO_PX = 1800       # photos larger than this are shrunk (the originals in the repo are untouched)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PUB_TYPES = {"journal": "Journal", "conference": "Conference", "report": "Report"}
PROFILE_KEYS = [  # order and wording of the profile links shown for each person
    ("cv", "CV"), ("linkedin", "LinkedIn"), ("scholar", "Google Scholar"), ("orcid", "ORCID"),
    ("researchgate", "ResearchGate"), ("github", "GitHub"), ("website", "Website"),
]
TITLES = {"dr", "dr.", "mr", "mr.", "mrs", "mrs.", "ms", "ms.", "miss", "prof", "prof."}

errors, warnings = [], []


def err(msg):
    errors.append(msg)


def load(name):
    path = DATA / name
    try:
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = f" near line {mark.line + 1}" if mark else ""
        err(f"data/{name}: the file could not be read{where}. Usually a missing space after a colon, "
            f"a wrong indent, or text containing a colon that needs \"double quotes\".")
        return None


def check_file(ref, where):
    """A photo reference must be a web link or a file that exists in the repository."""
    if not ref:
        return
    if re.match(r"https?://", ref):
        return
    if not (ROOT / ref).is_file() and not (DRIVE_CACHE / ref).is_file():
        near = [p.name for p in (ROOT / ref).parent.glob("*")] if (ROOT / ref).parent.is_dir() else []
        hint = ""
        if near:
            hint = " Files in that folder: " + ", ".join(sorted(near)[:8])
        err(f"{where}: the picture '{ref}' was not found. Check the spelling (capital letters matter: "
            f"IMG_1.JPG is not img_1.jpg) and that the file was uploaded.{hint}")
    elif ref.lower().endswith((".heic", ".heif")):
        err(f"{where}: '{ref}' is an iPhone HEIC picture, which browsers cannot show. "
            f"Export or convert it to JPG first.")


def norm_date(value, where):
    """YAML turns 2026-06-25 into a date and 2026 into a number. Return (sort_key, display_text)."""
    if isinstance(value, (datetime.date, datetime.datetime)):
        s = value.strftime("%Y-%m-%d")
    else:
        s = str(value).strip()
    m = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", s)
    if not m or (m.group(2) and not 1 <= int(m.group(2)) <= 12):
        err(f"{where}: the date '{s}' is not valid. Use 2027-01-15, 2027-01 or 2027.")
        return "0000-00-00", s
    y, mo, d = m.groups()
    key = f"{y}-{mo or '00'}-{d or '00'}"      # year-only items sort below dated ones of the same year
    if d:
        disp = f"{int(d)} {MONTHS[int(mo) - 1]} {y}"
    elif mo:
        disp = f"{MONTHS[int(mo) - 1]} {y}"
    else:
        disp = y
    return key, disp


def initials(name):
    words = [w for w in name.split() if w.lower() not in TITLES]
    return "".join(w[0].upper() for w in words[:2])


def profile_links(p):
    src = dict(p)
    src.update(p.get("links") or {})
    out = [{"label": label, "url": src[key]} for key, label in PROFILE_KEYS if src.get(key)]
    if src.get("email"):
        out.append({"label": "Email", "url": "mailto:" + src["email"]})
    return out


def need(d, keys, where):
    for k in keys:
        if d.get(k) in (None, ""):
            err(f"{where}: the line '{k}:' is missing or empty.")


# ----------------------------------------------------------------------------- load data
site = load("site.yml") or {}
news_raw = load("news.yml") or []


def load_cache(name):
    """Items pulled from Google by sync_drive.py (absent when Drive sync is not set up)."""
    path = DRIVE_CACHE / name
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            warnings.append(f"The saved Google data '{name}' could not be read and was ignored.")
    return []


news_raw = news_raw + load_cache("news.json")
team = load("team.yml") or {}
pubs_raw = (load("publications.yml") or []) + load_cache("publications.json")
research = load("research.yml") or {}
home = load("home.yml") or {}
collaborations = load("collaborations.yml") or {}
gallery = load("gallery.yml") or {}

# news
news = []
for i, n in enumerate(news_raw, 1):
    if not isinstance(n, dict):
        err(f"data/news.yml: item {i} is not in the expected format.")
        continue
    where = f"data/news.yml, item {i} ('{n.get('title', '?')}')"
    need(n, ["date", "title"], where)
    n = dict(n)
    n["sort_key"], n["date_display"] = norm_date(n.get("date"), where)
    check_file(n.get("photo"), where)
    photo = n.get("photo")
    n["thumb"] = photo if photo and not photo.lower().endswith(".svg") else None
    if photo and not photo.lower().endswith(".svg") and n.get("alt") is None:
        warnings.append(f"{where}: add an  alt:  line describing the photo (helps visually impaired visitors).")
    news.append(n)
news.sort(key=lambda n: n["sort_key"], reverse=True)          # stable: ties keep file order
highlights = [n for n in news if n.get("highlight")][: int(site.get("home_slides", 6))]

# publications
pubs = []
for i, p in enumerate(pubs_raw, 1):
    where = f"data/publications.yml, entry {i} ('{str(p.get('title', '?'))[:50]}')"
    need(p, ["year", "type", "title", "authors", "venue"], where)
    if p.get("type") not in PUB_TYPES:
        err(f"{where}: type must be one of journal, conference, report (found '{p.get('type')}').")
    p = dict(p)
    p["type_label"] = PUB_TYPES.get(p.get("type"), "")
    try:
        p["year"] = int(p["year"])
    except (TypeError, ValueError):
        err(f"{where}: year must be a number such as 2026.")
        p["year"] = 0
    pubs.append(p)
pubs.sort(key=lambda p: p["year"], reverse=True)
pub_counts = {"all": len(pubs), **{t: sum(1 for p in pubs if p["type"] == t) for t in PUB_TYPES}}

# team
pi = team.get("pi") or {}
need(pi, ["name"], "data/team.yml, principal investigator")
pi["initials"] = pi.get("initials") or initials(pi.get("name", ""))
pi["profile_links"] = profile_links(pi)
check_file(pi.get("photo"), "data/team.yml, principal investigator")
check_file((pi.get("links") or {}).get("cv"), "data/team.yml, principal investigator")
pi.setdefault("links", {})
for g in team.get("groups") or []:
    for j, p in enumerate(g.get("people") or [], 1):
        where = f"data/team.yml, group '{g.get('title')}', person {j}"
        need(p, ["name"], where)
        p["initials"] = p.get("initials") or initials(p.get("name", ""))
        p["profile_links"] = profile_links(p)
        check_file(p.get("photo"), where)
        check_file(p.get("cv"), where)

# research + home
for t in research.get("themes") or []:
    where = f"data/research.yml, theme '{t.get('title')}'"
    need(t, ["title", "text", "illustration"], where)
    check_file(t.get("photo"), where)
    check_file(t.get("illustration"), where)
for b in home.get("blocks") or []:
    where = f"data/home.yml, block '{b.get('title')}'"
    need(b, ["title", "text", "illustration"], where)
    check_file(b.get("photo"), where)
    check_file(b.get("illustration"), where)

# collaborations
for g in collaborations.get("groups") or []:
    g["partners"] = g.get("partners") or []
    for j, p in enumerate(g["partners"], 1):
        where = f"data/collaborations.yml, group '{g.get('title')}', partner {j}"
        need(p, ["name"], where)
        check_file(p.get("logo"), where)

# gallery
photos = []
for i, ph in enumerate((gallery.get("photos") or []) + load_cache("gallery.json"), 1):
    where = f"data/gallery.yml, photo {i}"
    need(ph, ["photo"], where)
    ph = dict(ph)
    check_file(ph.get("photo"), where)
    ph["sort_key"], ph["date_display"] = norm_date(ph["date"], where) if ph.get("date") else ("0000-00-00", "")
    if not ph.get("caption") and not ph.get("file_name"):         # photos from Google Drive may legitimately have no caption
        warnings.append(f"{where}: add a  caption:  line (it is also the text read aloud to visually impaired visitors).")
    photos.append(ph)
photos.sort(key=lambda ph: ph["sort_key"], reverse=True)
gallery["photos"] = photos

# menu items that only appear when their content exists (e.g. Gallery)
flags = {"gallery": bool(photos)}
site["nav"] = [n for n in site.get("nav", []) if not n.get("show_if") or flags.get(n["show_if"])]

if errors:
    print("\nThe website could not be built. Please fix these problems:\n")
    for e in errors:
        print("  - " + e)
    print()
    sys.exit(1)

# ----------------------------------------------------------------------------- render pages
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()

env = Environment(loader=FileSystemLoader(str(ROOT)), autoescape=select_autoescape(["html"]),
                  trim_blocks=False, lstrip_blocks=False)
context = dict(site=site, news=news, highlights=highlights, team=team, publications=pubs,
               pub_counts=pub_counts, research=research, home=home, collaborations=collaborations, gallery=gallery,
               year=datetime.date.today().year)

pages = sorted(p for p in ROOT.glob("*.html") if not (p.name == "gallery.html" and not photos))
for page in pages:
    html = env.get_template(page.name).render(current=page.name, **context)
    (OUT / page.name).write_text(html, encoding="utf-8")
print(f"Built {len(pages)} pages.")

# ----------------------------------------------------------------------------- static files
for f in ROOT.glob("*"):
    if f.is_file() and (f.suffix in {".css", ".js"} or f.name == "CNAME"):
        shutil.copy(f, OUT / f.name)

for folder in ("fonts", "files"):          # fonts, and PDFs such as CVs
    if (ROOT / folder).is_dir():
        shutil.copytree(ROOT / folder, OUT / folder)
(OUT / ".nojekyll").write_text("")

urls = [f"{site.get('url', '').rstrip('/')}/{p.name if p.name != 'index.html' else ''}" for p in pages if p.name != "404.html"]
(OUT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
(OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.get('url', '').rstrip('/')}/sitemap.xml\n")

# ----------------------------------------------------------------------------- images
def copy_images():
    try:
        from PIL import Image, ImageOps
    except ImportError:
        shutil.copytree(ROOT / "images", OUT / "images")
        if (DRIVE_CACHE / "images").is_dir():
            shutil.copytree(DRIVE_CACHE / "images", OUT / "images", dirs_exist_ok=True)
        warnings.append("Pillow is not installed, so photos were copied without shrinking.")
        return
    shrunk = 0
    sources = [(ROOT, p) for p in (ROOT / "images").rglob("*")]
    if (DRIVE_CACHE / "images").is_dir():                              # photos synced from Google Drive
        sources += [(DRIVE_CACHE, p) for p in (DRIVE_CACHE / "images").rglob("*")]
    for base, src in sorted(sources, key=lambda t: str(t[1])):
        if not src.is_file() or src.name == "README.txt":
            continue
        dst = OUT / src.relative_to(base)
        dst.parent.mkdir(parents=True, exist_ok=True)
        ext = src.suffix.lower()
        if ext in {".jpg", ".jpeg", ".png"} and not src.name.lower().startswith(("logo", "favicon")):
            try:
                with Image.open(src) as im:
                    oriented = ImageOps.exif_transpose(im)               # fixes sideways phone photos
                    rotated = oriented is not im and im.getexif().get(0x0112, 1) != 1
                    big = max(oriented.size) > MAX_PHOTO_PX or src.stat().st_size > 900_000
                    if rotated or big:
                        out = oriented.copy()
                        out.thumbnail((MAX_PHOTO_PX, MAX_PHOTO_PX))
                        if ext == ".png":
                            out.save(dst, optimize=True)
                        else:
                            out.convert("RGB").save(dst, quality=82, optimize=True, progressive=True)
                        shrunk += 1
                        continue
            except Exception as e:                                       # never fail the site over a photo
                warnings.append(f"Could not optimise {src.name} ({e}); copied as is.")
        shutil.copy(src, dst)
    print(f"Copied images ({shrunk} resized or rotated).")


copy_images()

for w in warnings:
    print("Note: " + w)
print(f"Done. {len(news)} news items ({len(highlights)} in the slideshow), {len(pubs)} publications.")
