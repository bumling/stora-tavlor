# Stora tavlor

A Swedish gallery of Auctionet listings with a shortest side of at least 100 cm.
Filter paintings by portrait, landscape, or square format.

## GitHub Pages

The site is the checked-in `index.html`, published at
<https://bumling.github.io/stora-tavlor/>.

GitHub Pages publishes the root of the `main` branch on every push. The
`.nojekyll` file keeps this a plain static site, with no build dependencies.

Repository setting: **Settings → Pages → Source → Deploy from a branch**,
branch **main**, folder **/ (root)**. Deployment progress is available in the
repository's Actions tab.

## Update the listings

Python 3 is required; there are no third-party dependencies.

```sh
python3 main.py --out index.html
```

The generator fetches current listings from Auctionet and opens the generated
page in your browser. Commit and push `index.html` to publish the refreshed
gallery. Listings, bids, and closing times are a snapshot of the last generation;
they do not refresh automatically. Images are loaded from Auctionet.

Optional filters:

```sh
python3 main.py --min 150 --out index.html
python3 main.py --category 27 --out index.html
```

## Preview locally

```sh
python3 -m http.server 8000
```

Open <http://localhost:8000>.
