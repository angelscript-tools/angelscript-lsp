#!/usr/bin/env python3
"""Verify that FetchContent dependencies in server/cmake/*.cmake are pinned to stable release tags.

Each FetchContent_Declare(...) declaration with GIT_REPOSITORY must set GIT_TAG to either:
  - an upstream stable release tag (no -rc, -beta, -alpha, -dev, -pre, -snapshot), or
  - a 40-character hexadecimal commit SHA whose GIT_TAG line carries a trailing `# <tag>`
    comment naming a stable remote tag whose peeled commit matches that SHA.

Branch and ref names such as `master`, `main`, and `HEAD` fail. Remote tags are resolved via
`git ls-remote --tags`, using the peeled `^{}` SHA when present.

Exceptions require a nonblank reason in server/scripts/dependency-pins.json as
{"<declare name>": "<reason>"}.

Usage:
    python server/scripts/check-dependency-pins.py            # verify all FetchContent pins
    python server/scripts/check-dependency-pins.py --report   # also list newer stable tags
"""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent
DEFAULT_CMAKE_DIR = SERVER / "cmake"
DEFAULT_EXCEPTIONS = Path(__file__).resolve().parent / "dependency-pins.json"

UNSTABLE = re.compile(r"(?i)(?:^|[-_.])(rc|beta|alpha|dev|pre|snapshot)\d*(?:$|[-_.+])")
VERSION = re.compile(r"(\d+(?:\.\d+)*)([a-z]?)")
SHA40 = re.compile(r"^[0-9a-fA-F]{40}$")
BRANCH_NAMES = {"master", "main", "HEAD"}
BRACKET_OPEN = re.compile(r"\[(=*)\[")


@dataclass(frozen=True)
class Token:
    """One CMake argument or parenthesis; `comment` is the line comment that ends its line, if any."""

    val: str
    lineno: int
    comment: str = ""


@dataclass(frozen=True)
class DependencyPin:
    name: str
    repo: str
    git_tag: str | None
    comment_tag: str | None
    source: Path


def tokenize_cmake(text: str) -> list[Token]:
    """Tokenize CMake source into arguments and parentheses.

    Quoted and bracket arguments (`[=[ ... ]=]`) become one token each. A bracket comment
    (`#[[ ... ]]`) is dropped, and a line comment is kept on the last token that precedes it on its line.
    """
    tokens: list[Token] = []
    i = 0
    n = len(text)
    lineno = 1
    while i < n:
        ch = text[i]
        if ch == "\n":
            lineno += 1
            i += 1
            continue
        if ch in " \t\r":
            i += 1
            continue
        if ch == "#":
            opener = BRACKET_OPEN.match(text, i + 1)
            if opener:
                close = "]" + opener.group(1) + "]"
                stop = text.find(close, opener.end())
                stop = n if stop < 0 else stop + len(close)
                lineno += text.count("\n", i, stop)
                i = stop
                continue
            stop = text.find("\n", i)
            stop = n if stop < 0 else stop
            if tokens and tokens[-1].lineno == lineno:
                tokens[-1] = replace(tokens[-1], comment=text[i + 1 : stop].strip())
            i = stop
            continue
        if ch in "()":
            tokens.append(Token(ch, lineno))
            i += 1
            continue
        if ch == '"':
            i += 1
            chars: list[str] = []
            first_line = lineno
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    lineno += text[i + 1] == "\n"
                    chars.append(text[i + 1])
                    i += 2
                    continue
                lineno += text[i] == "\n"
                chars.append(text[i])
                i += 1
            i += 1
            tokens.append(Token("".join(chars), first_line))
            continue
        opener = BRACKET_OPEN.match(text, i)
        if opener:
            close = "]" + opener.group(1) + "]"
            stop = text.find(close, opener.end())
            inner_end = n if stop < 0 else stop
            first_line = lineno
            lineno += text.count("\n", i, inner_end)
            tokens.append(Token(text[opener.end() : inner_end], first_line))
            i = n if stop < 0 else stop + len(close)
            continue
        start = i
        while i < n and text[i] not in ' \t\r\n()#"':
            i += 1
        tokens.append(Token(text[start:i], lineno))
    return tokens


def parse_declarations(cmake_path: Path) -> list[DependencyPin]:
    """Extract FetchContent_Declare entries that specify GIT_REPOSITORY from a CMake file."""
    tokens = tokenize_cmake(cmake_path.read_text(encoding="utf-8-sig"))
    pins: list[DependencyPin] = []

    i = 0
    total = len(tokens)
    while i < total:
        if tokens[i].val.lower() == "fetchcontent_declare" and i + 1 < total and tokens[i + 1].val == "(":
            i += 2
            depth = 1
            body: list[Token] = []
            while i < total and depth > 0:
                tok = tokens[i]
                if tok.val == "(":
                    depth += 1
                elif tok.val == ")":
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
                body.append(tok)
                i += 1

            if body:
                name = body[0].val
                repo: str | None = None
                git_tag: str | None = None
                tag_tok: Token | None = None
                k = 1
                while k < len(body):
                    key = body[k].val
                    if key == "GIT_REPOSITORY" and k + 1 < len(body):
                        repo = body[k + 1].val
                        k += 2
                        continue
                    if key == "GIT_TAG" and k + 1 < len(body):
                        git_tag = body[k + 1].val
                        tag_tok = body[k + 1]
                        k += 2
                        continue
                    k += 1

                if repo is not None:
                    comment_tag: str | None = None
                    if tag_tok is not None and tag_tok.comment:
                        comment_tag = tag_tok.comment.split()[0]
                    pins.append(DependencyPin(name=name, repo=repo, git_tag=git_tag, comment_tag=comment_tag, source=cmake_path))
            continue
        i += 1

    return pins


def remote_tags(repo: str) -> dict[str, str]:
    """Query remote tags via `git ls-remote --tags`, preferring peeled `^{}` commit SHAs."""
    proc = subprocess.run(
        ["git", "ls-remote", "--tags", repo],
        capture_output=True,
        check=True,
        timeout=30,
    )
    tags: dict[str, str] = {}
    for line in proc.stdout.decode("utf-8", errors="replace").splitlines():
        if "\t" not in line:
            continue
        sha, ref = line.split("\t", 1)
        if not ref.startswith("refs/tags/"):
            continue
        name = ref[len("refs/tags/") :]
        peeled = name.endswith("^{}")
        name = name[:-3] if peeled else name
        if peeled or name not in tags:
            tags[name] = sha.lower()
    return tags


def sort_key(tag: str) -> tuple[tuple[int, ...], str]:
    match = VERSION.search(tag)
    if not match:
        return ((), "")
    return (tuple(int(part) for part in match.group(1).split(".")), match.group(2))


def check_pin(pin: DependencyPin, exceptions: dict[str, str], report: bool) -> bool:
    """Validate one DependencyPin. Returns True if skipped or valid, False on failure."""
    if pin.name in exceptions:
        print(f"skip {pin.name}: {exceptions[pin.name].strip()}")
        return True

    if not pin.git_tag:
        print(f"FAIL {pin.name}: missing GIT_TAG in {pin.source.name}")
        return False

    if pin.git_tag in BRANCH_NAMES or pin.git_tag.lower() in {"master", "main", "head"}:
        print(f"FAIL {pin.name}: GIT_TAG '{pin.git_tag}' is a branch or ref name, not a stable release tag")
        return False

    try:
        all_tags = remote_tags(pin.repo)
    except (OSError, subprocess.SubprocessError):
        print(f"FAIL {pin.name}: cannot read tags of {pin.repo}")
        return False

    stable_tags = {t: s for t, s in all_tags.items() if not UNSTABLE.search(t)}

    if SHA40.match(pin.git_tag):
        sha = pin.git_tag.lower()
        if not pin.comment_tag:
            print(f"FAIL {pin.name}: SHA {sha[:10]} has no trailing '# <tag>' comment")
            return False
        if pin.comment_tag not in stable_tags:
            print(f"FAIL {pin.name}: tag {pin.comment_tag} is not a stable tag of {pin.repo}")
            return False
        tag_sha = stable_tags[pin.comment_tag]
        if tag_sha != sha:
            print(f"FAIL {pin.name}: tag {pin.comment_tag} is {tag_sha[:10]} but the pin is {sha[:10]}")
            return False
        newer = [t for t in stable_tags if sort_key(t) > sort_key(pin.comment_tag)]
        note = f" (newer stable: {max(newer, key=sort_key)})" if report and newer else ""
        print(f"ok   {pin.name}: {pin.comment_tag} ({sha[:10]}){note}")
        return True

    if pin.git_tag not in stable_tags:
        print(f"FAIL {pin.name}: tag {pin.git_tag} is not a stable tag of {pin.repo}")
        return False

    newer = [t for t in stable_tags if sort_key(t) > sort_key(pin.git_tag)]
    note = f" (newer stable: {max(newer, key=sort_key)})" if report and newer else ""
    print(f"ok   {pin.name}: {pin.git_tag}{note}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", action="store_true", help="also warn about newer stable tags")
    parser.add_argument("--cmake-dir", type=Path, default=DEFAULT_CMAKE_DIR, help="directory containing CMake files")
    parser.add_argument("--exceptions", type=Path, default=DEFAULT_EXCEPTIONS, help="JSON file of pin exceptions")
    args = parser.parse_args()

    if not args.cmake_dir.is_dir():
        print(f"ERROR: CMake directory not found: {args.cmake_dir}", file=sys.stderr)
        return 2

    try:
        exceptions = json.loads(args.exceptions.read_text(encoding="utf-8-sig")) if args.exceptions.exists() else {}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read exceptions file {args.exceptions}: {exc}", file=sys.stderr)
        return 2

    if not isinstance(exceptions, dict) or not all(
        isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in exceptions.items()
    ):
        print(f"ERROR: {args.exceptions} must map string names to nonblank reasons", file=sys.stderr)
        return 2

    pins: list[DependencyPin] = []
    for cmake_path in sorted(args.cmake_dir.glob("*.cmake")):
        pins.extend(parse_declarations(cmake_path))

    failures = sum(0 if check_pin(pin, exceptions, args.report) else 1 for pin in pins)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
