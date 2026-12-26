# polyglav-website

Source for https://polyglav.com, the central website for Polyglav and Polyglav Hub.

## Structure

- `index.html` - home page for both projects
- `polyglav/index.html` - Polyglav product page
- `hub/index.html` - Polyglav Hub product page
- `hub/demo/index.html` - interactive Hub demo copied verbatim from the Hub repository
- `docs/index.html` - docs landing page
- `404.html` - custom not found page
- `assets/` - shared CSS, JS, logos, Hub screenshots, and social preview images
- `scripts/sync-demo.sh` - copy `../hub/demo/index.html` into `hub/demo/`
- `scripts/capture-demo-shots.sh` - recapture the Hub screenshots with headless Chrome and cwebp
- `deploy/nginx.conf` - nginx server blocks for polyglav.com
- `tests/test_site.py` - standard library checks for pages, links, demo, and metadata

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

The suite checks required pages and assets, internal links, metadata, image dimensions, external link attributes, the self-contained demo, and the sync of `hub/demo/index.html` with the sibling Hub repository when it is present.

## Hub demo

The demo is maintained in the Hub repository at `demo/index.html`. After it changes, sync it from the sibling checkout:

```bash
./scripts/sync-demo.sh
```

The site links the demo at `https://polyglav.com/hub/demo/` in a new tab. `/demo` redirects there through nginx. The file is self-contained: no build step, no network requests, and no server needed.

## Deploy

The site is static. On the existing VPS, clone this repository and point nginx at it:

```bash
sudo git clone https://github.com/polyglav/polyglav-website.git /var/www/polyglav-website
sudo cp /var/www/polyglav-website/deploy/nginx.conf /etc/nginx/sites-available/polyglav
sudo ln -sfn /etc/nginx/sites-available/polyglav /etc/nginx/sites-enabled/polyglav
```

The nginx config redirects HTTP to HTTPS and `www.polyglav.com` to `polyglav.com`, serves `404.html` for missing pages, redirects `/demo` to `/hub/demo/`, and caches `/assets/`. Make sure the existing certificate covers both names:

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
for path in / /polyglav/ /hub/ /hub/demo/ /docs/ /robots.txt /sitemap.xml /missing-page; do
  printf "%-16s %s\n" "$path" "$(curl -s -o /dev/null -w '%{http_code}' "https://polyglav.com$path")"
done
curl -sI http://polyglav.com/ | grep -i '^location:'
curl -sI https://www.polyglav.com/ | grep -i '^location:'
curl -sI https://polyglav.com/demo | grep -i '^location:'
```

Expected: `200` for pages and metadata, `404` for `/missing-page`, and `301` redirects to `https://polyglav.com/...` and `/hub/demo/`.
