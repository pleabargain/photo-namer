"""Sends finished rows of review-live.csv to a synced Google Drive folder, for the script in a sheet.

usage: python feed.py WORK_FOLDER SOURCE_FOLDER FEED_FOLDER [--every MINUTES]

Works on Windows with Google Drive for desktop, which tells each file's Drive ID. It only reads
the photos' IDs, never their contents, and it never changes a photo.
"""
import csv, io, json, os, re, sys, time

HEADER = ["open", "date", "approximate", "place", "description", "new_folder", "new_name", "old_file", "same_as", "notes", "file_modified"]
ROWS_PER_PART = 2000


def drive_id(path):
    try:
        with open(path + ":user.drive.id", encoding="utf-8") as f:
            found = f.read().strip()
        return found if re.fullmatch(r"[A-Za-z0-9_-]{10,100}", found) else ""
    except OSError:
        return ""


def finished_rows(path):
    """Every complete line; one still being written is left for next time."""
    with open(path, "rb") as f:
        data = f.read()
    text = data[: data.rfind(b"\n") + 1].decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text, newline="")))


def sheet_row(row, source):
    named = re.match(r"(\d{4}(?:-\d\d){0,2}|undated)(~?)_([^_]*)_", row["new_name"])
    date, about, place = named.groups() if named else ("", "", "")
    marks = [w for w, on in (("date", about), ("place", place.endswith("~"))) if on]
    return [drive_id(os.path.join(source, *row["file"].split("/"))), "" if date == "undated" else date, " and ".join(marks),
            "" if place == "unknown-place" else place.rstrip("~"), row["description"], row["new_folder"], row["new_name"],
            row["file"], row["same_as"], row["flags"], row["file_modified"]]


def send(work, source, feed):
    live = os.path.join(work, "review-live.csv")
    if not os.path.exists(live):
        return 0
    os.makedirs(feed, exist_ok=True)
    log = os.path.join(work, "sheet-sent.jsonl")
    sent, part = set(), 0
    if os.path.exists(log):
        for line in open(log, encoding="utf-8"):
            done = json.loads(line)
            sent.update(done["files"])
            part = done["part"]
    todo = [r for r in finished_rows(live) if r["file"] not in sent]
    for at in range(0, len(todo), ROWS_PER_PART):
        rows = todo[at: at + ROWS_PER_PART]
        part += 1
        name = os.path.join(feed, f"part-{part:05}.json")
        with open(name + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"header": HEADER, "rows": [sheet_row(r, source) for r in rows]}, f, ensure_ascii=False)
        os.replace(name + ".tmp", name)
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"part": part, "files": [r["file"] for r in rows]}) + "\n")
    return len(todo)


def main():
    args = sys.argv[1:]
    every = 0.0
    if "--every" in args:
        at = args.index("--every")
        every = float(args[at + 1])
        del args[at: at + 2]
    if len(args) != 3:
        sys.exit(__doc__)
    while True:
        try:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), "sent", send(*args), "rows", flush=True)
        except (OSError, ValueError, KeyError) as e:
            print(time.strftime("%Y-%m-%d %H:%M:%S"), "will try again:", repr(e), flush=True)
            if not every:
                sys.exit(1)
        if not every:
            break
        time.sleep(every * 60)


if __name__ == "__main__":
    main()
