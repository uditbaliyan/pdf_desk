# Extract text

## What it does
Shows, copies or downloads the text of a PDF (`text.txt`).

## How it works
`extract_text()` uses pypdf.

## Limits
The on-screen box shows the first 20,000 characters; the download has all of it. Scanned pages have no text (no OCR). Reading order and tables may not be preserved.

## Errors
- "No text found. Scanned pages aren't supported yet."
- "Oops, something didn't work": open the browser console for details.
