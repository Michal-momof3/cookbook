#!/usr/bin/env python3
"""Builds the cookbook website and printable PDF from source/recipes.json.

  pip install weasyprint pillow
  python3 source/build.py            website + PDF
  python3 source/build.py --no-pdf   website only

Add a recipe: add it to recipes.json, put its photo at img/<id>.jpg, run this.
"""
import json, shutil, sys
from html import escape as e
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
DATA = json.loads((SRC / "recipes.json").read_text(encoding="utf-8"))
CFG, RECIPES = DATA["config"], DATA["recipes"]
TITLE = CFG["book_title"]
SPRIG = ('<svg width="{0}" height="{0}" viewBox="0 0 54 54" fill="none" stroke="#6e8f70" stroke-width="1.6" aria-hidden="true">'
         '<path d="M27 50V14"/><path d="M27 22C18 21 13 15 13 8c8 0 14 5 14 14ZM27 30c9-1 14-7 14-14-8 0-14 5-14 14ZM27 38c-9-1-14-7-14-14 8 0 14 5 14 14Z"/></svg>')
FLAKE = ('<span class="emo"><svg viewBox="0 0 24 24" fill="none" stroke="#295c8a" stroke-width="2" stroke-linecap="round">'
         '<path d="M12 2V22M3.3 7L20.7 17M3.3 17L20.7 7M9 4L12 6 15 4M9 20L12 18 15 20"/></svg></span>')


def ordered():
    unknown = {r["section"] for r in RECIPES} - set(CFG["sections"])
    ids = [r["id"] for r in RECIPES]
    assert not unknown, f"Unknown sections: {unknown}"
    assert len(ids) == len(set(ids)), "Duplicate recipe ids"
    out = [(s, [r for r in RECIPES if r["section"] == s]) for s in CFG["sections"]]
    return [(s, rs) for s, rs in out if rs]


def badge(r):
    return f'<span class="badge {r["kosher"].lower()}">{e(r["kosher"])}</span>'


def has_photo(r):
    return (ROOT / "img" / f'{r["id"]}.jpg').exists()


def article(r, flake, attrs="", tag="h1"):
    ing = ""
    for g in r["ingredient_groups"]:
        if g["name"]:
            ing += f'<h4>{e(g["name"])}</h4>'
        ing += "<ul>" + "".join(f"<li>{e(i)}</li>" for i in g["items"]) + "</ul>"
    steps = "".join(f"<li>{e(d)}</li>" for d in r["directions"])
    f, s = r["freezer"], r["storage"]
    fz = f'<p>Freezes well? <b>{e(f["rating"])}</b></p><p><b>To freeze:</b> {e(f["how"])}</p>'
    if f.get("thaw", "").strip() not in ("", "—"):
        fz += f'<p><b>To defrost &amp; reheat:</b> {e(f["thaw"])}</p>'
    st = "".join(f"<dt>{n}</dt><dd>{e(s[k])}</dd>" for n, k in
                 (("Room temp", "room"), ("Fridge", "fridge"), ("Freezer", "freezer")))
    tip = f'<p class="tip"><b>Tip</b> {e(r["tip"])}</p>' if r.get("tip") else ""
    src = f'<p class="source">{e(r["source"])}</p>' if r.get("source") else ""
    return (f'<article class="recipe"{attrs}><p class="kicker">{e(r["section"])}</p>'
            f'<{tag} class="rtitle">{e(r["title"])}</{tag}>'
            f'<div class="meta">{badge(r)}<span><b>Makes</b> {e(r["yield"])}</span>'
            f'<span><b>Prep</b> {e(r["prep"])}</span><span><b>Cook</b> {e(r["cook"])}</span></div>'
            f'<div class="divline"></div><div class="cols"><div class="ingredients"><h3>Ingredients</h3>{ing}</div>'
            f'<div class="directions"><h3>Directions</h3><ol>{steps}</ol></div></div>'
            f'<div class="boxes"><aside class="box freezer"><h3>{flake} Freezer</h3>{fz}</aside>'
            f'<aside class="box storage"><h3>Storage</h3><dl>{st}</dl></aside></div>{tip}{src}</article>')


def page(title, body, up="", desc="", image=""):
    og = f'<meta property="og:image" content="{image}">' if image else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, nofollow, noimageindex">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}"><meta property="og:title" content="{e(title)}">{og}
<meta name="theme-color" content="#445f4c">
<link rel="icon" href="{up}icon-192.png"><link rel="apple-touch-icon" href="{up}icon-180.png">
<link rel="manifest" href="{up}manifest.webmanifest"><link rel="stylesheet" href="{up}web.css">
</head><body>
{body}
<footer><p>{e(CFG["kitchen"])}</p></footer>
</body></html>
"""


SEARCH_JS = """<script>
(function(){
var q=document.getElementById('q'),none=document.getElementById('none'),
norm=function(s){return s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')},
secs=[].slice.call(document.querySelectorAll('.toc-sec')),
items=[].slice.call(document.querySelectorAll('.toc-sec li')).map(function(li){return{li:li,t:norm(li.getAttribute('data-s'))}});
function run(){
var w=norm(q.value).split(/\\s+/).filter(Boolean),n=0;
items.forEach(function(i){var ok=w.every(function(x){return i.t.indexOf(x)>-1});i.li.hidden=!ok;if(ok)n++});
secs.forEach(function(s){s.hidden=!s.querySelector('li:not([hidden])')});
none.hidden=n>0}
q.addEventListener('input',run);if(q.value)run();
window.addEventListener('pageshow',run);
})();
</script>"""


def build_web():
    from PIL import Image
    secs = ordered()
    (ROOT / "thumb").mkdir(exist_ok=True)
    rdir = ROOT / "r"
    shutil.rmtree(rdir, ignore_errors=True)
    rdir.mkdir()
    toc = ""
    for s, rs in secs:
        toc += f'<section class="toc-sec"><h3>{e(s)}</h3><ul>'
        for r in rs:
            img = '<span class="nophoto"></span>'
            if has_photo(r):
                t = ROOT / "thumb" / f'{r["id"]}.jpg'
                p = ROOT / "img" / t.name
                if not t.exists() or t.stat().st_mtime < p.stat().st_mtime:
                    im = Image.open(p).convert("RGB")
                    w, h = im.size
                    c = min(w, h)
                    im.crop(((w-c)//2, (h-c)//2, (w+c)//2, (h+c)//2)).resize((156, 156), Image.LANCZOS).save(t, quality=80)
                img = f'<img src="thumb/{t.name}" alt="" width="52" height="52" loading="lazy">'
            words = " ".join([r["title"], r["section"], r["kosher"]] + [i for g in r["ingredient_groups"] for i in g["items"]])
            toc += (f'<li data-s="{e(words)}"><a href="r/{r["id"]}.html">{img}<span class="t">{e(r["title"])}</span>{badge(r)}</a></li>')
        toc += "</ul></section>"
    body = f"""<main><header class="cover"><div class="arch">{SPRIG.format(54)}<p class="small">{e(CFG["kitchen"])}</p>
<h1>{e(TITLE)}</h1><p class="sub">{e(CFG["subtitle"])}</p><p class="count">{len(RECIPES)} recipes</p>
<p class="dl"><a class="button" href="cookbook.pdf">Download the printable PDF</a></p></div></header>
<div class="toc"><h2>Contents</h2><input id="q" type="search" placeholder="Search recipes or ingredients…" aria-label="Search recipes or ingredients" autocomplete="off">
<p id="none" role="status" hidden>No recipes found.</p>{toc}</div></main>{SEARCH_JS}"""
    (ROOT / "index.html").write_text(page(TITLE, body, desc=CFG["subtitle"]), encoding="utf-8")
    flat = [r for _, rs in secs for r in rs]
    for i, r in enumerate(flat):
        photo = f'<img class="photo" src="../img/{r["id"]}.jpg" alt="{e(r["title"])}" width="900" height="600">' if has_photo(r) else ""
        prev = f'<a href="{flat[i-1]["id"]}.html">← {e(flat[i-1]["title"])}</a>' if i else "<span></span>"
        nxt = f'<a href="{flat[i+1]["id"]}.html">{e(flat[i+1]["title"])} →</a>' if i + 1 < len(flat) else "<span></span>"
        body = (f'<nav class="top"><a href="../index.html">← {e(TITLE)}</a></nav><main>{photo}{article(r, "❄️")}'
                f'<nav class="pager">{prev}{nxt}</nav></main>')
        (rdir / f'{r["id"]}.html').write_text(page(f'{r["title"]} · {TITLE}', body, "../", f'{r["section"]} · {r["kosher"]}'), encoding="utf-8")
    shutil.copy(SRC / "web.css", ROOT / "web.css")
    (ROOT / "manifest.webmanifest").write_text(json.dumps({
        "name": TITLE, "short_name": "Cookbook", "start_url": "./index.html", "display": "standalone",
        "background_color": "#f4f5ef", "theme_color": "#445f4c",
        "icons": [{"src": f"icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}, indent=1))
    print(f"Website: {len(flat)} recipes, {sum(map(has_photo, flat))} photos")
    for r in flat:
        if not has_photo(r):
            print("  no photo:", r["title"])


def build_pdf():
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
    fc = FontConfiguration()
    css = CSS(string=(SRC / "print.css").read_text().replace("FONTDIR", (SRC / "fonts").as_uri()), font_config=fc)

    def doc(b):
        return HTML(string=f'<html lang="en"><head><title>{e(TITLE)}</title></head><body>{b}</body></html>', base_url=str(ROOT)).render(
            stylesheets=[css], font_config=fc)

    def block(r, h=None, fit=0, side=""):
        style = f' style="height:{h}in"' if h else ""
        ph = f'<img class="photo"{style} src="img/{r["id"]}.jpg" alt="">' if has_photo(r) else ""
        cls = f" fit{fit}" if fit else ""
        art = article(r, FLAKE, f' data-sec="{e(r["section"])}"', "h2")
        if side:  # photo at the foot of one column instead of across the top
            end = {"left": '</div><div class="directions">', "right": '</div></div><div class="boxes">'}[side]
            art, ph = art.replace(end, ph + end, 1), ""
        return f'<div class="rblock{cls}" id="{r["id"]}">{ph}{art}</div>'

    # Every recipe must fit on one page. Trim the photo first, then tighten
    # the spacing and text a little at a time (.fit1 to .fit4 in print.css), and for
    # the longest ones move the photo to the foot of a column.
    steps = [(None, 0), (1.9, 0), (None, 1), (1.9, 1), (1.5, 1),
             *((h, fit, side) for h, fit in ((1.5, 1), (1.5, 2), (1.2, 2), (1.2, 3), (1.0, 4)) for side in ("left", "right")),
             (1.2, 2), (1.2, 3)]

    def fitted(r):
        for step in steps:
            b = block(r, *step)
            if len(doc(b).pages) == 1:
                if step[1]:
                    print(f"  tightened {step}: {r['title']}")
                return b
        raise SystemExit(f"{r['title']} does not fit on one PDF page: shorten it or add a tighter step")

    toc = body = ""
    for s, rs in ordered():
        toc += f'<li class="tsec">{e(s)}</li>' + "".join(f'<li class="trec"><a href="#{r["id"]}">{e(r["title"])}</a></li>' for r in rs)
        body += f'<section class="divider"><div class="rule-line"></div><h2>{e(s)}</h2><div class="rule-line"></div></section>'
        body += "".join(fitted(r) for r in rs)
    cover = (f'<section class="cover"><div class="arch">{SPRIG.format(54)}<p class="small">{e(CFG["kitchen"])}</p>'
             f'<h1>{e(TITLE)}</h1><p class="sub">{e(CFG["subtitle"])}</p></div></section>')
    d = doc(cover + f'<section class="toc"><h2>Contents</h2><ul>{toc}</ul></section>' + body)
    d.write_pdf(ROOT / "cookbook.pdf")
    print(f"PDF: {len(d.pages)} pages, {(ROOT/'cookbook.pdf').stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    build_web()
    if "--no-pdf" not in sys.argv:
        build_pdf()
