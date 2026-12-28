"""Screen-state tests: main.py with stand-ins for the browser objects."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

APP = Path(__file__).parents[1] / "app"
sys.path.insert(0, str(APP))
import tools
from test_tools import PDF


def load():
    elements = {}
    document = MagicMock()
    document.getElementById = lambda i: elements.setdefault(i, NS(innerHTML="", value="", disabled=False))
    for name in ("pyodide_js", "js", "pyscript", "pyscript.ffi"):
        sys.modules[name] = MagicMock()
    sys.modules["pyscript"].document = document
    source = (APP / "main.py").read_text().replace("asyncio.ensure_future(boot())", "")
    main = {}
    exec(source, main)
    main["tools"] = tools

    async def preview(data):
        return ["thumb"]

    main["preview"] = preview
    return main


def files(*datas):
    async def read(data):
        return NS(to_bytes=lambda: data)

    chosen = [NS(name=f"{n}.pdf", size=len(d), arrayBuffer=lambda d=d: read(d)) for n, d in enumerate(datas)]
    return NS(length=len(chosen), item=chosen.__getitem__)


def add(main, tool, *datas):
    asyncio.run(main["guard"](tool, main["add"](tool, files(*datas))))


def test_bad_file_adds_nothing():
    main = load()
    add(main, "merge", PDF, b"junk")
    assert main["items"]["merge"] == []
    assert "1.pdf" in main["el"]("status-merge").innerHTML


def test_bad_replacement_keeps_open_file():
    main = load()
    add(main, "organize", PDF)
    add(main, "organize", b"junk")
    assert len(main["items"]["organize"]) == 3 and main["source"]["organize"][1] == PDF


def test_each_tool_keeps_its_own_link():
    main = load()
    main["publish"]("merge", b"1", "a.pdf")
    main["publish"]("text", b"2", "b.txt")
    assert set(main["urls"]) == {"merge", "text"}
    main["on_option"](NS(target=NS(id="text-x")))
    assert set(main["urls"]) == {"merge"}
