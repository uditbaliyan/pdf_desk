import io, sys, zipfile
from pathlib import Path
import pytest
from PIL import Image
from pypdf import PdfReader
sys.path.insert(0, str(Path(__file__).parents[1] / "app"))
import tools

buf = io.BytesIO()
Image.new("RGB", (200, 300), "red").save(buf, "PNG")
PDF = tools.images_to_pdf([buf.getvalue()] * 3)
pages = lambda d: len(PdfReader(io.BytesIO(d)).pages)

def test_pages():
    assert pages(tools.merge([PDF, PDF])) == 6
    assert pages(tools.organize(PDF, "3,1", "90")) == 2
    assert len(zipfile.ZipFile(io.BytesIO(tools.split(PDF, "1-2,3"))).namelist()) == 2
    assert pages(tools.stamp(PDF, "Draft", "yes")) == 3
    assert pages(tools.compress(PDF)) == 3

def test_password_and_errors():
    locked = tools.protect(PDF, "s3cret")
    assert PdfReader(io.BytesIO(locked)).is_encrypted
    assert pages(tools.protect(locked, "s3cret", "unlock")) == 3
    for call in (lambda: tools.protect(locked, "no", "unlock"),
                 lambda: tools.merge([b"junk"]),
                 lambda: tools.organize(PDF, "9")):
        with pytest.raises(ValueError):
            call()
