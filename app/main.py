"""Navigation and DOM events."""
import asyncio
from html import escape

import micropip

from js import Blob, URL, Uint8Array, localStorage, window
from pyscript import document
from pyscript.ffi import create_proxy, to_js

import tools
from registry import MANY, TOOLS

LIMIT = 50 * 1024 * 1024
files = {k: [] for k in TOOLS}  # (name, bytes)
busy = False
url = None


def el(id):
    return document.getElementById(id)


def key():
    return window.location.hash[1:]


async def prepare(tool):
    """Fetch a tool's extra packages, only when that tool is used."""
    if tool == "stamp":
        await micropip.install("reportlab")


def reset(tool):
    files[tool].clear()
    el(f"picker-{tool}").value = ""
    show_files(tool)


async def warm(*_):
    if key() in TOOLS:
        try:
            await prepare(key())
        except Exception as exc:
            print(repr(exc))  # run() tries again and reports it


def show_files(tool):
    rows = ""
    for i, (name, data) in enumerate(files[tool]):
        up = f'<button data-up="{i}" aria-label="Move up">↑</button>' if i else ""
        rows += (f"<li><span>{escape(name)} ({len(data) / 1048576:.1f} MB)</span>"
                 f'{up}<button data-remove="{i}">Remove</button></li>')
    el(f"list-{tool}").innerHTML = rows
    el(f"run-{tool}").disabled = not files[tool] or (tool == "merge" and len(files[tool]) < 2)
    el(f"status-{tool}").innerHTML = ""


def fail(tool, message):
    el(f"status-{tool}").innerHTML = f'<p class="error">{escape(message)}</p>'


async def add(tool, chosen):
    picked = [chosen.item(i) for i in range(chosen.length)]
    if tool not in MANY:
        picked = picked[:1]
        files[tool].clear()
    if sum(len(d) for _, d in files[tool]) + sum(f.size for f in picked) > LIMIT:
        return fail(tool, "These files are over the 50 MB limit.")
    for f in picked:
        data = (await f.arrayBuffer()).to_bytes()
        files[tool].append((f.name, data))
    show_files(tool)


async def run():
    global busy, url
    tool = key()
    title, _, name, output, fields = TOOLS[tool]
    options = {f: el(f"{tool}-{f}").value for f, _, _ in fields}
    data = [d for _, d in files[tool]]
    busy = True
    el(f"run-{tool}").disabled = True
    el(f"status-{tool}").innerHTML = "<p>Processing…</p><progress></progress>"
    await asyncio.sleep(0.05)  # let the page repaint
    try:
        await prepare(tool)
        func = getattr(tools, name)
        result = func(data) if tool in MANY else func(data[0], **options)
        if url:
            URL.revokeObjectURL(url)
        array = Uint8Array.new(len(result))
        array.assign(result)
        url = URL.createObjectURL(Blob.new(to_js([array])))
        el(f"status-{tool}").innerHTML = (
            f'<p>Your file is ready ({len(result) / 1048576:.2f} MB).</p>'
            f'<a class="btn primary" href="{url}" download="{output}">Download</a> '
            '<button data-reset>Start over</button>')
    except ValueError as exc:
        fail(tool, str(exc))
    except Exception as exc:
        print(repr(exc))
        fail(tool, "Something went wrong with this file. Try another one.")
    finally:
        busy = False
        el(f"run-{tool}").disabled = False


def on_click(event):
    target = event.target
    if target.id == "theme":
        dark = document.documentElement.classList.toggle("dark")
        localStorage.setItem("theme", "dark" if dark else "light")
    elif busy:
        return
    elif target.id == f"run-{key()}":
        asyncio.ensure_future(run())
    elif target.hasAttribute("data-reset"):
        reset(key())
    elif target.hasAttribute("data-remove"):
        files[key()].pop(int(target.getAttribute("data-remove")))
        el(f"picker-{key()}").value = ""
        show_files(key())
    elif target.hasAttribute("data-up"):
        i, chosen = int(target.getAttribute("data-up")), files[key()]
        chosen[i - 1], chosen[i] = chosen[i], chosen[i - 1]
        show_files(key())


def on_change(event):
    target = event.target
    if target.id.startswith("picker-") and not busy:
        asyncio.ensure_future(add(target.id[7:], target.files))


def on_drag(event):
    event.preventDefault()


def on_drop(event):
    event.preventDefault()
    if key() in TOOLS and not busy:
        asyncio.ensure_future(add(key(), event.dataTransfer.files))


for name, handler in (("click", on_click), ("change", on_change),
                      ("dragover", on_drag), ("drop", on_drop)):
    document.addEventListener(name, create_proxy(handler))
window.addEventListener("hashchange", create_proxy(warm))
if localStorage.getItem("theme") == "dark":
    document.documentElement.classList.add("dark")
el("engine").hidden = True
for tool in TOOLS:  # pick up files chosen while Python was loading
    picker = el(f"picker-{tool}")
    if picker.files.length:
        asyncio.ensure_future(add(tool, picker.files))
asyncio.ensure_future(warm())
