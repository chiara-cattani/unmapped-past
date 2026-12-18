"""Build the static Unmapped Past case-file site (a detective-game look) from site/cases.json.

Usage: python build_site.py [output_dir]   (default: site/dist)

Zero dependencies. Images come from site/img/ (made by prepare_site_images.py) and are
copied next to the pages. Every image needs a credit and a source link. Edit
site/cases.json to add or update a case, then rebuild and run the tests.
"""
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SITE = ROOT / "site"
E = html.escape

STATUS_LABEL = {"confirmed": "Solved", "strong-candidate": "Prime suspect", "open": "Cold case", "rejected": "Closed"}
STAMP = {"confirmed": "SOLVED", "strong-candidate": "PRIME SUSPECT", "open": "COLD CASE", "rejected": "CLOSED"}
STATUS_ORDER = ["confirmed", "strong-candidate", "open", "rejected"]
VERDICT_LABEL = {"prime": "Prime suspect", "possible": "Possible", "unlikely": "Unlikely",
                 "eliminated": "Eliminated", "herring": "Red herring"}
STATE_LABEL = {"known": "Known", "likely": "Likely", "unknown": "Unknown"}
SLOTS = [("where", "WHERE"), ("what", "WHAT"), ("when", "WHEN")]
SLOT_MARK = {"known": "&#9679;", "likely": "&#9680;", "unknown": "&#9675;"}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="{root}style.css?v={ver}">
</head><body>
<header><a class="brand" href="{root}index.html"><span class="mono">&#9670;</span> {site_name}</a>
<nav><a href="{root}index.html">The Case Board</a><a href="{root}help.html">Help wanted</a><a href="{root}toolkit.html">Toolkit</a><a href="{root}method.html">How to play</a></nav></header>
<div class="banner">Work in progress. Every finding is a hypothesis unless it carries the SOLVED stamp.</div>
<main>{body}</main>
<footer>
<p>{site_name} &middot; updated {updated}</p>
<p class="rights">Images are historical items shown for identification and research. Each one carries its credit and a link to its source. We have not verified the rights to every image individually. If you hold rights and want something removed, <a href="{feedback}">tell us here</a> and we will take it down. Private names and addresses are never shown.</p>
</footer>
<div id="lightbox" class="lightbox" hidden><button class="lb-close" aria-label="Close">&times;</button><div class="lb-body"></div></div>
<script src="{root}game.js?v={ver}"></script>
</body></html>
"""


def asset_version():
    import hashlib
    h = hashlib.sha1()
    for f in ("style.css", "game.js"):
        h.update((SITE / f).read_bytes())
    return h.hexdigest()[:10]


STRING_ATTR = {
    "solid": 'fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round"',
    "dashed": 'fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round" stroke-dasharray="9 7"',
    "missing": 'fill="none" stroke="#1e1a12" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="3 8"',
}


def page(title, body, data, desc=""):
    return PAGE.format(
        title=E(title), desc=E(desc or data["site"]["tagline"]), body=body, root="",
        site_name=E(data["site"]["name"]), updated=E(data["site"]["updated"]),
        feedback=E(data["site"]["feedback_url"]), ver=asset_version(),
    )


def stamp(status):
    return f'<span class="stamp {E(status)}">{E(STAMP[status])}</span>'


def ul(items):
    if not items:
        return "<p class='none'>Nothing yet.</p>"
    return "<ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>"


def pins_html(pins):
    out = ""
    for n, p in enumerate(pins or [], 1):
        side = " l" if float(p["x"]) > 55 else ""
        out += (f'<span class="pin{side}" style="left:{float(p["x"])}%;top:{float(p["y"])}%">'
                f'<i>{n}</i><b>{E(p["label"])}</b></span>')
    return out


def pinlist(pins):
    if not pins:
        return ""
    return '<span class="pinlist">' + " ".join(f"<b>{n}</b> {E(p['label'])}" for n, p in enumerate(pins, 1)) + "</span>"


def exhibit(im, letter, tilt):
    return f"""<figure class="polaroid" style="--tilt:{tilt}deg">
<button class="zoom" type="button" aria-label="Enlarge exhibit {letter}">
<div class="frame"><img src="img/{E(im['file'])}" alt="{E(im['caption'])}" loading="lazy">{pins_html(im.get('pins'))}</div>
</button>
<figcaption><strong>Exhibit {letter}.</strong> {E(im['caption'])}{pinlist(im.get('pins'))}
<small>Credit: {E(im['credit'])} &middot; <a href="{E(im['source'])}" rel="noopener">source</a></small></figcaption></figure>"""


def envelope_html(env):
    cards = ""
    for key, label in SLOTS:
        s = env[key]
        note = f"<p class='note'>{E(s['note'])}</p>" if s.get("note") else ""
        cards += f"""<div class="slot {E(s['state'])}"><div class="slot-top">{label}</div>
<div class="slot-state">{SLOT_MARK[s['state']]} {E(STATE_LABEL[s['state']])}</div>
<div class="slot-answer">{E(s['answer'])}</div>{note}</div>"""
    return f'<div class="envelope">{cards}</div>'


def questions_html(c):
    if not c.get("questions"):
        return "<p class='none'>No suspects yet. The notebook is blank: that is your chance.</p>"
    out = ""
    for qi, q in enumerate(c["questions"]):
        opts = ""
        for oi, o in enumerate(q["options"]):
            oid = f"{c['id']}-{qi}-{oi}"
            opts += f"""<li class="suspect {E(o['verdict'])}" data-key="{E(oid)}">
<button type="button" class="token" aria-label="Mark in your notebook: {E(o['name'])}"><span class="tk"></span></button>
<div class="sbody"><strong>{E(o['name'])}</strong> <span class="tag {E(o['verdict'])}">{E(VERDICT_LABEL[o['verdict']])}</span>
<p>{E(o['why'])}</p></div></li>"""
        out += f"""<div class="question"><h3>{E(q['q'])}</h3>
<p class="hintline">Click a token to mark it in your own notebook: unmarked, ? maybe, &#10007; no, &#10003; yes. Tags show what our evidence says.</p>
<ul class="suspects">{opts}</ul></div>"""
    return out


def _short(t, n):
    t = t.strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:.") + "..."


def auto_board(c):
    """A basic board for cases without a hand-made one: photos on top, then what we know,
    what is ruled out, and what is missing. Strings run from the main photo."""
    nodes, links = [], []

    def row(items, y):
        n = len(items)
        for i, it in enumerate(items):
            it["x"] = round(100 * (i + 1) / (n + 1), 1)
            it["y"] = y
            nodes.append(it)
    imgs = [{"id": f"i{i}", "kind": "photo", "image": im["file"], "title": _short(im["caption"], 60), "state": "known", "w": 22}
            for i, im in enumerate(c["images"][:3])]
    known = []
    for key, label in SLOTS:
        s = c["envelope"][key]
        if s["state"] in ("known", "likely"):
            known.append({"kind": "note", "title": label, "text": s["answer"],
                          "state": "known" if s["state"] == "known" else "likely", "w": 22})
    for t in c["clues"][:3]:
        known.append({"kind": "note", "title": "Clue", "text": _short(t, 120), "state": "known", "w": 22})
    ruled = [{"kind": "ruled", "title": "Ruled out", "text": _short(t, 100), "state": "missing", "w": 22} for t in c["rejected"][:3]]
    missing = []
    for key, label in SLOTS:
        if c["envelope"][key]["state"] == "unknown":
            missing.append({"kind": "missing", "title": label + "?", "text": c["envelope"][key]["answer"], "state": "missing", "w": 22})
    for t in c["open"][:2]:
        missing.append({"kind": "missing", "title": "Still hidden", "text": _short(t, 110), "state": "missing", "w": 22})
    rows = [(imgs, 3), (known[:4], 34), (ruled, 56), (missing[:4], 78)]
    for items, y in rows:
        if items:
            row(items, y)
    for i, n in enumerate(nodes):
        n.setdefault("id", f"n{i}")
    first = nodes[0]["id"]
    for n in nodes[1:]:
        if n["id"] == first:
            continue
        if n["kind"] == "photo":
            links.append({"a": first, "b": n["id"], "label": "", "style": "solid"})
        elif n["kind"] == "missing":
            links.append({"a": first, "b": n["id"], "label": "", "style": "missing"})
        else:
            links.append({"a": first, "b": n["id"], "label": "", "style": "dashed" if n["state"] == "likely" or n["kind"] == "ruled" else "solid"})
    return {"h": 900, "nodes": nodes, "links": links}


def board_html(c):
    b = c.get("board") or auto_board(c)
    H = b.get("h", 900)
    by_img = {im["file"]: im for im in c["images"]}
    ids = {n["id"]: n for n in b["nodes"]}
    paths, labels, cards = "", "", ""
    for lk in b["links"]:
        a, z = ids[lk["a"]], ids[lk["b"]]
        x1, y1, x2, y2 = a["x"] * 10, a["y"] * H / 100, z["x"] * 10, z["y"] * H / 100
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + 14
        st = lk.get("style", "solid")
        paths += f'<path class="string {E(st)}" {STRING_ATTR[st]} d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my + 14:.1f} {x2:.1f},{y2:.1f}"/>'
        if lk.get("label"):
            labels += (f'<span class="slabel {E(st)}" style="left:{(a["x"] + z["x"]) / 2:.1f}%;'
                       f'top:{((a["y"] + z["y"]) / 2) + 14 * 100 / H / 2 + 0.6:.1f}%">{E(lk["label"])}</span>')
    count = {"known": 0, "likely": 0, "missing": 0}
    for n in b["nodes"]:
        if n["kind"] == "ruled":
            continue
        count[n["state"]] += 1
        tilt = ((hash(n["id"]) % 5) - 2) * 0.9
        style = f'left:{n["x"]}%;top:{n["y"]}%;width:{n.get("w", 15)}%;--tilt:{tilt}deg'
        if n["kind"] == "photo":
            im = by_img[n["image"]]
            cards += f"""<figure class="bnode photo {E(n['state'])}" style="{style}"><i class="bpin"></i>
<button class="zoom" type="button" aria-label="Enlarge: {E(n.get('title', ''))}"><div class="frame"><img src="img/{E(im['file'])}" alt="{E(im['caption'])}" loading="lazy">{pins_html(im.get('pins'))}</div></button>
<figcaption><b>{E(n.get('title', ''))}</b><span class="more"><br>{E(im['caption'])}{pinlist(im.get('pins'))}<small>Credit: {E(im['credit'])} &middot; <a href="{E(im['source'])}" rel="noopener">source</a></small></span></figcaption></figure>"""
        else:
            word = {"note": "", "missing": "MISSING", "ruled": "RULED OUT"}[n["kind"]]
            cards += f"""<div class="bnode {E(n['kind'])} {E(n['state'])}" style="{style}"><i class="bpin"></i>
<h4>{E(n.get('title', word))}</h4><p>{E(n['text'])}</p></div>"""
    for n in b["nodes"]:
        if n["kind"] == "ruled":
            count["missing"] += 0
    legend = ('<div class="blegend"><span><i class="bpin known"></i> known</span><span><i class="bpin likely"></i> hypothesis</span>'
              '<span><i class="bpin missing"></i> missing</span><span><svg width="38" height="8"><path class="string solid" fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round" d="M0,4 L38,4"/></svg> supported link</span>'
              '<span><svg width="38" height="8"><path class="string dashed" fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round" stroke-dasharray="9 7" d="M0,4 L38,4"/></svg> guess</span>'
              '<span><svg width="38" height="8"><path class="string missing" fill="none" stroke="#1e1a12" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="3 8" d="M0,4 L38,4"/></svg> the gap</span></div>')
    tally = (f'<p class="tally"><b>{count["known"]}</b> known &middot; <b>{count["likely"]}</b> hypotheses &middot; '
             f'<b>{count["missing"]}</b> missing</p>')
    return f"""<h2>The Evidence Board</h2>
<p class="hintline">Follow the red thread. Click any photograph to enlarge it. Dashed cards are what we are still missing. On a phone, swipe sideways.</p>
{tally}{legend}
<div class="corkwrap"><div class="cork" style="aspect-ratio:1000/{H}">
<svg class="strings" style="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none" viewBox="0 0 1000 {H}" preserveAspectRatio="none" aria-hidden="true">{paths}</svg>
{labels}{cards}</div></div>"""


def case_page(c, data):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    tilts = [-1.6, 1.3, -0.8, 1.8, -1.2, 0.9]
    gallery = "".join(exhibit(im, letters[i], tilts[i % len(tilts)]) for i, im in enumerate(c["images"]))
    clues = "".join(
        f"<details class='clue'><summary><span class='cn'>{i}</span> Clue card</summary><p>{E(t)}</p></details>"
        for i, t in enumerate(c["clues"], 1))
    steps = "".join(
        f"<li><strong>{E(s['title'])}.</strong> {E(s['text'])}</li>" for s in c["steps"])
    ev = "".join(f'<li><a href="{E(e["url"])}" rel="noopener">{E(e["label"])}</a></li>' for e in c["evidence"])
    log = "".join(f"<li><time>{E(l['date'])}</time> {E(l['text'])}</li>" for l in c["log"])
    body = f"""
<p class="crumb"><a href="index.html">&larr; The Case Board</a></p>
<section class="dossier">
<div class="dos-head"><div><p class="caseno">CASE FILE No. {E(c['id'])}</p><h1>{E(c['title'])}</h1>
<p class="place">{E(c['place'])}</p></div>{stamp(c['status'])}</div>
<p class="statusnote">{E(c['status_note'])}</p>
<p class="summary">{E(c['summary'])}</p>
<p><a href="{E(c['forum'])}" rel="noopener">Original forum thread</a></p>
</section>
{board_html(c)}
<h2>The Exhibits</h2><p class="hintline">Click an exhibit to look closer. Numbered pins mark what to look at.</p>
<div class="gallery">{gallery}</div>
<h2>The Solution Envelope</h2>
<p class="hintline">Like the envelope in the board game: Where, What and When. Filled circle: known. Half: our best guess. Empty: still hidden.</p>
{envelope_html(c['envelope'])}
<h2>Clue Cards</h2><p class="hintline">Tap a card to turn it over.</p><div class="clues">{clues}</div>
<h2>The Suspects</h2>{questions_html(c)}
<h2>The Trail</h2><ol class="steps">{steps}</ol>
<div class="two"><div><h2>Ruled Out</h2>{ul(c['rejected'])}</div><div><h2>Still Hidden</h2>{ul(c['open'])}</div></div>
<h2>Help the Detective</h2>{ul(c['hints'])}
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">Share a tip or a source</a></p>
<h2>Sources</h2><ul>{ev}</ul>
<h2>Case Log</h2><ul class="log">{log}</ul>
"""
    return page(f"Case {c['id']}: {c['title']} - {data['site']['name']}", body, data, c["summary"])


def card(c):
    thumb = c["images"][0]
    slots = "".join(f"<span class='ms {E(c['envelope'][k]['state'])}' title='{lab}: {E(STATE_LABEL[c['envelope'][k]['state']])}'>{lab[0]}{SLOT_MARK[c['envelope'][k]['state']]}</span>"
                    for k, lab in SLOTS)
    return f"""<a class="folder" href="{E(c['slug'])}.html">
<div class="tab">CASE {E(c['id'])}</div>
<div class="thumb"><img src="img/{E(thumb['file'])}" alt="" loading="lazy">{stamp(c['status'])}</div>
<h3>{E(c['title'])}</h3><p>{E(c['summary'][:150].rstrip())}{'...' if len(c['summary']) > 150 else ''}</p>
<div class="minislots">{slots}</div></a>"""


def index_page(data):
    cases = sorted(data["cases"], key=lambda c: STATUS_ORDER.index(c["status"]))
    counts = {s: sum(1 for c in cases if c["status"] == s) for s in STATUS_ORDER}
    stats = "".join(f"<div class='stat'><b>{counts[s]}</b><span>{STATUS_LABEL[s].lower()}</span></div>" for s in STATUS_ORDER)
    body = f"""
<section class="hero">
<p class="eyebrow">A game of historical detection</p>
<h1>{E(data['site']['name'])}</h1>
<p class="lead">{E(data['site']['tagline'])}</p>
<div class="stats">{stats}</div>
</section>
<h2>The Case Board</h2>
<p class="hintline">Every folder is pinned to the board. Open one to see its own evidence wall with the red thread.</p>
<div class="board">{''.join(card(c) for c in cases)}</div>
<h2>How to play</h2>
<ol class="howto"><li><strong>Study the exhibits.</strong> Old photographs, postcards and maps, with numbered pins.</li>
<li><strong>Turn the clue cards.</strong> What can really be seen, and what can only be guessed.</li>
<li><strong>Open the solution envelope.</strong> Where, What and When: which slots are filled, which are hidden.</li>
<li><strong>Question the suspects.</strong> Mark your own notebook, then help us break a case.</li></ol>
"""
    return page(data["site"]["name"], body, data)


def method_page(data):
    m = data["method"]
    legend = "".join(f"<li>{stamp(s)} {E(m['statuses'][s])}</li>" for s in STATUS_ORDER)
    verdicts = "".join(f"<li><span class='tag {k}'>{E(v)}</span></li>" for k, v in VERDICT_LABEL.items())
    body = f"""
<h1>How to play</h1>
<h2>The stamps</h2><ul class="legend">{legend}</ul>
<h2>The suspect tags</h2><ul class="legend inline">{verdicts}</ul>
<h2>The rules of the house</h2>{ul(m['principles'])}
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">Share a tip or a source</a></p>
"""
    return page(f"How to play - {data['site']['name']}", body, data)


def help_page(data):
    """One task board with every open question and hint from every case."""
    cases = sorted(data["cases"], key=lambda c: STATUS_ORDER.index(c["status"]))
    blocks = ""
    total = 0
    for c in cases:
        if c["status"] == "confirmed":
            continue
        gaps = "".join(f"<li class='gap'>{E(t)}</li>" for t in c["open"])
        tips = "".join(f"<li class='tip'>{E(t)}</li>" for t in c["hints"])
        total += len(c["open"]) + len(c["hints"])
        thumb = c["images"][0]["file"]
        blocks += f"""<article class="wanted">
<a class="wthumb" href="{E(c['slug'])}.html"><img src="img/{E(thumb)}" alt="" loading="lazy">{stamp(c['status'])}</a>
<div><p class="caseno">CASE {E(c['id'])} &middot; {E(c['place'])}</p><h3><a href="{E(c['slug'])}.html">{E(c['title'])}</a></h3>
<h4>What is missing</h4><ul>{gaps or "<li>Nothing listed.</li>"}</ul>
<h4>How you can help</h4><ul>{tips or "<li>Any idea is welcome.</li>"}</ul></div></article>"""
    body = f"""
<h1>Help Wanted</h1>
<p class="lead">Every open question on one board: {total} tasks across {len(cases)} cases. Some need local knowledge or an old family album, some only need a person with a normal browser and patience.</p>
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">Send a tip or a source</a> <span class="hintline">Tips go to the public issue tracker. Please do not post private people's current addresses.</span></p>
<div class="wantedlist">{blocks}</div>
"""
    return page(f"Help wanted - {data['site']['name']}", body, data)


def toolkit_page(data):
    """The free sources we actually use, so anyone can solve their own mystery photo."""
    groups = {}
    for r in data["method"]["resources"]:
        groups.setdefault(r["group"], []).append(r)
    out = ""
    for g, items in groups.items():
        lis = "".join(f'<li><a href="{E(r["url"])}" rel="noopener">{E(r["name"])}</a> &ndash; {E(r["what"])}</li>' for r in items)
        out += f"<h2>{E(g)}</h2><ul class='tools'>{lis}</ul>"
    steps = "".join(f"<li>{E(t)}</li>" for t in data["method"]["recipe"])
    body = f"""
<h1>The Detective's Toolkit</h1>
<p class="lead">Free sources and a recipe for locating an old photograph yourself. Everything here costs nothing.</p>
<h2>The recipe</h2><ol class="steps">{steps}</ol>
{out}
<h2>Open data</h2>
<p>All case files are free to reuse: <a href="data/cases.json">cases.json</a> (everything on this site) and <a href="data/sources.csv">sources.csv</a> (every source we cite, one row each). Images keep the rights of their owners; see each credit.</p>
"""
    return page(f"Toolkit - {data['site']['name']}", body, data)


def build(out_dir=None):
    out = Path(out_dir) if out_dir else SITE / "dist"
    data = json.loads((SITE / "cases.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.html"):
        old.unlink()
    for f in ("style.css", "game.js"):
        shutil.copy(SITE / f, out / f)
    (out / "img").mkdir(exist_ok=True)
    used = {im["file"] for c in data["cases"] for im in c["images"]}
    for name in sorted(used):
        shutil.copy(SITE / "img" / name, out / "img" / name)
    (out / "index.html").write_text(index_page(data), encoding="utf-8")
    (out / "method.html").write_text(method_page(data), encoding="utf-8")
    (out / "help.html").write_text(help_page(data), encoding="utf-8")
    (out / "toolkit.html").write_text(toolkit_page(data), encoding="utf-8")
    import csv
    (out / "data").mkdir(exist_ok=True)
    (out / "data" / "cases.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "data" / "sources.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case", "status", "kind", "label", "url"])
        for c in data["cases"]:
            for e in c["evidence"]:
                w.writerow([c["id"], c["status"], "source", e["label"], e["url"]])
            for im in c["images"]:
                w.writerow([c["id"], c["status"], "image", im["credit"], im["source"]])
    for c in data["cases"]:
        (out / f"{c['slug']}.html").write_text(case_page(c, data), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else None))
