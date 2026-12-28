# Compare text

Takes exactly two PDFs, old first, and lists changed lines page by page. **Not a visual comparison**: layout, pictures and formatting are ignored, and an added page shifts later pages. Uses pypdf and difflib. Output: `differences.txt`.

Locked files must be unlocked first.
