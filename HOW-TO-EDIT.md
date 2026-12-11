# How to edit the GDCL website (no web-design experience needed)

Everything you change is plain text in the **`data/`** folder, plus photos in **`images/`**.
After you save a change on GitHub, the website updates by itself in about 1 to 2 minutes.

| I want to... | Edit this file | Photos go in |
|---|---|---|
| Add news / a lab event / an open position | `data/news.yml` | `images/news/` |
| Show something in the home-page slideshow | `data/news.yml` (add `highlight: true`) | `images/news/` |
| Add a publication | `data/publications.yml` | |
| Add or edit a team member or their profile links | `data/team.yml` | `images/team/` |
| Use real lab photos in the research themes | `data/research.yml` | `images/lab/` |
| Use real photos on the home page blocks | `data/home.yml` | `images/lab/` |
| Add a collaborator, university, company or funder | `data/collaborations.yml` | `images/partners/` (logos, optional) |
| Add photos to the gallery ("Life in the lab") | `data/gallery.yml` | `images/gallery/` |
| Add alumni | `data/team.yml` (the "Alumni" group at the bottom) | |
| Change menu, emails, address, form links | `data/site.yml` | |

## The basic steps (the same every time)

1. On github.com open your repository, then the file (for example `data/news.yml`).
2. Click the **pencil icon** (Edit this file).
3. Copy one existing entry, paste it, and change the words. The comment lines at the top of each file (they start with `#`) show a template.
4. Click **Commit changes** (green button), then **Commit changes** again.
5. Wait 1-2 minutes, then refresh the website.

**Check it worked:** open the **Actions** tab. A green tick means the site is live; a red cross means there is a typing mistake. Click the red run, then **build**, and read the message: it names the file and the entry to fix. Your live site stays as it was until you fix it, so nothing breaks for visitors.

## Rules for the text files (YAML)

- Keep the **indentation (spaces)** exactly as in the examples. Never use the Tab key.
- Keep a **space after each colon**: `title: My title`.
- If your text contains a colon, wrap it in double quotes: `title: "Workshop: day one"`.
- A line starting with `#` is a comment and is ignored.

## Add a news item with a photo

1. Open the `images/news` folder on GitHub, click **Add file > Upload files**, drag your photo in and commit. Use a simple name without spaces, e.g. `2027-02-workshop.jpg`. Phone photos are fine; the site shrinks them and fixes sideways ones. (iPhone HEIC photos must be saved as JPG first.)
2. Edit `data/news.yml` and paste a new block at the top:

```yaml
- date: 2027-02-14
  category: Event
  title: Workshop on HVDC grids at IIT Indore
  text: Our lab hosted a two-day workshop with partners from KU Leuven.
  highlight: true
  photo: images/news/2027-02-workshop.jpg
  alt: Participants of the workshop in the seminar hall
```

It now appears on the **News page** and (because of `highlight: true`) in the **home-page slideshow**. You typed it once. The slideshow shows the newest highlighted items (up to 6; change `home_slides` in `site.yml`). Remove `highlight: true` if you want it on the News page only.

Dates can be `2027-02-14`, `2027-02` or `2027`. File names are case sensitive: `IMG_1.JPG` is not `img_1.jpg`.

## News and photos from Google Drive and a Google Sheet

Lab members can add news (one row per item in a Google Sheet) and photos (Drive folders) without GitHub. The one-time
setup is in **DRIVE-SETUP.md**, and the instructions for lab members are in **CONTRIBUTOR-GUIDE.md**. Items from the
sheet are merged with the ones in `data/news.yml`, so both ways work together.

## Real lab photos instead of the illustrations

Upload the photo to `images/lab/`, then in `data/research.yml` remove the `#` in front of the `photo:` lines of that theme and put your file name:

```yaml
    photo: images/lab/mmc-prototype.jpg
    photo_alt: Laboratory-scale MMC prototype on the test bench
    focus: "50% 40%"     # optional: which part of the photo stays visible when cropped
```

The same photo is used on the Research page and on the home-page tiles. Themes without a `photo` keep their illustration, so you can switch one theme at a time. The home-page blocks work the same way in `data/home.yml`.

## Collaborations and funding

`data/collaborations.yml` has three groups (Indian institutes, International universities, Industry and funding agencies). Copy a block inside a group and edit it; only `name` is required (`place`, `note`, `url` and `logo` are optional). The same list feeds the **Collaborations** page, the strip on the home page and the chips on the About page. Please check the entries I pre-filled from your existing pages and add the other IITs and international universities you work with.

## Photo gallery ("Life in the lab")

Upload photos to `images/gallery/`, then add a block for each in `data/gallery.yml` (the template is in the file). The **Gallery** menu item and page appear automatically once there is at least one photo. The newest 6 photos also show on the home page, and clicking a photo enlarges it.

## Alumni

At the bottom of `data/team.yml` there is an empty **Alumni** group. Add people (`name`, `year`, `detail` such as "M.Tech 2024-2026, now at ...") and the section appears on the Team page.

## Team profiles

In `data/team.yml`, add any of these lines under a person. Only the ones you fill in are shown:
`linkedin`, `scholar` (Google Scholar), `orcid`, `researchgate`, `github`, `website`, `email`, and `photo`.
The principal investigator's links are under `links:` at the top. Suggested priorities for researchers: **LinkedIn and Google Scholar**, then **ORCID** (a permanent ID that avoids name mix-ups; free at orcid.org), then ResearchGate and GitHub for those who share code.

## Changing the web address

Option A (free, quick): rename the GitHub organisation to something short (Settings of the organisation > Rename), for example `gdcl-iiti`, and rename the repository to `gdcl-iiti.github.io`. The site is then at `https://gdcl-iiti.github.io/`. Old links stop working, and the Pages setting may need to be checked afterwards.
Option B (best for a lab website): ask the IIT Indore IT office for an institute address such as `gdcl.iiti.ac.in`. They create a DNS record pointing to GitHub; then in the repository go to Settings > Pages > Custom domain and enter it. Add a file named `CNAME` containing that address to the repository so it is kept.
After either change, update `url:` in `data/site.yml`.

## One-time setup (done once, when this version is first uploaded)

1. In the repository go to **Settings > Pages**. Under **Build and deployment > Source** choose **GitHub Actions**.
2. Upload the contents of the ZIP (see the reply that came with it), commit, and check the **Actions** tab for a green tick.

## Good habits

- Add a short `alt:` / `photo_alt:` description to photos.
- Ask people before publishing their photo, and only upload partner logos you have permission to use.
- Fonts are stored in the `fonts/` folder, so the site does not depend on Google.
- GitHub keeps the full history: any edit can be undone from the file's **History**.

## New pages and sections (home redesign)

| What | Where to edit |
|---|---|
| Home headline, introduction, "Inside the lab" text | `data/home.yml` (or the **Home** tab of the Google Sheet, see DRIVE-SETUP.md Part E) |
| "A note from the PI" box on the home page | **Home** tab of the Google Sheet (`message_*` keys) |
| Open-positions bar at the top | **Deadline** column of the News tab (Category: Open position) |
| Facilities page (hardware, tools, computing) | `data/facilities.yml` |
| Text of each research theme page | `data/themes/<theme>.md` (plain text, `## Heading` and `- ` bullets) |
| Which papers appear on a theme page | **Theme** column of the Publications tab |
| Papers shown on the home page | **Featured** column of the Publications tab (`yes`) |
| Partner logos | upload to `images/partners/`, named like the partner: `iit-bombay.png` |
