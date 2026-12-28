# PDF Desk
Run locally: `python -m http.server 8000`, then open http://localhost:8000
After editing `app/registry.py`, run `python build.py` to rebuild the pages in `index.html`.
Test: `pip install pypdf pillow reportlab cryptography pymupdf pypdfium2 pytest && pytest`
Deploy: upload the folder to GitHub Pages, Netlify or Cloudflare Pages.
Documentation: [docs/](docs/README.md)

Python runs in a web worker. `mini-coi.js` (MIT) adds the headers the worker needs on static hosts.
Previews use pypdfium2 (BSD-3-Clause / Apache-2.0). Compress, Flatten and Grayscale use PyMuPDF, which is licensed AGPL-3.0 (or commercially).

License: AGPL-3.0, see [LICENSE](LICENSE).
