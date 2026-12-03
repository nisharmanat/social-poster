# social-poster

Automatic posting for my apps' social channels, run on GitHub Actions.

## Gurbani Home

Each day the job builds the Gurbani Home app, runs its hidden render mode in an iPhone
simulator to make the day's cards (Daily Quote and Hukamnama, 1080 x 1350 for the feed),
then posts them to Instagram and the Gurbani Home Facebook Page.

- `gurbanihome/render.sh`: builds the app, makes the cards, copies them to `out/`
- `gurbanihome/plan_posts.py`: picks the images for each post (Hukamnama capped at `MAX_HUKAMNAMA_PAGES`) and writes the captions to `out/posts.json`
- `.github/workflows/gurbanihome-render.yml`: run by hand from the Actions tab for now

### Secrets (Settings, Secrets and variables, Actions)

- `GURBANIHOME_REPO_TOKEN`: read-only token for the private gurbaniHome repo
- Later: the Facebook Page token, Page ID, Instagram account ID, Cloudflare key
