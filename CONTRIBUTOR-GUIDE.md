# Adding news and photos to the lab website (for lab members)

You do not need GitHub. You use Google Drive and one Google Sheet. The website updates by itself within about 6 hours
(ask the website administrator to press "Run workflow" if it is urgent).

Before you add a photo, make sure the people in it are happy to appear on the public website, and never add anything
private. Everything in these folders and the sheet becomes public.

## 1. Photos for "Life in the lab"

Drop photos into the Drive folder **GDCL Life in the lab**. Phone photos are fine; they are shrunk automatically.

**Caption and date: put them in the file name**, like this:

`2027-02-14 Workshop on HVDC at IIT Indore.jpg`

- The part before the first space is the date: `2027-02-14`, or `2027-02`, or `2027`.
- The rest is the caption shown under the photo.
- If you leave the name as it came from the camera (`IMG_1234.jpg`), the photo still appears, with the date the photo
  was taken and no caption.

**Longer description (optional):** in Drive, right-click the photo, choose **File information > Details**, and type
text in **Description**. It shows when someone clicks the photo to enlarge it.

To remove a photo, delete it from the folder; it disappears from the website at the next update.

## 2. News, events and announcements: the "GDCL news" sheet

Add **one row per item**. Columns:

| Column | What to write | Required |
|---|---|---|
| Date | `2027-02-14`, or `2027-02`, or `2027` | yes |
| Category | For example `Event`, `Achievement`, `Paper`, `Project`, `Open position` | no (default: News) |
| Title | A short headline | yes |
| Text | One or two sentences | no |
| Photo | The **file name** of a picture in the Drive folder **GDCL News photos**, e.g. `workshop.jpg` | no |
| Link label | Words for a link button, e.g. `Programme` or `Apply` | no |
| Link URL | The full address, starting with `https://` | no |
| Highlight | Write `yes` to also show it in the home-page slideshow "Lab events and recent highlights" | no |

Example row:

| Date | Category | Title | Text | Photo | Link label | Link URL | Highlight |
|---|---|---|---|---|---|---|---|
| 2027-02-14 | Event | HVDC workshop at IIT Indore | Two-day workshop with partners from KU Leuven. | workshop.jpg | Programme | https://example.org/programme | yes |

Steps for an item with a photo:
1. Upload the photo to **GDCL News photos**.
2. Add the row and type the photo's file name in the **Photo** column (spelling and the ending, such as `.jpg`, must match;
   capital letters do not matter).

Notes:
- To correct an item, edit its row. To remove it, delete the row.
- Open positions and announcements are simply rows with the category `Open position`, plus a link to the advertisement
  or the application form.
- A row with no title, or a date that cannot be understood, is skipped. The website administrator can see which row
  and why on the Actions page.
- Newest items appear first, whatever their order in the sheet.
