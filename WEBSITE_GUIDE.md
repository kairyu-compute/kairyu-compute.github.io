# Kairyu Compute website builds statically from registry JSON and deploys via GitHub Actions

The static website repository (`kairyu-compute.github.io` locally at `website/`) uses a zero-dependency Python 3 standard-library static site generator (`build.py`) paired with semantic HTML5, modern CSS (`light-dark()`, `@layer`, container queries, native Popover), and an automated validator (`validate.py`).

## Why zero-dependency Python static generation beats heavier frameworks

- **Evaluated alternatives**: Jekyll (requires Ruby/Bundler gem dependency management), Hugo (external binary), Astro (Node.js build tree and npm supply chain), and plain hand-edited HTML (duplicates project/compatibility tables manually).
- **Selected choice**: A single Python 3 standard-library generator (`website/build.py`) reading `../registry/projects/*.json` and `../registry/patches/*.json`. It builds deterministically in under `0.2 s`, requires zero npm packages or backend services, collects zero user data, and guarantees that project compatibility matrices never drift from `kairyu-registry`.

## Local build, validation, and preview commands

```zsh
# Build all 10 pages and SVG assets into website/dist/
python3 website/build.py

# Run HTML, link, asset, accessibility, registry parity, and privacy checks
python3 website/validate.py

# Preview locally over loopback HTTP
python3 -m http.server 8765 --bind 127.0.0.1 --directory website/dist
```

Open `http://127.0.0.1:8765/` in a browser and verify both light and dark themes as well as narrow mobile widths (`390 px`).

## GitHub Pages deployment

1. **Public site workflow**: [deploy-pages.yml](.github/workflows/deploy-pages.yml) runs `python3 build.py && python3 validate.py` on every push to `main` (and manual `workflow_dispatch`), verifies that `registry_snapshot/projects/kd-sniffles2.json` marks `release.public == true`, and deploys `dist/` directly to GitHub Pages.
2. **Publication order**: Verify `registry/` records, enable Pages source `GitHub Actions` on `kairyu-compute/kairyu-compute.github.io`, run the deployment workflow, and verify the live site at `https://kairyu-compute.github.io/`.
