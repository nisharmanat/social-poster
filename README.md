# social-poster

Automatic posting for my apps' social channels, run on GitHub Actions.

## Gurbani Home

Each day the job builds the Gurbani Home app, runs its hidden render mode in an iPhone
simulator to make the day's cards (Daily Quote and Hukamnama, 1080 x 1350 for the feed),
then posts them to Instagram and the Gurbani Home Facebook Page.

- `gurbanihome/render.sh`: builds the app, makes the cards, copies them to `out/`
- `gurbanihome/plan_posts.py`: picks the images for each post (Hukamnama capped at `MAX_HUKAMNAMA_PAGES`, 10, Instagram's carousel limit) and writes the captions to `out/posts.json`
- `gurbanihome/cards.sh`: puts the day's images on the `cards` branch, so Instagram and Facebook can fetch them from public raw GitHub links. The branch starts empty each new India day. Runs that save at the same time keep each other's files.
- `gurbanihome/post.py`: posts to Instagram and the Facebook Page, and records what was posted in `posted-quotereel.json` / `posted-hukamnama.json` / `posted-reel.json` on the cards branch, so nothing is posted twice
- `gurbanihome/reel.py`: makes the two Reels. The morning Reel is today's dated quote card (the quote is no longer posted as a photo). The evening Reel is the quote card of a random past day (up to a year back), with no date. Each is a 1080 x 1920 video, up to 30 seconds, with a track from the `social-audio` folder of the private gurbaniHome repo. Tracks with `149327` in the name are picked five times as often (`AUDIO_WEIGHTS`). The Reel video is uploaded straight to Meta, so the music never goes on the public cards branch.
- `.github/workflows/gurbanihome-render.yml`: the job
- `.github/workflows/gurbanihome-own-quote.yml` and `gurbanihome/own_quote.py`: "create your own quote"

### When it runs

cron-job.org starts the workflow on time through GitHub's API (jobs "Gurbani Home Hukamnama", "Gurbani Home
Daily Quote" and "Gurbani Home Random Image", using a GitHub token that covers this repo). GitHub's own
schedule stays on as a backup for the Hukamnama and the daily quote; it often starts hours late.

- Hukamnama: tries every half hour from 03:15 to 05:45 IST until it's posted
- Daily quote, as a Reel with music: 06:00 IST, with a second try at 06:30 IST
- Quote image: once a day at 18:05 IST (cron-job.org only), the card of a random past quote, with no date and no music, is saved to the `quote-images` folder on main as `<India date>_<HHMM>_IST.jpg`, for posting by hand. Nothing is posted. (The evening Reel is no longer scheduled; it can still be run by hand.)
- By hand from the Actions tab (menu: "daily quote and hukamnama", "daily quote", "hukamnama", "random quote" = random past quote Reel, "random image" = saved image only)
- Your own quote: the separate "Gurbani Home - create your own quote" workflow asks for the Gurbani line, its Punjabi and English meanings and details (the last three optional), makes the card with the app's design and saves it to `quote-images` as `<India date>_<HHMM>_IST_own.jpg`. Nothing is posted.: makes the cards; tick "Also post" to post them too. Choose "random quote" (the Reel) without "Also post" to make a Reel you can download from the run's `gurbanihome-cards` artifact and check first.

The Hukamnama and the daily quote wait in separate lines, so one can't cancel the other. The Actions
list shows what each run is for.

To pause posting, turn off the cron-job.org jobs and also set the `POSTING_ENABLED` variable to
something other than `true` (Settings, Secrets and variables, Actions, Variables). That variable only
stops GitHub's own schedule.

### Secrets (Settings, Secrets and variables, Actions)

- `GURBANIHOME_REPO_TOKEN`: read-only token for the private gurbaniHome repo
- `FB_PAGE_TOKEN`: Gurbani Home Facebook Page token (also used for Instagram)
- `FB_PAGE_ID`: Gurbani Home Facebook Page ID
- `IG_USER_ID`: Gurbani Home Instagram account ID
