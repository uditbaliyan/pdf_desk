# Deployment

1. Run `python build.py` and `pytest`, then commit.
2. GitHub Pages: in the repository, open Settings, then Pages. Under "Build and deployment", choose "Deploy from a branch", your branch, and the `/ (root)` folder. Do **not** choose `/docs`: that would publish this documentation instead of the app.
3. Open the published address over HTTPS and do the [manual check](testing.md#manual-browser-check).

Netlify and Cloudflare Pages can also serve the folder as static files, with no build command. These steps have not been tested for this project.

`mini-coi.js` must stay next to `index.html`. After an update, do a hard reload if you still see the old version.
