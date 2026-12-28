# PDF to images

Renders each page to JPG or PNG at 72, 150 or 300 DPI. Pages over 25 megapixels are saved at a lower DPI, and the result says so. Uses pypdfium2 and Pillow. Output: `pages.zip`. Long files at 300 DPI may run out of memory.

Locked files must be unlocked first.
