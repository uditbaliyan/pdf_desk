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
    assert tools.page_count(tools.watermark(PDF, "Draft")) == 3
    assert tools.page_count(tools.compress(PDF)) == 3
    assert len(list(tools.thumbnails(PDF))) == 3

def test_password_and_errors():
    locked = tools.protect(PDF, "s3cret", confirm="s3cret")
    with pytest.raises(tools.Locked):
        tools.page_count(locked)
    assert tools.page_count(tools.unlock(locked, "s3cret")) == 3
    for call in (lambda: tools.merge([b"junk"]), lambda: tools.arrange(PDF, [])):
        with pytest.raises(ValueError):
            call()

def test_overlay_is_visible_on_cropped_rotated_page():
    import pypdfium2
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject
    for turn in (0, 90, 180, 270):
        writer = PdfWriter()
        page = writer.add_blank_page(400, 600)
        page.cropbox = RectangleObject([100, 100, 300, 400])
        page.rotate(turn)
        source = tools._save(writer)
        for result in (tools.numbers(source), tools.watermark(source, "Draft")):
            image = pypdfium2.PdfDocument(result)[0].render().to_pil().convert("L")
            assert image.getextrema()[0] < 250, turn

def test_bad_input_and_locked_files():
    locked = tools.protect(PDF, "pw", confirm="pw")
    for call in (lambda: tools.watermark(PDF, " "), lambda: tools.watermark(locked, "x"),
                 lambda: tools.numbers(locked), lambda: tools.numbers(b"junk"),
                 lambda: tools.protect(PDF, "a", "b"), lambda: tools.protect(locked, "a", "a"),
                 lambda: tools.unlock(PDF, "pw"), lambda: tools.unlock(locked, "no")):
        with pytest.raises(tools.Problem):
            call()

from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

def sized(*widths, turn=0):
    writer = PdfWriter()
    for w in widths:
        writer.add_blank_page(w, 600).rotate(turn)
    return tools._save(writer)

def widths(data):
    return [int(p.mediabox.width) for p in PdfReader(io.BytesIO(data)).pages]

def test_page_tools():
    source = sized(100, 200, 300)
    assert widths(tools.reverse(source)) == [300, 200, 100]
    assert widths(tools.delete(source, [1])) == [100, 300]
    assert widths(tools.extract(source, [], "3,1-2,1")) == [300, 100, 200]
    assert widths(tools.extract(source, [1])) == [200]
    turned = PdfReader(io.BytesIO(tools.rotate(sized(100, 200, turn=90), [0], "180")))
    assert [p.rotation for p in turned.pages] == [270, 90]

def test_crop_uses_visible_sides():
    for turn, side in ((0, "top"), (90, "left"), (180, "bottom"), (270, "right")):
        writer = PdfWriter()
        page = writer.add_blank_page(400, 600)
        page.cropbox = RectangleObject([50, 50, 350, 550])
        page.rotate(turn)
        box = PdfReader(io.BytesIO(tools.crop(tools._save(writer), top="25.4"))).pages[0].cropbox
        expected = [50, 50, 350, 550]
        index = {"left": 0, "bottom": 1, "right": 2, "top": 3}[side]
        expected[index] += 72 if index < 2 else -72
        assert [round(float(v)) for v in box] == expected, turn

def test_metadata_is_really_removed():
    writer = PdfWriter(clone_from=io.BytesIO(PDF))
    writer.add_metadata({"/Author": "SecretAuthor"})
    from pypdf.xmp import XmpInformation
    xmp = XmpInformation.create()
    xmp.dc_creator = ["SecretXmp"]
    writer.xmp_metadata = xmp
    source = tools._save(writer)
    assert b"SecretXmp" in source and tools.read_metadata(source)["author"] == "SecretAuthor"
    clean = tools.metadata(source, action="Remove all")
    assert b"SecretXmp" not in clean and b"SecretAuthor" not in clean
    edited = tools.metadata(source, title="New")
    assert tools.read_metadata(edited) == {"title": "New", "author": "", "subject": "", "keywords": ""}
    assert b"SecretXmp" not in edited and b"SecretAuthor" not in edited

def test_wave1_bad_input_and_locked():
    locked = tools.protect(PDF, "pw", confirm="pw")
    calls = [lambda: f(locked) for f in (tools.rotate, tools.reverse, tools.metadata, tools.read_metadata)]
    calls += [lambda: tools.delete(locked, [0]), lambda: tools.extract(locked, [0]),
              lambda: tools.crop(locked, "1"), lambda: tools.rotate(PDF, []),
              lambda: tools.delete(PDF, []), lambda: tools.delete(PDF, [0, 1, 2]),
              lambda: tools.extract(PDF, []), lambda: tools.extract(PDF, [], "3-1"),
              lambda: tools.extract(PDF, [], "x"), lambda: tools.extract(PDF, [], "4"),
              lambda: tools.crop(PDF), lambda: tools.crop(PDF, "-1"), lambda: tools.crop(PDF, "9999")]
    for call in calls:
        with pytest.raises(tools.Problem):
            call()

def test_overlay_position_and_links_on_rotated_pages():
    import pypdfium2
    from pypdf.annotations import Link
    for turn in (0, 90, 180, 270):
        writer = PdfWriter()
        page = writer.add_blank_page(400, 600)
        page.cropbox = RectangleObject([50, 100, 350, 500])
        page.rotate(turn)
        writer.add_annotation(0, Link(rect=(60, 110, 90, 130), url="https://example.com"))
        result = tools.numbers(tools._save(writer))
        after = PdfReader(io.BytesIO(result)).pages[0]
        assert after.rotation == turn and [float(v) for v in after["/Annots"][0].get_object()["/Rect"]] == [60, 110, 90, 130]
        image = pypdfium2.PdfDocument(result)[0].render().to_pil().convert("L")
        left, top, right, bottom = image.point(lambda v: 255 if v < 128 else 0).getbbox()
        assert abs((left + right) / 2 - image.width / 2) < 5 and image.height - bottom < 30, turn

def names(data):
    return zipfile.ZipFile(io.BytesIO(data)).namelist()

def text_of(data, page=0):
    return PdfReader(io.BytesIO(data)).pages[page].extract_text()

def test_images_out():
    source = sized(100, 200, turn=90)
    archive = zipfile.ZipFile(io.BytesIO(tools.tojpg(source, "PNG", "72")))
    assert Image.open(archive.open("page-001.png")).size == (600, 100)
    huge = sized(5000)
    assert tools.capped_pages(huge, "300") == 1 and tools.capped_pages(PDF, "72") == 0
    big = Image.open(zipfile.ZipFile(io.BytesIO(tools.tojpg(huge, "JPG", "300"))).open("page-001.jpg"))
    assert big.width * big.height <= tools.MAX_PIXELS
    assert len(names(tools.extractimages(PDF))) == 1  # the same picture on three pages

def test_stamped_text():
    source = sized(400, 400, turn=90)
    out = tools.headerfooter(source, "Top text", "Bottom text", "Right")
    assert "Top text" in text_of(out) and "Bottom text" in text_of(out)
    assert "AB-0008" in text_of(tools.bates(source, "AB-", "7", "4"), 1)

def test_compare():
    old = tools.headerfooter(sized(400), "one")
    new = tools.headerfooter(sized(400, 400), "two")
    report = tools.compare(old, new).decode()
    assert "-one" in report and "+two" in report and "Page 2" in report
    assert tools.compare(old, old) == b"No text differences found."

def test_wave2_bad_input_and_locked():
    locked = tools.protect(PDF, "pw", confirm="pw")
    calls = [lambda: f(locked) for f in (tools.tojpg, tools.extractimages, tools.bates, tools.capped_pages)]
    calls += [lambda: tools.headerfooter(locked, "x"), lambda: tools.compare(locked, locked),
              lambda: tools.headerfooter(PDF), lambda: tools.bates(PDF, start="-1"),
              lambda: tools.bates(PDF, digits="0"), lambda: tools.compare(PDF, PDF),
              lambda: tools.extractimages(sized(100))]
    for call in calls:
        with pytest.raises(tools.Problem):
            call()

def form():
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(300, 400))
    c.setFillColorRGB(1, 0, 0)
    c.drawString(30, 370, "Heading")
    c.drawImage(ImageReader(Image.new("RGBA", (20, 20), (0, 255, 0, 128))), 200, 300, mask="auto")
    a = c.acroForm
    a.textfield(name="who", x=30, y=300, width=120, height=20)
    a.checkbox(name="ok", x=30, y=260)
    a.radio(name="size", value="S", x=30, y=220, selected=True)
    a.radio(name="size", value="L", x=60, y=220, selected=False)
    a.choice(name="city", options=["Pune", "Delhi"], value="Pune", x=30, y=180, width=100, height=20)
    c.save()
    return buf.getvalue()

def colored(data):
    import pypdfium2
    doc = pypdfium2.PdfDocument(data)
    doc.init_forms()
    image = doc[0].render(may_draw_forms=True).to_pil().convert("HSV")
    return image.getchannel("S").point(lambda v: 255 if v > 40 else 0).getbbox() is not None

def test_fill_and_flatten():
    assert [f["name"] for f in tools.form_fields(form())] == ["who", "ok", "size", "city"]
    wanted = {"who": "Asha", "ok": "/Yes", "size": "/L", "city": "Delhi"}
    filled = tools.fill_form(form(), wanted)
    assert {f["name"]: f["value"] for f in tools.form_fields(filled)} == wanted
    flat = tools.flatten(filled)
    assert not PdfReader(io.BytesIO(flat)).get_fields()
    assert "Asha" in text_of(flat) and "Delhi" in text_of(flat)

def test_grayscale():
    assert colored(form())
    out = tools.grayscale(form())
    assert not colored(out) and "Heading" in text_of(out)
    filled = tools.grayscale(tools.fill_form(form(), {"who": "Asha"}))
    assert "Asha" in text_of(filled) and not colored(filled)

def test_sign():
    mark = io.BytesIO()
    Image.new("RGB", (100, 40), "black").save(mark, "PNG")
    out = tools.sign(sized(400, 400, turn=90), mark.getvalue(), "Top left")
    import pypdfium2
    doc = pypdfium2.PdfDocument(out)
    boxes = [doc[i].render().to_pil().convert("L").point(lambda v: 255 if v < 128 else 0).getbbox() for i in (0, 1)]
    assert boxes[0] is None and all(abs(v - 36) <= 1 for v in boxes[1][:2])

def test_wave3_bad_input_and_locked():
    locked = tools.protect(PDF, "pw", confirm="pw")
    png = b"\x89PNG junk"
    calls = [lambda: f(locked) for f in (tools.form_fields, tools.flatten, tools.grayscale)]
    calls += [lambda: tools.form_fields(PDF), lambda: tools.flatten(PDF), lambda: tools.sign(PDF),
              lambda: tools.sign(PDF, png), lambda: tools.fill_form(form(), {}),
              lambda: tools.fill_form(form(), {"who": "नाम"}), lambda: tools.grayscale(b"junk")]
    for call in calls:
        with pytest.raises(tools.Problem):
            call()
