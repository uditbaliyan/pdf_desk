# PDF Desk
Run locally: `python -m http.server 8000`, then open http://localhost:8000
After editing `app/registry.py`, run `python build.py` to rebuild the pages in `index.html`.
Test: `pip install pypdf pillow reportlab cryptography pytest && pytest`
Deploy: upload the folder to GitHub Pages, Netlify or Cloudflare Pages.
