"""Tool list, shared by build.py and main.py."""
# key: title, description, function, output name, option fields
TOOLS = {
    "merge": ("Merge PDFs", "Join several files into one.", "merge", "merged.pdf", []),
    "split": ("Split PDF", "Save page ranges as separate files.", "split", "split.zip",
              [("ranges", "Ranges, e.g. 1-3, 5 (blank: every page)", "text")]),
    "organize": ("Organize pages", "Rotate, delete and reorder.", "organize", "organized.pdf",
                 [("order", "Pages to keep, in order, e.g. 3, 1-2 (blank: all)", "text"),
                  ("rotate", "Rotate clockwise (degrees)", ["0", "90", "180", "270"])]),
    "images": ("Images to PDF", "Turn JPG and PNG files into a PDF.", "images_to_pdf", "images.pdf", []),
    "stamp": ("Watermark and numbers", "Add text or page numbers.", "stamp", "stamped.pdf",
              [("text", "Watermark text", "text"), ("numbers", "Page numbers", ["no", "yes"])]),
    "protect": ("Protect or unlock", "Add or remove a known password.", "protect", "secured.pdf",
                [("action", "Action", ["protect", "unlock"]), ("password", "Password", "password")]),
    "text": ("Extract text", "Save the text as a .txt file.", "extract_text", "text.txt", []),
    "compress": ("Compress PDF", "Shrink the file where possible.", "compress", "compressed.pdf", []),
}
MANY = ("merge", "images")
