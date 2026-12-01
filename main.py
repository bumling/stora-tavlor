#!/usr/bin/env python3
"""Hitta stora tavlor på Auctionet.

Hämtar alla aktuella objekt i en kategori från Auctionets publika API,
plockar ut mått ur titel/beskrivning och skriver en HTML-sida med de som
är minst --min cm på kortaste sidan.

    python3 main.py --out index.html     # måleri, kortsida >= 100 cm
    python3 main.py --min 150 --out index.html
    python3 main.py --category 27 --out index.html  # grafik (119 teckningar, 26 foto)
"""
import argparse
import html
import json
import re
import time
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://auctionet.com/api/v2/items.json?category_id={cat}&per_page=200&page={page}"
# "100 x 120", "100x120 cm", "100 × 120 mm", "100,5 x 120"
DIM = re.compile(r"(\d{2,4}(?:[.,]\d)?)\s*[x×]\s*(\d{2,4}(?:[.,]\d)?)\s*(mm|cm)?", re.I)
MAX_CM = 500  # större än så är nästan alltid mm eller skräp


def fetch(cat):
    page, items = 1, []
    while True:
        req = urllib.request.Request(API.format(cat=cat, page=page), headers={"User-Agent": "python"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        items += data["items"]
        total = data["pagination"]["total_pages"]
        print(f"\rhämtar sida {page}/{total}", end="", flush=True)
        if page >= total:
            print()
            return items
        page += 1
        time.sleep(0.2)


def biggest_dims(text):
    """Största måttparet i cm som nämns i texten, i textens ordning, eller None."""
    best = None
    for a, b, unit in DIM.findall(text):
        a, b = (float(v.replace(",", ".")) for v in (a, b))
        if (unit or "").lower() == "mm":
            a, b = a / 10, b / 10
        if max(a, b) > MAX_CM:
            continue
        if best is None or a * b > best[0] * best[1]:
            best = (a, b)
    return best


MONTHS = "jan feb mar apr maj jun jul aug sep okt nov dec".split()


def money(amount, currency):
    return f"{amount:,} {currency}".replace(",", " ") if amount else "–"


def orientation(a, b):
    """Gissning utifrån texten (höjd x bredd). Sidan rättar den mot fotot."""
    if abs(a - b) / max(a, b) < 0.05:
        return "s"
    return "p" if a > b else "l"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--min", type=float, default=100, help="minsta kortsida i cm (default 100)")
    p.add_argument("--category", type=int, default=28, help="kategori-id (default 28 = måleri)")
    p.add_argument("--out", default="stora_tavlor.html")
    p.add_argument("--no-open", action="store_true", help="öppna inte sidan i webbläsaren")
    args = p.parse_args()

    items = fetch(args.category)
    hits, no_dims = [], 0
    for it in items:
        text = re.sub(r"<[^>]+>", " ", f"{it['title']} {it['description']}")
        dims = biggest_dims(text)
        if dims is None:
            no_dims += 1
        elif min(dims) >= args.min:
            hits.append((dims, it))
    hits.sort(key=lambda h: h[0][0] * h[0][1], reverse=True)

    stockholm = ZoneInfo("Europe/Stockholm")
    now = datetime.now(stockholm)
    cards = []
    for (a, b), it in hits:
        short, long_ = sorted((a, b))
        img = it["images"][0]["w640"] if it["images"] else ""
        thumb = it["images"][0]["thumb"] if it["images"] else ""
        cur = it["currency"]
        bids = it["bids"]
        if bids:
            amount = bids[0]["amount"]
            price_label = f"Bud ({len(bids)})"
        else:
            amount = it["starting_bid_amount"]
            price_label = "Utrop"
        price = money(amount, cur)
        estimate = it["estimate"]
        area_m2 = a * b / 10_000
        price_per_m2 = amount / area_m2 if amount and area_m2 > 0 else ""
        value_ratio = amount / estimate if amount and estimate and estimate > 0 else ""
        end = datetime.fromtimestamp(it["ends_at"], stockholm)
        today = now <= end and end.date() == now.date()
        card_class = "c ends-today" if today else "c"
        ends = f"{end.day} {MONTHS[end.month - 1]} {end:%H:%M}"
        end_label = f"Slutar idag {end:%H:%M}" if today else f"Slutar {ends}"
        # "KONSTNÄR (1900-1980). Titel, teknik." -> konstnär + resten
        m = re.match(r"^(.*?(?:\w{3,}|\)))\.\s+(.+)$", it["title"])
        head, rest = m.groups() if m else (it["title"], "")
        listing_url = it["url"].replace("/en/", "/sv/")
        listing_id = html.escape(str(it.get("id") or listing_url))
        cards.append(
            f'<article class="{card_class}" data-id="{listing_id}" data-o="{orientation(a, b)}" data-t="{html.escape(thumb)}"'
            f' data-area="{a * b}" data-short="{short}" data-end="{end.timestamp()}"'
            f' data-price="{html.escape(str(amount)) if amount else ""}" data-currency="{html.escape(cur)}"'
            f' data-estimate="{estimate or ""}" data-value="{value_ratio}" data-price-per-m2="{price_per_m2}"'
            f'><a class="listing" href="{html.escape(listing_url)}" target="_blank" rel="noopener">'
            f'<div class="img"><img loading="lazy" src="{html.escape(img)}">'
            f"<em>{long_:g} × {short:g} cm</em></div>"
            f'<div class="t"><b>{html.escape(head)}</b><span>{html.escape(rest)}</span></div>'
            f"<dl><div><dt>{price_label}</dt><dd>{price}</dd></div>"
            f"<div><dt>Värdering</dt><dd>{money(estimate, cur)}</dd></div></dl>"
            f'<small><span>{html.escape(it["house"])}</span><time datetime="{end.isoformat()}">{end_label}</time></small></a>'
            '<button type="button" class="favorite" aria-label="Favorit" aria-pressed="false">♡</button></article>'
        )

    site_url = "https://bumling.github.io/stora-tavlor/"
    page_title = "Stora tavlor – hitta stora målningar på Auctionet"
    description = (
        f"Hitta stora tavlor på Auctionet med en kortsida på minst {args.min:g} cm. "
        "Filtrera efter format och sortera efter storlek eller sluttid."
    )

    favorites_script = (Path(__file__).resolve().parent / "public" / "favorites.js").read_text(encoding="utf-8")
    Path(args.out).write_text(
        f"""<!doctype html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{site_url}">
<link rel="icon" href="{site_url}favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" type="image/png" sizes="96x96" href="{site_url}favicon.png">
<link rel="apple-touch-icon" sizes="180x180" href="{site_url}apple-touch-icon.png">
<meta name="theme-color" content="#f4f2ee">
<meta property="og:type" content="website">
<meta property="og:locale" content="sv_SE">
<meta property="og:site_name" content="Stora tavlor">
<meta property="og:title" content="{page_title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{site_url}">
<meta property="og:image" content="{site_url}share.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Stora tavlor – stora målningar på Auctionet">
<meta name="twitter:card" content="summary_large_image">
<style>
body{{font:14px system-ui;margin:16px;background:#f4f2ee;color:#222}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}}
.g{{grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}}
.c{{background:#fff;border-radius:10px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column;box-shadow:0 1px 3px #0002;transition:box-shadow .15s}}
.c{{position:relative}}
.listing{{display:flex;flex-direction:column;flex:1;text-decoration:none;color:inherit}}
.favorite{{position:absolute;top:8px;right:8px;width:40px;height:40px;padding:0;font-size:23px;background:#fff;color:#222}}
.favorite[aria-pressed=true]{{color:#a62339;border-color:#a62339}}
#favorites{{box-sizing:border-box;width:min(860px,calc(100% - 24px));max-height:85vh;border:0;border-radius:12px;padding:16px;background:#f4f2ee;color:#222;box-shadow:0 12px 40px #0004}}
#favorites:not(:has(#saved-list > li:nth-child(2))){{width:min(360px,calc(100% - 24px))}}
#favorites::backdrop{{background:#2227}}
#favorites header{{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}}
#favorites h2{{margin:0}}
#favorites :focus-visible{{outline:2px solid #253831;outline-offset:2px}}
#saved-list{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:16px;margin:0;padding:0;list-style:none}}
#saved-list .img{{min-height:180px}}
#saved-list .img img{{height:180px}}
#saved-list small{{flex-wrap:wrap}}
#saved-list .t b{{overflow-wrap:anywhere;-webkit-line-clamp:3}}
.c:hover{{box-shadow:0 4px 14px #0003}}
.img{{position:relative;background:#e9e6e0}}
.img img{{display:block;width:100%;height:230px;object-fit:contain}}
.img em{{position:absolute;left:8px;bottom:8px;font-style:normal;font-weight:600;font-size:13px;background:#000c;color:#fff;padding:3px 8px;border-radius:4px}}
.t{{padding:10px 12px 8px;flex:1}}
.t b,.t span{{font-size:13px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.t b{{letter-spacing:.02em}}
.t span{{color:#555}}
dl{{display:grid;grid-template-columns:1fr 1fr;margin:0;padding:8px 12px;border-top:1px solid #eee;gap:8px}}
dt{{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#888}}
dd{{margin:2px 0 0;font-size:15px;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}}
small{{display:flex;justify-content:space-between;gap:8px;color:#777;padding:7px 12px 9px;border-top:1px solid #eee}}
small span{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
time{{white-space:nowrap}}
.c.ends-today{{outline:2px solid #b45309;outline-offset:-2px}}
.ends-today time{{background:#fef3c7;color:#78350f;border-radius:4px;padding:2px 6px;font-weight:700}}
button{{font:inherit;padding:6px 12px;border:1px solid #bbb;border-radius:16px;background:#fff;cursor:pointer}}
button.on{{background:#222;color:#fff;border-color:#222}}
label[for=sort]{{display:inline-flex;align-items:center;gap:8px;margin-bottom:12px}}
#sort{{appearance:none;font:inherit;padding:5px 30px 5px 8px;border:1px solid #bbb;border-radius:6px;color:inherit;
background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='m1 1 5 5 5-5' fill='none' stroke='%23555' stroke-width='1.5'/%3E%3C/svg%3E") right 10px center / 12px 8px no-repeat}}
@media (forced-colors:active){{#sort{{appearance:auto;background:none;padding-right:8px}}}}
body[data-f=p] .g > .c:not([data-o=p]),body[data-f=l] .g > .c:not([data-o=l]),body[data-f=s] .g > .c:not([data-o=s]){{display:none}}
</style>
</head>
<body>
<h1>{len(hits)} tavlor med kortsida ≥ {args.min:g} cm</h1>
<p>{len(items)} objekt genomsökta, {no_dims} saknade läsbara mått. Måtten kan avse ramen.</p>
<button type="button" id="open-favorites">Favoriter</button>
<dialog id="favorites" aria-labelledby="favorites-title">
<header><h2 id="favorites-title">Favoriter</h2><form method="dialog"><button>Stäng</button></form></header>
<ul id="saved-list"></ul>
</dialog>
<p id="favorite-status" role="status"></p>
<p id="f"><button data-f="">Alla</button> <button data-f="p">Stående</button>
<button data-f="l">Liggande</button> <button data-f="s">Kvadratiska</button></p>
<label for="sort">Sortera efter
<select id="sort">
  <option value="area">Störst yta först</option>
  <option value="short">Längst kortsida först</option>
  <option value="end">Slutar tidigast</option>
  <option value="end-desc">Slutar senast</option>
  <option value="price">Lägsta pris per valuta</option>
  <option value="price-desc">Högsta pris per valuta</option>
  <option value="estimate">Lägsta värdering per valuta</option>
  <option value="estimate-desc">Högsta värdering per valuta</option>
  <option value="value">Bäst värde (pris / värdering)</option>
  <option value="price-per-m2">Lägsta pris per m² och valuta</option>
</select></label>
<div class="g">{''.join(cards)}</div>
<script>
const cards=[...document.querySelectorAll('.c')],btns=[...document.querySelectorAll('#f button')];
const grid=document.querySelector('.g'),sort=document.querySelector('#sort');
function compareAmount(a, b, field, direction, groupByCurrency = true){{
  const left = a.dataset[field], right = b.dataset[field];
  if (!left || !right) return Number(!left) - Number(!right);
  const currencyOrder = groupByCurrency ? a.dataset.currency.localeCompare(b.dataset.currency, 'sv') : 0;
  return currencyOrder || direction * (Number(left) - Number(right));
}}
const comparisons={{
  area:(a,b)=>Number(b.dataset.area)-Number(a.dataset.area),
  short:(a,b)=>Number(b.dataset.short)-Number(a.dataset.short),
  end:(a,b)=>Number(a.dataset.end)-Number(b.dataset.end),
  price:(a,b)=>compareAmount(a,b,'price',1),
  'price-desc':(a,b)=>compareAmount(a,b,'price',-1),
  estimate:(a,b)=>compareAmount(a,b,'estimate',1),
  'estimate-desc':(a,b)=>compareAmount(a,b,'estimate',-1),
  'price-per-m2':(a,b)=>compareAmount(a,b,'pricePerM2',1),
  value:(a,b)=>compareAmount(a,b,'value',1,false),
  'end-desc':(a,b)=>Number(b.dataset.end)-Number(a.dataset.end),
}};
sort.addEventListener('change',()=>grid.append(...cards.slice().sort(comparisons[sort.value])));
const labels=btns.map(b=>b.textContent);
function show(f){{
  document.body.dataset.f=f;
  btns.forEach((b,i)=>{{
    const n=cards.filter(c=>!b.dataset.f||c.dataset.o===b.dataset.f).length;
    b.textContent=labels[i]+' ('+n+')';
    b.classList.toggle('on',b.dataset.f===f);
  }});
}}
btns.forEach(b=>b.onclick=()=>show(b.dataset.f));
show('');
// Måttordningen i texten stämmer inte alltid, så fotot får avgöra formatet.
cards.forEach(c=>{{
  if(!c.dataset.t)return;
  const i=new Image();
  i.onload=()=>{{
    const w=i.naturalWidth,h=i.naturalHeight;
    c.dataset.o=Math.abs(w-h)/Math.max(w,h)<.05?'s':h>w?'p':'l';
    show(document.body.dataset.f);
  }};
  i.src=c.dataset.t;
}});
</script>
<script>{favorites_script}</script>
</body>
</html>""",
        encoding="utf-8",
    )
    print(f"{len(hits)} träffar av {len(items)} ({no_dims} utan mått) → {args.out}")
    if not args.no_open:
        webbrowser.open(Path(args.out).resolve().as_uri())


if __name__ == "__main__":
    main()
