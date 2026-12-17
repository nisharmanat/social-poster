#!/usr/bin/env python3
"""Posts the day's Gurbani Home cards to Instagram and the Gurbani Home Facebook Page.

Usage:
  post.py done  <day-dir> <what>                    exit 0 if already posted everywhere
  post.py stage <out-dir> <day-dir> <what>          copy images to post; exit 1 if nothing to post
  post.py post  <out-dir> <day-dir> <base-url> <what>

<what> is quote, hukamnama, all or reel. The day's quote goes out as a Reel (quotereel) with the
dated quote card; it is no longer posted as a photo. reel is the evening Reel of a random past quote. <day-dir> is the day's folder on the cards branch; what got
posted is recorded there as posted-<kind>.json, so a rerun never posts the same thing twice.
Needs FB_PAGE_TOKEN, FB_PAGE_ID and IG_USER_ID in the environment.
REEL_SLOT is the evening (yyyy-MM-dd) the Reel belongs to. A Reel counts as posted only for that
evening, so a late run that posts the previous evening's Reel after midnight doesn't stop the
new day's Reel.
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

API_VERSION = "v21.0"
GRAPH = f"https://graph.facebook.com/{API_VERSION}"
RUPLOAD = "https://rupload.facebook.com"
PLATFORMS = ["instagram", "facebook"]
# Added to the Facebook captions of the daily quote and the Hukamnama only; Instagram
# captions don't make links tappable.
APP_STORE_URL = "https://apps.apple.com/us/app/gurbani-home/id6838541658"
FACEBOOK_APP_LINE = f"Download the Gurbani Home app on the App Store: {APP_STORE_URL}"
FACEBOOK_LINK_KINDS = {"quotereel", "hukamnama"}


def kinds(what: str) -> list[str]:
    # The quote is posted only as a Reel now, not as a photo.
    if what == "all":
        return ["quotereel", "hukamnama"]
    return ["quotereel"] if what == "quote" else [what]


def marker(day_dir: Path, kind: str) -> dict:
    f = day_dir / f"posted-{kind}.json"
    record = json.loads(f.read_text()) if f.exists() else {}
    slot = os.environ.get("REEL_SLOT")
    if kind == "reel" and slot and record.get("slot") != slot:
        record = {"slot": slot}  # a Reel posted for another evening doesn't count
    return record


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


def upload_video(url: str, video: Path) -> None:
    """Sends the video file itself to Meta's upload server (no public link needed)."""
    data = video.read_bytes()
    req = Request(url, data=data, headers={
        "Authorization": f"OAuth {os.environ['FB_PAGE_TOKEN']}",
        "offset": "0", "file_size": str(len(data)), "Content-Type": "application/octet-stream"})
    try:
        with urlopen(req, timeout=300) as r:
            r.read()
    except HTTPError as e:
        raise RuntimeError(f"video upload: HTTP {e.code} {e.read().decode(errors='replace')[:400]}") from None


def wait_ready(container: str, tries: int = 45) -> None:
    for _ in range(tries):
        status = call(container, {"fields": "status_code"}, "GET").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container {container}: {status}")
        time.sleep(2)
    raise RuntimeError(f"Instagram container {container} not ready after {tries * 2} seconds")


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


REEL_TRIES = 3
REEL_RETRY_WAIT = 300  # seconds (5 minutes)


def post_instagram_reel(video: Path, caption: str) -> str:
    # Instagram sometimes rejects a good video upload ("ProcessingFailedError") and takes the same
    # file fine a little later, so the upload is tried again with a fresh container. Only the upload
    # is retried, never the publish, so a Reel can't go out twice.
    ig = os.environ["IG_USER_ID"]
    for attempt in range(1, REEL_TRIES + 1):
        try:
            r = call(f"{ig}/media", {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
                                     "share_to_feed": "true", "thumb_offset": "2000"})
            upload_video(r.get("uri") or f"{RUPLOAD}/ig-api-upload/{API_VERSION}/{r['id']}", video)
            wait_ready(r["id"], tries=150)  # videos take longer to process
            break
        except RuntimeError as e:
            if attempt == REEL_TRIES:
                raise
            print(f"instagram Reel upload try {attempt} failed ({e}); trying again in {REEL_RETRY_WAIT} s",
                  file=sys.stderr)
            time.sleep(REEL_RETRY_WAIT)
    return call(f"{ig}/media_publish", {"creation_id": r["id"]})["id"]


def post_facebook_reel(video: Path, caption: str) -> str:
    page = os.environ["FB_PAGE_ID"]
    r = call(f"{page}/video_reels", {"upload_phase": "start"})
    upload_video(r.get("upload_url") or f"{RUPLOAD}/video-upload/{API_VERSION}/{r['video_id']}", video)
    call(f"{page}/video_reels", {"upload_phase": "finish", "video_id": r["video_id"],
                                 "video_state": "PUBLISHED", "description": caption})
    return r["video_id"]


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
            # A Reel's video is uploaded straight to Meta, so it is not put on the cards branch.
            for name in post.get("images", []):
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
        if "video" in post:
            media, what_posted = out / post["video"], f"Reel, {post.get('track')}"
            fns = (("instagram", post_instagram_reel), ("facebook", post_facebook_reel))
        else:
            media = [f"{base}/{name}" for name in post["images"]]
            what_posted = f"{len(media)} image{'s' if len(media) > 1 else ''}"
            fns = (("instagram", post_instagram), ("facebook", post_facebook))
        record = marker(day_dir, kind)
        for platform, fn in fns:
            if platform in record:
                continue
            try:
                caption = post["caption"]
                if platform == "facebook" and kind in FACEBOOK_LINK_KINDS:
                    caption = f"{caption}\n\n{FACEBOOK_APP_LINE}"
                record[platform] = fn(media, caption)
                print(f"{kind}: posted to {platform} ({what_posted})")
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
