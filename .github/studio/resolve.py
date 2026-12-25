#!/usr/bin/env python3
"""Resolves the conflicts of a stopped `git merge` by fixed rules, without guessing.

Run it from the repository root while the merge is stopped. HEAD is the fork, MERGE_HEAD is upstream.

- Go, JavaScript, the <script> blocks of Vue files, and other JSON: mergiraf, which merges by syntax instead of by line.
  It also combines two edits of one statement when they touch different parts of it, such as two added arguments.
- i18n/*.json: merged key by key.
- Go, JavaScript and SQL, for what is left: when both sides only added whole top-level declarations, imported names,
  named queries or rows of values at the same place, both are kept, upstream's first, unless they share a line. Shared lines mean both
  sides may have added the same thing.
- Vue templates and every other file: only what git can merge by itself.

Resolved files are staged. The exit code is 0 when nothing is left, 1 otherwise; the lines printed say which is which.
The result still has to pass the build and the tests before it is used.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

SCRIPT_BLOCK = re.compile(r"(^<script\b[^>]*>\n)(.*?)(^</script>)", re.S | re.M)
HUNK = re.compile(r"^<{7} [^\n]*\n(.*?)^\|{7} [^\n]*\n(.*?)^={7}\n(.*?)^>{7} [^\n]*\n", re.S | re.M)
MARKER = re.compile(r"^(<{7}|\|{7}|>{7})( |$)", re.M)
# What an addition may consist of to be kept next to another one. Lines inside a function never qualify: two edits of the
# same code can compile together and still be wrong.
WHOLE = {
    ".go": re.compile(r"(//|func |type |var |const )(.*\n)*[})]\n\Z"),
    ".js": re.compile(r"(//|/\*|export |const |function |describe\(|test\(|it\()(.*\n)*[})\]]+;?\n\Z"),
    ".sql": re.compile(r"(-- name: (.*\n)*.*;\n\Z|(\s*\(.*\),\n)+\Z)"),
}


class Unresolved(Exception):
    pass


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def run_merge(command, base, ours, theirs):
    """Runs a three-way merge tool on three texts; the result has diff3 markers where it could not decide."""
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
            paths.append(os.path.join(tmp, name))
            with open(paths[-1], "w") as f:
                f.write(text)
        done = subprocess.run(command(*paths), capture_output=True, text=True)
    if done.returncode < 0 or done.returncode > 127 or (done.returncode and not MARKER.search(done.stdout)):
        raise Unresolved(f"merge tool failed: {done.stderr.strip()[:200]}")
    return done.stdout


def merge_lines(base, ours, theirs):
    return run_merge(lambda o, b, t: ["git", "merge-file", "-p", "--diff3", o, b, t], base, ours, theirs)


def merge_syntax(name, base, ours, theirs):
    return run_merge(lambda o, b, t: ["mergiraf", "merge", "-p", name, b, o, t], base, ours, theirs)


def merge_vue(base, ours, theirs):
    """Merges each <script> block by syntax and everything around it by line."""
    split = [SCRIPT_BLOCK.split(text) for text in (base, ours, theirs)]
    if len({len(parts) for parts in split}) != 1:
        return merge_lines(base, ours, theirs)
    out = []
    for i, (b, o, t) in enumerate(zip(*split)):
        # split() yields: text, opening tag, script, closing tag, text, ...
        if i % 4 == 2:
            out.append(keep_both_additions(merge_syntax("script.js", b, o, t), WHOLE[".js"]))
        else:
            out.append(merge_lines(b, o, t))
    return "".join(out)


def merge_translations(base, ours, theirs):
    """Applies the fork's changed keys to upstream's file, each new key after the key it follows in the fork."""
    dump = lambda d: json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    b, o, t = (json.loads(text) for text in (base, ours, theirs))
    if dump(t).strip() != theirs.strip() or not all(isinstance(v, str) for d in (b, o, t) for v in d.values()):
        raise Unresolved("not a flat, two-space indented translation file")
    result = list(t.items())
    previous = None
    for key in list(o) + [k for k in b if k not in o]:
        was, mine, upstream = b.get(key), o.get(key), t.get(key)
        if mine != was and upstream != mine:
            if upstream != was:
                raise Unresolved(f"both sides changed {key}")
            keys = [k for k, _ in result]
            if mine is None:
                del result[keys.index(key)]
            elif upstream is not None:
                result[keys.index(key)] = (key, mine)
            else:
                result.insert(keys.index(previous) + 1 if previous in keys else 0, (key, mine))
        if key in o and (key in t or mine != was):
            previous = key
    text = dump(dict(result))
    return text if theirs.endswith("\n") else text.rstrip("\n")


IMPORTED_NAMES = re.compile(r"([ \t]*[\w$]+( as [\w$]+)?,\n)+\Z")
OPEN_IMPORT = re.compile(r"^import \{[^}]*\Z", re.M)


def keep_both_additions(text, whole):
    def keep(hunk):
        ours, base, theirs = hunk.groups()
        lines = lambda s: {line.strip() for line in s.splitlines() if re.search(r"\w", line)}
        ours, theirs = ours.strip("\n") + "\n", theirs.strip("\n") + "\n"
        if base.strip() or lines(ours) & lines(theirs):
            return hunk.group(0)
        if OPEN_IMPORT.search(text[: hunk.start()]) and IMPORTED_NAMES.match(ours) and IMPORTED_NAMES.match(theirs):
            return theirs + ours
        if not whole.match(ours) or not whole.match(theirs):
            return hunk.group(0)
        return theirs + ("" if theirs.endswith("),\n") else "\n") + ours

    return HUNK.sub(keep, text)


def resolve(path):
    stages = {line.split()[2] for line in git("ls-files", "-u", "--", path).splitlines()}
    if stages != {"1", "2", "3"}:
        raise Unresolved("added, deleted or renamed on one side")
    base, ours, theirs = (git("show", f":{stage}:{path}") for stage in (1, 2, 3))
    extension = os.path.splitext(path)[1]
    if re.fullmatch(r"i18n/[^/]+\.json", path):
        merged = merge_translations(base, ours, theirs)
    elif extension == ".vue":
        merged = merge_vue(base, ours, theirs)
    elif extension in (".go", ".js", ".json"):
        merged = merge_syntax(path, base, ours, theirs)
    else:
        merged = merge_lines(base, ours, theirs)
    if extension in WHOLE:
        merged = keep_both_additions(merged, WHOLE[extension])
    if MARKER.search(merged):
        raise Unresolved(f"{len(re.findall(r'^<{7}', merged, re.M))} real clash(es)")
    if extension == ".go":
        done = subprocess.run(["gofmt"], input=merged, capture_output=True, text=True)
        if done.returncode:
            raise Unresolved("the merged file is not valid Go")
        merged = done.stdout
    with open(path, "w") as f:
        f.write(merged)
    git("add", "--", path)


def main():
    failed = False
    for path in git("diff", "--name-only", "--diff-filter=U", "-z").split("\0"):
        if not path:
            continue
        try:
            resolve(path)
            print(f"resolved: {path}")
        except (Unresolved, ValueError, UnicodeDecodeError) as error:
            failed = True
            print(f"left: {path} ({error})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
