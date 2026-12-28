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
                         "This PDF is locked. Use Unlock PDF first.")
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


def _overlay(data, draw, only=None):
    """Draw on the visible part of each page. draw(canvas, width, height, number).

    The page itself is not rotated or rewritten, so links and fields stay put.
    """
    from pypdf import Transformation
    from reportlab.pdfgen import canvas
    writer = PdfWriter(clone_from=_read(data))
    for n, page in enumerate(writer.pages, 1):
        if only is not None and n not in only:
            continue
        media, crop = page.mediabox, page.cropbox
        x0, y0 = float(max(crop.left, media.left)), float(max(crop.bottom, media.bottom))
        x1, y1 = float(min(crop.right, media.right)), float(min(crop.top, media.top))
        turn = page.rotation % 360
        width, height = (y1 - y0, x1 - x0) if turn in (90, 270) else (x1 - x0, y1 - y0)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(width, height))
        draw(c, width, height, n)
        c.showPage()
        c.save()
        matrix = {0: (1, 0, 0, 1, x0, y0), 90: (0, 1, -1, 0, x1, y0),
                  180: (-1, 0, 0, -1, x1, y1), 270: (0, -1, 1, 0, x0, y1)}[turn]
        page.merge_transformed_page(PdfReader(buf).pages[0], Transformation(matrix))
    return _save(writer)


def watermark(data, text="", position="Diagonal", opacity="Light"):
    if not text.strip():
        raise Problem("Type the watermark text.")
    try:
        text.encode("cp1252")
    except UnicodeEncodeError:
        raise Problem("The watermark supports Latin letters only.") from None
    alpha = {"Light": 0.25, "Medium": 0.45, "Strong": 0.7}[opacity]

    def draw(c, w, h, n):
        c.translate(w / 2, {"Diagonal": h / 2, "Top": h - 60, "Bottom": 48}[position])
        c.rotate(45 if position == "Diagonal" else 0)
        c.setFont("Helvetica", min(48, w * 1.5 / len(text)))
        c.setFillGray(0.4, alpha)
        c.drawCentredString(0, 0, text)

    return _overlay(data, draw)


def numbers(data):
    def draw(c, w, h, n):
        c.setFont("Helvetica", 11)
        c.drawCentredString(w / 2, 20, str(n))

    return _overlay(data, draw)


def _latin(*texts):
    try:
        "".join(texts).encode("cp1252")
    except UnicodeEncodeError:
        raise Problem("Only Latin letters are supported here.") from None


def headerfooter(data, header="", footer="", align="Center"):
    if not (header.strip() or footer.strip()):
        raise Problem("Type a header or a footer.")
    _latin(header, footer)

    def draw(c, w, h, n):
        for text, y in ((header, h - 30), (footer, 34)):
            if text:
                size = min(10, 10 * (w - 72) / c.stringWidth(text, "Helvetica", 10))
                c.setFont("Helvetica", max(size, 1))
                if align == "Left":
                    c.drawString(36, y, text)
                elif align == "Right":
                    c.drawRightString(w - 36, y, text)
                else:
                    c.drawCentredString(w / 2, y, text)

    return _overlay(data, draw)


def bates(data, prefix="", start="1", digits="6"):
    if not (start.isdecimal() and digits.isdecimal() and 1 <= int(digits) <= 12):
        raise Problem("Use a whole start number, and 1 to 12 digits.")
    _latin(prefix)

    def draw(c, w, h, n):
        c.setFont("Helvetica", 10)
        c.drawRightString(w - 36, 20, f"{prefix}{int(start) + n - 1:0{int(digits)}d}")

    return _overlay(data, draw)


MAX_PIXELS = 25_000_000


def _scale(width, height, dpi):
    """Render scale for a page size in points, held under MAX_PIXELS."""
    return min(dpi / 72, (MAX_PIXELS / (width * height)) ** 0.5 * 0.999)


def capped_pages(data, dpi="150"):
    """How many pages tojpg will render below the chosen DPI."""
    return sum(_scale(float(p.cropbox.width), float(p.cropbox.height), int(dpi)) < int(dpi) / 72
               for p in _read(data).pages)


def tojpg(data, kind="JPG", dpi="150"):
    import pypdfium2
    _read(data)
    doc, out = pypdfium2.PdfDocument(data), io.BytesIO()
    try:
        doc.init_forms()  # so filled form fields are drawn
        with zipfile.ZipFile(out, "w") as archive:
            for i in range(len(doc)):
                page = doc[i]
                image = page.render(scale=_scale(*page.get_size(), int(dpi))).to_pil().convert("RGB")
                buf = io.BytesIO()
                image.save(buf, "JPEG" if kind == "JPG" else "PNG", quality=90)
                archive.writestr(f"page-{i + 1:03}.{kind.lower()}", buf.getvalue())
    finally:
        doc.close()
    return out.getvalue()


def extractimages(data):
    """ZIP of embedded pictures. Unreadable ones are listed in skipped.txt."""
    out, seen, skipped = io.BytesIO(), set(), []
    with zipfile.ZipFile(out, "w") as archive:
        for n, page in enumerate(_read(data).pages, 1):
            try:
                keys = list(page.images.keys())
            except Exception:
                skipped.append(f"page {n}")
                continue
            for i, key in enumerate(keys, 1):
                try:
                    image = page.images[key]
                    content, suffix = image.data, image.name.rsplit(".", 1)[-1]
                except Exception:
                    skipped.append(f"page {n}, image {i}")
                    continue
                if content not in seen:
                    seen.add(content)
                    archive.writestr(f"page-{n:03}-image-{i}.{suffix}", content)
        if seen and skipped:
            archive.writestr("skipped.txt", "Could not read:\n" + "\n".join(skipped))
    if not seen:
        raise Problem("The images in this PDF can't be read." if skipped else "No images found.")
    return out.getvalue()


def compare(old, new):
    """Line-by-line text differences, page by page."""
    import difflib
    a, b = ([p.extract_text().splitlines() for p in _read(d).pages] for d in (old, new))
    if not any(a) or not any(b):
        raise Problem("One of these files has no text. Scanned pages can't be compared.")
    report = []
    for i in range(max(len(a), len(b))):
        before, after = (pages[i] if i < len(pages) else [] for pages in (a, b))
        diff = list(difflib.unified_diff(before, after, "old", "new", lineterm=""))
        if diff:
            report += [f"=== Page {i + 1} ===", *diff, ""]
    return ("\n".join(report) or "No text differences found.").encode("utf-8")


def form_fields(data):
    """Editable fields: [{name, kind, value, options, multiline}, ...]."""
    reader = _read(data)
    if "/XFA" in reader.trailer["/Root"].get("/AcroForm", {}):
        raise Problem("This is an XFA form, which isn't supported.")
    found = []
    for name, field in (reader.get_fields() or {}).items():
        kind, flags = field.get("/FT"), int(field.get("/Ff", 0))
        if kind not in ("/Tx", "/Btn", "/Ch") or flags & 1 or (kind == "/Btn" and flags & 65536):
            continue  # signatures, read-only fields and push buttons
        options = []
        if kind != "/Tx":
            options = [str(o[0] if isinstance(o, list) else o) for o in field.get("/_States_", [])]
            if kind == "/Btn" and "/Off" not in options:
                options.append("/Off")
        value = str(field.get("/V", "/Off" if kind == "/Btn" else ""))
        found.append(dict(name=name, kind=kind, value=value, options=options,
                          multiline=kind == "/Tx" and bool(flags & 4096)))
    if not found:
        raise Problem("This PDF has no fields you can fill in.")
    return found


def fill_form(data, values):
    """values: {field name: text}. Only changed fields are rewritten."""
    old = {f["name"]: f["value"] for f in form_fields(data)}
    changed = {k: v for k, v in values.items() if k in old and v != old[k]}
    if not changed:
        raise Problem("Change at least one field.")
    _latin(*changed.values())
    writer = PdfWriter(clone_from=_read(data))
    writer.update_page_form_field_values(None, changed, auto_regenerate=False)
    return _save(writer)


def flatten(data):
    import pymupdf
    _read(data)
    with pymupdf.open(stream=data) as doc:
        if not any(page.first_annot or page.first_widget for page in doc):
            raise Problem("This PDF has no form fields or comments to flatten.")
        doc.bake()
        return doc.tobytes(garbage=3, deflate=True)


def grayscale(data):
    import pymupdf
    _read(data)
    with pymupdf.open(stream=data) as doc:
        doc.bake(annots=False, widgets=True)  # recolor skips form fields
        doc.recolor(1)
        return doc.tobytes(garbage=3, deflate=True)


def sign(data, signature=b"", position="Bottom right", page="Last page", width="50"):
    from PIL import Image, ImageOps
    from reportlab.lib.utils import ImageReader
    if not signature.startswith((b"\x89PNG", b"\xff\xd8")):
        raise Problem("Choose a PNG or JPG signature.")
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(signature))).convert("RGBA")
    except Exception as exc:
        raise Problem("We couldn't read the signature picture.") from exc
    if not (width.isdecimal() and int(width) > 0):
        raise Problem("Enter a width in whole millimetres.")
    total = page_count(data)
    only = {"Last page": {total}, "First page": {1}, "All pages": None}[page]

    def draw(c, w, h, n):
        wide = int(width) * 72 / 25.4
        tall = wide * image.height / image.width
        fit = min(1, (w - 72) / wide, (h - 72) / tall)
        if fit <= 0:
            raise Problem("This page is too small for a signature.")
        wide, tall = wide * fit, tall * fit
        x = 36 if "left" in position else w - 36 - wide if "right" in position else (w - wide) / 2
        y = h - 36 - tall if "Top" in position else 36 if "Bottom" in position else (h - tall) / 2
        c.drawImage(ImageReader(image), x, y, wide, tall, mask="auto")

    return _overlay(data, draw, only)


def protect(data, password="", confirm=""):
    if not password:
        raise Problem("Enter a password.")
    if password != confirm:
        raise Problem("The two passwords don't match.")
    writer = PdfWriter(clone_from=_read(data))
    writer.encrypt(password, algorithm="AES-256")
    return _save(writer)


def unlock(data, password=""):
    if not password:
        raise Problem("Enter a password.")
    reader = _read(data, password)
    if not reader.is_encrypted:
        raise Problem("This PDF isn't locked.")
    return _save(PdfWriter(clone_from=reader))


def rotate(data, pages=None, turn="90"):
    """pages: indexes to turn, or None for all."""
    if pages is not None and not pages:
        raise Problem("Select at least one page.")
    writer = PdfWriter(clone_from=_read(data))
    for i in range(len(writer.pages)) if pages is None else pages:
        writer.pages[i].rotate(int(turn))
    return _save(writer)


def delete(data, pages):
    if not pages:
        raise Problem("Select the pages to delete.")
    keep = [(i, 0) for i in range(page_count(data)) if i not in pages]
    if not keep:
        raise Problem("You can't delete every page.")
    return arrange(data, keep)


def _parse_range(text, total):
    """"1-3,8" -> [0, 1, 2, 7], in the order typed, without repeats."""
    found = []
    for part in text.split(","):
        first, dash, last = part.strip().partition("-")
        try:
            a, b = int(first), int(last if dash else first)
        except ValueError:
            raise Problem("Write pages like 1-3,8.") from None
        if not 1 <= a <= b <= total:
            raise Problem(f"Pages must be between 1 and {total}, lowest first.")
        found += range(a - 1, b)
    return list(dict.fromkeys(found))


def extract(data, selected=(), pages=""):
    if pages.strip():
        selected = _parse_range(pages, page_count(data))
    return arrange(data, [(i, 0) for i in selected])


def reverse(data):
    return arrange(data, [(i, 0) for i in reversed(range(page_count(data)))])


def crop(data, top="0", bottom="0", left="0", right="0"):
    """Margins in mm, measured on the page as you see it."""
    from pypdf.generic import RectangleObject
    try:
        seen = [float(v or 0) * 72 / 25.4 for v in (top, right, bottom, left)]
    except ValueError:
        raise Problem("Margins must be numbers.") from None
    if not all(0 <= v < 1e6 for v in seen) or not any(seen):
        raise Problem("Enter margins of 0 or more, with at least one above 0.")
    writer = PdfWriter(clone_from=_read(data))
    for page in writer.pages:
        k = page.rotation // 90  # map visible sides to the unrotated page
        t, r, b, l = (seen[(i + k) % 4] for i in range(4))
        media, box = page.mediabox, page.cropbox
        x0 = float(max(box.left, media.left)) + l
        y0 = float(max(box.bottom, media.bottom)) + b
        x1 = float(min(box.right, media.right)) - r
        y1 = float(min(box.top, media.top)) - t
        if x1 - x0 < 1 or y1 - y0 < 1:
            raise Problem("These margins leave nothing of the page.")
        page.cropbox = RectangleObject([x0, y0, x1, y1])
    return _save(writer)


FIELDS = ("title", "author", "subject", "keywords")


def read_metadata(data):
    info = _read(data).metadata or {}
    return {f: str(info.get(f"/{f.title()}", "")) for f in FIELDS}


def metadata(data, title="", author="", subject="", keywords="", action="Save changes"):
    from pypdf.generic import NameObject, NullObject
    writer = PdfWriter(clone_from=_read(data))
    root = writer.root_object
    if "/Metadata" in root:  # XMP: blank the object too, or its text stays in the file
        xmp = root.raw_get("/Metadata")
        del root[NameObject("/Metadata")]
        if hasattr(xmp, "idnum"):
            writer._replace_object(xmp, NullObject())
    if action == "Remove all":
        writer.metadata = None
    else:
        info = dict(writer.metadata or {})
        for field, value in zip(FIELDS, (title, author, subject, keywords)):
            info.pop(f"/{field.title()}", None)
            if value:
                info[f"/{field.title()}"] = value
        writer.metadata = None
        writer.add_metadata(info)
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
