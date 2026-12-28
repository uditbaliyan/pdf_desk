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


def test_unlock_accepts_a_locked_file():
    main = load()
    add(main, "unlock", tools.protect(PDF, "pw", confirm="pw"))
    assert main["source"]["unlock"]


def test_cards_are_toggle_buttons():
    main = load()
    add(main, "split", PDF)
    assert main["el"]("list-split").innerHTML.count('aria-pressed="false"') == 3


def test_search_and_groups():
    main = load()
    grouped = [k for keys in main["GROUPS"].values() for k in keys]
    assert sorted(grouped) == sorted(main["TOOLS"])
    main["search"]("password")
    assert not main["el"]("card-unlock").hidden and main["el"]("card-merge").hidden
    assert main["el"]("group-Edit").hidden and main["el"]("no-match").hidden


def test_compare_takes_exactly_two():
    main = load()
    add(main, "compare", PDF)
    assert main["el"]("run-compare").disabled
    add(main, "compare", PDF)
    add(main, "compare", PDF)
    assert len(main["items"]["compare"]) == 2 and "exactly two" in main["el"]("status-compare").innerHTML


def test_form_fields_are_listed_and_escaped():
    main = load()
    main["show_fields"]([dict(name="<b>", kind="/Tx", value='"x', options=[], multiline=False)])
    html = main["el"]("fields-fillform").innerHTML
    assert "&lt;b&gt;" in html and "&quot;x" in html
