"""Write every page into index.html, so it shows before Python loads."""

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "app")
from registry import GROUPS, MANY, TOOLS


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
    if key == "fillform":
        inputs += '<div id="fields-fillform"></div>'
    return (
        f'<section class="view" id="{key}"><a href="#">All tools</a><h1>{title}</h1><p>{about}</p>'
        f'<div class="drop">Drop files here or click to choose (50 MB max)'
        f'<input id="picker-{key}" type="file" accept="{accept}"{many}></div>'
        f'<ul class="cards" id="list-{key}"></ul>{inputs}'
        f'<button class="primary run" id="run-{key}" disabled>{button}</button>'
        f'<div id="status-{key}" role="status"></div></section>'
    )


def card(k):
    return f'<a class="card" id="card-{k}" href="#{k}"><h3>{TOOLS[k][0]}</h3>{TOOLS[k][1]}</a>'


groups = "".join(
    f'<section id="group-{name}"><h2>{name}</h2><div class="grid">{"".join(map(card, keys))}</div></section>'
    for name, keys in GROUPS.items()
)
pages = [
    '<div id="engine" role="status"><p>Getting ready. You can pick a tool and files now.</p>'
    '<p class="slow">This is taking longer than usual. Check your connection and reload the page.</p></div>',
    '<div id="home"><h1>PDF tools that stay on your device</h1>'
    "<p>Your files are processed in this browser and are never uploaded.</p>"
    '<label class="field">Search tools<input id="search" type="search" placeholder="Try “rotate” or “password”" disabled></label>'
    f'{groups}<p id="no-match" role="status" hidden>No tool matches.</p></div>',
]
pages += [view(k, *t) for k, t in TOOLS.items()]
pages.append(  # old links
    '<section class="view" id="stamp"><a href="#">All tools</a><h1>Watermark and numbers</h1>'
    '<p>These are now two tools: <a href="#watermark">Add watermark</a> and '
    '<a href="#numbers">Add page numbers</a>.</p></section>'
)
path = Path("index.html")
block = "<!--views-->\n" + "\n".join(pages) + "\n<!--/views-->"
path.write_text(
    re.sub(
        r"<!--views-->.*<!--/views-->", lambda _: block, path.read_text(), flags=re.S
    )
)
