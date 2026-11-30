#!/usr/bin/env bash
# Regenerate the notebook's diagrams from the SVG sources, in two steps:
#   1. SVG -> PNG  (crisp 2x raster, via rsvg-convert)
#   2. PNG -> inline base64 in Agent_Memory.ipynb
#
# Why inline? The repo is PRIVATE, and GitHub's notebook renderer cannot fetch
# relative image files in a private repo (the request isn't authenticated), so
# <img src="images/..."> shows broken on github.com. Embedding the bytes as a
# data: URI sidesteps that entirely — the image travels inside the .ipynb.
#
# The SVGs remain the editable source of truth. Edit a .svg, then run this to
# refresh both its .png and the copy embedded in the notebook.
#
# Each embedded <img> carries data-src="images/<name>.png" so this script knows
# which file to re-inline where. Don't remove that attribute (GitHub ignores it).
#
# Usage:    cd 05_Agent_Memory/images && ./regen.sh
# Requires: rsvg-convert (macOS: `brew install librsvg` / `sudo port install librsvg`)
#           python3

set -euo pipefail
cd "$(dirname "$0")"

NOTEBOOK="../Agent_Memory.ipynb"
WIDTH=1520   # 2x the 760px display width, for retina crispness

if ! command -v rsvg-convert >/dev/null 2>&1; then
  echo "error: rsvg-convert not found. Install librsvg (brew install librsvg)." >&2
  exit 1
fi

# --- Step 1: SVG -> PNG ------------------------------------------------------
shopt -s nullglob
svgs=(*.svg)
if [ ${#svgs[@]} -eq 0 ]; then
  echo "no .svg files here; nothing to do."
  exit 0
fi
for f in "${svgs[@]}"; do
  out="${f%.svg}.png"
  rsvg-convert -w "$WIDTH" "$f" -o "$out"
  echo "  svg->png  $f -> $out"
done
echo "regenerated ${#svgs[@]} PNG(s) at ${WIDTH}px wide."

# --- Step 2: PNG -> inline base64 in the notebook ----------------------------
if [ ! -f "$NOTEBOOK" ]; then
  echo "note: $NOTEBOOK not found; skipped inlining." >&2
  exit 0
fi

python3 - "$NOTEBOOK" <<'PY'
import base64, json, os, re, sys

nb_path = sys.argv[1]
img_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
nb = json.load(open(nb_path))

# Replace the src of any <img ...> that carries data-src="images/<name>.png"
# with a fresh base64 data: URI rebuilt from that file on disk.
tag_rx = re.compile(r'<img\s+[^>]*?>', re.DOTALL)
src_rx = re.compile(r'src="[^"]*"')
dsrc_rx = re.compile(r'data-src="(images/[^"]+\.png)"')

updated, missing = 0, []

def fix_tag(m):
    global updated
    tag = m.group(0)
    ds = dsrc_rx.search(tag)
    if not ds:
        return tag
    rel = ds.group(1)                       # e.g. images/task-1.png
    path = os.path.join(os.getcwd(), os.path.basename(rel))
    if not os.path.exists(path):
        missing.append(rel)
        return tag
    b64 = base64.b64encode(open(path, "rb").read()).decode("ascii")
    new_src = 'src="data:image/png;base64,%s"' % b64
    if src_rx.search(tag):
        return src_rx.sub(new_src, tag, count=1)
    # no src yet: insert right after "<img "
    updated_tag = tag.replace("<img ", "<img " + new_src + " ", 1)
    return updated_tag

for c in nb["cells"]:
    if c["cell_type"] != "markdown":
        continue
    s = "".join(c["source"])
    if "data-src=\"images/" not in s:
        continue
    before = s
    s = tag_rx.sub(fix_tag, s)
    if s != before:
        c["source"] = s.splitlines(keepends=True)
        updated += 1

json.dump(nb, open(nb_path, "w"), indent=1, ensure_ascii=False)
open(nb_path, "a").write("\n")

print("  inlined base64 into %d notebook cell(s)." % updated)
if missing:
    print("  WARNING: missing PNG(s), left unchanged: %s" % ", ".join(sorted(set(missing))))
print("  notebook size: %.2f MB" % (os.path.getsize(nb_path) / 1024 / 1024))
PY

echo "done."
