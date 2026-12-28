# Watermark and numbers

## What it does
Adds watermark text, page numbers, or both. Position: diagonal, top or bottom. Strength: light, medium or strong. Output: `watermarked.pdf`.

## How it works
`stamp()` draws one overlay per page with ReportLab and merges it with pypdf.

## Limits
Latin (cp1252) text only. On cropped pages, page numbers may fall outside the visible area.

## Errors
- "Type a watermark or turn on page numbers".
- "The watermark supports Latin letters only".
- "Oops, something didn't work": open the browser console for details.
