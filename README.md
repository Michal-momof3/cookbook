# Our Family Cookbook

The Aharonoff Kitchen's recipe site, hosted free on GitHub Pages.

- `source/recipes.json`: every recipe. This is the only file to edit for recipe changes.
- `img/`: recipe photos, named `<recipe id>.jpg`
- `source/build.py`: rebuilds the site and `cookbook.pdf` (`python3 source/build.py`)
- `source/web.css`, `source/print.css`: website and PDF styles

Everything else (`index.html`, `r/`, `thumb/`, `web.css`, `manifest.webmanifest`, `cookbook.pdf`) is generated.
