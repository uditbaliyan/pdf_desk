# Architecture

```mermaid
flowchart LR
  subgraph Main["Browser main thread"]
    Page["index.html + style.css"]
    PyScript["PyScript core.js"]
    SW["mini-coi.js service worker"]
  end
  subgraph Worker["Web worker (Pyodide)"]
    Main_py["main.py: events and screen"]
    Tools["tools.py: PDF operations"]
    Libs["pypdf, Pillow, cryptography<br/>pypdfium2, ReportLab, PyMuPDF"]
  end
  Page --> PyScript --> Main_py
  Main_py <-->|DOM access| Page
  Main_py --> Tools --> Libs
  SW -.adds headers.-> Page
```

- **Page:** `build.py` writes every tool view into `index.html`, so the pages show before Python is ready. CSS `:target` switches views using the URL hash (`#merge`).
- **Worker:** `<script type="py" worker>` runs Python off the main thread, so the page stays responsive.
- **Headers:** the worker reads and changes the page through `SharedArrayBuffer`, which needs cross-origin isolation headers. `mini-coi.js` adds them on static hosts, and may reload the page on the first visit.
- **Separation:** `tools.py` has no browser code, so it can be tested in ordinary Python.

## When packages load
| When | Packages |
|---|---|
| start-up | pypdf, Pillow, cryptography |
| opening Merge, Split, Organize, Images | pypdfium2 |
| opening Watermark, Page numbers, Header and footer, Bates, or Signature | ReportLab |
| opening PDF to images | pypdfium2 |
| opening Compress, Flatten, Grayscale | PyMuPDF |

`need()` installs each package once. Versions of pypdf, ReportLab and pypdfium2 are pinned in `PINS` in `main.py`. The others come with the Pyodide release that PyScript uses. cryptography is installed before pypdf is imported, so that AES files work.

## From choosing a file to downloading
```mermaid
sequenceDiagram
  participant U as User
  participant P as Page
  participant M as main.py (worker)
  participant T as tools.py
  U->>P: choose or drop a file
  P->>M: change event
  M->>P: arrayBuffer()
  M->>T: page_count, thumbnails
  M->>P: draw cards, enable button
  U->>P: click the button
  P->>M: click event
  M->>T: tool function(bytes, options)
  T-->>M: result bytes
  M->>P: Blob URL as a download link
  U->>P: Download
```

1. `on_change` calls `add()`. It reads every file before changing the screen, so one bad file adds nothing.
2. `guard()` runs one job at a time and turns `tools.Problem` errors into messages. Other errors show a generic message; details go to the browser console.
3. `run()` collects the options and calls `tools.py`.
4. `publish()` makes a Blob URL, one per tool. Changing files or options removes it.
