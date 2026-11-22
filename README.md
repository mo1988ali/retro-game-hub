# Retro Game Hub — GitHub Pages package

This package contains your 60-game Retro Game Hub, the corrected LaunchBox database IDs from your supplied `index.html`, a cached media manifest, and a GitHub Actions workflow.

## Install on GitHub

1. Download and unzip this package.
2. Upload the **contents** of the `retro-game-hub` folder to the root of `mo1988ali/retro-game-hub` on the `main` branch (including the hidden `.github` folder and `.nojekyll`).
3. In the repository, open **Settings → Pages** and set the source to **GitHub Actions**.
4. Open **Actions** and run **Update LaunchBox assets and deploy GitHub Pages**, or let the push-triggered workflow run.
5. Open the workflow run and check that both the scraper and Pages deployment steps succeed.

Expected Pages address: https://mo1988ali.github.io/retro-game-hub/

## How media is handled

- `games.json` contains all 60 games and their corrected database IDs.
- `assets.json` begins with the four image pairs and seven video URLs you personally confirmed from the matching LaunchBox game pages.
- `scripts/scrape_launchbox.py` visits each exact LaunchBox game-details URL using its database ID. It does not search by title or fabricate image URLs. It only accepts image URLs from `images.launchbox-app.com` when associated with a recognizable media label, and it reads YouTube links only when associated with the LaunchBox **Video URL** field.
- Existing verified assets are retained if LaunchBox is temporarily unavailable or the page markup changes. Missing assets remain blank rather than being replaced with guessed links.
- The workflow refreshes assets weekly and can also be run manually.

LaunchBox's public website is not a documented API, and I could not test live page extraction from this environment. The workflow is therefore designed to fail safely: the confirmed URLs stay in the manifest, and unrecognized media is left empty. Check the first Actions run's scraper log; if LaunchBox changes its page markup, the extraction selectors may need adjusting.

## Important browser-data change

The page now uses a new localStorage key (`ibraheem_games_db_v4`). This prevents old saved v3 game records from overriding the corrected database IDs. Any old v3 customizations remain in the browser but are no longer used by this version.
