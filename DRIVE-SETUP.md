# One-time setup: photos and news from Google Drive / Google Sheets

After this, lab members add news in a Google Sheet and photos in Google Drive folders, and the website picks them up
automatically (every 6 hours, or immediately when you press "Run workflow"). Nobody needs GitHub for daily updates.
Allow about 30 minutes for the setup.

What you will create:

| Thing | Name suggestion | Purpose |
|---|---|---|
| Drive folder | GDCL Life in the lab | Gallery photos and the "Life in the lab" strip |
| Drive folder | GDCL News photos | Pictures used by news items |
| Google Sheet | GDCL news | One row per news item, event or announcement |
| Google API key | gdcl-website | Lets the website read the folders (read only) |
| 4 GitHub secrets | | Store the IDs and the key |

## Part A: Drive folders and the sheet

1. In Google Drive create the folder **GDCL Life in the lab**. Right-click it, **Share**, set **General access** to
   **Anyone with the link** with role **Viewer**. Add your lab members under "Add people" as **Editors**.
2. Open the folder. In the browser address bar the folder ID is the long text after `folders/`, for example
   `https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQr` gives the ID `1AbCdEfGhIjKlMnOpQr`. Write it down.
3. Repeat steps 1 and 2 for a second folder, **GDCL News photos**.
4. Create a new Google Sheet called **GDCL news**. Use **File > Import > Upload**, choose `news-sheet-template.csv`
   from this repository, and select "Replace spreadsheet". It puts the column headings in row 1:
   `Date, Category, Title, Text, Photo, Link label, Link URL, Highlight`.
5. Select column A (Date), then **Format > Number > Plain text**, so dates stay exactly as typed (2027-02-14).
6. **Share** the sheet the same way: General access **Anyone with the link, Viewer**, lab members as **Editors**.
7. The sheet ID is the long text between `/d/` and `/edit` in its address. Write it down.

Everything in these folders and the sheet can be seen by anyone who has the link, so only put material there that you
want to be public.

## Part B: a Google API key (read only)

8. Go to https://console.cloud.google.com and sign in. Create a new project named **gdcl-website**.
9. Open **APIs & Services > Library**, search for **Google Drive API**, and click **Enable**.
10. Open **APIs & Services > Credentials > Create credentials > API key**. Copy the key.
11. Click the new key, then under **API restrictions** choose **Restrict key**, tick **Google Drive API**, and save.
    Leave "Application restrictions" as None (GitHub's computers have changing addresses).

## Part C: tell GitHub (four secrets)

12. In the repository open **Settings > Secrets and variables > Actions > New repository secret**. Create these four,
    with exactly these names:

| Name | Value |
|---|---|
| `DRIVE_API_KEY` | the API key from step 10 |
| `DRIVE_LIFE_FOLDER_ID` | folder ID of "GDCL Life in the lab" |
| `DRIVE_NEWS_FOLDER_ID` | folder ID of "GDCL News photos" |
| `NEWS_SHEET_ID` | sheet ID of "GDCL news" |

13. Open the **Actions** tab, click **Build and publish the website**, then **Run workflow**.
14. When it finishes, open the run, then the step **Pull photos and news from Google Drive / Sheets**. The last line
    should read like `Drive sync finished: 12 gallery photos, 8 news rows, 0 warnings.`

Yellow warnings on the run page name any problem row or photo, for example a date that was not understood.

## Part D (optional): publications in the same Google Sheet

Papers can be kept in a second tab of the same Google Sheet, so lab members add them just like news.

1. In the Google Sheet click the **+** at the bottom left to add a tab and rename it **Publications**. Keep the News tab
   as the first tab.
2. In row 1 of the new tab type these headings, exactly (or paste `publications-sheet-template.csv`):
   `Year, Type, Title, Authors, Venue, Status, Link label, Link URL, Link 2 label, Link 2 URL`
3. One paper per row. **Type** must be Journal, Conference or Report. **Status** is optional (Submitted or Accepted
   shows a small badge; leave it empty once the paper is published). Links are optional.
4. Find the tab's number: click the Publications tab and look at the address bar, which ends in `#gid=123456789`.
   The digits after `gid=` are the tab number.
5. In GitHub add one more secret (**Settings > Secrets and variables > Actions**): name `PUBS_SHEET_GID`, value the digits.
6. Run the workflow. The last line of the sync step now also says `N publications`.

The order and the counters on the Publications page are automatic (newest year first). Papers already in
`data/publications.yml` stay on the site, so once you have copied them into the sheet, empty that file (replace it with the
`publications.yml` supplied) so nothing shows twice.

If the publications live in a separate spreadsheet, also add the secret `PUBS_SHEET_ID` with that spreadsheet's ID.

## Part E (optional): home page text, vacancy bar and featured papers

**Home tab (for the PI).** Add a tab called **Home** with two columns, Key and Value (paste `home-sheet-template.csv`).
Fill in only what you want to change. Keys: `hero_headline` (big headline), `intro_title` and `intro_text` (the
introduction), and a note from the PI (recent lab highlights): `message_title`, `message_text`, `message_photo` (file name from the News photos folder),
`message_link_label`, `message_link_url` and `message_until` (the note disappears after this date, for example 2027-01-15).
Empty values keep the default text. Then add the secret `HOME_SHEET_GID` (the digits after `gid=` of that tab).
Tip: protect this tab (Data > Protect sheets and ranges) so only the PI can edit it.

**Vacancy bar.** In the News tab add a column **Deadline** (for example 2027-01-15). A row with Category `Open position`
and a deadline in the future appears in a slim bar above the menu, linking to that item on the News page. It disappears
by itself after the deadline.

**Research theme of a paper.** In the Publications tab add a column **Theme** and type one or more of `hvdc-grids`, `mmc`, `interaction-stability`, `wide-area-simulation` (separated by commas). The paper is then listed on that research theme page. Papers without a theme only appear on the Publications page.

**Featured papers.** In the Publications tab add a column **Featured** and type `yes` for up to three papers to show on the
home page. If none are marked, the three newest published papers are shown.

## If something does not work

| What you see | Meaning and fix |
|---|---|
| "Drive sync is not configured" | The secrets are missing or misspelled. Check step 12. |
| "HTTP 403 ... has not been used in project" | Drive API is not enabled (step 9). Wait a few minutes after enabling. |
| "HTTP 403 ... API key not valid" or "referer" | The key is wrong or restricted to the wrong API (steps 10, 11). |
| "HTTP 404" for a folder | The folder ID is wrong, or the folder is not shared with Anyone with the link. |
| "the sheet is not shared" | Share the sheet with Anyone with the link, Viewer (step 6). |
| A photo is missing | iPhone HEIC photos may need converting to JPG. Check the yellow warnings. |
| A publication row is missing | The warning names the row: a missing Year/Title/Authors/Venue, or a Type that is not Journal, Conference or Report. |
| A news row is missing | The row had no title, or a date that was not understood. The warning names the row number. |

## Good to know

- If Google cannot be reached, the website keeps showing the last good copy; it does not break.
- Photos are shrunk automatically. The gallery keeps the newest 60 photos from the Drive folder.
- To switch the sync off, delete the four secrets. News in `data/news.yml` and photos in `images/` keep working.
- GitHub pauses scheduled runs after 60 days without any activity in the repository. Any commit, or pressing "Run
  workflow", restarts them.
- The API key can only read what is shared publicly, and it is restricted to the Drive API. If it ever leaks, delete it
  in Google Cloud and create a new one.
