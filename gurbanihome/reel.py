#!/usr/bin/env python3
"""Makes a Daily Quote card into a 9:16 Reel with a track from the social-audio folder of the
gurbaniHome repo. Two kinds:
  reel       the evening Reel: the quote card of a random past day (no date on the card)
  quotereel  the morning Reel: today's quote card, with its date (the quote is no longer posted as a photo)

Usage:
  reel.py pick-day <today>                              prints the past India date whose quote goes in the evening Reel
  reel.py make <out-dir> <audio-dir> <today> [kind]     makes <out-dir>/<kind>.mp4 and adds <kind> to posts.json

The day and the track are picked from <today>, so a rerun on the same day makes the same Reel.
Needs ffmpeg and ffprobe.
"""
import json
import random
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


def pick_day(today: str) -> str:
    back = rng(today, "day").randint(1, MAX_DAYS_BACK)
    return (date.fromisoformat(today) - timedelta(days=back)).isoformat()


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
        print(pick_day(args[0]))
    elif cmd == "make":
        make(Path(args[0]), Path(args[1]), args[2], *(args[3:4]))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
