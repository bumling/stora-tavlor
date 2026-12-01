# Stora tavlor

A Swedish gallery of Auctionet listings with a shortest side of at least 100 cm.
Filter paintings by portrait, landscape, or square format.

## GitHub Pages

The gallery is published at <https://bumling.github.io/stora-tavlor/>.

GitHub Actions fetches fresh listings and deploys the generated HTML at minute
17 of each hour and on pushes to `main`. You can also run **Refresh and deploy
gallery** from the Actions tab. The Pages source is **GitHub Actions**.
Each successful run publishes a snapshot. Closing times use Stockholm time.

## Generate a local snapshot

Python 3 is required. Run `python3 main.py --out index.html` to fetch current
listings and open the generated page. Use `--no-open` to skip opening a browser.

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
