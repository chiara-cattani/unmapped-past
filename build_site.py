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
import zlib
from pathlib import Path

ROOT = Path(__file__).parent
SITE = ROOT / "site"
E = html.escape
LANG = "en"   # set by build(); every other language is built in its own folder
LANGS = {"en": "English", "nl": "Nederlands", "it": "Italiano"}
R = ""        # path prefix from a page to the site root ("" or "../")
UI = {l: json.loads((SITE / f"{l}_ui.json").read_text(encoding="utf-8")) for l in LANGS if l != "en"}
CONTENT = {l: json.loads((SITE / f"{l}.json").read_text(encoding="utf-8")) for l in LANGS if l != "en"}
MISSING = set()


def sub(lang):
    return "" if lang == "en" else lang + "/"


def T(s):
    """Interface text in the current language."""
    if LANG == "en":
        return s
    if s not in UI[LANG]:
        MISSING.add((LANG, s))
        return s
    return UI[LANG][s]

STATUS_LABEL = {"confirmed": "Solved", "strong-candidate": "Prime suspect", "open": "Cold case", "rejected": "Closed"}
STAMP = {"confirmed": "SOLVED", "strong-candidate": "PRIME SUSPECT", "open": "COLD CASE", "rejected": "CLOSED"}
PLURAL = {"confirmed": "solved", "rejected": "closed", "strong-candidate": "prime suspects", "open": "cold cases"}
STATUS_ORDER = ["confirmed", "strong-candidate", "open", "rejected"]
VERDICT_LABEL = {"prime": "Prime suspect", "possible": "Possible", "unlikely": "Unlikely",
                 "eliminated": "Eliminated", "herring": "Red herring"}
STATE_LABEL = {"known": "Known", "likely": "Likely", "unknown": "Unknown"}
SLOTS = [("where", "WHERE"), ("what", "WHAT"), ("when", "WHEN")]
SLOT_MARK = {"known": "&#9679;", "likely": "&#9680;", "unknown": "&#9675;"}

PAGE = """<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="{author}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site_name}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
{alternates}<link rel="alternate" hreflang="x-default" href="{alt_en}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%233b2415'/%3E%3Cpath d='M16 5l10 11-10 11L6 16z' fill='%23e0a52b'/%3E%3C/svg%3E">
{jsonld}<link rel="stylesheet" href="{root}style.css?v={ver}">
</head><body>
<header><a class="brand" href="index.html"><span class="mono">&#9670;</span> {site_name}</a>
<nav><a href="index.html">{t_board}</a><a href="help.html">{t_help}</a><a href="toolkit.html">{t_tool}</a><a href="method.html">{t_how}</a><a href="about.html">{t_about}</a>{switches}</nav></header>
<div class="banner">{t_banner}</div>
<main>{body}</main>
<footer>
<p>{site_name} &middot; {t_by} <a href="about.html">{author}</a> &middot; {t_updated} {updated}</p>
<p class="rights">{t_rights1} <a href="{feedback}">{t_rights2}</a> {t_rights3}</p>
</footer>
<div id="lightbox" class="lightbox" role="dialog" aria-modal="true" aria-label="{t_enlarge}" hidden><button class="lb-close" aria-label="{t_close}">&times;</button><div class="lb-body"></div></div>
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


def page(title, body, data, desc="", path="", jsonld=None, image="mystery-8474.jpg"):
    ld = ""
    if jsonld:
        ld = '<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"
    base = data["site"]["base_url"]
    switches = "".join(f'<a class="lang" href="{E(R + sub(l) + (path or "index.html"))}" hreflang="{l}" lang="{l}">{n}</a>' for l, n in LANGS.items() if l != LANG)
    alternates = "".join(f'<link rel="alternate" hreflang="{l}" href="{E(base + sub(l) + path)}">\n' for l in LANGS)
    return PAGE.format(
        title=E(title), desc=E(desc or data["site"]["tagline"]), body=body, root=R, lang=LANG,
        og=E(base + "img/" + image), author=E(data["site"]["author"]), canon=E(base + sub(LANG) + path), jsonld=ld,
        alt_en=E(base + path), alternates=alternates, switches=switches,
        t_board=T("The Case Board"), t_help=T("Help wanted"), t_tool=T("Toolkit"), t_how=T("How to play"), t_about=T("About"),
        t_banner=T("Work in progress. Every finding is a hypothesis unless it carries the SOLVED stamp."),
        t_by=T("a project by"), t_updated=T("updated"), t_close=T("Close"), t_enlarge=T("Enlarge"),
        t_rights1=T("Images are historical items shown for identification and research. Each one carries its credit and a link to its source. We have not verified the rights to every image individually. If you hold rights and want something removed,"),
        t_rights2=T("tell us here"), t_rights3=T("and we will take it down. We do not try to identify private people in these images."),
        site_name=E(data["site"]["name"]), updated=E(data["site"]["updated"]),
        feedback=E(data["site"]["feedback_url"]), ver=asset_version(),
    )


def stamp(status):
    return f'<span class="stamp {E(status)}">{E(T(STAMP[status]))}</span>'


def review_html(c):
    """Shown while a finding is with an archive or a local expert."""
    if c["status"] == "confirmed":
        return f"<aside class='review done'><b>{T('Confirmed')}</b><p>{E(c['reviewed_by']['text'])}</p></aside>"
    if not c.get("review"):
        return ""
    return f"<aside class='review'><b>{T('Waiting for confirmation')}</b><p>{E(c['review']['text'])}</p></aside>"


def letter_card(l, tilt, link=""):
    return (f"<blockquote class='letter' style='--tilt:{tilt}deg'><p>{E(l['text'])}</p><div class='sig'><b>{E(l['from'])}</b>"
            f"<small>{T('Translated from Dutch, ')}<time>{E(l['date'])}</time></small>{link}</div></blockquote>")


def letters_html(c):
    """Answers from archives and local experts. Institution only, never a person's name without permission."""
    if not c.get("letters"):
        return ""
    cards = "".join(letter_card(l, (-0.8, 0.9)[i % 2]) for i, l in enumerate(c["letters"]))
    return f"<h2>{T('Letters to the detective')}</h2><div class='letters'>{cards}</div>"


def letters_home(cases):
    seen, cards = set(), ""
    for c in cases:
        for l in c.get("letters", []) if c["status"] == "confirmed" else []:
            if l["text"] not in seen and not l.get("case_only"):
                cards += letter_card(l, (-0.8, 0.9, -0.4)[len(seen) % 3], f"<a href='{E(c['slug'])}.html'>{E(c['title'])}</a>")
                seen.add(l["text"])
    return f"<h2>{T('Letters to the detective')}</h2><p class='hintline'>{T('What archives and local experts wrote back.')}</p><div class='letters'>{cards}</div>" if cards else ""


def streetview_html(c):
    """A plain link to the place today. Google's pictures may not be copied to this site, so we only point to them."""
    s = c.get("streetview")
    if not s:
        return ""
    url = (f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={s['lat']},{s['lon']}"
           + "".join(f"&{k}={s[k]}" for k in ("pano", "heading", "pitch", "fov") if k in s))
    return f"<p><a class='btn' href='{E(url)}' rel='noopener noreferrer'>{E(s.get('label') or T('See the place today in Google Street View'))}</a></p>"


def ul(items):
    if not items:
        return f"<p class='none'>{T('Nothing yet.')}</p>"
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
<button class="zoom" type="button" aria-label="{T('Enlarge exhibit')} {letter}">
<div class="frame"><img src="{R}img/{E(im['file'])}" alt="{E(im['caption'])}" loading="lazy">{pins_html(im.get('pins'))}</div>
</button>
<figcaption><strong>{T('Exhibit')} {letter}.</strong> {E(im['caption'])}{pinlist(im.get('pins'))}
<small>{T('Credit')}: {E(im['credit'])} &middot; <a href="{E(im['source'])}" rel="noopener">{T('source')}</a></small></figcaption></figure>"""


def envelope_html(env):
    cards = ""
    for key, label in SLOTS:
        s = env[key]
        note = f"<p class='note'>{E(s['note'])}</p>" if s.get("note") else ""
        cards += f"""<div class="slot {E(s['state'])}"><div class="slot-top">{T(label)}</div>
<div class="slot-state">{SLOT_MARK[s['state']]} {E(T(STATE_LABEL[s['state']]))}</div>
<div class="slot-answer">{E(s['answer'])}</div>{note}</div>"""
    return f'<div class="envelope">{cards}</div>'


def questions_html(c):
    if not c.get("questions"):
        return f"<p class='none'>{T('No suspects yet. The notebook is blank: that is your chance.')}</p>"
    out = ""
    for qi, q in enumerate(c["questions"]):
        opts = ""
        for oi, o in enumerate(q["options"]):
            oid = f"{c['id']}-{qi}-{oi}"
            opts += f"""<li class="suspect {E(o['verdict'])}" data-key="{E(oid)}">
<button type="button" class="token" data-marks="{T('maybe')}|{T('no')}|{T('yes')}" aria-label="{T('Mark in your notebook')}: {E(o['name'])}"><span class="tk"></span></button>
<div class="sbody"><strong>{E(o['name'])}</strong> <span class="tag {E(o['verdict'])}">{E(T(VERDICT_LABEL[o['verdict']]))}</span>
<p>{E(o['why'])}</p></div></li>"""
        out += f"""<div class="question"><h3>{E(q['q'])}</h3>
<p class="hintline">{T('Click a token to mark it in your own notebook: unmarked, ? maybe, &#10007; no, &#10003; yes. Tags show what our evidence says.')}</p>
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
            for i, im in enumerate(c["images"])]
    known = []
    for key, label in SLOTS:
        s = c["envelope"][key]
        if s["state"] in ("known", "likely"):
            known.append({"kind": "note", "title": T(label), "text": s["answer"],
                          "state": "known" if s["state"] == "known" else "likely", "w": 18})
    for t in c["clues"][:3]:
        known.append({"kind": "note", "title": T("Clue"), "text": _short(t, 120), "state": "known", "w": 18})
    ruled = [{"kind": "ruled", "title": T("Ruled out"), "text": _short(t, 100), "state": "missing", "w": 18} for t in c["rejected"][:3]]
    missing = []
    for key, label in SLOTS:
        if c["envelope"][key]["state"] == "unknown":
            missing.append({"kind": "missing", "title": T(label) + "?", "text": c["envelope"][key]["answer"], "state": "missing", "w": 18})
    for t in c["open"][:2]:
        missing.append({"kind": "missing", "title": T("Still hidden"), "text": _short(t, 110), "state": "missing", "w": 18})
    # Every exhibit goes on the board, three to a row; extra rows make the board taller.
    photo_rows = [imgs[i:i + 3] for i in range(0, len(imgs), 3)]
    extra = 380 * max(0, len(photo_rows) - 1)
    H = 1000 + extra
    rows = [(r, 30 + 380 * i) for i, r in enumerate(photo_rows)]
    rows += [(known[:4], 410 + extra), (ruled, 620 + extra), (missing[:4], 810 + extra)]
    for items, y in rows:
        if items:
            row(items, round(100 * y / H, 1))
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
    return {"h": H, "nodes": nodes, "links": links}


def full_board(c):
    """The case's board plus every picture and every written source that is not on it yet,
    in rows of four below the rest. Notes that already tell about a source get a link to it."""
    base = c.get("board") or auto_board(c)
    nodes = [dict(n) for n in base["nodes"]]
    links = list(base["links"])
    H = base.get("h", 900)
    if c.get("reviewed_by") and not c.get("board"):
        links.append({"a": nodes[0]["id"], "b": "rv", "label": "", "style": "solid"})
    ids = {n["id"]: n for n in nodes}
    shown = {n["image"] for n in nodes if n["kind"] == "photo"}
    extra = []
    if c.get("reviewed_by") and not c.get("board"):
        extra.append({"id": "rv", "kind": "note", "title": T("Independent check: yes"), "text": c["reviewed_by"]["text"], "state": "known"})
    for i, im in enumerate(c["images"]):
        if im["file"] not in shown:
            extra.append({"id": f"xi{i}", "kind": "photo", "image": im["file"], "title": im.get("title") or _short(im["caption"], 60),
                          "state": "known", "to": im.get("to")})
    for i, e in enumerate(c["evidence"]):
        p = e.get("proof")
        if p and p.get("node") in ids:
            n = ids[p["node"]]
            n["urls"] = n.get("urls", []) + [e["url"]]
        elif p:
            extra.append({"id": f"xe{i}", "kind": "paper", "title": T(p["type"]), "text": e.get("text") or e["label"], "urls": [e["url"]],
                          "state": "known", "to": p["to"]})
    if not extra:
        return {"h": H, "nodes": nodes, "links": links}
    rows = [extra[i:i + 4] for i in range(0, len(extra), 4)]
    heights = [345 if any(n["kind"] == "photo" for n in r) else 265 for r in rows]
    total = H + sum(heights)
    for n in nodes:
        n["y"] = round(n["y"] * H / total, 2)
    top = H + 10
    for r, h in zip(rows, heights):
        aim = lambda n: ids[n["to"]]["x"] if n.get("to") in ids else 50
        r.sort(key=aim)   # keeps the threads from crossing
        for i, n in enumerate(r):
            x = min(86, max(14, aim(n))) if len(r) == 1 else 100 * (i + 0.5) / len(r)
            n["x"], n["y"], n["w"] = round(x, 1), round(100 * top / total, 2), 20
            to = n.pop("to", None)
            if n["id"] != "rv":
                links.append({"a": to if to in ids else nodes[0]["id"], "b": n["id"], "label": "", "style": "solid"})
        nodes += r
        top += h
    return {"h": total, "nodes": nodes, "links": links}


def papers_html(c):
    """Written sources as exhibits of their own."""
    papers = [e for e in c["evidence"] if e.get("proof")]
    if not papers:
        return ""
    cards = "".join(f'''<div class="paper"><h3>{T(e["proof"]["type"])}</h3><p>{E(e.get("text") or e["label"])}</p>
<a href="{E(e["url"])}" rel="noopener">{T("Read the source")}</a></div>''' for e in papers)
    return f'''<h3 class="papers-h">{T("Written proof")}</h3>
<p class="hintline">{T("Newspapers, books, archives and other sources behind the case. Most are linked, not copied, because of their rights.")}</p>
<div class="papers">{cards}</div>'''


def board_html(c):
    b = full_board(c)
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
            labels += (f'<span class="slabel {E(st)}" data-c="{x1:.0f},{y1:.0f},{mx:.0f},{my + 14:.0f},{x2:.0f},{y2:.0f},{H}" style="left:{(a["x"] + z["x"]) / 2:.1f}%;'
                       f'top:{((a["y"] + z["y"]) / 2) + 14 * 100 / H / 2 + 0.6:.1f}%">{E(lk["label"])}</span>')
    count = {"known": 0, "likely": 0, "missing": 0}
    for n in b["nodes"]:
        if n["kind"] != "ruled":
            count[n["state"]] += 1
        tilt = ((zlib.crc32(n["id"].encode()) % 5) - 2) * 0.9
        style = f'left:{n["x"]}%;top:{n["y"]}%;width:{n.get("w", 15)}%;--tilt:{tilt}deg'
        if n["kind"] == "photo":
            im = by_img[n["image"]]
            cards += f"""<figure class="bnode photo {E(n['state'])}" style="{style}"><i class="bpin"></i>
<button class="zoom" type="button" aria-label="{T('Enlarge')}: {E(n.get('title', ''))}"><div class="frame"><img src="{R}img/{E(im['file'])}" alt="{E(im['caption'])}">{pins_html(im.get('pins'))}</div></button>
<figcaption><b>{E(n.get('title', ''))}</b><span class="more"><br>{E(im['caption'])}{pinlist(im.get('pins'))}<small>{T('Credit')}: {E(im['credit'])} &middot; <a href="{E(im['source'])}" rel="noopener">{T('source')}</a></small></span></figcaption></figure>"""
        else:
            word = {"note": "", "missing": T("MISSING"), "ruled": T("RULED OUT"), "paper": ""}[n["kind"]]
            src = "".join(f' <a class="nsrc" href="{E(x)}" rel="noopener">{T("source")}</a>' for x in n.get("urls", []))
            cards += f"""<div class="bnode {E(n['kind'])} {E(n['state'])}" style="{style}"><i class="bpin"></i>
<h4>{E(n.get('title', word))}</h4><p>{E(n['text'])}{src}</p></div>"""
    legend = (f'<div class="blegend"><span><i class="bpin known"></i> {T("known")}</span><span><i class="bpin likely"></i> {T("hypothesis")}</span>'
              f'<span><i class="bpin missing"></i> {T("missing")}</span><span><svg width="38" height="8"><path class="string solid" fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round" d="M0,4 L38,4"/></svg> ' + T("supported link") + '</span>'
              '<span><svg width="38" height="8"><path class="string dashed" fill="none" stroke="#c0281f" stroke-width="3" stroke-linecap="round" stroke-dasharray="9 7" d="M0,4 L38,4"/></svg> ' + T("guess") + '</span>'
              '<span><svg width="38" height="8"><path class="string missing" fill="none" stroke="#1e1a12" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="3 8" d="M0,4 L38,4"/></svg> ' + T("the gap") + '</span></div>')
    tally = (f'<p class="tally"><b>{count["known"]}</b> {T("known")} &middot; <b>{count["likely"]}</b> {T("hypothesis") if count["likely"] == 1 else T("hypotheses")} &middot; '
             f'<b>{count["missing"]}</b> {T("missing") if count["missing"] == 1 else T("are missing").replace("are ", "")}</p>')
    return f"""<h2>{T('The Evidence Board')}</h2>
<p class="hintline">{T('Follow the red thread. Click any photograph to enlarge it. Dashed cards are what we are still missing. On a phone, swipe sideways.')}</p>
{tally}{legend}
<div class="corkwrap"><div class="cork" style="aspect-ratio:1000/{H}">
<svg class="strings" style="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none" viewBox="0 0 1000 {H}" preserveAspectRatio="none" aria-hidden="true">{paths}</svg>
{labels}{cards}</div></div>"""


def case_page(c, data):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    tilts = [-1.6, 1.3, -0.8, 1.8, -1.2, 0.9]
    gallery = "".join(exhibit(im, letters[i], tilts[i % len(tilts)]) for i, im in enumerate(c["images"]))
    clues = "".join(
        f"<details class='clue'><summary><span class='cn'>{i}</span> {T('Clue card')}</summary><p>{E(t)}</p></details>"
        for i, t in enumerate(c["clues"], 1))
    steps = "".join(
        f"<li><strong>{E(s['title'])}.</strong> {E(s['text'])}</li>" for s in c["steps"])
    ev = "".join(f'<li><a href="{E(e["url"])}" rel="noopener">{E(e["label"])}</a></li>' for e in c["evidence"])
    log = "".join(f"<li><time>{E(l['date'])}</time> {E(l['text'])}</li>" for l in c["log"])
    body = f"""
<p class="crumb"><a href="index.html">&larr; {T('The Case Board')}</a></p>
<section class="dossier">
<div class="dos-head"><div><p class="caseno">{T('CASE FILE No.')} {E(c['id'])}</p><h1>{E(c['title'])}</h1>
<p class="place">{E(c['place'])}</p></div>{stamp(c['status'])}</div>
<p class="statusnote">{E(c['status_note'])}</p>
{review_html(c)}
<p class="summary">{E(c['summary'])}</p>
<p><a href="{E(c['forum'])}" rel="noopener">{E(c.get('source_label') or T('Original forum thread'))}</a></p>
{streetview_html(c)}
</section>
{letters_html(c)}
{board_html(c)}
<h2>{T('The Exhibits')}</h2><p class="hintline">{T('Click an exhibit to look closer. Numbered pins mark what to look at.')}</p>
<div class="gallery">{gallery}</div>
{papers_html(c)}
<h2>{T('The Solution Envelope')}</h2>
<p class="hintline">{T('Like the envelope in the board game: Where, What and When. Filled circle: known. Half: our best guess. Empty: still hidden.')}</p>
{envelope_html(c['envelope'])}
<h2>{T('Clue Cards')}</h2><p class="hintline">{T('Tap a card to turn it over.')}</p><div class="clues">{clues}</div>
<h2>{T('The Suspects')}</h2>{questions_html(c)}
<h2>{T('The Trail')}</h2><ol class="steps">{steps}</ol>
<div class="two"><div><h2>{T('Ruled Out')}</h2>{ul(c['rejected'])}</div><div><h2>{T('Still Hidden')}</h2>{ul(c['open'])}</div></div>
<h2>{T('Help the Detective')}</h2>{ul(c['hints'])}
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">{T('Share a tip or a source')}</a></p>
<h2>{T('Sources')}</h2><ul>{ev}</ul>
<h2>{T('Case Log')}</h2><ul class="log">{log}</ul>
"""
    return page(f"{T('Case')} {c['id']}: {c['title']} - {data['site']['name']}", body, data, c["summary"], f"{c['slug']}.html", image=c["images"][0]["file"])


def card(c):
    thumb = c["images"][0]
    slots = "".join(f"<span class='ms {E(c['envelope'][k]['state'])}' title='{T(lab)}: {E(T(STATE_LABEL[c['envelope'][k]['state']]))}'>{T(lab).capitalize()} {SLOT_MARK[c['envelope'][k]['state']]}</span>"
                    for k, lab in SLOTS)
    waiting = f"<div class='waiting'>{T('Waiting for confirmation')}</div>" if c.get("review") else ""
    return f"""<a class="folder" href="{E(c['slug'])}.html">
<div class="tab">{T('CASE')} {E(c['id'])}</div>
<div class="thumb"><img src="{R}img/{E(thumb['file'])}" alt="" loading="lazy">{stamp(c['status'])}</div>
<h3>{E(c['title'])}</h3><p>{E(_short(c['summary'], 150))}</p>
<div class="minislots">{slots}</div>{waiting}</a>"""


MAP_H = 850                       # the cork is 1000 units wide and this high
MAP_BOX = (205, 24, 590, 802)     # the paper map on it: x, y, width, height


def map_xy(lat, lon):
    """Longitude and latitude to units on the paper map (a plain projection, good enough for one small country)."""
    k = 220
    return 33 + (lon - 3.36) * 0.6135 * k, 98 + (53.56 - lat) * k


def province_of(lat, lon, provinces):
    for name, rings in provinces.items():
        for r in rings:
            inside = False
            for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
                if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                    inside = not inside
            if inside:
                return name
    return None


def spread(points, gap=19):
    """Push pins that would cover each other a little apart."""
    pts = [list(p) for p in points]
    for _ in range(200):
        moved = False
        for i in range(len(pts)):
            for j in range(i):
                dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
                d = (dx * dx + dy * dy) ** 0.5
                if d < gap - 0.1:
                    if d < 0.01:
                        dx, dy, d = 1, 0, 1
                    m = (gap - d) / 2
                    pts[i][0] += dx / d * m; pts[i][1] += dy / d * m
                    pts[j][0] -= dx / d * m; pts[j][1] -= dy / d * m
                    moved = True
        if not moved:
            break
    return pts


def map_html(cases, data):
    """The Netherlands on the cork: a pin for every placed case, the cold cases around it."""
    prov = json.loads((SITE / "nl_map.json").read_text(encoding="utf-8"))["provinces"]
    bx, by, bw, bh = MAP_BOX
    placed = [c for c in cases if c.get("map") and not c["map"].get("guess")]
    cold = [c for c in cases if c["status"] == "open"]
    guesses = [c for c in cold if c.get("map")]
    shapes = ""
    for rings in prov.values():
        xy = [[map_xy(la, lo) for lo, la in r] for r in rings]
        d = "".join("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in r) + "Z" for r in xy)
        shapes += f'<path class="prov" d="{d}"/>'
    spots = placed + guesses
    xy = spread([map_xy(c["map"]["lat"], c["map"]["lon"]) for c in spots])
    pins = ""
    for c, (x, y) in zip(spots, xy):
        state = "missing" if c["map"].get("guess") else "known" if c["status"] == "confirmed" else "likely"
        side = ("below" if y < bh * .42 else "above") + (" toleft" if x > bw * .72 else " toright" if x < bw * .28 else "")
        im = c["images"][0]
        pins += (f'<a class="mpin {state} {side}" href="{E(c["slug"])}.html" style="left:{x / bw * 100:.2f}%;top:{y / bh * 100:.2f}%" aria-label="{E(c["title"])}: {E(c["place"])}">'
                 f'<i class="bpin {state}"></i><span class="mcard"><img src="{R}img/{E(im["file"])}" alt="" loading="lazy"><b>{E(c["title"])}</b><small>{E(c["place"])}</small></span></a>')
    half = (len(cold) + 1) // 2
    order = sorted(cold, key=lambda c: -c["map"]["lat"] if c.get("map") else 0)   # guesses first, north to south, on the left
    col_l, col_r = order[:half], order[half:]
    spot_of = {c["slug"]: q for c, q in zip(spots, xy)}
    cards, threads = "", ""
    for col, x in ((col_l, 9.9), (col_r, 90.1)):
        for i, c in enumerate(col):
            y = 4 + i * (94 / max(len(col), 4))
            tilt = ((zlib.crc32(c["id"].encode()) % 5) - 2) * 1.1
            im = c["images"][0]
            cards += (f'<a class="cold" href="{E(c["slug"])}.html" style="left:{x}%;top:{y:.1f}%;--tilt:{tilt:.1f}deg"><i class="bpin missing"></i>'
                      f'<img src="{R}img/{E(im["file"])}" alt="{E(im["caption"])}" loading="lazy"><b>{E(c["title"])}</b></a>')
            if c["slug"] in spot_of:
                x1, y1 = x * 10, y * MAP_H / 100
                x2, y2 = bx + spot_of[c["slug"]][0], by + spot_of[c["slug"]][1]
                threads += f'<path class="string dashed" {STRING_ATTR["dashed"]} d="M{x1:.1f},{y1:.1f} Q{(x1 + x2) / 2:.1f},{(y1 + y2) / 2 + 26:.1f} {x2:.1f},{y2:.1f}"/>'
    done = f'<span><i class="bpin known"></i> {T("solved and confirmed")}</span>' if any(c["status"] == "confirmed" for c in placed) else ""
    return f"""<h2>{T('The Map')}</h2>
<p class="hintline">{T('Each pin is the place where our evidence puts a photograph. The cold cases wait on the cork around the map. A red pin on the map is only a guess.')}</p>
<div class="blegend">{done}<span><i class="bpin likely"></i> {T('strong evidence, not yet confirmed')}</span><span><i class="bpin missing"></i> {T('only a guess')}</span></div>
<div class="mapboard" style="--ratio:1000/{MAP_H}">
<div class="nlmap" role="group" aria-label="{T('Map of the Netherlands with the cases pinned on it')}" style="left:{bx / 10}%;top:{by / MAP_H * 100:.2f}%;width:{bw / 10}%;aspect-ratio:{bw}/{bh}">
<svg viewBox="0 0 {bw} {bh}" aria-hidden="true">
<rect class="mframe" x="10" y="10" width="{bw - 20}" height="{bh - 20}"/><rect class="mframe thin" x="15" y="15" width="{bw - 30}" height="{bh - 30}"/>
<g class="coast">{shapes}</g><g>{shapes}</g>
<text class="sea" x="130" y="265" transform="rotate(-58 130 265)">{T('North Sea')}</text>
<g class="rose" transform="translate(92 118)"><circle r="33"/><circle r="26"/><path d="M0,-44L6,-6L44,0L6,6L0,44L-6,6L-44,0L-6,-6Z"/><path class="n" d="M0,-44L6,-6L0,0Z M0,44L-6,6L0,0Z M44,0L6,6L0,0Z M-44,0L-6,-6L0,0Z"/><text y="-49">N</text></g></svg>
{pins}</div>
<svg class="strings" viewBox="0 0 1000 {MAP_H}" preserveAspectRatio="none" aria-hidden="true">{threads}</svg>
<div class="colds{' dense' if half > 5 else ''}">{cards}</div></div>
<p class="hintline mcredit">{T('Province borders: CBS and Kadaster, via cartomap (CC BY 4.0).')}</p>"""


def index_page(data):
    cases = sorted(data["cases"], key=lambda c: STATUS_ORDER.index(c["status"]))
    counts = {s: sum(1 for c in cases if c["status"] == s) for s in STATUS_ORDER}
    stats = "".join(f"<div class='stat'><b>{counts[s]}</b><span>{(T(PLURAL[s]) if counts[s] != 1 and s in PLURAL else T(STATUS_LABEL[s]).lower())}</span></div>" for s in STATUS_ORDER if counts[s])
    n = sum(1 for c in cases if c.get("review"))
    with_expert = f"<p class='hintline'>{T('{n} findings are now with an archive or a local expert to be checked.').format(n=n)}</p>" if n > 1 else ""
    body = f"""
<section class="hero">
<p class="eyebrow">{T('A game of historical detection')}</p>
<h1>{E(data['site']['name'])}</h1>
<p class="lead">{E(data['site']['tagline'])}</p>
<div class="stats">{stats}</div>
{with_expert}
</section>
{map_html(cases, data)}
{letters_home(cases)}
<h2>{T('The Case Board')}</h2>
<p class="hintline">{T('Every folder is pinned to the board. Open one to see its own evidence wall with the red thread.')}</p>
<div class="board">{''.join(card(c) for c in cases)}</div>
<h2>{T('How to play')}</h2>
<ol class="howto"><li><strong>{T('Study the exhibits.')}</strong> {T('Old photographs, postcards and maps, with numbered pins.')}</li>
<li><strong>{T('Turn the clue cards.')}</strong> {T('What can really be seen, and what can only be guessed.')}</li>
<li><strong>{T('Open the solution envelope.')}</strong> {T('Where, What and When: which slots are filled, which are hidden.')}</li>
<li><strong>{T('Question the suspects.')}</strong> {T('Mark your own notebook, then help us break a case.')}</li></ol>
"""
    site = data["site"]
    ld = {"@context": "https://schema.org", "@type": "WebSite", "name": site["name"], "url": site["base_url"],
          "description": site["tagline"], "inLanguage": LANG, "author": person(data)}
    return page(f"{site['name']}: {T('unlocated historical photographs of the Netherlands, by')} {site['author']}", body, data,
                f"{site['tagline']} {T('A project by')} {site['author']} {T('on Dutch history and old photographs.')}", "", ld)


def person(data):
    site = data["site"]
    return {"@type": "Person", "name": site["author"], "url": site["base_url"] + "about.html",
            "jobTitle": "Statistical programmer and independent researcher of Dutch history",
            "knowsAbout": ["Dutch history", "Nederlandse geschiedenis", "historical photographs", "historische foto's"],
            "sameAs": [site["author_url"], "https://chiara-cattani.github.io/"]}


ABOUT = [
    ("en", "About", "{a} is a statistical programmer and an independent researcher of Dutch history. Unmapped Past is her project. She collects old photographs and postcards, mostly from the Netherlands, whose place nobody has identified, and tries to locate them with free public sources: archives, old newspapers and maps. Every step of the reasoning, the dead ends included, is shown on the case pages, so anyone can check the work or help. AI tools help with searching, comparing and writing; each case links to its sources, so every claim can be checked."),
    ("nl", "Over", "{a} is statistisch programmeur en onafhankelijk onderzoeker van de Nederlandse geschiedenis. Unmapped Past is haar project. Ze verzamelt oude foto's en ansichtkaarten, meestal uit Nederland, waarvan niemand weet waar ze gemaakt zijn, en zoekt die plekken op met vrij toegankelijke bronnen: archieven, oude kranten en kaarten. Elke stap van de redenering, ook de doodlopende sporen, staat op de dossierpagina's, zodat iedereen het werk kan controleren of kan helpen. AI-hulpmiddelen helpen bij het zoeken, vergelijken en schrijven; elke zaak verwijst naar de bronnen, zodat elke bewering te controleren is."),
    ("it", "Chi sono", "{a} è una programmatrice statistica e ricercatrice indipendente di storia olandese. Unmapped Past è il suo progetto: raccoglie fotografie e cartoline storiche, per lo più dei Paesi Bassi, di cui nessuno conosce il luogo, e cerca di individuarlo con fonti pubbliche gratuite come archivi, giornali d'epoca e mappe. Ogni passo del ragionamento, compresi i vicoli ciechi, è visibile nelle pagine dei casi, così chiunque può verificare il lavoro o dare una mano. Strumenti di IA aiutano a cercare, confrontare e scrivere; ogni caso rimanda alle fonti, così ogni affermazione si può controllare."),
]


def about_page(data):
    site = data["site"]
    a = site["author"]
    secs = "".join(f'<section lang="{lg}"><h2>{E(h)}</h2><p>{E(t.format(a=a))}</p></section>' for lg, h, t in ABOUT if lg == LANG)
    body = f"""
<h1>{E(a)}</h1>
<p class="lead">{T('Statistical programmer and independent researcher of Dutch history')}</p>
{secs}
<h2>{T('Contact')}</h2>
<p>{T('Tips, sources and corrections:')} <a href="{E(site['feedback_url'])}" rel="noopener">{T('the public issue tracker')}</a>. {T('Homepage:')} <a href="https://chiara-cattani.github.io/{sub(LANG)}">chiara-cattani.github.io</a>. {T('Code and data:')} <a href="{E(site['author_url'])}" rel="noopener">github.com/chiara-cattani</a>.</p>
"""
    ld = {"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": person(data)}
    return page(f"{a}: {T('researcher of Dutch history and historical photographs')} - {site['name']}", body, data,
                f"{a}, {T('statistical programmer and independent researcher of Dutch history, behind')} {site['name']}: {T('old photographs of the Netherlands located with public sources.')}",
                "about.html", ld)


def method_page(data):
    m = data["method"]
    legend = "".join(f"<li>{stamp(s)} {E(m['statuses'][s])}</li>" for s in STATUS_ORDER if any(c["status"] == s for c in data["cases"]))
    verdicts = "".join(f"<li><span class='tag {k}'>{E(T(v))}</span></li>" for k, v in VERDICT_LABEL.items())
    body = f"""
<h1>{T('How to play')}</h1>
<h2>{T('The stamps')}</h2><ul class="legend">{legend}</ul>
<h2>{T('The suspect tags')}</h2><ul class="legend inline">{verdicts}</ul>
<h2>{T('The rules of the house')}</h2>{ul(m['principles'])}
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">{T('Share a tip or a source')}</a></p>
"""
    return page(f"{T('How to play')} - {data['site']['name']}", body, data, path="method.html")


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
<a class="wthumb" href="{E(c['slug'])}.html"><img src="{R}img/{E(thumb)}" alt="" loading="lazy">{stamp(c['status'])}</a>
<div><p class="caseno">{T('CASE')} {E(c['id'])} &middot; {E(c['place'])}</p><h3><a href="{E(c['slug'])}.html">{E(c['title'])}</a></h3>
<h4>{T('What is missing')}</h4><ul>{gaps or "<li>" + T("Nothing listed.") + "</li>"}</ul>
<h4>{T('How you can help')}</h4><ul>{tips or "<li>" + T("Any idea is welcome.") + "</li>"}</ul></div></article>"""
    body = f"""
<h1>{T('Help Wanted')}</h1>
<p class="lead">{T('Every open question on one board: {total} tasks across {n} cases. Some need local knowledge or an old family album, some only need a person with a normal browser and patience.').format(total=total, n=sum(c["status"] != "confirmed" for c in cases))}</p>
<p><a class="btn" href="{E(data['site']['feedback_url'])}" rel="noopener">{T('Send a tip or a source')}</a> <span class="hintline">{T("Tips go to the public issue tracker. Please do not post private people's current addresses.")}</span></p>
<div class="wantedlist">{blocks}</div>
"""
    return page(f"{T('Help wanted')} - {data['site']['name']}", body, data, path="help.html")


def toolkit_page(data):
    """The free sources we actually use, so anyone can solve their own mystery photo."""
    groups = {}
    for r in data["method"]["resources"]:
        groups.setdefault(r["group"], []).append(r)
    out = ""
    for g, items in groups.items():
        lis = "".join(f'<li><a href="{E(r["url"])}" rel="noopener">{E(r["name"])}</a> - {E(r["what"])}</li>' for r in items)
        out += f"<h2>{E(g)}</h2><ul class='tools'>{lis}</ul>"
    steps = "".join(f"<li>{E(t)}</li>" for t in data["method"]["recipe"])
    body = f"""
<h1>{T("The Detective's Toolkit")}</h1>
<p class="lead">{T('Free sources and a recipe for locating an old photograph yourself. Everything here costs nothing.')}</p>
<h2>{T('The recipe')}</h2><ol class="steps">{steps}</ol>
{out}
<h2>{T('Open data')}</h2>
<p>{T('All case files are free to reuse:')} <a href="{R}data/cases.json">cases.json</a> ({T('everything on this site')}) {T('and')} <a href="{R}data/sources.csv">sources.csv</a> ({T('every source we cite, one row each')}). {T('Images keep the rights of their owners; see each credit.')}</p>
"""
    return page(f"{T('Toolkit')} - {data['site']['name']}", body, data, path="toolkit.html")


KEEP = {"url", "pano", "source", "file", "image", "slug", "id", "status", "style", "kind", "state", "verdict", "date",
        "a", "b", "author", "asked", "author_url", "base_url", "feedback_url", "forum", "updated", "proof", "to"}


def translate(o):
    """A copy of the case data with every text found translated to the current language."""
    if isinstance(o, str):
        return CONTENT[LANG].get(o, o)
    if isinstance(o, list):
        return [translate(v) for v in o]
    if isinstance(o, dict):
        return {k: (v if k in KEEP else translate(v)) for k, v in o.items()}
    return o


def write_pages(out, data):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.html"):
        old.unlink()
    (out / "index.html").write_text(index_page(data), encoding="utf-8")
    (out / "method.html").write_text(method_page(data), encoding="utf-8")
    (out / "help.html").write_text(help_page(data), encoding="utf-8")
    (out / "toolkit.html").write_text(toolkit_page(data), encoding="utf-8")
    (out / "about.html").write_text(about_page(data), encoding="utf-8")
    for c in data["cases"]:
        (out / f"{c['slug']}.html").write_text(case_page(c, data), encoding="utf-8")


def build(out_dir=None):
    global LANG, R
    out = Path(out_dir) if out_dir else SITE / "dist"
    data = json.loads((SITE / "cases.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    for f in ("style.css", "game.js"):
        shutil.copy(SITE / f, out / f)
    (out / "img").mkdir(exist_ok=True)
    used = {im["file"] for c in data["cases"] for im in c["images"]}
    for name in sorted(used):
        shutil.copy(SITE / "img" / name, out / "img" / name)
    LANG, R = "en", ""
    write_pages(out, data)
    try:
        for lang in CONTENT:
            LANG, R = lang, "../"
            write_pages(out / lang, translate(data))
    finally:
        LANG, R = "en", ""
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
    pages = ["", "about.html", "method.html", "help.html", "toolkit.html"] + [f"{c['slug']}.html" for c in data["cases"]]
    base = data["site"]["base_url"]
    urls = ""
    for pre in map(sub, LANGS):
        for pg in pages:
            urls += (f"<url><loc>{E(base + pre + pg)}</loc><lastmod>{E(data['site']['updated'])}</lastmod>"
                     + "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{E(base + sub(l) + pg)}"/>' for l in LANGS) + "</url>")
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                     'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + urls + "</urlset>\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else None))
