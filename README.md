# polyglav-website

Source for https://polyglav.com, the central website for Polyglav and Polyglav Hub.

## Pages

- `index.html` - home page
- `polyglav/index.html` - Polyglav product page
- `hub/index.html` - Polyglav Hub product page
- `hub/demo/index.html` - interactive Hub demo copied verbatim from the Hub repository
- `docs/index.html` - docs landing page
- `404.html` - custom not found page

## Preview locally

Run a static server from the repository root so root-relative URLs resolve:

```bash
python3 -m http.server 8000
```

Then open http://127.0.0.1:8000/. There is no build step and no runtime dependency.
