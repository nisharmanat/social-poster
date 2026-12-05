#!/usr/bin/env python3
"""Turns the render output (manifest.json) into out/posts.json: which images go in each
feed post, in order, and the caption for each. The posting step reads posts.json.

Usage: gurbanihome/plan_posts.py <out-dir>
"""
import json
import sys
from datetime import date
from pathlib import Path

# Most pages in the Hukamnama post (Instagram's API allows 10 per carousel):
# Gurbani pages first, then Punjabi, then English.
# On long days the last Punjabi or English pages are left out.
# The app's render mode uses the same limit (CardRenderMode.maxPages).
MAX_HUKAMNAMA_PAGES = 10  # Instagram API carousel limit

QUOTE_HASHTAGS = "#Gurbani #Waheguru #Sikhi #DailyGurbani"

HUKAMNAMA_FIXED_TAGS = ["#Hukamnama", "#HarmandirSahib"]
HUKAMNAMA_ROTATING_TAGS = [
    "#Gurbani", "#Waheguru", "#Sikhi", "#GoldenTemple", "#DarbarSahib", "#Amritsar",
    "#GuruGranthSahib", "#DailyHukamnama", "#Mukhwak", "#Sikh", "#Gurmukhi", "#Sikhism",
]
ROTATING_PER_DAY = 3


def long_date(day: date) -> str:
    return f"{day.day} {day.strftime('%B %Y')}"


def rotating_tags(day: date) -> list[str]:
    pool = HUKAMNAMA_ROTATING_TAGS
    start = (day.toordinal() * ROTATING_PER_DAY) % len(pool)
    return [pool[(start + i) % len(pool)] for i in range(ROTATING_PER_DAY)]


def quote_post(q: dict) -> dict:
    caption = "\n".join([
        q["gurmukhi"].strip(),
        q["sourceLine"].strip(),
        "",
        "Daily Gurbani from the Gurbani Home app",
        "",
        QUOTE_HASHTAGS,
    ])
    return {"images": [q["file"]], "caption": caption}


def hukamnama_post(h: dict, day: date) -> dict:
    pages = h.get("gurbani", []) + h.get("punjabi", []) + h.get("english", [])
    images = pages[:MAX_HUKAMNAMA_PAGES]
    lines = [f"Today's Hukamnama from Sachkhand Sri Harmandir Sahib, {long_date(day)}"]
    if h.get("heading"):
        lines.append(h["heading"].strip())
    if h.get("ang"):
        lines.append(f"Ang {h['ang']}")
    lines += ["", " ".join(HUKAMNAMA_FIXED_TAGS + rotating_tags(day))]
    # The app stops at the same limit itself (so the source line lands on the last page kept)
    # and reports what it left out.
    left_out = h.get("pagesLeftOut", 0) + len(pages) - len(images)
    return {"images": images, "caption": "\n".join(lines), "pagesLeftOut": left_out}


def main() -> None:
    out = Path(sys.argv[1])
    manifest = json.loads((out / "manifest.json").read_text())
    day = date.fromisoformat(manifest["day"])
    posts = {"day": manifest["day"], "quote": None, "hukamnama": None, "notes": []}

    if manifest.get("quote"):
        posts["quote"] = quote_post(manifest["quote"])

    h = manifest.get("hukamnama")
    if h and h.get("status") == "ok":
        posts["hukamnama"] = hukamnama_post(h, day)
    elif h:
        posts["notes"].append(f"Hukamnama {h.get('status')}: no Hukamnama post today.")

    posts["notes"] += manifest.get("errors", [])
    (out / "posts.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(posts, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
