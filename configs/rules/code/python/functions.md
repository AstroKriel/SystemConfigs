# Python: Functions and Data Structures

How to write Python function definitions, covering signatures, call-site layout, and type annotations.

---

## Signatures

For two or more parameters, use `*,` to enforce keyword-only arguments:

- Private functions: `*,` always at the first position (all keyword-only)
- Public functions: may place `*,` after a single leading subject parameter whose identity is already implied by the function name, allowing that subject to be passed positionally

Every parameter goes on its own line with a trailing comma, even for single-parameter functions:

```python
## all keyword-only: when the subject is not implied by the function name
def <verb>_<noun>(
    *,
    <param>: <type>,
    <param>: <type>,
    <param>: <type> = <default>,
) -> <type>:

## subject-first: when the function name already identifies the subject type, making its position unambiguous
def <verb>_<noun>(
    <subject>: <type>,
    *,
    <param>: <type>,
    <param>: <type> = <default>,
) -> <type>:
```

---

## Type Annotations

| Rule | Detail |
|---|---|
| Public functions | fully annotated, parameters and return types |
| Void return type | always annotate with `-> None`; never omit the return type even when obvious |
| Union types | `NDArray[Any] \| list[float]`, `str \| Path`, `float \| None` |
| `Any` | use only when genuinely heterogeneous (e.g. mixed-type containers, argparse kwargs); never as a default escape hatch |
| Private functions | type hints yes, docstrings optional |
| Complex types | use `TypeAlias` |

---

## Structure

| Rule | Detail |
|---|---|
| Size | typically 20-80 lines, single-responsibility |
| Blank lines | no blank lines inside a function body, except one blank line above and below a nested function definition |
| Validation | always separated into `ensure_*` / `check_*` helpers, called before any logic |
| Helpers | private (`_` prefix), each doing exactly one sub-task |
| Nested functions | only to adapt a third-party callback signature, such as `scipy.optimize.root(fun=<callback>)`: convert the arguments the library passes, then call one private helper; the logic lives in the helper |
| Recipe | public functions read as a recipe: validate -> sub-task 1 -> sub-task 2 -> return |
| No ternaries | never `<a> if <condition> else <b>`, including in returns, keyword arguments and comprehensions; assign a local with `if`/`else`, then use the local |
| Alternatives | when an `if` picks between answers, the last one gets its own `else:` even when the first returns; an `if` that stops the function on a failed check (raising, or returning a failure value such as `False` or `None`) has no `else:`, and the code after it carries on unindented |
| No coercion | a function does what its name and docstring promise; when it reads a request in a different sensible way, the docstring says so; it never drops or alters input silently (non-finite values raise; filtering is the caller's explicit step); a value it would otherwise pick silently, such as a tolerance, is a parameter passed as a typed object |

Alternatives versus gates:

```python
## answers: when an if picks the result, including a shortcut for a special input; the last answer gets its own else
if <condition>:
    return <first_answer>
else:
    return <second_answer>

## answer chain: when there are more than two answers; one flat if/elif/else
if <first_condition>:
    return <first_answer>
elif <second_condition>:
    return <second_answer>
else:
    return <last_answer>

## gates: when an if stops the function on a failed check; no else, and the main path carries on unindented
if <check_fails>:
    raise ValueError("<what failed>.")
if <other_check_fails>:
    return <failure_value>
<main_path>
```

---

## Conditions

A part of a condition is trivial when it is a name, an attribute, a literal, a comparison between those, or an `isinstance` check: `<value> is None`, `<count> != 0`, `not <flag>`. Evaluate any other part first, such as a function call or `len(<items>) > 0`, and store it in a named boolean, `<subject>_is_<predicate>`, so the condition reads as a sentence. This holds for `if`, `elif`, `while`, and `return`; a filter inside a comprehension has nowhere to store a variable, so it stays as it is.

```python
<subject>_is_<predicate> = <check>(<args>)
<items>_are_<predicate> = len(<items>) > 0
if <subject>_is_<predicate> and <items>_are_<predicate>:
```

When a call returns a raw value that is then tested, store the value first, named for what it holds, then name the test:

```python
## the test is buried at the end of the call
<subject>_is_<predicate> = <call>(<args>) <comparison> <reference>

## the value is named first, so the test reads on its own
<value_name> = <call>(<args>)
<subject>_is_<predicate> = <value_name> <comparison> <reference>
```

When a part is only safe because an earlier part guards it, such as a check on a value that may be `None`, decide the named boolean with a flat `if`/`else`, so the guarded check runs only in its own branch:

```python
if <value> is None:
    <value>_is_valid = True
else:
    <value>_is_valid = <check>(<value>)
if not <value>_is_valid:
    raise ValueError("<what failed>.")
```

---

## Call Sites

- Pass each argument explicitly by keyword name.
- Three kinds of argument may stay positional: positional-only arguments (e.g. `str.split(",", 1)`), the leading subject of a subject-first function (see Signatures), e.g. `<verb>_<noun>(<subject>, <param>=<value>)`, and arguments to an external function whose parameter names do not say what they hold, e.g. `<external_function>(<value>, <value>)`. Pass an external argument by keyword when its name does say what it holds: `<external_function>(<descriptive_parameter>=<value>)`.

**Single-argument calls** stay on one line:

```python
result = compute_magnitude(vector)
```

**Multi-argument calls** go one argument per line with a trailing comma:

```python
result = compute_something(
    param_a=value_a,
    param_b=value_b,
)
```

**Nested calls** where the outer has one argument and the inner has two or more: expand both:

```python
result = outer_fn(
    inner_fn(
        param_a=value_a,
        param_b=value_b,
    ),
)
```
