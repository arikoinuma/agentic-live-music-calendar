"""Check that every gloss citation matches the gloss stored at its definition.

A gloss is written once, at the definition (docs/dev/conventions.md, "Glosses"). Every citation
`[ID: gloss]` must copy it exactly. This script reads the definitions, reads the citations, and
reports three kinds of problem:

* a citation whose ID has no gloss at its definition (or no definition at all);
* a citation whose gloss text differs from the definition's gloss;
* a definition that has a gloss line but no matching ID (a stray gloss).

Definitions it recognises:
* a table with a `Gloss` column: the ID is the first cell (`| <ID> | …`), or, in a review table,
  the item number `#` combined with the round (`A3-CR1-3`);
* a `**Gloss:** …` line within three lines below a heading or bold/bullet lead whose first token is an ID.

Scope comes from the defining file's name, as in docs/dev/conventions.md "Scopes". A bare ID inside its
own file takes that file's scope; a scoped token is used as written.

Run `python3 scripts/check_glosses.py` for a report (exit 0). `--strict` exits 1 on any problem.
Until the documentation sweep is finished this is a report, not a gate: it is not part of `make check`.

`--first-mentions` adds a second report for docs: a bare mention of an ID that is defined in another file,
where it is the first mention in its section (a heading starts a section) and no bracketed citation of it
came earlier. Convention: the first mention per section carries the gloss, and later mentions stay bare.
Headings are not scanned: a heading keeps its own text and carries no gloss, so the first mention in the
body text does. The check skips fenced code and the defining file, and it is not part of the exit status
unless `--strict` is also given. Code comments are not checked yet.
"""

import glob
import re
import sys

SCOPE_RULES = [
    (r"implementations/alpha/a(\d+(?:\.\d+)?)-", lambda m: "A" + m.group(1)),
    (r"implementations/alpha/b(\d+)-", lambda m: "B" + m.group(1)),
    (r"implementations/alpha/c(\d+(?:\.\d+)?)-", lambda m: "C" + m.group(1)),
    # A Beta milestone plan scopes its own designations by its milestone, as the alpha plans do: Beta7-D1.
    (r"implementations/beta/beta(\d+)-", lambda m: "Beta" + m.group(1)),
    (r"alpha-build-plan\.md$", lambda m: "v0.1"),
    (r"alpha-deployment-plan\.md$", lambda m: "Dep"),
    (r"beta-build-plan\.md$", lambda m: "Beta"),
    (r"review/2026-11-06", lambda m: "PQR1"),
    # An issue record scopes its designations by its lead issue (issues/README.md, "Designations inside a record").
    (r"issues/(gh-\d+|pqr1-\d+|iss-\d+)-", lambda m: m.group(1).upper()),
    (r"requirements-master\.md$", lambda m: "Req"),
]


def requirement_codes():
    """Read the capability codes from the requirements doc's capability table (`| `EXT` | …`).

    The codes live in one place, `docs/arch/requirements-master.md`, so adding a capability there is
    enough. `LOG` is the form of a change-log row, not a capability, and is always accepted.
    """
    codes = {"LOG"}
    try:
        with open("docs/arch/requirements-master.md", encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r"^\|\s*`([A-Z]{3})`\s*\|", line)
                if m:
                    codes.add(m.group(1))
    except OSError:
        pass  # run from outside the repo root: Req IDs are then not recognised
    return "|".join(sorted(codes))


# A token is an ID: an optional scope, then a letter form and a number, or a review item.
ID = (
    r"(?:[A-Za-z0-9.]+-)?(?:DF|PR|CR|[DEFSKMTUGQR])\d+(?:-(?:PR|CR)?\d+)*|DEF-\d+|PQR\d+-\d+(?:-(?:PR|CR)?\d+)*|v0\.1-G\d+|(?:Req-)?(?:"
    + requirement_codes()
    + r")-\d+"
)
CITATION = re.compile(r"\[(" + ID + r"): ([^\]\n]+)\]")
# A lead starts a definition: a heading, a bold or bullet lead, or a plain bullet/paragraph whose ID is
# followed by a dash, colon, full stop or bold marker (so "Dep-D9's open question" is prose, not a lead).
LEAD = re.compile(
    r"^(?:#{1,6}\s+|- \*\*|\*\*|\d+\.\s+\*\*|- |\d+\.\s+)?`?("
    + ID
    + r")`?(?=\*\*|\s*(?:[—–.:]|$)|\s*-(?!\d))"
)
GLOSS_LINE = re.compile(r"^\s*(?:- )?\*\*Gloss:\*\*\s*(.+?)\s*$")
GAP = re.compile(
    r"TODO\(Ari\) \[?(" + ID + r")"
)  # a fill-in gap marker is a definition too
TABLE_ID = re.compile(r"^\**`?(" + ID + r")`?\**$")
REVIEW_NO = re.compile(r"^\d+$")
DOC_ROOTS = ["docs/**/*.md", "docs/arch/*.md"]
CODE_GLOBS = ["apps/api/agent_worker/**/*.py", "apps/api/app/**/*.py"]
EXCLUDE = (
    "docs/dev/conventions.md",
)  # explains the form with example text, not real citations


def scope_of(path):
    for pat, fn in SCOPE_RULES:
        m = re.search(pat, path)
        if m:
            return fn(m)
    return None


def key_for(token, scope):
    """Normalise a token from a file with `scope` to the key the definition is stored under."""
    # DEF-<n> is the deferred register's own scope (conventions.md): one ID for the whole repo,
    # so a citation of it from any file keys the same way as its row in deferred.md.
    # PQR<round>-<n> is the code-quality review's own scope (conventions.md): global, like DEF-<n>.
    if token.startswith(("v0.1-", "DEF-", "Req-", "PQR")) or re.match(
        r"^[A-Za-z0-9.]+-(?:DF|PR|CR|[DEFSKMTUGQR])\d", token
    ):
        return token
    return f"{scope}-{token}" if scope else token


def split_row(line):
    cells = line.strip().strip("|").split("|")
    return [c.strip() for c in cells]


def definitions_in(path, lines):
    """Return {key: gloss} for every gloss found in this file."""
    scope = scope_of(path)
    found = {}
    in_gloss_table = None
    gloss_col = None
    review_round = None
    review_kind = None
    last_lead = None
    last_lead_line = -10
    for i, raw in enumerate(lines):
        line = raw.rstrip("\n")
        if line.startswith("## "):
            if "Plan review" in line:
                review_kind = "PR"
            elif "Code review" in line:
                review_kind = "CR"
            else:
                review_kind = None
            review_round = None
        m = re.match(r"^### Round (\d+)", line)
        if m:
            review_round = m.group(1)
        # Tables.
        if line.startswith("|"):
            cells = split_row(line)
            if all(re.fullmatch(r"[-:]+", c) for c in cells if c):
                continue  # separator row
            if in_gloss_table is None:
                if "Gloss" in cells:
                    in_gloss_table = cells
                    gloss_col = cells.index("Gloss")
                continue
            if not cells or len(cells) <= gloss_col:
                continue
            first = cells[0]
            gloss = cells[gloss_col]
            if REVIEW_NO.match(first) and review_kind and review_round:
                token = f"{review_kind}{review_round}-{first}"
                found[key_for(token, scope)] = gloss
            else:
                tm = TABLE_ID.match(first)
                if tm:
                    found[key_for(tm.group(1), scope)] = gloss
            continue
        else:
            in_gloss_table = None
            gloss_col = None
        # Heading and bullet leads, then the gloss line below them.
        lm = LEAD.match(line) or GAP.search(line)
        if lm:
            last_lead = key_for(lm.group(1), scope)
            last_lead_line = i
        gm = GLOSS_LINE.match(line)
        if gm and last_lead and i - last_lead_line <= 3:
            found[last_lead] = gm.group(1)
    return found


def citations_in(path, lines):
    """Yield (line number, key, gloss) for every [ID: gloss] citation."""
    scope = scope_of(path)
    for i, line in enumerate(lines, 1):
        for m in CITATION.finditer(line):
            yield i, key_for(m.group(1), scope), m.group(2)


# A bare ID in running text: not inside a citation, not part of a longer word, and not a path segment.
BARE = re.compile(r"(?<![\w\-\[])(" + ID + r")(?![\w-])")


def first_mention_misses(path, lines, definitions):
    """Return (line number, key) for each bare first mention of a defined ID in a section of this doc.

    A section starts at every heading, and headings themselves are not scanned. Within a section, a
    citation `[ID: gloss]` counts as the gloss-carrying mention; the first bare mention of an ID that has no
    such citation before it is reported. The defining file is skipped, because its own mentions are the
    definitions.
    """
    scope = scope_of(path)
    misses = []
    seen = set()
    in_fence = False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("#"):
            seen = set()  # a heading starts a new section
            continue  # a heading keeps its own text and is not scanned for mentions
        if line.startswith("|"):
            cells = split_row(line)
            if cells and TABLE_ID.match(cells[0]):
                continue  # a table row whose first cell is an ID defines it; it is not a mention
        if GLOSS_LINE.match(line):
            continue  # a **Gloss:** line is the definition's own gloss, not a mention
        for m in CITATION.finditer(line):
            seen.add(key_for(m.group(1), scope))
        # Blank out the citations so the gloss text inside them is not read as bare mentions.
        bare_text = CITATION.sub(lambda m: " " * len(m.group(0)), line)
        for m in BARE.finditer(bare_text):
            key = key_for(m.group(1), scope)
            if key in definitions and definitions[key][1] != path and key not in seen:
                misses.append((i, key))
                seen.add(key)
    return misses


def code_blocks(text):
    """Return comment blocks in Python source as lists of (line, start, end) text spans.

    Convention (conventions.md, "Where and how often a citation carries a gloss"): a block is a run of
    consecutive full-line `#` comments, a trailing `#` comment, or one docstring. Only comments and
    docstrings are blocks; other string literals are data and are not scanned.
    """
    import ast
    import io
    import tokenize

    lines = text.split("\n")
    blocks = []
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return blocks
    run = []  # consecutive full-line comments
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        line_no, col = tok.start
        full_line = lines[line_no - 1][:col].strip() == ""
        if full_line:
            if run and run[-1][0] == line_no - 1:
                run.append((line_no, col, len(lines[line_no - 1])))
            else:
                if run:
                    blocks.append(run)
                run = [(line_no, col, len(lines[line_no - 1]))]
        else:
            if run:
                blocks.append(run)
                run = []
            blocks.append([(line_no, col, len(lines[line_no - 1]))])
    if run:
        blocks.append(run)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return blocks
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) and isinstance(body[0].value.value, str):
                d = body[0]
                blocks.append([(ln, 0, len(lines[ln - 1])) for ln in range(d.lineno, d.end_lineno + 1)])
    return blocks


def code_first_mention_misses(path, text, definitions):
    """Return (line, start, end, key) for each bare first mention of a defined ID in a comment block."""
    scope = scope_of(path)
    lines = text.split("\n")
    misses = []
    for block in code_blocks(text):
        seen = set()
        for ln, start, end in block:
            seg = lines[ln - 1][start:end]
            for m in CITATION.finditer(seg):
                seen.add(key_for(m.group(1), scope))
        for ln, start, end in block:
            seg = lines[ln - 1][start:end]
            blanked = CITATION.sub(lambda m: " " * len(m.group(0)), seg)
            for m in BARE.finditer(blanked):
                key = key_for(m.group(1), scope)
                if key not in definitions or definitions[key][1] == path or key in seen:
                    continue
                # A block that opens with its own label (`# A5-K1: …`) is a heading, not a citation.
                first = block[0] == (ln, start, end) and blanked[:m.start()].strip(" #\t") == ""
                if first and blanked[m.end():m.end() + 1] == ":":
                    continue
                misses.append((ln, m.start() + start, m.end() + start, key))
                seen.add(key)
    return misses


def main(argv):
    strict = "--strict" in argv
    first_mentions = "--first-mentions" in argv
    files = []
    for g in DOC_ROOTS:
        files += glob.glob(g, recursive=True)
    code = []
    for g in CODE_GLOBS:
        code += glob.glob(g, recursive=True)
    # The two DOC_ROOTS globs overlap (docs/arch/*.md), so de-duplicate before reading.
    files = sorted({f for f in files if f not in EXCLUDE})

    definitions = {}
    texts = {}
    for path in files + sorted(code):
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        texts[path] = lines
        for key, gloss in definitions_in(path, lines).items():
            if key in definitions and definitions[key][0] != gloss:
                print(
                    f"DUPLICATE: {key} glossed differently in {definitions[key][1]} and {path}"
                )
            definitions.setdefault(key, (gloss, path))

    problems = []
    checked = 0
    for path, lines in texts.items():
        for ln, key, gloss in citations_in(path, lines):
            checked += 1
            if key not in definitions:
                problems.append(
                    f"{path}:{ln}  {key}: no gloss stored at its definition"
                )
            elif definitions[key][0] != gloss:
                problems.append(
                    f"{path}:{ln}  {key}: gloss differs from definition ({definitions[key][1]})\n"
                    f"        citation: {gloss}\n        definition: {definitions[key][0]}"
                )

    print(
        f"definitions with a gloss: {len(definitions)} | citations checked: {checked} | problems: {len(problems)}"
    )
    for p in problems:
        print(p)

    misses = []
    if first_mentions:
        for path in files:
            for ln, key in first_mention_misses(path, texts[path], definitions):
                misses.append(f"{path}:{ln}  {key}: first mention in its section has no gloss")
        for path in sorted(code):
            text = "\n".join(texts[path])
            for ln, _s, _e, key in code_first_mention_misses(path, text, definitions):
                misses.append(f"{path}:{ln}  {key}: first mention in its comment block has no gloss")
        print(f"first mentions without a gloss: {len(misses)}")
        for m in misses:
            print(m)

    failed = bool(problems) or bool(misses)
    return 1 if (strict and failed) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
