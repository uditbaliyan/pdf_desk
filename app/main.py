"""Screen logic. Runs in a web worker, so the page never freezes."""
import asyncio
import base64
import traceback
from html import escape

import pyodide_js
from js import Blob, URL, Uint8Array
from pyscript import document, window
from pyscript.ffi import create_proxy, to_js

from registry import GROUPS, MANY, PAGED, PREVIEW, SELECT, TOOLS

LIMIT = 50 * 1024 * 1024
PINS = {"pypdf": "pypdf==7.4.2", "reportlab": "reportlab==4.4.3",
        "pypdfium2": "pypdfium2==5.16.1"}  # tested versions
NEEDS = {"watermark": ["reportlab"], "numbers": ["reportlab"], "compress": ["pymupdf"],
         "headerfooter": ["reportlab"], "bates": ["reportlab"], "tojpg": ["pypdfium2"],
         "flatten": ["pymupdf"], "grayscale": ["pymupdf"], "sign": ["reportlab"]}
OUTPUT = {"watermark": "watermarked.pdf", "numbers": "numbered.pdf",
          "protect": "protected.pdf", "unlock": "unlocked.pdf",
          "reverse": "reversed.pdf", "crop": "cropped.pdf", "metadata": "metadata.pdf",
          "headerfooter": "header-footer.pdf", "bates": "bates.pdf", "extractimages": "images.zip",
          "flatten": "flattened.pdf", "grayscale": "grayscale.pdf"}
MIN = {"merge": 2, "compare": 2}  # files needed
items = {k: [] for k in TOOLS}  # cards on screen
fields = []  # fields of the open form
source = {}  # the single open file for each non-merge tool
installed = set()
lock = asyncio.Lock()
install_lock = asyncio.Lock()  # warm-up and jobs must not install at once
micropip = tools = None
urls = {}  # one download link per tool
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
    async with install_lock:
        missing = [p for p in packages if p not in installed]
        if not missing:
            return
        if micropip is None:
            await pyodide_js.loadPackage("micropip")
            import micropip as module
            micropip = module
        await micropip.install([PINS.get(p, p) for p in missing])
        installed.update(missing)


async def warm(*_):
    """Fetch only what the open tool will need."""
    tool = key()
    wanted = NEEDS.get(tool, []) + (["pypdfium2"] if tool in PREVIEW else [])
    try:
        await need(*wanted)
    except Exception:
        traceback.print_exc()  # the job itself will retry and report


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
    el(f"run-{tool}").disabled = len(items[tool]) < MIN.get(tool, 1) and tool not in source


def button(act, i, label, name):
    return f'<button data-act="{act}" data-i="{i}" aria-label="{name}">{label}</button>'


def invalidate(tool):
    """Remove a result that no longer matches the files or options."""
    if tool in urls:
        URL.revokeObjectURL(urls.pop(tool))
    say(tool, "")


def count(tool):
    if tool in SELECT:
        el(f"count-{tool}").textContent = f"{sum(bool(c.get('on')) for c in items[tool])} selected"


def file_bar(tool):
    html = ""
    if tool not in MANY and tool in source:
        name, data = source[tool]
        pages = f"{len(items[tool])} pages · " if tool in PAGED else ""
        html = (f'<div class="filebar"><span><b>{escape(name)}</b><br>{pages}{len(data) / 1048576:.2f} MB</span>'
                '<button data-act="reset" aria-label="Remove file">✕</button></div>')
    el(f"file-{tool}").innerHTML = html


def draw(tool):
    html = ""
    for i, item in enumerate(items[tool]):
        image = (f'<img src="{item["thumb"]}" alt="" style="transform:rotate({item["turn"]}deg)">'
                 if item["thumb"] else "")
        controls = ""
        if tool not in SELECT:
            controls = (button("left", i, "← Earlier", "Move earlier") + button("right", i, "Later →", "Move later")
                        + (button("turn", i, "⟳", "Rotate") if tool == "organize" else "")
                        + button("remove", i, "✕", "Remove"))
        body = f"{image}<span>{escape(item['label'])}</span>"
        if tool in SELECT:
            pressed = "true" if item.get("on") else "false"
            body = (f'<button type="button" class="pick" data-act="pick" data-i="{i}" '
                    f'aria-pressed="{pressed}">{body}</button>')
        html += f"<li>{body}<div>{controls}</div></li>"
    el(f"list-{tool}").innerHTML = html
    invalidate(tool)
    refresh(tool)
    count(tool)
    file_bar(tool)
    if tool == "merge":
        n = len(items[tool])
        el("run-merge").textContent = f"Merge {n} PDFs" if n > 1 else "Merge PDFs"


def data_url(png):
    return "data:image/png;base64," + base64.b64encode(png).decode()


async def preview(data):
    await need("pypdfium2", "pillow")
    return [data_url(png) for png in tools.thumbnails(data)]


def show_fields(found):
    """One control per form field. Ids use the position, not the field's name."""
    fields[:] = found
    html = ""
    for i, f in enumerate(found):
        id, value = f"fillform-f{i}", f["value"]
        if f["options"]:
            choices = f["options"] if value in f["options"] else [value, *f["options"]]
            control = f'<select id="{id}">' + "".join(
                f'<option value="{escape(o)}"{" selected" if o == value else ""}>{escape(o.lstrip("/"))}</option>'
                for o in choices) + "</select>"
        elif f["multiline"]:
            control = f'<textarea id="{id}">{escape(value)}</textarea>'
        else:
            control = f'<input id="{id}" type="text" value="{escape(value)}">'
        html += f'<label class="field">{escape(f["name"])}{control}</label>'
    el("fields-fillform").innerHTML = html


async def add(tool, chosen):
    """Read every file first; change the screen's state only if all succeed."""
    picked = [chosen.item(i) for i in range(chosen.length)]
    el(f"picker-{tool}").value = ""  # so the same file can be chosen again
    if not picked:
        return
    if tool not in MANY:
        picked = picked[:1]
    used = sum(len(i["data"]) for i in items[tool]) if tool in MANY else 0
    if used + sum(f.size for f in picked) > LIMIT:
        raise tools.Problem("These files are over the 50 MB limit.")
    if tool == "compare" and len(items[tool]) + len(picked) > 2:
        raise tools.Problem("Choose exactly two PDFs.")
    invalidate(tool)
    say(tool, "<p>Reading your files…</p><progress></progress>")
    cards, opened = [], None
    for f in picked:
        data = (await f.arrayBuffer()).to_bytes()
        name = str(f.name)
        try:
            total = tools.page_count(data) if tool not in ("images", "protect", "unlock") else 0
            thumbs = await preview(data) if tool in PREVIEW else []
            found = tools.form_fields(data) if tool == "fillform" else []
        except tools.Problem as exc:
            raise tools.Problem(f"{name}: {exc}") from exc
        opened = (name, data)
        if tool in PAGED:
            cards += [dict(label=f"Page {n + 1}", page=n, data=b"", turn=0,
                           thumb=thumbs[n] if n < len(thumbs) else "") for n in range(total)]
        else:
            label = f"{name} ({total} pages)" if tool in ("merge", "compare") else name
            cards.append(dict(label=label, data=data, turn=0, thumb=thumbs[0] if thumbs else ""))
    if tool in MANY:
        items[tool].extend(cards)
    else:
        items[tool][:] = cards
        source[tool] = opened
        if tool == "fillform":
            show_fields(found)
        if tool == "metadata":
            for name, value in tools.read_metadata(opened[1]).items():
                el(f"metadata-{name}").value = value
    draw(tool)


def publish(tool, result, filename, note=""):
    invalidate(tool)
    array = Uint8Array.new(len(result))
    array.assign(result)
    urls[tool] = URL.createObjectURL(Blob.new(to_js([array])))
    say(tool, f'<div class="done"><h2>Your file is ready</h2><p>{filename} · {len(result) / 1048576:.2f} MB</p>'
              f'<a class="btn primary" href="{urls[tool]}" download="{filename}">Download</a> '
              '<button data-act="edit">Edit again</button> <button data-act="reset">Start over</button>'
              f'<div>{note}</div><p>Next: <a href="#merge">Merge</a> <a href="#compress">Compress</a> <a href="#protect">Protect</a></p></div>')


async def run(tool):
    global extracted
    el(f"run-{tool}").disabled = True
    say(tool, "<p>Working…</p><progress></progress>")
    await asyncio.sleep(0.05)
    await need(*NEEDS.get(tool, []))
    options = {f: str(el(f"{tool}-{f}").value) for f, *_ in TOOLS[tool][3]}
    cards = items[tool]
    data = source[tool][1] if tool in source else b""
    selected = [c["page"] for c in cards if c.get("on")]
    if tool == "fillform":
        # textareas report CRLF or LF; the PDF keeps what it had unless edited
        values = {f["name"]: str(el(f"fillform-f{i}").value) for i, f in enumerate(fields)}
        publish(tool, tools.fill_form(data, values), "filled.pdf")
    elif tool == "sign":
        chosen = el("sign-signature").files
        if not chosen.length:
            raise tools.Problem("Choose a signature picture.")
        if chosen.item(0).size > LIMIT // 10:
            raise tools.Problem("The signature picture is over 5 MB.")
        options["signature"] = (await chosen.item(0).arrayBuffer()).to_bytes()
        publish(tool, tools.sign(data, **options), "signed.pdf")
    elif tool == "rotate":
        pages = selected if options["apply"] == "Selected pages" else None
        publish(tool, tools.rotate(data, pages, options["turn"]), "rotated.pdf")
    elif tool == "delete":
        publish(tool, tools.delete(data, selected), "deleted.pdf")
    elif tool == "extract":
        publish(tool, tools.extract(data, selected, options["pages"]), "extracted.pdf")
    elif tool == "merge":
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
    elif tool == "compare":
        result = tools.compare(*[c["data"] for c in cards])
        publish(tool, result, "differences.txt",
                f'<br><textarea readonly>{escape(result.decode()[:20000])}</textarea>')
    elif tool == "tojpg":
        lowered = tools.capped_pages(data, options["dpi"])
        note = f"{lowered} large page(s) saved below {options['dpi']} DPI." if lowered else ""
        publish(tool, tools.tojpg(data, **options), "pages.zip", note)
    elif tool == "compress":
        result = tools.compress(data, options["level"])
        saved = 100 - 100 * len(result) / len(data)
        publish(tool, result, "compressed.pdf",
                f"{saved:.0f}% smaller." if saved >= 1 else "This file is already as small as we can make it.")
    else:
        publish(tool, getattr(tools, tool)(data, **options), OUTPUT[tool])


async def copy():
    await window.navigator.clipboard.writeText(extracted)


def on_click(event):
    if event.target.id == "theme":  # CSS has already switched; just remember it
        return save_theme()
    chosen = event.target.closest(".menu a")
    if chosen:
        chosen.closest(".menu").hidePopover()
        return
    global extracted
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
    if act == "edit":
        return invalidate(tool)
    if act in ("all", "none", "odd", "even"):
        for n, c in enumerate(cards):
            c["on"] = act == "all" or (act == "odd" and n % 2 == 0) or (act == "even" and n % 2 == 1)
        return draw(tool)
    if act == "reset":
        cards.clear()
        source.pop(tool, None)
        if tool == "fillform":
            fields.clear()
            el("fields-fillform").innerHTML = ""
        for name, _, kind, default in TOOLS[tool][3]:
            if not isinstance(kind, list):
                el(f"{tool}-{name}").value = default  # also forgets passwords
        if tool == "text":
            extracted = ""
    else:
        i = int(node.getAttribute("data-i"))
        if act == "pick":  # no redraw, so keyboard focus stays on the card
            cards[i]["on"] = not cards[i].get("on")
            node.setAttribute("aria-pressed", "true" if cards[i]["on"] else "false")
            count(tool)
            return invalidate(tool)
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
    else:
        on_option(event)


def search(text):
    words, found = text.lower().split(), 0
    if words:  # search every category
        el("cat-All").checked = True
    for group, keys in GROUPS.items():
        for k in keys:
            about = f"{group} {TOOLS[k][0]} {TOOLS[k][1]}".lower()
            hit = all(word in about for word in words)
            el(f"card-{k}").hidden = not hit
            found += hit
    el("no-match").hidden = bool(found)


def on_option(event):
    if str(event.target.id) == "search":
        return search(str(event.target.value))
    if str(event.target.id).startswith("size-"):
        el(f"list-{key()}").style.setProperty("--thumb", f"{event.target.value}px")
        return
    if str(event.target.name) == "split-radio":
        el("split-mode").value = event.target.value
    tool = str(event.target.id).split("-")[0]
    if tool in urls and not lock.locked():
        invalidate(tool)


async def boot():
    global tools
    try:
        await need("pypdf", "pillow", "cryptography")  # before pypdf is imported
        import tools as module
        tools = module
        document.addEventListener("click", create_proxy(on_click))
        document.addEventListener("change", create_proxy(on_change))
        document.addEventListener("input", create_proxy(on_option))
        el("engine").className = "ready"
        el("engine").title = "Ready"
        el("engine").innerHTML = "<i></i><b>Ready</b>"
        el("search").disabled = False
        for tool in TOOLS:  # files chosen while loading
            picker = el(f"picker-{tool}")
            if picker.files.length:
                start(tool, add(tool, picker.files))
        window.addEventListener("hashchange", create_proxy(lambda e: asyncio.ensure_future(warm())))
        await warm()
    except Exception:
        traceback.print_exc()
        if tools is None:
            el("engine").innerHTML = '<p class="error">Oops, we couldn\'t start. Please reload the page.</p>'


def system_dark():
    return bool(window.matchMedia("(prefers-color-scheme: dark)").matches)


def save_theme():
    dark = bool(el("theme").checked) != system_dark()
    window.localStorage.setItem("theme", "dark" if dark else "light")


def restore_theme():
    """The checkbox flips the system theme. A click made while loading wins."""
    saved = window.localStorage.getItem("theme")
    if getattr(el("theme"), "checked", False):
        save_theme()
    elif saved:
        el("theme").checked = (saved == "dark") != system_dark()


restore_theme()
asyncio.ensure_future(boot())
