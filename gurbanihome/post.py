#!/usr/bin/env python3
"""Posts the day's Gurbani Home cards to Instagram and the Gurbani Home Facebook Page.

Usage:
  post.py done  <day-dir> <what>                    exit 0 if already posted everywhere
  post.py stage <out-dir> <day-dir> <what>          copy images to post; exit 1 if nothing to post
  post.py post  <out-dir> <day-dir> <base-url> <what>

<what> is quote, hukamnama or all. <day-dir> is the day's folder on the cards branch; what got
posted is recorded there as posted-<kind>.json, so a rerun never posts the same thing twice.
Needs FB_PAGE_TOKEN, FB_PAGE_ID and IG_USER_ID in the environment.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

GRAPH = "https://graph.facebook.com/v21.0"
PLATFORMS = ["instagram", "facebook"]


def kinds(what: str) -> list[str]:
    return ["quote", "hukamnama"] if what == "all" else [what]


def marker(day_dir: Path, kind: str) -> dict:
    f = day_dir / f"posted-{kind}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def is_done(day_dir: Path, kind: str) -> bool:
    return all(p in marker(day_dir, kind) for p in PLATFORMS)


def load_posts(out: Path) -> dict:
    return json.loads((out / "posts.json").read_text())


# Graph API

def call(path: str, params: dict, method: str = "POST") -> dict:
    params = {**params, "access_token": os.environ["FB_PAGE_TOKEN"]}
    body = urlencode(params)
    req = Request(f"{GRAPH}/{path}?{body}") if method == "GET" else Request(f"{GRAPH}/{path}", data=body.encode())
    try:
        with urlopen(req, timeout=90) as r:
            return json.load(r)
    except HTTPError as e:
        raise RuntimeError(f"{path.split('/')[-1]}: HTTP {e.code} {e.read().decode(errors='replace')[:400]}") from None


def wait_ready(container: str) -> None:
    for _ in range(45):
        status = call(container, {"fields": "status_code"}, "GET").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container {container}: {status}")
        time.sleep(2)
    raise RuntimeError(f"Instagram container {container} not ready after 90 seconds")


def post_instagram(urls: list[str], caption: str) -> str:
    ig = os.environ["IG_USER_ID"]
    if len(urls) == 1:
        container = call(f"{ig}/media", {"image_url": urls[0], "caption": caption})["id"]
    else:
        children = [call(f"{ig}/media", {"image_url": u, "is_carousel_item": "true"})["id"] for u in urls]
        for child in children:
            wait_ready(child)
        container = call(f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(children),
                                         "caption": caption})["id"]
    wait_ready(container)
    return call(f"{ig}/media_publish", {"creation_id": container})["id"]


def post_facebook(urls: list[str], caption: str) -> str:
    page = os.environ["FB_PAGE_ID"]
    if len(urls) == 1:
        r = call(f"{page}/photos", {"url": urls[0], "message": caption})
        return r.get("post_id") or r["id"]
    photos = [call(f"{page}/photos", {"url": u, "published": "false"})["id"] for u in urls]
    params = {"message": caption}
    for i, photo in enumerate(photos):
        params[f"attached_media[{i}]"] = json.dumps({"media_fbid": photo})
    return call(f"{page}/feed", params)["id"]


# Commands

def cmd_done(day_dir: Path, what: str) -> int:
    return 0 if all(is_done(day_dir, k) for k in kinds(what)) else 1


def cmd_stage(out: Path, day_dir: Path, what: str) -> int:
    posts = load_posts(out)
    staged = False
    for kind in kinds(what):
        post = posts.get(kind)
        if is_done(day_dir, kind):
            print(f"{kind}: already posted today")
        elif not post:
            print(f"{kind}: nothing to post ({'; '.join(posts.get('notes', [])) or 'no card'})")
        else:
            for name in post["images"]:
                shutil.copy2(out / name, day_dir / name)
            staged = True
    return 0 if staged else 1


def cmd_post(out: Path, day_dir: Path, base: str, what: str) -> int:
    posts = load_posts(out)
    failed = False
    for kind in kinds(what):
        post = posts.get(kind)
        if not post or is_done(day_dir, kind):
            continue
        urls = [f"{base}/{name}" for name in post["images"]]
        record = marker(day_dir, kind)
        for platform, fn in (("instagram", post_instagram), ("facebook", post_facebook)):
            if platform in record:
                continue
            try:
                record[platform] = fn(urls, post["caption"])
                print(f"{kind}: posted to {platform} ({len(urls)} image{'s' if len(urls) > 1 else ''})")
            except Exception as e:  # keep going so the other platform still gets the post
                failed = True
                print(f"{kind}: {platform} failed: {e}", file=sys.stderr)
        (day_dir / f"posted-{kind}.json").write_text(json.dumps(record, indent=2) + "\n")
    return 1 if failed else 0


def main() -> int:
    cmd, *args = sys.argv[1:]
    if cmd == "done":
        return cmd_done(Path(args[0]), args[1])
    if cmd == "stage":
        return cmd_stage(Path(args[0]), Path(args[1]), args[2])
    if cmd == "post":
        return cmd_post(Path(args[0]), Path(args[1]), args[2].rstrip("/"), args[3])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
