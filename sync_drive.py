#!/usr/bin/env python3
"""
Pulls photos and news from Google Drive / Google Sheets into the website build.

GitHub runs this automatically (see .github/workflows/deploy.yml) before build.py. You never run it by hand.

What it reads (all set up once, see DRIVE-SETUP.md):
  * a Drive folder "Life in the lab"   -> the photo gallery (date and caption come from the file name,
                                          a longer description from the Drive "Description" field)
  * a Drive folder "News photos"       -> pictures that the news sheet refers to by file name
  * a Google Sheet "GDCL news"         -> one row per news item / event / announcement
  * a second tab "Publications" in it  -> one row per paper (optional, needs PUBS_SHEET_GID)

Results are stored in the folder  .drive-cache/  (photos already shrunk, plus two small data files).
build.py merges them with data/news.yml and data/gallery.yml.

If anything goes wrong (Google unreachable, a typo in the sheet), the problem is printed as a warning and the
last good copy in .drive-cache is kept, so the website still publishes.
"""
import csv
import datetime
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".drive-cache"
API = "https://www.googleapis.com/drive/v3"
MAX_LIFE_PHOTOS = 60          # newest photos kept for the gallery
MAX_PX = 1800                 # photos are shrunk to this many pixels on the long side
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}

warnings = []


def warn(msg):
    warnings.append(msg)
    print(f"::warning::{msg}")          # shows up as a yellow note on the GitHub Actions page
    sys.stdout.flush()


# ------------------------------------------------------------------ network (kept tiny so it can be replaced in tests)
def http_get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "gdcl-website-sync"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
        raise RuntimeError(f"Google answered HTTP {e.code} {e.reason}. {body}".strip()) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Could not reach Google ({e.reason}).") from None


def api_json(key, path, params):
    q = urllib.parse.urlencode({**params, "key": key})
    return json.loads(http_get(f"{API}{path}?{q}"))


def list_images(key, folder_id):
    files, token = [], None
    while True:
        params = {
            "q": f"'{folder_id}' in parents and trashed=false and mimeType contains 'image/'",
            "fields": "nextPageToken,files(id,name,description,mimeType,createdTime,modifiedTime,imageMediaMetadata(time))",
            "pageSize": 200,
            "orderBy": "createdTime desc",
        }
        if token:
            params["pageToken"] = token
        d = api_json(key, "/files", params)
        files += d.get("files", [])
        token = d.get("nextPageToken")
        if not token:
            return files


def download(key, file_id):
    q = urllib.parse.urlencode({"alt": "media", "key": key})
    return http_get(f"{API}/files/{file_id}?{q}", timeout=180)


def fetch_sheet_csv(sheet_id, gid=""):
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
    if gid:
        url += f"&gid={gid}"
    raw = http_get(url)
    text = raw.decode("utf-8-sig", "replace")
    if text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise RuntimeError("the sheet is not shared. Open it, click Share, and set General access to "
                           "'Anyone with the link' (Viewer).")
    return text


# ------------------------------------------------------------------ helpers
def slug(text, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:n].strip("-") or "photo"


def norm_date(value):
    """Return YYYY-MM-DD, YYYY-MM or YYYY, or None if it cannot be understood."""
    s = str(value or "").strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d{4})(?:[-/.](\d{1,2})(?:[-/.](\d{1,2}))?)?", s)
    if m:
        y, mo, d = m.groups()
        if mo is None:
            return y
        if not 1 <= int(mo) <= 12:
            return None
        if d is None:
            return f"{y}-{int(mo):02d}"
        try:
            datetime.date(int(y), int(mo), int(d))
        except ValueError:
            return None
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    day_first = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y"]
    for fmt in day_first:
        try:
            return datetime.datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    for fmt in ("%b %Y", "%B %Y"):
        try:
            return datetime.datetime.strptime(s, fmt).strftime("%Y-%m")
        except ValueError:
            pass
    return None


NAME_DATE = re.compile(r"^\s*(\d{4}(?:[-_.]\d{2}(?:[-_.]\d{2})?)?)[\s_\-–]+(.+?)\s*$")
JUNK_NAME = re.compile(r"^(img|dsc|dscn|pxl|photo|image|vid|whatsapp image|screenshot)[\s_\-]*[\d\s_\-.()at]*$", re.I)


def caption_and_date(file):
    """File name '2027-02-14 Workshop on HVDC.jpg' -> ('2027-02-14', 'Workshop on HVDC')."""
    stem = Path(file["name"]).stem
    date = None
    caption = ""
    m = NAME_DATE.match(stem)
    if m:
        date = norm_date(re.sub(r"[_.]", "-", m.group(1)))
        caption = m.group(2)
    elif not JUNK_NAME.match(stem) and not re.fullmatch(r"[\d\s_\-.()]+", stem):
        caption = stem
    caption = re.sub(r"\s*_\s*", " ", caption).strip()
    if not date:
        t = (file.get("imageMediaMetadata") or {}).get("time")        # '2027:02:14 10:11:12'
        if t and re.match(r"\d{4}:\d{2}:\d{2}", t):
            date = t[:10].replace(":", "-")
    if not date:
        date = (file.get("createdTime") or "")[:10] or None
    return date, caption


def save_photo(data, dest):
    """Shrink, fix rotation, store as JPEG. Returns True on success."""
    from PIL import Image, ImageOps
    try:                                                    # optional: iPhone HEIC photos
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    import io as _io
    with Image.open(_io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im)
        im.thumbnail((MAX_PX, MAX_PX))
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.convert("RGB").save(dest, "JPEG", quality=82, optimize=True, progressive=True)
    return True


def sync_folder(key, folder_id, kind, limit=None):
    """Mirror one Drive folder into .drive-cache. Returns a list of photo records, or None on failure."""
    try:
        files = list_images(key, folder_id)
    except Exception as e:
        warn(f"Drive folder for '{kind}': {e} (keeping the previous copy). Check that the folder ID is right "
             f"and the folder is shared with 'Anyone with the link'.")
        return None
    files = [f for f in files if Path(f["name"]).suffix.lower() in IMAGE_EXT]
    if limit:
        files = files[:limit]
    manifest_path = CACHE / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    out_dir = CACHE / "images" / "drive" / kind
    records, keep = [], set()
    for f in files:
        rel = f"images/drive/{kind}/{slug(Path(f['name']).stem)}-{f['id'][:8]}.jpg"
        dest = CACHE / rel.replace("images/", "images/", 1)
        keep.add(dest.name)
        cached = manifest.get(f["id"])
        if not (cached and cached.get("modified") == f.get("modifiedTime") and dest.is_file()):
            try:
                save_photo(download(key, f["id"]), dest)
                manifest[f["id"]] = {"modified": f.get("modifiedTime"), "path": rel}
            except Exception as e:
                is_heic = f["name"].lower().endswith((".heic", ".heif"))
                why = ("iPhone HEIC photos need converting to JPG first" if is_heic
                       else "it could not be read as a picture" if "identify image" in str(e) else str(e))
                warn(f"Photo '{f['name']}' in '{kind}' was skipped: {why}.")
                continue
        date, caption = caption_and_date(f)
        records.append({"photo": rel, "file_name": f["name"], "caption": caption,
                        "description": (f.get("description") or "").strip(), "date": date})
    if out_dir.is_dir():                                    # remove photos that were deleted from Drive
        for old in out_dir.iterdir():
            if old.is_file() and old.name not in keep:
                old.unlink()
    CACHE.mkdir(exist_ok=True)
    manifest_path.write_text(json.dumps(manifest))
    return records


def safe_url(url):
    url = (url or "").strip()
    return url if re.match(r"(https?://|mailto:)", url, re.I) else None


def yes(value):
    return str(value or "").strip().lower() in {"yes", "y", "true", "1", "x", "✓"}


HEADER_ALIASES = {
    "date": "date", "category": "category", "type": "category", "title": "title", "headline": "title",
    "text": "text", "description": "text", "details": "text", "photo": "photo", "image": "photo",
    "photo file": "photo", "highlight": "highlight", "link label": "l1", "link text": "l1", "link": "l1",
    "link url": "u1", "url": "u1", "link 2 label": "l2", "link 2 text": "l2", "link 2 url": "u2",
    "deadline": "deadline", "apply by": "deadline", "last date": "deadline", "closing date": "deadline",
}


def deadline_date(value):
    """A deadline as YYYY-MM-DD ('2027-03' means the end of that month); None if empty or not understood."""
    d = norm_date(value)
    if not d:
        return None
    if len(d) == 10:
        return d
    y, m = (d + "-12").split("-")[:2]
    last = (datetime.date(int(y) + (int(m) == 12), int(m) % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return f"{y}-{int(m):02d}-{last:02d}"


def parse_news(csv_text, news_photos):
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    if not rows:
        raise RuntimeError("the sheet is empty.")
    header = [HEADER_ALIASES.get(re.sub(r"[\s_]+", " ", h.strip().lower()), "") for h in rows[0]]
    if "date" not in header or "title" not in header:
        raise RuntimeError("the first row of the sheet must contain the headings 'date' and 'title' "
                           "(see news-sheet-template.csv).")
    photo_lookup = photo_index(news_photos)
    items = []
    for n, row in enumerate(rows[1:], start=2):
        cell = {}
        for h, v in zip(header, row):
            if h and v.strip() and h not in cell:
                cell[h] = v.strip()
        if not cell:
            continue                                        # empty row
        where = f"News sheet, row {n}"
        title = cell.get("title")
        date = norm_date(cell.get("date"))
        if not title:
            warn(f"{where}: skipped because the title is empty.")
            continue
        if not date:
            warn(f"{where} ('{title}'): skipped because the date '{cell.get('date', '')}' is not understood. "
                 f"Use 2027-02-14, 2027-02 or 2027.")
            continue
        item = {"date": date, "category": cell.get("category", "News"), "title": title,
                "text": cell.get("text", ""), "highlight": yes(cell.get("highlight")), "source": "sheet"}
        p = cell.get("photo")
        if p:
            found = photo_lookup.get(p.lower()) or photo_lookup.get(Path(p.lower()).stem)
            if found:
                item["photo"], item["alt"] = found, title
            else:
                warn(f"{where} ('{title}'): the photo '{p}' was not found in the News photos folder, "
                     f"so the item is shown without a photo. Check the spelling of the file name.")
        links = []
        for lab, url in (("l1", "u1"), ("l2", "u2")):
            if cell.get(url):
                u = safe_url(cell[url])
                if u:
                    links.append({"label": cell.get(lab) or "Read more", "url": u})
                else:
                    warn(f"{where} ('{title}'): a link was ignored because it does not start with https://")
        if links:
            item["links"] = links
        if cell.get("deadline"):
            dl = deadline_date(cell["deadline"])
            if dl:
                item["deadline"] = dl
            else:
                warn(f"{where} ('{title}'): the deadline '{cell['deadline']}' was not understood and was ignored. "
                     f"Use 2027-03-15.")
        items.append(item)
    return items


PUB_HEADERS = {
    "year": "year", "type": "type", "title": "title", "authors": "authors", "author": "authors",
    "venue": "venue", "journal": "venue", "conference": "venue", "published in": "venue",
    "status": "status", "theme": "theme", "themes": "theme", "research theme": "theme", "featured": "featured", "selected": "featured", "link label": "l1", "link text": "l1", "link": "l1", "link url": "u1", "url": "u1",
    "doi": "u1", "link 2 label": "l2", "link 2 text": "l2", "link 2 url": "u2",
}
PUB_TYPE_WORDS = {"journal": "journal", "journal paper": "journal", "article": "journal",
                  "conference": "conference", "conference paper": "conference", "proceedings": "conference",
                  "report": "report", "technical report": "report", "preprint": "report"}


def parse_publications(csv_text):
    """Rows of the publications sheet -> list of dicts in the same shape as data/publications.yml."""
    rows = list(csv.reader(io.StringIO(csv_text)))
    if not rows:
        raise RuntimeError("the sheet is empty.")
    header = [PUB_HEADERS.get(re.sub(r"[\s_]+", " ", h.strip().lower()), "") for h in rows[0]]
    need = {"year", "type", "title", "authors", "venue"}
    if not need <= set(header):
        raise RuntimeError("the first row must contain the headings Year, Type, Title, Authors and Venue "
                           "(see publications-sheet-template.csv). Is this the right tab?")
    items = []
    for n, row in enumerate(rows[1:], start=2):
        cell = {}
        for h, v in zip(header, row):
            if h and v.strip() and h not in cell:
                cell[h] = v.strip()
        if not cell:
            continue
        where = f"Publications sheet, row {n}"
        title = cell.get("title", "")
        missing = [k.capitalize() for k in ("year", "type", "title", "authors", "venue") if not cell.get(k)]
        if missing:
            warn(f"{where} ('{title[:50]}'): skipped because {', '.join(missing)} is empty.")
            continue
        m = re.search(r"(19|20)\d{2}", cell["year"])
        ptype = PUB_TYPE_WORDS.get(cell["type"].strip().lower())
        if not m:
            warn(f"{where} ('{title[:50]}'): skipped because the year '{cell['year']}' is not a year such as 2026.")
            continue
        if not ptype:
            warn(f"{where} ('{title[:50]}'): skipped because the type '{cell['type']}' is not Journal, "
                 f"Conference or Report.")
            continue
        item = {"year": int(m.group(0)), "type": ptype, "title": title, "authors": cell["authors"],
                "venue": cell["venue"]}
        if cell.get("status"):
            item["status"] = cell["status"]
        if yes(cell.get("featured")):
            item["featured"] = True
        if cell.get("theme"):
            item["theme"] = cell["theme"]
        links = []
        for lab, url in (("l1", "u1"), ("l2", "u2")):
            if cell.get(url):
                u = safe_url(cell[url])
                if u:
                    links.append({"label": cell.get(lab) or "Link", "url": u})
                else:
                    warn(f"{where} ('{title[:50]}'): a link was ignored because it does not start with https://")
        if links:
            item["links"] = links
        items.append(item)
    return items


HOME_KEYS = {"hero_headline", "intro_title", "intro_text", "message_title", "message_text", "message_photo",
             "message_link_label", "message_link_url", "message_until"}


def photo_index(news_photos):
    lookup = {}
    for rec in news_photos or []:
        name = rec["file_name"].lower()
        lookup[name] = rec["photo"]
        lookup[Path(name).stem] = rec["photo"]
    return lookup


def parse_home(csv_text, news_photos):
    """The 'Home' tab: two columns, Key and Value. Returns {key: value} for the keys the site understands."""
    rows = list(csv.reader(io.StringIO(csv_text)))
    if not rows:
        raise RuntimeError("the sheet is empty.")
    out = {}
    for n, row in enumerate(rows, start=1):
        if len(row) < 2 or not row[0].strip():
            continue
        key = re.sub(r"[\s\-]+", "_", row[0].strip().lower())
        key = key.replace("notice_", "message_", 1) if key.startswith("notice_") else key     # old name still works
        value = row[1].strip()
        if key == "key":
            continue
        if key not in HOME_KEYS:
            warn(f"Home sheet, row {n}: the key '{row[0].strip()}' is not known and was ignored. Known keys: "
                 f"{', '.join(sorted(HOME_KEYS))}.")
            continue
        if value:
            out[key] = value
    if not out and not any(r and r[0].strip().lower() == "key" for r in rows):
        raise RuntimeError("the first column must contain keys such as hero_headline (see home-sheet-template.csv). "
                           "Is this the right tab?")
    if "message_until" in out:
        dl = deadline_date(out["message_until"])
        if dl:
            out["message_until"] = dl
        else:
            warn(f"Home sheet: message_until '{out['message_until']}' was not understood and was ignored. Use 2027-03-15.")
            del out["message_until"]
    if "message_link_url" in out:
        u = safe_url(out["message_link_url"])
        if u:
            out["message_link_url"] = u
        else:
            warn("Home sheet: message_link_url was ignored because it does not start with https://")
            del out["message_link_url"]
    if "message_photo" in out:
        p = out["message_photo"]
        found = photo_index(news_photos).get(p.lower()) or photo_index(news_photos).get(Path(p.lower()).stem)
        if found:
            out["message_photo"] = found
        else:
            warn(f"Home sheet: the photo '{p}' was not found in the News photos folder, so the notice has no photo.")
            del out["message_photo"]
    return out


def main():
    key = os.environ.get("DRIVE_API_KEY", "").strip()
    life = os.environ.get("DRIVE_LIFE_FOLDER_ID", "").strip()
    news_folder = os.environ.get("DRIVE_NEWS_FOLDER_ID", "").strip()
    sheet = os.environ.get("NEWS_SHEET_ID", "").strip()
    gid = os.environ.get("NEWS_SHEET_GID", "").strip()
    if not (key or sheet):
        print("Drive sync is not configured (no secrets set): skipping. See DRIVE-SETUP.md.")
        return
    CACHE.mkdir(exist_ok=True)

    news_photos = None
    if key and news_folder:
        news_photos = sync_folder(key, news_folder, "news")
        if news_photos is None:                             # failed: reuse the previous list of names
            prev = CACHE / "news_photos.json"
            news_photos = json.loads(prev.read_text()) if prev.exists() else []
        else:
            (CACHE / "news_photos.json").write_text(json.dumps(news_photos))
    if key and life:
        gallery = sync_folder(key, life, "life", MAX_LIFE_PHOTOS)
        if gallery is not None:
            (CACHE / "gallery.json").write_text(json.dumps(gallery, ensure_ascii=False))
    if sheet:
        try:
            items = parse_news(fetch_sheet_csv(sheet, gid), news_photos)
            (CACHE / "news.json").write_text(json.dumps(items, ensure_ascii=False))
        except Exception as e:
            warn(f"News sheet: {e} (keeping the previous copy).")
    home_gid = os.environ.get("HOME_SHEET_GID", "").strip()
    home_sheet = os.environ.get("HOME_SHEET_ID", "").strip() or sheet
    if home_sheet and (home_gid or os.environ.get("HOME_SHEET_ID", "").strip()):
        try:
            data = parse_home(fetch_sheet_csv(home_sheet, home_gid), news_photos)
            (CACHE / "home.json").write_text(json.dumps(data, ensure_ascii=False))
        except Exception as e:
            warn(f"Home sheet: {e} (keeping the previous copy).")

    pubs_gid = os.environ.get("PUBS_SHEET_GID", "").strip()
    pubs_sheet = os.environ.get("PUBS_SHEET_ID", "").strip() or sheet
    if pubs_sheet and (pubs_gid or os.environ.get("PUBS_SHEET_ID", "").strip()):
        try:
            items = parse_publications(fetch_sheet_csv(pubs_sheet, pubs_gid))
            (CACHE / "publications.json").write_text(json.dumps(items, ensure_ascii=False))
        except Exception as e:
            warn(f"Publications sheet: {e} (keeping the previous copy).")

    def count(name):
        p = CACHE / name
        return len(json.loads(p.read_text())) if p.exists() else 0
    print(f"Drive sync finished: {count('gallery.json')} gallery photos, {count('news.json')} news rows, "
          f"{count('publications.json')} publications, {count('home.json')} home settings, "
          f"{len(warnings)} warnings.")


if __name__ == "__main__":
    main()
