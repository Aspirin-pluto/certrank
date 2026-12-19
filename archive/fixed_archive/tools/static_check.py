"""Static sanity checks for the LIPIcs manuscript (no LaTeX installation needed)."""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "main.tex")
BIB = os.path.join(ROOT, "refs.bib")

def strip_comments(text):
    out = []
    for line in text.splitlines():
        res, i = [], 0
        while i < len(line):
            c = line[i]
            if c == "\\" and i + 1 < len(line):
                res.append(line[i:i+2]); i += 2; continue
            if c == "%":
                break
            res.append(c); i += 1
        out.append("".join(res))
    return "\n".join(out)

def read(p):
    with open(p, encoding="utf-8") as f:
        return strip_comments(f.read())

files = [MAIN]
sections_dir = os.path.join(ROOT, "sections")
files += sorted(glob.glob(os.path.join(sections_dir, "*.tex")))

errors, warnings, labels, refs, cites, bib_keys = [], [], {}, [], [], set()

if os.path.exists(BIB):
    bib_text = open(BIB, encoding="utf-8").read()
    bib_keys = set(re.findall(r"@\w+\{([^,]+),", bib_text))
else:
    errors.append("refs.bib not found")

for p in files:
    rel = os.path.relpath(p, ROOT)
    text = read(p)
    lines = text.splitlines()

    # environment balance
    stack = []
    for n, line in enumerate(lines, 1):
        for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", line):
            kind, env = m.group(1), m.group(2).strip()
            if kind == "begin":
                stack.append((env, n))
            else:
                if not stack:
                    errors.append(f"{rel}:{n}: \\end{{{env}}} without \\begin")
                elif stack[-1][0] != env:
                    errors.append(f"{rel}:{n}: \\end{{{env}}} closes \\begin{{{stack[-1][0]}}} (line {stack[-1][1]})")
                    stack.pop()
                else:
                    stack.pop()
    for env, n in stack:
        errors.append(f"{rel}:{n}: unclosed \\begin{{{env}}}")

    # brace balance (ignoring escaped braces)
    depth, bad = 0, False
    for n, line in enumerate(lines, 1):
        i = 0
        while i < len(line):
            c = line[i]
            if c == "\\":
                i += 2; continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth < 0:
                    errors.append(f"{rel}:{n}: unbalanced closing brace"); bad = True; depth = 0
            i += 1
    if depth != 0:
        errors.append(f"{rel}: EOF brace depth {depth}")

    if len(re.findall(r"(?<!\\)\$", text)) % 2:
        errors.append(f"{rel}: unpaired dollar sign")
    for fig in re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}",text):
        if not os.path.isfile(os.path.join(ROOT,fig)):
            errors.append(f"{rel}: missing {fig}")

    for m in re.finditer(r"\\label\{([^}]+)\}", text):
        if m.group(1).strip() in labels:
            errors.append(f"{rel}: duplicate {m.group(1)}")
        labels.setdefault(m.group(1).strip(), rel)
    for m in re.finditer(r"\\(?:ref|eqref|autoref)\{([^}]+)\}", text):
        for k in m.group(1).split(","):
            refs.append((k.strip(), rel))
    for m in re.finditer(r"\\cite[a-z]*\*?(?:\[[^\]]*\])?\{([^}]+)\}", text):
        for k in m.group(1).split(","):
            cites.append((k.strip(), rel))
    for m in re.finditer(r"\\input\{([^}]+)\}", text):
        t = m.group(1).strip()
        cand = [os.path.join(ROOT, t + ".tex"), os.path.join(ROOT, t)]
        if not any(os.path.exists(c) for c in cand):
            errors.append(f"{rel}: \\input{{{t}}} not found")

for k, where in refs:
    if k not in labels:
        errors.append(f"{where}: \\ref{{{k}}} has no \\label")
for k, where in cites:
    if bib_keys and k not in bib_keys:
        errors.append(f"{where}: \\cite{{{k}}} missing from refs.bib")

used_labels = {k for k, _ in refs}
for k, where in sorted(labels.items()):
    if k not in used_labels:
        warnings.append(f"{where}: label {k} never referenced")

used_cites = {k for k, _ in cites}
for k in sorted(bib_keys):
    if k not in used_cites:
        warnings.append(f"refs.bib: entry {k} never cited")

print("FILES:", len(files), "| labels:", len(labels), "| refs:", len(refs),
      "| cites:", len(cites), "| bib:", len(bib_keys))
for e in errors:
    print("ERROR  ", e)
for w in warnings:
    print("WARN   ", w)
print("SUMMARY: %d errors, %d warnings" % (len(errors), len(warnings)))
sys.exit(1 if errors else 0)
