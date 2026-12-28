"""Write every page into index.html, so it shows before Python loads."""

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, "app")
from registry import MANY, TOOLS


def view(key, title, about, button, fields):
    inputs = ""
    for name, label, kind, default in fields:
        if isinstance(kind, list):
            options = "".join(f"<option>{o}</option>" for o in kind)
            control = f'<select id="{key}-{name}">{options}</select>'
        else:
            control = (
                f'<input id="{key}-{name}" type="{kind}" value="{default}" min="1">'
            )
        inputs += f'<label class="field">{label}{control}</label>'
    accept = ".jpg,.jpeg,.png" if key == "images" else ".pdf"
    many = " multiple" if key in MANY else ""
    return (
        f'<section class="view" id="{key}"><a href="#">All tools</a><h1>{title}</h1><p>{about}</p>'
        f'<div class="drop">Drop files here or click to choose (50 MB max)'
        f'<input id="picker-{key}" type="file" accept="{accept}"{many}></div>'
        f'<ul class="cards" id="list-{key}"></ul>{inputs}'
        f'<button class="primary run" id="run-{key}" disabled>{button}</button>'
        f'<div id="status-{key}" role="status"></div></section>'
    )


cards = "".join(
    f'<a class="card" href="#{k}"><h2>{t[0]}</h2>{t[1]}</a>' for k, t in TOOLS.items()
)
pages = [
    '<div id="engine" role="status"><p>Getting ready. You can pick a tool and files now.</p>'
    '<p class="slow">This is taking longer than usual. Check your connection and reload the page.</p></div>',
    '<div id="home"><h1>PDF tools that stay on your device</h1>'
    "<p>Your files are processed in this browser and are never uploaded.</p>"
    f'<div class="grid">{cards}</div></div>',
]
pages += [view(k, *t) for k, t in TOOLS.items()]
path = Path("index.html")
block = "<!--views-->\n" + "\n".join(pages) + "\n<!--/views-->"
path.write_text(
    re.sub(
        r"<!--views-->.*<!--/views-->", lambda _: block, path.read_text(), flags=re.S
    )
)
