# Code: Backwards Compatibility

What happens to old behaviour, names, and files when code changes.

---

## Only How Things Work Now

Code describes how things should work now. It does not keep supporting how they used to work, because that adds bloat: more paths to read and test, and more ways for two of them to disagree.

| Instead of | Do |
|---|---|
| an old argument, option, or name kept as an alias, or behind a deprecation warning | remove it, and update every caller |
| a reader that accepts both the old and the new file format or file name | read only the new one; convert or recompute the old files |
| an option that supplies what older data does not hold | add the missing information to the data once, so that the data stays the only source |

---

## Breaking Cleanly

| Rule | Detail |
|---|---|
| Stop, never misread | old input stops with an error that says what is missing and how to update it |
| Old results are not reused | a saved result records what it was computed from, and is only reused if that still matches; anything else is computed again, with a warning. The file name does not hint at how things used to work |
| Say what breaks | the pull request lists what no longer works, and what to do about it |
