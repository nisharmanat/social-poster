# social-poster

Automatic posting for my apps' social channels, run on GitHub Actions.

## Gurbani Home

Each day the job builds the Gurbani Home app, runs its hidden render mode in an iPhone
simulator to make the day's cards (Daily Quote and Hukamnama, 1080 x 1350 for the feed),
then posts them to Instagram and the Gurbani Home Facebook Page.

- `gurbanihome/render.sh`: builds the app, makes the cards, copies them to `out/`
- `gurbanihome/plan_posts.py`: picks the images for each post (Hukamnama capped at `MAX_HUKAMNAMA_PAGES`, 10, Instagram's carousel limit) and writes the captions to `out/posts.json`
- `gurbanihome/cards.sh`: puts the day's images on the `cards` branch, so Instagram and Facebook can fetch them from public raw GitHub links. The branch only holds one India day and starts empty each new day.
- `gurbanihome/post.py`: posts to Instagram and the Facebook Page, and records what was posted in `posted-quotereel.json` / `posted-hukamnama.json` / `posted-reel.json` on the cards branch, so nothing is posted twice
- `gurbanihome/reel.py`: makes the two Reels. The morning Reel is today's dated quote card (the quote is no longer posted as a photo). The evening Reel is the quote card of a random past day (up to a year back), with no date. Each is a 1080 x 1920 video, up to 30 seconds, with a track from the `social-audio` folder of the private gurbaniHome repo. Tracks with `149327` in the name are picked five times as often (`AUDIO_WEIGHTS`). The Reel video is uploaded straight to Meta, so the music never goes on the public cards branch.
- `.github/workflows/gurbanihome-render.yml`: the job

### When it runs

- Hukamnama: first try at 03:30 IST; if it isn't posted, the next try starts 2 minutes after the last one ends, up to 5 tries
- Daily quote, as a Reel with music: 06:00 IST
- Reel: 18:00 IST, with a second try at 18:30 IST. GitHub sometimes starts scheduled runs hours late; a Reel run that starts after midnight still counts as the previous evening's, so the new day's Reel still goes out.
- By hand from the Actions tab: makes the cards; tick "Also post" to post them too. Choose `reel` without "Also post" to make a Reel you can download from the run's `gurbanihome-cards` artifact and check first.

Scheduled runs stay off until the `POSTING_ENABLED` variable is `true`
(Settings, Secrets and variables, Actions, Variables).

### Secrets (Settings, Secrets and variables, Actions)

- `GURBANIHOME_REPO_TOKEN`: read-only token for the private gurbaniHome repo
- `FB_PAGE_TOKEN`: Gurbani Home Facebook Page token (also used for Instagram)
- `FB_PAGE_ID`: Gurbani Home Facebook Page ID
- `IG_USER_ID`: Gurbani Home Instagram account ID
