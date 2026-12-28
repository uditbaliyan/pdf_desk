"""Write every page into index.html, so it shows before Python loads."""

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "app")
from registry import GROUPS, MANY, SELECT, TOOLS


def view(key, title, about, button, fields):
    inputs = ""
    for name, label, kind, default in fields:
        if isinstance(kind, list):
            options = "".join(f"<option>{o}</option>" for o in kind)
            control = f'<select id="{key}-{name}">{options}</select>'
        elif kind == "file":
            control = f'<input id="{key}-{name}" type="file" accept=".png,.jpg,.jpeg">'
        else:
            limits = 'type="number" min="0" step="any"' if kind == "number0" else f'type="{kind}" min="1"'
            control = f'<input id="{key}-{name}" {limits} value="{default}">'
        inputs += f'<label class="field">{label}{control}</label>'
    accept = ".jpg,.jpeg,.png" if key == "images" else ".pdf"
    many = " multiple" if key in MANY else ""
    noun = "images" if key == "images" else "PDFs" if many else "PDF"
    if key == "fillform":
        inputs += '<div id="fields-fillform"></div>'
    if key == "split":
        modes = TOOLS[key][3][0][2]
        radios = "".join(f'<label class="opt"><input type="radio" name="split-radio" id="split-mode{n}" value="{o}"{" checked" if n == 1 else ""}>{o}</label>'
                         for n, o in enumerate(modes, 1))
        inputs = inputs.replace('<label class="field">How to split', radios + '<label class="field" hidden>How to split')
        inputs = inputs.replace('<label class="field">N (', '<label class="field f-size">N (')
    bar = ""
    if key in SELECT:
        bar = ('<div class="bar">' + "".join(f'<button type="button" data-act="{a}">{t}</button>' for a, t in
               (("all", "Select all"), ("none", "Clear"), ("odd", "Odd"), ("even", "Even")))
               + f'<b id="count-{key}">0 selected</b><label>Size <input type="range" id="size-{key}" min="110" max="240" value="160"></label></div>')
    return (
        f'<section class="view" id="{key}"><p class="crumbs"><a href="#">All tools</a> / {GROUP_OF[key]} / <b>{title}</b></p>'
        f'<h1>{title}</h1><p>{about}</p><div class="work"><div class="stage"><div id="file-{key}"></div>'
        f'<div class="drop"><span class="btn primary">Choose {noun}</span><span class="hint">or drop here</span>'
        f'<small>Max 50 MB. Stays on your device.</small><span class="again">{"+ Add more files" if many else "Change file"}</span>'
        f'<input id="picker-{key}" type="file" aria-label="Choose {noun}" accept="{accept}"{many}></div>'
        f'{bar}<ul class="cards" id="list-{key}"></ul></div><div class="panel">{inputs}'
        f'<button class="primary run" id="run-{key}" disabled>{button}</button></div></div>'
        f'<div id="status-{key}" role="status"></div></section>'
    )

ICONS = {
    "merge": "M4 4l6 6M10 5v5H5M20 20l-6-6M14 19v-5h5", "split": "M10 10L4 4M4 9V4h5M14 14l6 6M20 15v5h-5",
    "organize": "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z", "rotate": "M19 12a7 7 0 1 1-2-5M19 3v5h-5",
    "delete": "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13", "extract": "M12 15V3M7 8l5-5 5 5M5 14v6h14v-6",
    "reverse": "M8 4v16M4 16l4 4 4-4M16 20V4M12 8l4-4 4 4", "compare": "M4 4h6v16H4zM14 4h6v16h-6z",
    "images": "M4 5h16v14H4zM4 16l5-5 5 5 3-3 3 3", "tojpg": "M4 4h11v11H4zM9 20h11V9",
    "extractimages": "M4 4h16v10H4zM12 14v7M9 18l3 3 3-3", "text": "M5 6h14M5 10h14M5 14h14M5 18h8",
    "watermark": "M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z", "numbers": "M9 4L7 20M17 4l-2 16M4 9h16M3 15h16",
    "headerfooter": "M4 4h16v16H4zM4 8h16M4 16h16", "bates": "M4 6v12M8 6v12M11 6v12M15 6v12M20 6v12",
    "crop": "M7 2v15h15M2 7h15v15", "metadata": "M4 4h8l8 8-8 8-8-8zM8 8h.01",
    "fillform": "M4 20l1-5L16 4l4 4L9 19z", "flatten": "M3 9l9-5 9 5-9 5zM3 15l9 5 9-5",
    "protect": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3", "unlock": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8-1",
    "sign": "M3 16c4-10 7-10 6-3s3 5 5 1 2 3 7 0M3 21h18", "compress": "M12 3v6M9 6l3 3 3-3M12 21v-6M9 18l3-3 3 3M4 12h16",
    "grayscale": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 3v18M16 5v14",
}
GROUP_OF = {k: name for name, keys in GROUPS.items() for k in keys}


SHORT = dict(x.split(":") for x in (
    "merge:Merge|Combine PDFs into one file;split:Split|Separate pages into files;organize:Organize pages|Reorder, rotate and delete;"
    "rotate:Rotate|Turn pages 90 or 180 degrees;delete:Delete|Remove unwanted pages;extract:Extract pages|Save selected pages as PDF;"
    "reverse:Reverse|Flip page order back to front;compare:Compare text|Spot text changes between PDFs;images:Images to PDF|Convert JPG and PNG to PDF;"
    "tojpg:PDF to images|Export each page as PNG or JPG;extractimages:Extract images|Save embedded pictures;text:Extract text|Pull plain text from pages;"
    "watermark:Watermark|Stamp text across pages;numbers:Page numbers|Add page numbering;headerfooter:Header and footer|Add top or bottom text;"
    "bates:Bates numbering|Sequential legal numbering;crop:Crop|Trim page margins in mm;metadata:Metadata|Edit title, author and subject;"
    "fillform:Fill form|Complete interactive fields;flatten:Flatten|Lock form fields into pages;protect:Protect|Encrypt PDF with a password;"
    "unlock:Unlock|Remove password protection;sign:Add signature|Place a signature image;compress:Compress|Shrink file size;"
    "grayscale:Grayscale|Convert pages to black and white").split(";"))


def card(k, ident=True):
    name, about = SHORT[k].split("|")
    attr = f' id="card-{k}"' if ident else ""
    return (f'<a class="card cat-{GROUP_OF[k]}"{attr} href="#{k}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[k]}"/></svg>'
            f'<span><h3>{name}</h3>{about}</span></a>')


chips = "".join(
    f'<label><input type="radio" name="cat" id="cat-{c}"{" checked" if c == "All" else ""}>{c}</label>'
    for c in ("All", *GROUPS)
)
quick = "".join(card(k, False) for k in ("merge", "split", "compress", "images"))
groups = "".join(f'<section class="group cat-{g}"><h2>{g}</h2><div class="grid">{"".join(map(card, keys))}</div></section>'
                 for g, keys in GROUPS.items())
pages = [
    '<div id="home"><div class="hero"><div><h1>Every PDF tool, right on your device</h1>'
    "<p>Free to use. Your files never leave this browser.</p></div>"
    '<input id="search" type="search" aria-label="Search tools" placeholder="Search 25 PDF tools...  ( / )" disabled></div>'
    f'<div class="quick"><h2>Quick start</h2><div class="grid">{quick}</div></div>'
    f'<fieldset class="chips"><legend class="sr">Category</legend>{chips}</fieldset>{groups}'
    '<p id="no-match" role="status" hidden>No tool matches.</p>'
    '<div class="steps"><ol><li>Choose file</li><li>Adjust</li><li>Download</li></ol><span>All processing happens locally in your browser.</span></div></div>',
]
pages += [view(k, *t) for k, t in TOOLS.items()]
pages.append(  # old links
    '<section class="view" id="stamp"><a href="#">All tools</a><h1>Watermark and numbers</h1>'
    '<p>These are now two tools: <a href="#watermark">Add watermark</a> and '
    '<a href="#numbers">Add page numbers</a>.</p></section>'
)


def link(k, label=None):
    return f'<a href="#{k}">{label or TOOLS[k][0]}</a>'


def menu(name, label, body):
    return (f'<button type="button" popovertarget="menu-{name}">{label} ▾</button>'
            f'<div class="menu" id="menu-{name}" popover>{body}</div>')


everything = "".join(f"<div><strong>{n}</strong>{''.join(map(link, keys))}</div>" for n, keys in GROUPS.items())
header = (
    '<header><a href="#" class="brand"><span>PDF</span> Desk</a><nav>'
    + link("merge", "Merge") + link("split", "Split") + link("compress", "Compress")
    + menu("convert", "Convert", "<div>" + "".join(map(link, GROUPS["Convert"])) + "</div>")
    + menu("all", "All tools", everything)
    + '</nav><div id="engine" role="status" title="Getting ready"><i></i><b>Starting engine</b>'
    '<span class="slow">Slow to load. Try reloading.</span></div>'
    '<label class="theme" title="Light or dark"><input type="checkbox" id="theme" aria-label="Switch light or dark">'
    "<span aria-hidden=\"true\"></span></label></header>"
)
path = Path("index.html")
block = "<!--views-->\n" + "\n".join(pages) + "\n<!--/views-->"
html = re.sub(r"<header>.*</header>", lambda _: header, path.read_text(), flags=re.S)
path.write_text(re.sub(r"<!--views-->.*<!--/views-->", lambda _: block, html, flags=re.S))
