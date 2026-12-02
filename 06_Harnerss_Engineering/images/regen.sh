#!/usr/bin/env bash
# Regenerate this folder's notebook diagrams from the SVG sources, in two steps:
#   1. SVG -> PNG  (crisp 2x raster, via rsvg-convert)
#   2. PNG -> inline base64 in EVERY *.ipynb in the parent folder
#
# Why inline? The repo is PRIVATE, and GitHub's notebook renderer cannot fetch
# relative image files in a private repo, so <img src="images/..."> shows broken
# on github.com. Embedding the bytes as a data: URI sidesteps that — the image
# travels inside the .ipynb.
#
# Images are namespaced per notebook: da-*.png belong to Deep_Agents.ipynb,
# mm-*.png belong to Deep_Agents_Mental_Model.ipynb, and ma-*.png belong to
# Multi_Agent_Applications.ipynb (no longer shipped). Each <img> carries
# data-src="images/<name>.png" so this script knows which file to inline where.
#
# Usage:    cd 06_Harnerss_Engineering/images && ./regen.sh
# Requires: rsvg-convert (macOS: `brew install librsvg`), python3

set -euo pipefail
cd "$(dirname "$0")"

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

# --- Step 2: PNG -> inline base64 in each notebook ---------------------------
for NB in ../*.ipynb; do
  [ -f "$NB" ] || continue
  python3 - "$NB" <<'PY'
import base64, json, os, re, sys

nb_path = sys.argv[1]
nb = json.load(open(nb_path))

tag_rx = re.compile(r'<img\s+[^>]*?>', re.DOTALL)
# NOTE: the lookbehind keeps this from matching the `src="..."` *inside* `data-src="..."`
# (otherwise the base64 gets injected into data-src and the tag has no real src → no render).
src_rx = re.compile(r'(?<![\w-])src="[^"]*"')
dsrc_rx = re.compile(r'data-src="(images/[^"]+\.png)"')

updated, missing = 0, []

def fix_tag(m):
    tag = m.group(0)
    ds = dsrc_rx.search(tag)
    if not ds:
        return tag
    rel = ds.group(1)                       # e.g. images/da-task-1.png
    path = os.path.join(os.getcwd(), os.path.basename(rel))
    if not os.path.exists(path):
        missing.append(rel)
        return tag
    b64 = base64.b64encode(open(path, "rb").read()).decode("ascii")
    new_src = 'src="data:image/png;base64,%s"' % b64
    if src_rx.search(tag):
        return src_rx.sub(new_src, tag, count=1)
    return tag.replace("<img ", "<img " + new_src + " ", 1)

for c in nb["cells"]:
    if c["cell_type"] != "markdown":
        continue
    s = "".join(c["source"])
    if 'data-src="images/' not in s:
        continue
    before = s
    s = tag_rx.sub(fix_tag, s)
    if s != before:
        c["source"] = s.splitlines(keepends=True)
        updated += 1

json.dump(nb, open(nb_path, "w"), indent=1, ensure_ascii=False)
open(nb_path, "a").write("\n")

print(f"  {os.path.basename(nb_path)}: inlined base64 into {updated} cell(s), "
      f"size {os.path.getsize(nb_path)/1024/1024:.2f} MB")
if missing:
    print("  WARNING: missing PNG(s), left unchanged: %s" % ", ".join(sorted(set(missing))))
PY
done

echo "done."
