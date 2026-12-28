"""Screen logic. Runs in a web worker, so the page never freezes."""
import asyncio
import base64
import traceback
from html import escape

import pyodide_js
from js import Blob, URL, Uint8Array
from pyscript import document, window
from pyscript.ffi import create_proxy, to_js

from registry import MANY, PAGED, TOOLS

LIMIT = 50 * 1024 * 1024
PINS = {"pypdf": "pypdf==6.1.0", "reportlab": "reportlab==4.4.3"}  # tested versions
NEEDS = {"stamp": ["reportlab"], "compress": ["pymupdf"]}
items = {k: [] for k in TOOLS}  # cards on screen
source = {}  # the single open file for each non-merge tool
installed = set()
lock = asyncio.Lock()
micropip = tools = None
last_url = None
extracted = ""


def el(id):
    return document.getElementById(id)


def key():
    return str(window.location.hash)[1:]


def say(tool, html):
    el(f"status-{tool}").innerHTML = html


async def need(*packages):
    """Install each package once; later calls return immediately."""
    global micropip
    missing = [p for p in packages if p not in installed]
    if missing:
        if micropip is None:
            await pyodide_js.loadPackage("micropip")
            import micropip as module
            micropip = module
        await micropip.install([PINS.get(p, p) for p in missing])
        installed.update(missing)


async def guard(tool, job):
    """One job at a time. Users see plain messages; details go to the console."""
    async with lock:
        try:
            await job
        except Exception as exc:
            if not (tools and isinstance(exc, tools.Problem)):
                traceback.print_exc()
                exc = "Oops, something didn't work. Please try again."
            say(tool, f'<p class="error">{escape(str(exc))}</p>')
        refresh(tool)


def start(tool, job):
    asyncio.ensure_future(guard(tool, job))


def refresh(tool):
    el(f"run-{tool}").disabled = len(items[tool]) < (2 if tool == "merge" else 1) and tool not in source


def button(act, i, label, name):
    return f'<button data-act="{act}" data-i="{i}" aria-label="{name}">{label}</button>'


def draw(tool):
    html = ""
    for i, item in enumerate(items[tool]):
        image = (f'<img src="{item["thumb"]}" alt="" style="transform:rotate({item["turn"]}deg)">'
                 if item["thumb"] else "")
        controls = ""
        if tool != "split":
            controls = (button("left", i, "←", "Move earlier") + button("right", i, "→", "Move later")
                        + (button("turn", i, "⟳", "Rotate") if tool == "organize" else "")
                        + button("remove", i, "✕", "Remove"))
        pick = f' data-act="pick" data-i="{i}" tabindex="0"' if tool == "split" else ""
        chosen = ' class="on"' if item.get("on") else ""
        html += f"<li{chosen}{pick}>{image}<span>{escape(item['label'])}</span><div>{controls}</div></li>"
    el(f"list-{tool}").innerHTML = html
    say(tool, "")
    refresh(tool)


def data_url(png):
    return "data:image/png;base64," + base64.b64encode(png).decode()


async def preview(data):
    await need("pymupdf")
    return [data_url(png) for png in tools.thumbnails(data)]


async def add(tool, chosen):
    picked = [chosen.item(i) for i in range(chosen.length)]
    if not picked:
        return
    used = sum(len(i["data"]) for i in items[tool] if tool in MANY)
    if used + sum(f.size for f in picked) > LIMIT:
        raise tools.Problem("These files are over the 50 MB limit.")
    say(tool, "<p>Reading your files…</p><progress></progress>")
    if tool not in MANY:
        picked = picked[:1]
        items[tool].clear()
        source.pop(tool, None)
    for f in picked:
        data = (await f.arrayBuffer()).to_bytes()
        name = str(f.name)
        if tool == "images":
            thumbs = await preview(data)
            items[tool].append(dict(label=name, data=data, thumb=thumbs[0], turn=0))
            continue
        total = tools.page_count(data) if tool != "protect" else 0
        if tool == "merge":
            thumbs = await preview(data)
            items[tool].append(dict(label=f"{name} ({total} pages)", data=data, thumb=thumbs[0], turn=0))
            continue
        source[tool] = (name, data)
        if tool in PAGED:
            thumbs = await preview(data)
            for n in range(total):
                items[tool].append(dict(label=f"Page {n + 1}", page=n, data=b"", turn=0,
                                        thumb=thumbs[n] if n < len(thumbs) else ""))
        else:
            items[tool].append(dict(label=name, data=data, thumb="", turn=0))
    draw(tool)


def publish(tool, result, filename, note=""):
    global last_url
    if last_url:
        URL.revokeObjectURL(last_url)
    array = Uint8Array.new(len(result))
    array.assign(result)
    last_url = URL.createObjectURL(Blob.new(to_js([array])))
    say(tool, f'<p>Your file is ready ({len(result) / 1048576:.2f} MB). {note}</p>'
              f'<a class="btn primary" href="{last_url}" download="{filename}">Download</a> '
              '<button data-act="reset">Start over</button>')


async def run(tool):
    global extracted
    el(f"run-{tool}").disabled = True
    say(tool, "<p>Working…</p><progress></progress>")
    await asyncio.sleep(0.05)
    await need(*NEEDS.get(tool, []))
    options = {f: str(el(f"{tool}-{f}").value) for f, *_ in TOOLS[tool][3]}
    cards = items[tool]
    data = source[tool][1] if tool in source else b""
    if tool == "merge":
        publish(tool, tools.merge([c["data"] for c in cards]), "merged.pdf")
    elif tool == "images":
        publish(tool, tools.images_to_pdf([c["data"] for c in cards]), "images.pdf")
    elif tool == "organize":
        publish(tool, tools.arrange(data, [(c["page"], c["turn"]) for c in cards]), "organized.pdf")
    elif tool == "split":
        mode, on = options["mode"], [c["page"] for c in cards if c.get("on")]
        if mode == "Selected pages into one PDF":
            return publish(tool, tools.arrange(data, [(i, 0) for i in on]), "selected.pdf")
        if mode == "Every page separately":
            groups = [[c["page"]] for c in cards]
        elif mode == "Every N pages":
            size = int(options["size"]) if options["size"].isdigit() else 0
            if size < 1:
                raise tools.Problem("Enter a number of 1 or more.")
            groups = [[c["page"] for c in cards[i:i + size]] for i in range(0, len(cards), size)]
        else:
            groups = tools.runs(on)
        publish(tool, tools.split(data, groups), "split.zip")
    elif tool == "text":
        result = tools.extract_text(data)
        extracted = result.decode()
        publish(tool, result, "text.txt",
                f'<br><textarea readonly>{escape(extracted[:20000])}</textarea>'
                '<button data-act="copy">Copy text</button>')
    elif tool == "compress":
        result = tools.compress(data, options["level"])
        saved = 100 - 100 * len(result) / len(data)
        publish(tool, result, "compressed.pdf",
                f"{saved:.0f}% smaller." if saved >= 1 else "This file is already as small as we can make it.")
    else:
        publish(tool, getattr(tools, {"stamp": "stamp", "protect": "protect"}[tool])(data, **options),
                "watermarked.pdf" if tool == "stamp" else "secured.pdf")


async def copy():
    await window.navigator.clipboard.writeText(extracted)


def on_click(event):
    if event.target.id == "theme":
        dark = document.documentElement.classList.toggle("dark")
        window.localStorage.setItem("theme", "dark" if dark else "light")
        return
    tool = key()
    node = event.target.closest("[data-act], .run")
    if not node or tool not in TOOLS or lock.locked():
        return
    act = node.getAttribute("data-act")
    if not act:
        return start(tool, run(tool))
    if act == "copy":
        return start(tool, copy())
    cards = items[tool]
    if act == "reset":
        cards.clear()
        source.pop(tool, None)
        el(f"picker-{tool}").value = ""
    else:
        i = int(node.getAttribute("data-i"))
        if act == "pick":
            cards[i]["on"] = not cards[i].get("on")
        elif act == "turn":
            cards[i]["turn"] = (cards[i]["turn"] + 90) % 360
        elif act == "remove":
            cards.pop(i)
        else:
            j = i + (1 if act == "right" else -1)
            if 0 <= j < len(cards):
                cards[i], cards[j] = cards[j], cards[i]
    draw(tool)


def on_change(event):
    target = event.target
    if str(target.id).startswith("picker-") and target.files.length:
        tool = str(target.id)[7:]
        start(tool, add(tool, target.files))


async def boot():
    global tools
    try:
        await need("pypdf", "pillow", "cryptography")  # before pypdf is imported
        import tools as module
        tools = module
        document.addEventListener("click", create_proxy(on_click))
        document.addEventListener("change", create_proxy(on_change))
        el("engine").hidden = True
        for tool in TOOLS:  # files chosen while loading
            picker = el(f"picker-{tool}")
            if picker.files.length:
                start(tool, add(tool, picker.files))
        await need("pymupdf", "reportlab")  # warm up in the background
    except Exception:
        traceback.print_exc()
        if tools is None:
            el("engine").innerHTML = '<p class="error">Oops, we couldn\'t start. Please reload the page.</p>'


if window.localStorage.getItem("theme") == "dark":
    document.documentElement.classList.add("dark")
asyncio.ensure_future(boot())
