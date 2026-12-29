# photo-namer

**Free and open-source AI looks at your photos and videos, and suggests meaningful names for them.** It runs on your own
computer, with no paid service, no account and no upload:

```text
psn00012.jpg  ->  2003-06-12~_Grand-Canyon~_desert-rocks.jpg
```

A name is `DATE_PLACE_DESCRIPTION`, plus any real words from the old name. A `~` marks a date or place taken from a file or folder name
instead of the camera. `_002` separates files that would share a name.

## Free and open-source AI

| Job | Tool | Licence |
|---|---|---|
| Look at each picture and suggest a description | [Qwen3-VL 2B](https://github.com/QwenLM/Qwen3-VL), an open vision model | Apache 2.0 |
| Run the model on your computer | [Ollama](https://github.com/ollama/ollama) | MIT |
| Make previews, and stills from videos | [FFmpeg](https://ffmpeg.org) | LGPL or GPL, depending on the build |
| Read dates and GPS, and find the nearest town offline | [ExifTool](https://exiftool.org) | GPL or Artistic |
| Put the names together, copy and check | this project, in [Blood](https://github.com/anomalyco/blood) | MIT |

- **The AI gives ideas; you decide.** Its suggestions go into `review.csv`, where you can change any name before a file is
  copied.
- **The AI only describes what it sees.** Dates and places come from the camera or your folder names, never from a guess by
  the model. It is asked not to name people or places.
- **You can change the model.** Set `model` in `config.toml` to another Ollama model that can see pictures, and compare the
  names on a small folder.

## What a name contains

- **Folders:** dated folders in the output start with an ISO date, so they sort by date: `12Jun3_GrandCanyon` becomes
  `2003-06-12_GrandCanyon`. Undated folders keep their names. Your own folders are not renamed.
- **Date:** the camera's date, or else a date in the file or folder name (`12Jun3`, `5apr98`, `2014-08-16`).
- **Place:** the town nearest the GPS position, looked up offline, or else a folder word you listed in `places.tsv`.
- **Description:** 2 to 4 words suggested by the local AI model. Expect some wrong ones, so check them.
- **Old words:** real words in the old name are kept at the end, so `signs_of_spring.jpg` ends in `_signs-of-spring`.
  Camera names such as `psn00012` are dropped.

## Your originals

- `scan`, `suggest`, `apply` and `verify` only read them. `apply` makes copies and never replaces a file.
- Every copy is compared with its original, byte for byte.
- `retire --yes` moves originals with a proven copy to another folder, and `undo` moves them back.
- There is no delete command. When you are satisfied, delete the retired folder yourself.

## Install

| Needs | Windows | macOS | Linux |
|---|---|---|---|
| [Blood](https://github.com/anomalyco/blood) 0.0.25 | see its README | see its README | see its README |
| [ExifTool](https://exiftool.org) 12.78 or newer | `winget install OliverBetz.ExifTool` | `brew install exiftool` | your package manager, or exiftool.org |
| [FFmpeg](https://ffmpeg.org) | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | your package manager |
| [Ollama](https://ollama.com) | `winget install Ollama.Ollama` | `brew install ollama` | see ollama.com |

`curl` is also needed; all three systems normally include it. Then:

```sh
ollama pull qwen3-vl:2b-instruct
blood build photo_namer.main -o photo-namer      # photo-namer.exe on Windows
```

Blood is pre-alpha and its Windows version is experimental. This project has only been run on Windows 11.

## Use

Copy `config.example.toml` to `config.toml` and edit it. Try a small folder first.

1. `photo-namer doctor` checks the programs above.
2. `photo-namer scan` reads dates, places and duplicates, and writes `places.tsv` in the work folder.
   Remove the `#` in front of each suggestion that is right, and add your own lines.
3. `photo-namer folders` lists the new folder names in `folders.csv`, if you want to see them first.
   `photo-namer suggest` then writes `review.csv`. Check the `new_folder` and `new_name` columns and change any you
   like, keeping the extension. Save it as CSV with commas.
4. `photo-namer apply` makes the renamed copies, one batch at a time.
5. `photo-namer verify` compares every copy with its original.
6. `photo-namer retire` lists the originals that could be moved; `--yes` moves them.

Exact duplicates get one copy; `review.csv` lists the others under `same_as`. To redo the names after
changing `places.tsv`, move `review.csv` away and run `suggest` again. Descriptions are remembered.

`scan`, `suggest` and `apply` can be interrupted: run the same command again to carry on. Describing takes longest, about
12 seconds a picture on a 4 GB graphics card.

## Follow along in a Google Sheet (optional)

Google Sheets and Google Drive are not open source. Nothing else here needs them.

Only tried on Windows, with Google Drive for desktop, Python 3 and [clasp](https://github.com/google/clasp). `suggest`
saves each finished row in `review-live.csv`; `sheet/feed.py` passes new rows to a Google Drive folder, and the script in
`sheet/script` adds them to a sheet every 10 minutes, with a link to each original. Rows already there are never changed, so
you can sort and edit.

1. Turn on the [Apps Script API](https://script.google.com/home/usersettings) and run `clasp login` with the account
   that holds the photos.
2. Make a folder in Google Drive and put its ID (the end of its web address) in `sheet/script/FeedFolder.js`:
   `const FEED_FOLDER_ID = 'the folder ID';`
3. In `sheet/script`, run `clasp create-script --type sheets --title "Photo names" --rootDir .`. This replaces
   `appsscript.json`, so run `git checkout -- appsscript.json`, then `clasp push --force`.
4. Run `python sheet/feed.py WORK_FOLDER SOURCE_FOLDER FEED_FOLDER --every 10`, and leave it running.
5. In the sheet, choose **Photo names > Start automatic updates** and give permission.

Edits in the sheet do not reach `review.csv` by themselves yet; copy them there before `apply`.

## Privacy

- Pictures go only to the Ollama address in `config.toml`, which must be this computer unless you set `allow_remote`.
- Place lookup is offline.
- The Google Sheet steps send file names, folder names, dates, places and descriptions to your Google account.
- `config.toml`, `places.tsv`, the lists, logs and photos can reveal personal details. `.gitignore` leaves them out; check
  `git status` before you share a copy.

## Limits

- A name like `020917` is read as YYMMDD. A folder like `SEP15` is ignored: 15 could be a day or a year.
- `flags` in `review.csv` marks camera dates that disagree with the folder date, or fall on 1 January, which many
  cameras report when their clock was never set.
- Some cameras store video times in local time and others in UTC, so a video filmed near midnight can be a day off.
- Descriptions of videos come from three frames.
- Files with unknown extensions are left alone and listed in `skipped.txt`.
- If your output folder is synced to a cloud, wait for the upload to finish before `retire --yes`.

## Credits

Place lookup uses ExifTool's copy of [GeoNames](https://www.geonames.org) data (CC BY). The steps were inspired by
[renaim](https://github.com/tomdyson/renaim) and the name format by [NameForge](https://github.com/frontmesh/nameforge);
no code was copied. MIT license.
