"""PDF operations: bytes in, bytes out. No browser code here.

Heavy libraries are imported inside functions so they load only when needed.
"""
import io
import zipfile

from pypdf import PdfReader, PdfWriter


class Problem(ValueError):
    """A message that is safe to show to the user."""


class Locked(Problem):
    pass


def _read(data, password=None):
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(password or ""):
            raise Locked("Wrong password." if password else
                         "This PDF is locked. Unlock it first with Protect or unlock.")
        len(reader.pages)
    except Locked:
        raise
    except Exception as exc:
        raise Problem("We couldn't open this file. Is it a valid PDF?") from exc
    return reader


def _save(writer):
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def page_count(data):
    return len(_read(data).pages)


def thumbnails(data, limit=60, width=140):
    """PNG previews of the first `limit` pages (JPG and PNG files work too)."""
    def png(image):
        out = io.BytesIO()
        image.save(out, "PNG")
        return out.getvalue()

    if data.startswith((b"\x89PNG", b"\xff\xd8")):
        from PIL import Image, ImageOps
        try:
            image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            image.thumbnail((width, width * 4))
        except Exception as exc:
            raise Problem("This isn't an image we can read.") from exc
        yield png(image.convert("RGBA"))
        return
    import pypdfium2
    doc = pypdfium2.PdfDocument(data)
    try:
        for i in range(min(len(doc), limit)):
            page = doc[i]
            yield png(page.render(scale=width / max(page.get_width(), 1)).to_pil())
    finally:
        doc.close()


def merge(files):
    writer = PdfWriter()
    for data in files:
        writer.append(_read(data))
    return _save(writer)


def arrange(data, pages):
    """pages: [(index, clockwise_degrees), ...] in output order."""
    if not pages:
        raise Problem("Keep or select at least one page.")
    return _build(_read(data), pages)


def _build(reader, pages):
    writer = PdfWriter()
    for index, turn in pages:
        writer.add_page(reader.pages[index]).rotate(turn)
    return _save(writer)


def split(data, groups):
    """groups: lists of page indexes, one output file each. Returns a ZIP."""
    if not groups:
        raise Problem("Select at least one page.")
    reader, out = _read(data), io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for n, group in enumerate(groups, 1):
            archive.writestr(f"part-{n}.pdf", _build(reader, [(i, 0) for i in group]))
    return out.getvalue()


def runs(indexes):
    """[0, 1, 2, 5] -> [[0, 1, 2], [5]]"""
    groups = []
    for i in sorted(indexes):
        if groups and groups[-1][-1] == i - 1:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups


def images_to_pdf(files):
    from PIL import Image, ImageOps
    try:
        pages = []
        for data in files:
            image = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGBA")
            white = Image.new("RGBA", image.size, "white")
            pages.append(Image.alpha_composite(white, image).convert("RGB"))
    except Exception as exc:
        raise Problem("One of these files isn't an image we can read.") from exc
    out = io.BytesIO()
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:])
    return out.getvalue()


def stamp(data, text="", position="Diagonal", opacity="Light", numbers="No"):
    from reportlab.pdfgen import canvas
    if not text and numbers == "No":
        raise Problem("Type a watermark or turn on page numbers.")
    try:
        text.encode("cp1252")
    except UnicodeEncodeError:
        raise Problem("The watermark supports Latin letters only.") from None
    writer = PdfWriter(clone_from=_read(data))
    alpha = {"Light": 0.25, "Medium": 0.45, "Strong": 0.7}[opacity]
    for n, page in enumerate(writer.pages, 1):
        page.transfer_rotation_to_content()
        box = page.mediabox
        w, h = float(box.width), float(box.height)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(float(box.right), float(box.top)))
        c.translate(float(box.left), float(box.bottom))
        if numbers == "Yes":
            c.setFont("Helvetica", 11)
            c.drawCentredString(w / 2, 20, str(n))
        if text:
            size = min(48, w * 1.5 / max(len(text), 1))
            c.translate(w / 2, {"Diagonal": h / 2, "Top": h - 60, "Bottom": 48}[position])
            c.rotate(45 if position == "Diagonal" else 0)
            c.setFont("Helvetica", size)
            c.setFillGray(0.4, alpha)
            c.drawCentredString(0, 0, text)
        c.showPage()
        c.save()
        page.merge_page(PdfReader(buf).pages[0])
    return _save(writer)


def protect(data, password="", action="Protect", confirm=""):
    if not password:
        raise Problem("Enter a password.")
    if action == "Protect" and password != confirm:
        raise Problem("The two passwords don't match.")
    writer = PdfWriter(clone_from=_read(data, password if action == "Unlock" else None))
    if action == "Protect":
        writer.encrypt(password, algorithm="AES-256")
    return _save(writer)


def extract_text(data):
    text = "\n\n".join(p.extract_text() for p in _read(data).pages)
    if not text.strip():
        raise Problem("No text found. Scanned pages aren't supported yet.")
    return text.encode("utf-8")


def compress(data, level="Balanced"):
    import pymupdf
    _read(data)  # same friendly errors as the other tools
    dpi, quality = {"Best quality": (200, 85), "Balanced": (144, 65), "Smallest file": (96, 45)}[level]
    with pymupdf.open(stream=data) as doc:
        doc.rewrite_images(dpi_threshold=dpi + 10, dpi_target=dpi, quality=quality)
        result = doc.tobytes(garbage=4, deflate=True, use_objstms=1)
    return result if len(result) < len(data) else data
