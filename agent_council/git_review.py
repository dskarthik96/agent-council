"""Bound Git inputs before reading patch bodies. No checkout, hooks or shell."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
import re
import subprocess

LOCKS = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml",
         "bun.lock", "Pipfile.lock", "poetry.lock", "uv.lock", "Cargo.lock", "composer.lock"}
COMMON = ["git", "--no-pager", "diff", "--no-color", "--no-ext-diff", "--no-textconv",
          "--no-renames", "--no-relative", "--src-prefix=a/", "--dst-prefix=b/"]


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, check=False)
    except FileNotFoundError:
        raise ValueError("Install Git or pass a patch with review --stdin.") from None


def revision(ref):
    if not ref or ref.startswith("-") or any(not c.isprintable() for c in ref):
        raise ValueError("Invalid Git revision. Provide a local branch, tag or commit.")
    result = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    if result.returncode:
        raise ValueError("Unknown Git revision. Check the name or fetch the remote branch first.")
    return result.stdout.decode().strip()


def scope(staged=False, base=None, commit=None):
    if git("rev-parse", "--show-toplevel").returncode:
        raise ValueError("Run review in a Git checkout or use --stdin.")
    if base is not None:
        head = revision("HEAD")
        common = git("merge-base", revision(base), head)
        if common.returncode:
            raise ValueError("No merge base. Check the branch or fetch more history.")
        return [common.stdout.decode().strip(), head]
    if commit is not None:
        sha = revision(commit)
        parents = git("rev-list", "--parents", "-n", "1", sha).stdout.decode().split()
        if not parents:
            raise ValueError("Cannot resolve the commit parent.")
        if len(parents) == 1:
            empty = subprocess.run(["git", "hash-object", "-t", "tree", "--stdin"],
                                   input=b"", capture_output=True, check=True)
            return [empty.stdout.decode().strip(), sha]
        return [parents[1], sha]
    if staged or git("rev-parse", "--verify", "HEAD").returncode:
        return ["--cached"]
    return ["HEAD"]


def generated(path):
    p = PurePosixPath(path)
    return (p.name in LOCKS or p.name.endswith((".min.js", ".min.css", ".generated.js",
            ".generated.ts", ".pb.go", "_pb2.py")) or "node_modules" in p.parts)


def read(command, limit, message):
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        data = proc.stdout.read(limit + 1)
        proc.stdout.close()
        if len(data) > limit:
            raise ValueError(message)
        if proc.wait():
            raise ValueError("Unable to read the Git diff. Check revisions and path filters.")
    return data


@dataclass
class Changes:
    revisions: list[str]
    files: list[str]
    omitted: list[str]
    sensitive: int

    def patch(self, files):
        from agent_council.developer import LIMIT, bounded
        from io import BytesIO

        if not files:
            if self.omitted or self.sensitive:
                raise ValueError("No reviewable files. Generated files can be included with --include-generated. Sensitive files stay excluded.")
            raise ValueError("No input. For committed work use review --base main or --commit HEAD.")
        args = [":(top,literal)" + name for name in files]
        data = read([*COMMON, *self.revisions, "--", *args], LIMIT,
                    f"Input exceeds {LIMIT} bytes. Use --file-by-file or narrow the path.")
        return bounded(BytesIO(data))


def inventory(staged=False, paths=(), base=None, commit=None, include_generated=False):
    from agent_council.developer import SENSITIVE

    refs = scope(staged, base, commit)
    names = read([*COMMON, "--name-only", "-z", *refs, "--",
                  *[":(literal)" + p for p in paths]], 100_000,
                 "Input exceeds the file list limit. Narrow the paths.")
    files, omitted, sensitive = [], [], 0
    for raw in names.split(b"\0"):
        if not raw:
            continue
        path = raw.decode("utf-8", errors="replace")
        if not path.isprintable() or "\ufffd" in path or SENSITIVE.search(path):
            sensitive += 1
        elif generated(path) and not include_generated:
            omitted.append(path)
        else:
            files.append(path)
    return Changes(refs, files, omitted, sensitive)


def coordinates(lines, matched):
    """Translate only unified diff hunk lines. Deleted lines use the old side."""
    result = {}
    old = new = None
    before = after = None
    for index, line in enumerate(lines, 1):
        if line.startswith("diff --git "):
            old = new = before = after = None
        elif line.startswith("--- a/") and old is None:
            before = line[6:].split("\t")[0]
        elif line.startswith("+++ b/") and old is None:
            after = line[6:].split("\t")[0]
        elif line.startswith("@@ "):
            hunk = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
            if hunk:
                old, new = map(int, hunk.groups())
        elif old is not None and line.startswith(("+", "-", " ")):
            key = f"L{index}"
            removed = line.startswith("-")
            path = before if removed else after
            if key in matched and path:
                result[key] = {"path": path, "line": old if removed else new,
                               "side": "old" if removed else "new"}
            old += not line.startswith("+")
            new += not removed
    return result
