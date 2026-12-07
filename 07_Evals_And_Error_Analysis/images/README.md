# Diagrams

Unlike the other sessions (whose `.svg` files are hand-drawn), this session's
diagrams are **drawn from code** with the house SVG DSL (`svg_diagrams`, bundled
in the build-session-notebook skill). The definition files are the source of
truth - the `.svg`/`.png` are generated:

- `build_svgs_de.py` - every diagram for `Evals_and_Error_Analysis.ipynb`: the
  `hero` and the per-task pictures (`de-task-1..14`).
- `diagrams_mm.py` - the mental-model diagram (`mm-harness`), with numbered
  badges that index the picture to the companion notebook's Box N sections.

Both start with `from svg_diagrams import ...`; the render command puts the DSL
on the path, runs the file (authoring the SVGs), rasters them to PNG at 2x, and
re-inlines the base64 of each `<img ... data-src="images/NAME.png">`.

## Refresh the build notebook's diagrams

```bash
python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
    --folder 07_Evals_And_Error_Analysis --defs images/build_svgs_de.py \
    --notebooks Evals_and_Error_Analysis.ipynb
```

## Refresh the mental-model diagram

```bash
python .claude/skills/build-session-notebook/scripts/render_diagrams.py \
    --folder 07_Evals_And_Error_Analysis --defs images/diagrams_mm.py \
    --notebooks Evals_and_Error_Analysis_Mental_Model.ipynb
```

Rastering is incremental (untouched diagrams aren't re-encoded; `--force` to
re-render all). The `data-src` attribute is the contract that says which PNG goes
where - don't remove it (GitHub ignores it). Bytes are inlined because the repo
is private and GitHub can't fetch relative images in a private repo. Requires
`rsvg-convert` (`brew install librsvg`). Full DSL + flags:
`.claude/skills/build-session-notebook/references/diagrams.md`.

## Note on the retired generators

This session used to also carry whole-notebook generators (`build_notebook.py`,
`build_notebook_de.py`) and `regen*.sh`. They were removed:
`Evals_and_Error_Analysis.ipynb` had been edited directly and diverged from its
old generator, so regenerating would have reverted it. The notebook is maintained
directly now; do not reintroduce a generate-from-source step without first
reconciling it to the live notebook.
