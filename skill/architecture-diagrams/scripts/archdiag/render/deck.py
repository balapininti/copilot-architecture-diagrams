"""A presentation of the estate: one self-contained HTML file of slides.

``deck_html`` turns a list of slides into a single file that opens in any browser with
nothing installed and nothing fetched: no web fonts, no script or style sheet from
elsewhere. Each slide is a 1920 by 1080 stage scaled to the window. Arrow keys, Page Up /
Down, Home / End and a click move between slides; ``N`` shows the notes for the slide; the
address keeps the slide (``#4``); printing gives one slide per page, for a PDF.

A slide is a dict. ``kind`` picks the layout:

* ``cover``     - ``title``, ``lede``, ``tags`` (short labels along the bottom)
* ``cards``     - ``cards``: dicts of ``tag``, ``title``, ``body``
* ``diagram``   - ``svg`` (a diagram exactly as a style drew it), ``foot``
* ``rows``      - ``rows``: dicts of ``tag``, ``title``, ``text``; ``tone`` colours the tag
* ``statement`` - ``title`` alone, large

Every kind takes ``eyebrow``, ``title``, ``lede`` and ``notes`` (a list of lines, shown
with ``N`` and printed under nothing). The pictures are the scan's own SVGs, placed
unchanged apart from being scaled to fit: the deck never draws or alters a link.
"""
from __future__ import annotations

import html
import re
from typing import Dict, List, Optional

W, H = 1920, 1080

_TONES = {"confirmed": "#1E5F9E", "partial": "#B8431A", "loose": "#B42318", "shared": "#8A5A2B",
          "": "#B8431A"}

_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:#0B1420;overflow:hidden;font-family:"Segoe UI",Arial,sans-serif}
#stage{position:absolute;left:50%;top:50%;width:1920px;height:1080px;transform-origin:0 0}
section{position:absolute;inset:0;display:none;flex-direction:column;gap:36px;padding:112px 128px;
background:#F5F3EC;color:#0F1B2A;overflow:hidden}
section.on{display:flex}
section.dark{background:#0F1B2A;color:#F5F3EC}
section.accent{background:#EA6F3C}
.eyebrow{font-family:Consolas,"Courier New",monospace;font-size:24px;font-weight:700;letter-spacing:2px;
color:#B8431A;text-transform:uppercase}
.dark .eyebrow{color:#F0895C}
.accent .eyebrow{color:#0F1B2A}
h1{font-size:104px;line-height:1.05;font-weight:700;letter-spacing:-2px}
h2{font-size:60px;line-height:1.1;font-weight:700;letter-spacing:-1px}
h3{font-size:30px;line-height:1.2;font-weight:700}
.lede{font-size:30px;line-height:1.4;color:#4A5565;max-width:1500px}
.dark .lede{color:#B9C4D0}
.head{display:flex;flex-direction:column;gap:14px}
.grow{flex:1;min-height:0}
.cover{justify-content:space-between}
.tags{display:flex;gap:48px;flex-wrap:wrap}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:32px}
.card{background:#FCFBF7;border:2px solid #D8D3C4;border-radius:16px;padding:32px;display:flex;
flex-direction:column;gap:12px}
.card .tag{font-family:Consolas,"Courier New",monospace;font-size:24px;font-weight:700;color:#B8431A}
.card .big{font-size:72px;font-weight:700;line-height:1}
.card .body{font-size:24px;line-height:1.4;color:#4A5565}
.panel{flex:1;min-height:0;background:#FFFFFF;border:2px solid #D8D3C4;border-radius:16px;padding:20px;
display:flex;align-items:center;justify-content:center}
.panel svg{width:100%;height:100%}
.foot{font-size:24px;line-height:1.35;color:#4A5565}
.rows{display:flex;flex-direction:column;gap:12px}
.row{display:flex;gap:28px;align-items:baseline;background:#FCFBF7;border:2px solid #D8D3C4;
border-radius:14px;padding:14px 28px}
.row .tag{font-family:Consolas,"Courier New",monospace;font-size:24px;font-weight:700;width:250px;flex:none}
.row .name{font-size:24px;font-weight:700;width:640px;flex:none;line-height:1.25;overflow-wrap:anywhere}
.row .text{font-size:24px;line-height:1.35;color:#4A5565;flex:1;overflow-wrap:anywhere}
.statement{font-size:88px;line-height:1.1;font-weight:700;letter-spacing:-1px;margin:auto 0}
.pageno{position:absolute;right:128px;bottom:44px;font-family:Consolas,"Courier New",monospace;
font-size:24px;color:#6A7380}
.dark .pageno{color:#8FA0B2}
aside{display:none}
#notes{position:fixed;left:0;right:0;bottom:0;max-height:40%;overflow:auto;background:#0B1420;
color:#E6EBF0;font-size:18px;line-height:1.5;padding:16px 28px;display:none;white-space:pre-wrap;
border-top:3px solid #EA6F3C}
#notes.on{display:block}
@media print{
@page{size:1920px 1080px;margin:0}
html,body{height:auto;overflow:visible;background:#fff}
#stage{position:static;transform:none!important;width:auto;height:auto}
section{position:relative;display:flex;width:1920px;height:1080px;page-break-after:always}
#notes{display:none!important}
}
"""

_JS = """
(function(){
var s=[].slice.call(document.querySelectorAll('section')),i=0,st=document.getElementById('stage'),
n=document.getElementById('notes');
function fit(){var k=Math.min(innerWidth/1920,innerHeight/1080);
st.style.transform='scale('+k+') translate(-50%,-50%)';}
function go(j){i=Math.max(0,Math.min(s.length-1,j));
s.forEach(function(e,x){e.className=e.className.replace(/ ?\\bon\\b/,'')+(x===i?' on':'');});
var a=s[i].querySelector('aside');n.textContent=a?a.textContent:'';
if(location.hash!=='#'+(i+1))history.replaceState(null,'','#'+(i+1));}
addEventListener('resize',fit);
addEventListener('keydown',function(e){var k=e.key;
if(k==='ArrowRight'||k==='PageDown'||k===' ')go(i+1);
else if(k==='ArrowLeft'||k==='PageUp')go(i-1);
else if(k==='Home')go(0);else if(k==='End')go(s.length-1);
else if(k==='n'||k==='N')n.className=n.className==='on'?'':'on';});
addEventListener('click',function(e){if(e.target.closest('a,#notes'))return;
go(i+(e.clientX<innerWidth/3?-1:1));});
addEventListener('hashchange',function(){go((parseInt(location.hash.slice(1),10)||1)-1);});
fit();go((parseInt(location.hash.slice(1),10)||1)-1);
})();
"""


def _e(text: object) -> str:
    return html.escape(str(text), quote=True)


def fit_svg(svg: str) -> str:
    """The SVG with its fixed width and height taken off the root, so it scales to the slide
    by its viewBox. Nothing inside it is touched."""
    m = re.match(r"<svg\b[^>]*>", svg)
    if not m:
        return svg
    root = m.group(0)
    size = re.search(r'\bwidth="([\d.]+)"[^>]*\bheight="([\d.]+)"', root)
    fitted = re.sub(r'\s(?:width|height)="[^"]*"', "", root)
    if "viewBox=" not in fitted and size:
        fitted = fitted[:-1] + ' viewBox="0 0 %s %s">' % (size.group(1), size.group(2))
    return fitted[:-1] + ' preserveAspectRatio="xMidYMid meet">' + svg[m.end():]


def _head(slide: Dict[str, object], big: bool = False) -> str:
    out = []
    if slide.get("eyebrow"):
        out.append('<p class="eyebrow">%s</p>' % _e(slide["eyebrow"]))
    if slide.get("title"):
        tag = "h1" if big else "h2"
        out.append("<%s>%s</%s>" % (tag, _e(slide["title"]), tag))
    if slide.get("lede"):
        out.append('<p class="lede">%s</p>' % _e(slide["lede"]))
    return '<div class="head">%s</div>' % "".join(out)


def _body(slide: Dict[str, object]) -> str:
    kind = slide.get("kind")
    if kind == "cover":
        tags = "".join('<p class="eyebrow">%s</p>' % _e(t) for t in slide.get("tags", []))
        return ('<p class="eyebrow">%s</p>%s<div class="tags">%s</div>'
                % (_e(slide.get("eyebrow", "")), _head({"title": slide.get("title"),
                                                         "lede": slide.get("lede")}, big=True), tags))
    if kind == "statement":
        return '<p class="eyebrow">%s</p><p class="statement">%s</p>' % (
            _e(slide.get("eyebrow", "")), _e(slide.get("title", "")))
    if kind == "cards":
        cards = []
        for c in slide.get("cards", []):
            cards.append('<div class="card"><p class="tag">%s</p>%s<p class="body">%s</p></div>' % (
                _e(c.get("tag", "")),
                ('<p class="big">%s</p>' % _e(c["big"])) if c.get("big") is not None
                else "<h3>%s</h3>" % _e(c.get("title", "")),
                _e(c.get("body", ""))))
        return _head(slide) + '<div class="cards">%s</div>' % "".join(cards)
    if kind == "rows":
        rows = []
        for r in slide.get("rows", []):
            rows.append('<div class="row"><p class="tag" style="color:%s">%s</p>'
                        '<p class="name">%s</p><p class="text">%s</p></div>' % (
                            _TONES.get(str(r.get("tone", "")), _TONES[""]), _e(r.get("tag", "")),
                            _e(r.get("title", "")), _e(r.get("text", ""))))
        return _head(slide) + '<div class="rows">%s</div>' % "".join(rows)
    if kind == "diagram":
        foot = ('<p class="foot">%s</p>' % _e(slide["foot"])) if slide.get("foot") else ""
        return _head(slide) + '<div class="panel">%s</div>%s' % (fit_svg(str(slide["svg"])), foot)
    raise ValueError("unknown slide kind %r" % kind)


def deck_html(title: str, slides: List[Dict[str, object]], lang: Optional[str] = "en") -> str:
    """The whole presentation as one HTML document."""
    parts = []
    for i, slide in enumerate(slides):
        cls = {"cover": "dark cover", "statement": "accent"}.get(str(slide.get("kind")), "")
        if slide.get("dark"):
            cls = (cls + " dark").strip()
        notes = "\n".join(str(x) for x in slide.get("notes", []))
        parts.append('<section class="%s" id="s%d">%s<p class="pageno">%d / %d</p><aside>%s</aside>'
                     "</section>" % (cls, i + 1, _body(slide), i + 1, len(slides), _e(notes)))
    return ('<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            "<title>%s</title><style>%s</style></head><body>"
            '<div id="stage">%s</div><div id="notes"></div><script>%s</script></body></html>\n'
            % (_e(lang or "en"), _e(title), _CSS, "\n".join(parts), _JS))
