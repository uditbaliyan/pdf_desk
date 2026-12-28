# Merge PDFs

## What it does
Joins two or more PDFs in the order shown. Use the arrows to reorder. Output: `merged.pdf`.

## How it works
`merge()` appends each file with `PdfWriter.append`.

## Limits
Total size 50 MB. The preview shows each file's first page. The document title is not carried over.

## Errors
- "We couldn't open this file": it is damaged or not a PDF.
- "This PDF is locked": unlock it first.
- "Oops, something didn't work": open the browser console for details.
