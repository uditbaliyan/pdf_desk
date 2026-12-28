"""PDF operations: bytes in, bytes out. No browser code here."""
import io
import zipfile

from PIL import Image
from pypdf import PdfReader, PdfWriter


def _read(data, password=None):
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(password or ""):
            raise ValueError("Wrong or missing password.")
        len(reader.pages)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("This file could not be read as a PDF.") from exc
    return reader


def _save(writer):
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def parse_ranges(text, total):
    """'1-3, 5' -> [[0, 1, 2], [4]]. Blank means every page."""
    groups = []
    for part in (text.strip() or f"1-{total}").split(","):
        try:
            a, _, b = part.partition("-")
            a, b = int(a), int(b or a)
        except ValueError:
            raise ValueError(f"'{part.strip()}' is not a page range.") from None
        if not (1 <= a <= total and 1 <= b <= total):
            raise ValueError(f"Pages must be between 1 and {total}.")
        step = 1 if b >= a else -1
        groups.append([n - 1 for n in range(a, b + step, step)])
    return groups


def merge(files):
    writer = PdfWriter()
    for data in files:
        writer.append(_read(data))
    return _save(writer)


def split(data, ranges=""):
    reader = _read(data)
    total = len(reader.pages)
    groups = parse_ranges(ranges, total) if ranges.strip() else [[i] for i in range(total)]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for n, group in enumerate(groups, 1):
            writer = PdfWriter()
            for i in group:
                writer.add_page(reader.pages[i])
            archive.writestr(f"part-{n}.pdf", _save(writer))
    return out.getvalue()


def organize(data, order="", rotate="0"):
    reader = _read(data)
    writer = PdfWriter()
    for group in parse_ranges(order, len(reader.pages)):
        for i in group:
            page = writer.add_page(reader.pages[i])
            page.rotate(int(rotate))
    return _save(writer)


def images_to_pdf(files):
    try:
        pages = []
        for data in files:
            image = Image.open(io.BytesIO(data)).convert("RGBA")
            white = Image.new("RGBA", image.size, "white")
            pages.append(Image.alpha_composite(white, image).convert("RGB"))
    except Exception as exc:
        raise ValueError("One of the files is not a readable image.") from exc
    out = io.BytesIO()
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:])
    return out.getvalue()


def stamp(data, text="", numbers="no"):
    from reportlab.pdfgen import canvas  # loaded on demand

    writer = PdfWriter(clone_from=_read(data))
    for n, page in enumerate(writer.pages, 1):
        page.transfer_rotation_to_content()
        box = page.mediabox
        w, h = float(box.width), float(box.height)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(float(box.right), float(box.top)))
        c.translate(float(box.left), float(box.bottom))
        if numbers == "yes":
            c.drawCentredString(w / 2, 24, str(n))
        if text:
            c.translate(w / 2, h / 2)
            c.rotate(45)
            c.setFont("Helvetica", 48)
            c.setFillGray(0.5, 0.35)
            c.drawCentredString(0, 0, text)
        c.showPage()
        c.save()
        page.merge_page(PdfReader(buf).pages[0])
    return _save(writer)


def protect(data, password="", action="protect"):
    if not password:
        raise ValueError("Enter a password.")
    writer = PdfWriter(clone_from=_read(data, password if action == "unlock" else None))
    if action == "protect":
        writer.encrypt(password, algorithm="AES-256")
    return _save(writer)


def extract_text(data):
    text = "\n\n".join(p.extract_text() for p in _read(data).pages)
    if not text.strip():
        raise ValueError("No text found. Scanned pages need OCR, which is not supported.")
    return text.encode("utf-8")


def compress(data):
    writer = PdfWriter(clone_from=_read(data))
    for page in writer.pages:
        for item in page.images:
            try:
                if item.image.mode in ("RGB", "L"):
                    item.replace(item.image, quality=60)
            except Exception:
                pass  # leave images that cannot be re-encoded
        page.compress_content_streams()
    result = _save(writer)
    return result if len(result) < len(data) else data
