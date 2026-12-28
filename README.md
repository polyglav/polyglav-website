# polyglav-website

Source for https://polyglav.com, the site for Polyglav Hub and the Polyglav CLI.

## Structure

- `index.html` - Polyglav Hub page at the site root
- `cli/index.html` - Polyglav CLI page
- `demo/index.html` - interactive demo copied verbatim from the Hub repository
- `404.html` - custom not found page
- `assets/` - shared CSS, JS, logos, screenshots, and social preview images
- `cli/install.sh` - CLI installer served at https://polyglav.com/cli/install.sh
- `hub/install.sh` - Hub installer served at https://polyglav.com/hub/install.sh
- `scripts/sync-demo.sh` - copy `../hub/demo/index.html` into `demo/`
- `scripts/sync-installers.sh` - copy `../replio/install.sh` into `cli/`
- `scripts/sync-assets.sh` - sync `assets/polyglav-hub.svg` from the Hub repository and `assets/polyglav.svg` from the Polyglav repository (local sibling checkout or raw GitHub)
- `scripts/capture-demo-shots.sh` - recapture the demo screenshots with headless Chrome and cwebp
- `deploy/nginx.conf` - nginx server blocks for polyglav.com
- `tests/test_site.py` - standard library checks for pages, links, demo, and metadata
- `CHANGELOG.md` - version history

## Preview locally

Run a static server from the repository root so root-relative URLs resolve:

```bash
python3 -m http.server 8000
```

Then open http://127.0.0.1:8000/. There is no build step and no runtime dependency.

## Checks

```bash
python3 -m unittest discover -s tests -v
```

The suite checks required pages and assets, internal links, metadata, image dimensions, external link attributes, the self-contained demo, the sync of `demo/index.html` with the sibling Hub repository when it is present, and the nginx redirects.

## Assets

The Hub preview SVG and the CLI terminal SVG are synced from their source repositories:

```bash
./scripts/sync-assets.sh
```

The script copies from `../hub/polyglav-hub.svg` and `../replio/polyglav.svg` when the sibling checkouts exist, and otherwise downloads from raw GitHub (`polyglav/polyglav-hub` and `polyglav/polyglav`).

## Installers

Both product installers are served as plain text from the site so they can be referenced from outside:

```bash
curl -fsSL https://polyglav.com/cli/install.sh | sh
curl -fsSL https://polyglav.com/hub/install.sh | sh
```

The CLI script mirrors `../replio/install.sh` (upstream: https://raw.githubusercontent.com/polyglav/polyglav/refs/heads/main/install.sh); sync it after changes with:

```bash
./scripts/sync-installers.sh
```

The Hub script installs `polyglav-hub[server,agent]` with uv, pipx, or pip, then prints the migration, package sync, and serve commands.

## Demo

The demo is maintained in the Hub repository at `demo/index.html`. After it changes, sync it from the sibling checkout:

```bash
./scripts/sync-demo.sh
```

The site links the demo at `https://polyglav.com/demo/` in a new tab. The file is self-contained: no build step, no network requests, and no server needed.

## Deploy

The site is static. On the existing VPS, clone this repository and point nginx at it:

```bash
sudo git clone https://github.com/polyglav/polyglav-website.git /var/www/polyglav-website
sudo cp /var/www/polyglav-website/deploy/nginx.conf /etc/nginx/sites-available/polyglav
sudo ln -sfn /etc/nginx/sites-available/polyglav /etc/nginx/sites-enabled/polyglav
```

The nginx config redirects HTTP to HTTPS and `www.polyglav.com` to `polyglav.com`, serves `404.html` for missing pages, redirects old paths (`/hub/`, `/polyglav/`, `/hub/demo/`, `/docs/`) to their current locations, and caches `/assets/` briefly. Make sure the existing certificate covers both names:

```bash
sudo certbot certonly --webroot -w /var/www/polyglav-website \
  -d polyglav.com -d www.polyglav.com --expand \
  --deploy-hook "systemctl reload nginx"
sudo nginx -t && sudo systemctl reload nginx
```

To update later:

```bash
cd /var/www/polyglav-website
sudo git pull --ff-only
```

Verify the live site:

```bash
for path in / /cli/ /demo/ /cli/install.sh /hub/install.sh /robots.txt /sitemap.xml /missing-page; do
  printf "%-16s %s\n" "$path" "$(curl -s -o /dev/null -w '%{http_code}' "https://polyglav.com$path")"
done
for path in /hub/ /polyglav/ /hub/demo/ /demo /docs/; do
  printf "%-16s %s\n" "$path" "$(curl -sI "https://polyglav.com$path" | awk -F': ' 'tolower($1)=="location" {print $2}' | tr -d '\r')"
done
```

Expected: `200` for pages and metadata, `404` for `/missing-page`, and `301` redirects to `/`, `/cli/`, `/demo/`, or the Hub docs site.
