# LaTeX: Project Structure

How to structure a LaTeX project, covering file layout, figures, tables, bibliography, and submission versioning.

---

## File Structure

```text
<project>/
├── main.tex
├── response.tex
├── header/
│   ├── header.tex
│   ├── core.tex
│   ├── paper.tex
│   ├── refs.bib
│   ├── modules/
│   │   └── <module>.tex
│   └── journal/
│       ├── style.tex
│       ├── <journal>.cls
│       └── <journal>.bst
├── figures/
│   ├── results/
│   │   └── <name>.pdf
│   └── schematics/
│       └── <name>.pdf
├── tables/
│   └── <name>.tex
├── notes/
│   └── <name>.tex
└── version-<N>/
    └── main.tex
```

- `main.tex` holds the document class declaration, `\usepackage{import}`, `\subimport{header/}{header}`, and all paper content.
- Content is not split into per-section files.

---

## Header Directory

A new paper copies its header from `<latex-templates>/templates/`, where `<latex-templates>` is a clone of the LatexTemplates repo; its README lists the commands. A paper that already has `imports.tex` and `aliases.tex` keeps them.

| File | Purpose |
|---|---|
| `header.tex` | the list of what this paper loads, in order: a font, `core.tex`, the modules it names itself, `links.tex`, `journal/style.tex`, and `paper.tex` |
| `core.tex` | the list of modules that every paper loads |
| `modules/` | packages and the macros that need them, one purpose per file; the same for every journal |
| `journal/` | what the journal decides: `style.tex`, and the class and bibliography style files that TeX Live does not have |
| `paper.tex` | what belongs to this paper only: citation shortcuts, code names, and one-off symbols |
| `refs.bib` | bibliography database |

- Name only the modules the paper uses in `header.tex`; a package that is not used can still clash with a journal class, or change the layout.
- Define macros of one paper in `paper.tex`, grouped by purpose with a comment line; do not define them inline in `main.tex`.
- Change a shared macro for one paper with `\renewcommand` in `paper.tex`; do not edit the copied `core.tex`, `modules/`, or `journal/`.
- Add a macro or package that other papers will use to `<latex-templates>/templates/modules/`, then copy the file into the paper.
- Remove `drafting.tex` from the list before submitting, so that LaTeX stops at any `\TODO` that is left.
- To change journal, replace `journal/`, and the class, title block, and bibliography style in `main.tex`.

---

## Figures

| Directory | Contents |
|---|---|
| `figures/results/` | data-driven plots produced by Python scripts |
| `figures/schematics/` | hand-drawn diagrams produced in Inkscape or Blender |

---

## Tables

- Long or generated tables go in `tables/` as separate `.tex` files, pulled in with `\input{tables/<name>}`.
- Short inline tables can stay in `main.tex`.

---

## Notes

- Holds standalone technical derivations that inform the paper but are not part of it.
- Each is a self-contained `.tex` file that compiles independently.

---

## Submission and Versioning

- On submission: copy `main.tex` (and `response.tex` from version 2 onwards) into `version-<N>/`.
- The root `main.tex` continues to be the working file.

---

## Bibliography

- Use a single `refs.bib` in `header/`.
- Do not split the bibliography across multiple files.
