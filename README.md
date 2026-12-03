# social-poster

Automatic posting for my apps' social channels, run on GitHub Actions.

## Gurbani Home

Each day the job builds the Gurbani Home app, runs its hidden render mode in an iPhone
simulator to make the day's cards (Daily Quote and Hukamnama, 1080 x 1350 for the feed),
then posts them to Instagram and the Gurbani Home Facebook Page.

- `gurbanihome/render.sh`: builds the app, makes the cards, copies them to `out/`
- `gurbanihome/plan_posts.py`: picks the images for each post (Hukamnama capped at `MAX_HUKAMNAMA_PAGES`, 10, Instagram's carousel limit) and writes the captions to `out/posts.json`
- `gurbanihome/cards.sh`: puts the day's images on the `cards` branch, so Instagram and Facebook can fetch them from public raw GitHub links. The branch only holds one India day and starts empty each new day.
- `gurbanihome/post.py`: posts to Instagram and the Facebook Page, and records what was posted in `posted-quote.json` / `posted-hukamnama.json` on the cards branch, so nothing is posted twice
- `.github/workflows/gurbanihome-render.yml`: the job

### When it runs

- Hukamnama: tries at 03:15, 03:45, 04:15, 05:00 and 05:45 IST until it's posted
- Daily quote: 06:00 IST
- By hand from the Actions tab: makes the cards; tick "Also post" to post them too

Scheduled runs stay off until the `POSTING_ENABLED` variable is `true`
(Settings, Secrets and variables, Actions, Variables).

### Secrets (Settings, Secrets and variables, Actions)

- `GURBANIHOME_REPO_TOKEN`: read-only token for the private gurbaniHome repo
- `FB_PAGE_TOKEN`: Gurbani Home Facebook Page token (also used for Instagram)
- `FB_PAGE_ID`: Gurbani Home Facebook Page ID
- `IG_USER_ID`: Gurbani Home Instagram account ID
