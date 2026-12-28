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
    "images": ("Images to PDF", "Turn JPG and PNG files into one PDF.", "Create PDF", []),
    "stamp": ("Watermark and numbers", "Add a watermark or page numbers.", "Apply", [
        ("text", "Watermark text", "text", ""),
        ("position", "Position", ["Diagonal", "Top", "Bottom"], None),
        ("opacity", "Strength", ["Light", "Medium", "Strong"], None),
        ("numbers", "Page numbers", ["No", "Yes"], None)]),
    "protect": ("Protect or unlock", "Add a password, or remove one you know.", "Save PDF", [
        ("action", "Action", ["Protect", "Unlock"], None),
        ("password", "Password", "password", ""),
        ("confirm", "Repeat password (when protecting)", "password", "")]),
    "text": ("Extract text", "Read, copy or download the text.", "Extract text", []),
    "compress": ("Compress PDF", "Make the file smaller.", "Compress PDF", [
        ("level", "Compression", ["Balanced", "Smallest file", "Best quality"], None)]),
}
MANY = ("merge", "images")
PAGED = ("split", "organize")
