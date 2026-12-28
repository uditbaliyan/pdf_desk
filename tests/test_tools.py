import io, sys, zipfile
from pathlib import Path
import pytest
from PIL import Image
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))
import tools

buf = io.BytesIO()
Image.new("RGB", (200, 300), "red").save(buf, "PNG")
PDF = tools.images_to_pdf([buf.getvalue()] * 3)

def test_pages():
    assert tools.page_count(tools.merge([PDF, PDF])) == 6
    assert tools.page_count(tools.arrange(PDF, [(2, 90), (0, 0)])) == 2
    assert len(zipfile.ZipFile(io.BytesIO(tools.split(PDF, tools.runs([0, 2])))).namelist()) == 2
    assert tools.page_count(tools.stamp(PDF, "Draft", numbers="Yes")) == 3
    assert tools.page_count(tools.compress(PDF)) == 3
    assert len(list(tools.thumbnails(PDF))) == 3

def test_password_and_errors():
    locked = tools.protect(PDF, "s3cret", confirm="s3cret")
    with pytest.raises(tools.Locked):
        tools.page_count(locked)
    assert tools.page_count(tools.protect(locked, "s3cret", "Unlock")) == 3
    for call in (lambda: tools.merge([b"junk"]), lambda: tools.arrange(PDF, [])):
        with pytest.raises(ValueError):
            call()
