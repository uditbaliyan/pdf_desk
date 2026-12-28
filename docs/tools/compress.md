# Compress PDF

## What it does
Tries to make a PDF smaller. Output: `compressed.pdf`.

## How it works
`compress()` uses PyMuPDF to shrink and re-encode images and clean up the file. Image DPI / JPEG quality: Best quality 200/85, Balanced 144/65, Smallest file 96/45. If the result is not smaller, you get the original.

## Limits
50 MB. Image quality is reduced. Mostly-text files may not shrink.

## Errors
- "This file is already as small as we can make it."
- "This PDF is locked".
- "Oops, something didn't work": open the browser console for details.
