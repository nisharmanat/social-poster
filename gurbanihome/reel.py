#!/usr/bin/env python3
"""Makes a Daily Quote card into a 9:16 Reel with a track from the social-audio folder of the
gurbaniHome repo. Two kinds:
  reel       the evening Reel: the quote card of a random past day (no date on the card)
  quotereel  the morning Reel: today's quote card, with its date (the quote is no longer posted as a photo)

Usage:
  reel.py pick-day <today> [random]                     prints a past India date for a random past quote;
                                                        with "random" a new one on every run, else fixed by <today>
  reel.py pick-background <CardBackground.swift> <used-file>
                                                        prints a background id for a random quote card: each
                                                        background once before any repeats (see used-file)
  reel.py record-background <CardBackground.swift> <used-file> <id>
                                                        adds <id> to used-file, starting a new round when all are used
  reel.py make <out-dir> <audio-dir> <today> [kind]     makes <out-dir>/<kind>.mp4 and adds <kind> to posts.json

The track is picked from <today>, so a rerun on the same day uses the same track.
Needs ffmpeg and ffprobe.
"""
import json
import random
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

# How far back the quote can come from.
MAX_DAYS_BACK = 365

# How often each track is picked, matched by a piece of its file name. Others count 1.
AUDIO_WEIGHTS = {
    "149327": 5,  # the Minnah track: five times as often as the others
}
AUDIO_TYPES = {".mp3", ".m4a", ".aac", ".wav"}

# Reel length: the track's length, at most this many seconds.
MAX_SECONDS = 30
MIN_SECONDS = 5

WIDTH, HEIGHT = 1080, 1920


def rng(today: str, what: str) -> random.Random:
    return random.Random(f"{today}-{what}")


def pick_day(today: str, fresh: bool = False) -> str:
    r = random.SystemRandom() if fresh else rng(today, "day")
    back = r.randint(1, MAX_DAYS_BACK)
    return (date.fromisoformat(today) - timedelta(days=back)).isoformat()


def background_ids(swift_file: Path) -> list[str]:
    """The ids of the app's backgrounds, read from CardBackground.swift, so new ones count too."""
    ids = re.findall(r'\.init\(id:\s*"([^"]+)"', swift_file.read_text())
    if not ids:
        sys.exit(f"No backgrounds found in {swift_file}")
    return ids


def used_backgrounds(used_file: Path, ids: list[str]) -> list[str]:
    lines = used_file.read_text().split() if used_file.exists() else []
    return [x for x in lines if x in ids]


def pick_background(swift_file: Path, used_file: Path) -> str:
    """A background not used yet in this round; when all are used, any but the last one."""
    ids = background_ids(swift_file)
    used = used_backgrounds(used_file, ids)
    left = [x for x in ids if x not in used]
    if not left:
        left = [x for x in ids if not used or x != used[-1]] or ids
    return random.SystemRandom().choice(left)


def record_background(swift_file: Path, used_file: Path, bg: str) -> None:
    ids = background_ids(swift_file)
    used = used_backgrounds(used_file, ids)
    if set(ids) <= set(used):
        used = []  # every background has had its turn: start a new round
    used.append(bg)
    used_file.write_text("\n".join(used) + "\n")


def weight(track: Path) -> int:
    return next((w for key, w in AUDIO_WEIGHTS.items() if key.lower() in track.name.lower()), 1)


def pick_track(audio_dir: Path, today: str, kind: str = "reel") -> Path:
    tracks = sorted(p for p in audio_dir.iterdir() if p.suffix.lower() in AUDIO_TYPES) if audio_dir.is_dir() else []
    if not tracks:
        sys.exit(f"No audio tracks in {audio_dir}. Add MP3s to the social-audio folder of gurbaniHome.")
    # The evening Reel keeps its old seed; the morning Reel gets its own pick.
    seed = "track" if kind == "reel" else f"{kind}-track"
    return rng(today, seed).choices(tracks, weights=[weight(t) for t in tracks])[0]


def seconds(track: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(track)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def make_video(card: Path, track: Path, video: Path) -> float:
    length = min(seconds(track), MAX_SECONDS)
    if length < MIN_SECONDS:
        sys.exit(f"{track.name} is only {length:.1f} seconds; a Reel needs at least {MIN_SECONDS}.")
    d = f"{length:.2f}"
    # The card in the middle, over a blurred, darker copy of itself filling the 9:16 frame.
    picture = (
        f"[0:v]split[a][b];"
        f"[a]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},"
        f"boxblur=40:2,eq=brightness=-0.12[bg];"
        f"[b]scale={WIDTH}:-2[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p,"
        f"fade=t=in:st=0:d=0.8,fade=t=out:st={length - 1:.2f}:d=1[v];"
        f"[1:a]afade=t=in:st=0:d=1,afade=t=out:st={length - 2:.2f}:d=2[aud]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", "30", "-i", str(card), "-i", str(track),
        "-filter_complex", picture, "-map", "[v]", "-map", "[aud]", "-t", d,
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "20", "-r", "30",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(video),
    ], check=True)
    return length


def make(out: Path, audio_dir: Path, today: str, kind: str = "reel") -> None:
    posts = json.loads((out / "posts.json").read_text())
    quote = posts.get("quote")
    if not quote:
        sys.exit("No quote card to make the Reel from.")
    track = pick_track(audio_dir, today, kind)
    video = f"{kind}.mp4"
    length = make_video(out / quote["images"][0], track, out / video)
    posts[kind] = {"video": video, "caption": quote["caption"], "quoteDay": posts["day"],
                     "track": track.name, "seconds": round(length, 1)}
    (out / "posts.json").write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n")
    print(f"{kind}: quote of {posts['day']}, {track.name}, {length:.1f} s")


def main() -> None:
    cmd, *args = sys.argv[1:]
    if cmd == "pick-day":
        print(pick_day(args[0], args[1:2] == ["random"]))
    elif cmd == "pick-background":
        print(pick_background(Path(args[0]), Path(args[1])))
    elif cmd == "record-background":
        record_background(Path(args[0]), Path(args[1]), args[2])
    elif cmd == "make":
        make(Path(args[0]), Path(args[1]), args[2], *(args[3:4]))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
