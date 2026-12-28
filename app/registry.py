"""Tool list, shared by build.py and main.py."""
# key: (title, description, button label, option fields)
# field: (name, label, type or list of choices, default)
TOOLS = {
    "merge": ("Merge PDFs", "Join several files. Arrange them in the order you want.", "Merge PDFs", []),
    "split": ("Split PDF", "Click pages to select them, or split automatically.", "Split PDF", [
        ("mode", "How to split", ["Selected pages into one PDF", "Each group of selected pages",
                                  "Every page separately", "Every N pages"], None),
        ("size", "N (pages per file)", "number", "2")]),
    "organize": ("Organize pages", "Move, rotate or remove pages.", "Save PDF", []),
    "rotate": ("Rotate pages", "Turn all pages, or click the ones to turn.", "Rotate", [
        ("turn", "Degrees clockwise", ["90", "180", "270"], None),
        ("apply", "Apply to", ["All pages", "Selected pages"], None)]),
    "delete": ("Delete pages", "Click the pages to remove.", "Delete pages", []),
    "extract": ("Extract pages", "Click pages, or type a range, to save as one PDF.", "Extract pages", [
        ("pages", "Range such as 1-3,8 (leave blank to use clicked pages)", "text", "")]),
    "reverse": ("Reverse pages", "Put the last page first.", "Reverse", []),
    "crop": ("Crop pages", "Trim margins from every page. This hides content; it does not delete it.", "Crop", [
        (side, f"{side.title()} margin (mm)", "number0", "0") for side in ("top", "bottom", "left", "right")]),
    "metadata": ("Edit metadata", "View, change or remove title, author, subject and keywords.", "Save PDF", [
        *[(f, f.title(), "text", "") for f in ("title", "author", "subject", "keywords")],
        ("action", "Action", ["Save changes", "Remove all"], None)]),
    "images": ("Images to PDF", "Turn JPG and PNG files into one PDF.", "Create PDF", []),
    "tojpg": ("PDF to images", "Save each page as a JPG or PNG, in a ZIP.", "Create images", [
        ("kind", "Format", ["JPG", "PNG"], None),
        ("dpi", "Resolution (DPI)", ["150", "72", "300"], None)]),
    "extractimages": ("Extract images", "Save the pictures inside a PDF, in a ZIP.", "Extract images", []),
    "headerfooter": ("Header and footer", "Add text at the top or bottom of every page.", "Add text", [
        ("header", "Header", "text", ""),
        ("footer", "Footer", "text", ""),
        ("align", "Alignment", ["Center", "Left", "Right"], None)]),
    "bates": ("Bates numbering", "Stamp a running reference number on every page.", "Add numbers", [
        ("prefix", "Prefix", "text", ""),
        ("start", "Start number", "number0", "1"),
        ("digits", "Digits", "number", "6")]),
    "compare": ("Compare text", "Choose two PDFs, old first. Shows text changes, not visual ones.", "Compare", []),
    "fillform": ("Fill in a form", "Choose a PDF to see its fields.", "Save filled PDF", []),
    "flatten": ("Flatten PDF", "Make form answers and comments part of the page.", "Flatten", []),
    "sign": ("Add a signature", "Place a signature picture. This is not a digital signature.", "Sign", [
        ("signature", "Signature (PNG or JPG)", "file", ""),
        ("position", "Position", ["Bottom right", "Bottom left", "Bottom center", "Top right", "Top left", "Center"], None),
        ("page", "Page", ["Last page", "First page", "All pages"], None),
        ("width", "Width (mm)", "number", "50")]),
    "grayscale": ("Grayscale PDF", "Remove color. Text stays selectable; form fields are flattened.", "Convert", []),
    "watermark": ("Add watermark", "Put text across every page.", "Add watermark", [
        ("text", "Watermark text", "text", ""),
        ("position", "Position", ["Diagonal", "Top", "Bottom"], None),
        ("opacity", "Strength", ["Light", "Medium", "Strong"], None)]),
    "numbers": ("Add page numbers", "Number the pages at the bottom.", "Add numbers", []),
    "protect": ("Protect PDF", "Add a password.", "Protect PDF", [
        ("password", "Password", "password", ""),
        ("confirm", "Repeat password", "password", "")]),
    "unlock": ("Unlock PDF", "Remove a password you know.", "Unlock PDF", [
        ("password", "Password", "password", "")]),
    "text": ("Extract text", "Read, copy or download the text.", "Extract text", []),
    "compress": ("Compress PDF", "Make the file smaller.", "Compress PDF", [
        ("level", "Compression", ["Balanced", "Smallest file", "Best quality"], None)]),
}
MANY = ("merge", "images", "compare")
PAGED = ("split", "organize", "rotate", "delete", "extract")
SELECT = ("split", "rotate", "delete", "extract")  # page cards that can be selected
PREVIEW = ("merge", "images", *PAGED)  # tools that show thumbnails
GROUPS = {
    "Organize": ("merge", "split", "organize", "rotate", "delete", "extract", "reverse", "compare"),
    "Convert": ("images", "tojpg", "extractimages", "text"),
    "Edit": ("watermark", "numbers", "headerfooter", "bates", "crop", "metadata", "fillform", "flatten"),
    "Secure": ("protect", "unlock", "sign"),
    "Optimize": ("compress", "grayscale"),
}
