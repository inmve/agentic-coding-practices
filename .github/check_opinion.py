"""Check an opinion added by a pull request. It is never merged here: a person reads every opinion and merges it.

A pull request that touches anything outside opinions/ is not an opinion and is left alone.
Run locally on a file: python3 .github/check_opinion.py --file opinions/planning-and-prototyping/abcd1234.md
"""
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = re.compile(r"^opinions/([a-z0-9-]+)/[a-f0-9]{8}\.md$")
# the list's code is the reader's tier list as one base62 number, the same as in a shared link; it may be empty
# the code may carry the tiers of the practices added from nearby lists after «-», and the week the list was made after «_»
FILE = re.compile(r"\A---\nlist: ([a-z0-9-]+)\ntiers: ((?:[1-9a-zA-Z][0-9a-zA-Z]*)?(?:-[1-9a-zA-Z][0-9a-zA-Z]*)?(?:_[0-9a-zA-Z]+)?)\n---\n(.+)\Z", re.S)
MAX_TEXT = 1500
MAX_BYTES = 6000


def list_slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace("&", " and ")).strip("-")


def known_lists():
    """The addresses of the tier lists, the same as on the site."""
    meta = json.loads((ROOT / "data/entries.json").read_text(encoding="utf-8"))["meta"]
    titles = [s["title"]["en"] for s in meta["stages"]] + [g["title"]["en"] for g in meta["groups"]] + ["Approaches"]
    fun_file = ROOT / "data/fun-lists.json"
    if fun_file.exists():
        titles += [fun["title"]["en"] for fun in json.loads(fun_file.read_text(encoding="utf-8"))["lists"]]
    return {list_slug(title) for title in titles}


def problems(path, raw):
    """Everything wrong with one opinion file; an empty list means it is fine to read."""
    place = PATH.match(path)
    if not place:
        return [f"the file must be opinions/<list>/<8 hex characters>.md, not {path}"]
    if place.group(1) not in known_lists():
        return [f"there is no tier list called {place.group(1)}"]
    if len(raw.encode("utf-8")) > MAX_BYTES:
        return ["the file is larger than an opinion can be"]
    match = FILE.match(raw.replace("\r\n", "\n"))
    if not match:
        return ["the file must start with the three lines list:, tiers: and --- between two --- lines, then the text"]
    found = []
    if match.group(1) != place.group(1):
        found.append(f"list: says {match.group(1)}, but the file is in opinions/{place.group(1)}/")
    text = match.group(3).strip()
    if not text:
        found.append("the text is empty")
    elif len(text) > MAX_TEXT:
        found.append(f"the text is longer than {MAX_TEXT} characters")
    return found


def gh(*args):
    return subprocess.run(["gh", *args], check=True, text=True, capture_output=True).stdout


def main():
    if "--file" in sys.argv:
        path = sys.argv[sys.argv.index("--file") + 1]
        found = problems(path, (ROOT / path).read_text(encoding="utf-8"))
        print("fine" if not found else "rejected: " + "; ".join(found))
        sys.exit(1 if found else 0)
    repo, number = os.environ["GITHUB_REPOSITORY"], os.environ["PR_NUMBER"]
    files = json.loads(gh("api", f"repos/{repo}/pulls/{number}/files", "--paginate"))
    if any(not f["filename"].startswith("opinions/") for f in files):
        print("not an opinion: left for a person")
        return
    if len(files) != 1 or files[0]["status"] != "added":
        found = ["an opinion pull request adds exactly one new file"]
    elif not PATH.match(files[0]["filename"]):
        found = problems(files[0]["filename"], "")  # the path is checked before anything is fetched
    else:
        path = files[0]["filename"]
        raw = gh("api", f"repos/{os.environ['HEAD_REPO']}/contents/{path}?ref={os.environ['HEAD_SHA']}",
                 "-H", "Accept: application/vnd.github.raw")
        found = problems(path, raw)
    if found:
        gh("pr", "comment", number, "--repo", repo, "--body",
           "Thanks for writing. This file could not be accepted:\n\n" + "\n".join(f"- {p}" for p in found))
        sys.exit(1)
    gh("pr", "comment", number, "--repo", repo, "--body",
       "Thanks for writing. The file is in order; it appears under the tier list once it is read and merged. "
       "The site shows no name, only the text, the day and a link to the file.")
    print("fine, waits for a person")


if __name__ == "__main__":
    main()
