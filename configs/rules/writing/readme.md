# Writing: READMEs

How to structure and word the README of a code repository.

---

## Sections

Sections come in this order. Leave out one that has nothing to say.

| Section | What it holds |
|---|---|
| Title | the GitHub name; round brackets, `` (`<package>`; <origin of the name>) ``, only for projects directly related to Asgard |
| Opening | the problem, what the project does about it, then its scope; one paragraph, with no tagline |
| Getting set up | every install command, each labelled by what it installs; never `pip install <package>` for a package that is not on PyPI, since the name may belong to someone else |
| Quick start | one `###` per goal, named after the goal: `### <Doing the thing>`; each holds a command or snippet, then its caveats |
| Running the test suite | the commands |
| Project layout | a tree of folders, one line each; no files, because a list of files goes stale |
| References, acknowledgements, license | last; each reference says what it is cited for |

The README covers what a user needs. How the code works belongs in docstrings, and how to remake a figure belongs in the demo that makes it.

> **Note:** a package on PyPI needs full addresses for its images, because relative ones break on its PyPI page. The page of every past release keeps loading them from `main`, so do not rename or move these files.

---

## Figures

- Each figure shows something that the others do not.
- Figures follow the opening when pictures are what the project makes. Otherwise, each follows the command that makes it.
- A `> **Note:**` explains a feature that might look wrong to a newcomer: where it is, why it is there, and one pointer to further reading.
- Where figures are saved, and how they are named, is in [`<rules>/code/python/setup-project.md`](../code/python/setup-project.md).

---

## Wording

| Rule | Detail |
|---|---|
| Brevity | more words is not better; cut any sentence that a user can do without |
| Precise over evocative | use the term of the field: "gravity waves", not "air that bobs up and down" |
| Fewer, longer sentences | join related clauses with "and", "where", "since", or "so" |
| General before specific | pose the general problem first, then the case that the project handles |
| Personal references | none, except one line on why a public project exists |

Characters, formatting, and section separators follow [`<rules>/writing/markdown.md`](markdown.md).
