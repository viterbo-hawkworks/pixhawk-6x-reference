#!/usr/bin/env python3
"""Tiny S-expression reader/writer for KiCad text files (symbols, footprints, schematics).

Standard library only. Quoted strings are parsed as ``Q`` (a ``str`` subclass) so the
writer knows to quote them again; everything else is a plain ``str`` atom or a ``list``.
This is deliberately not a full KiCad parser - it is just enough structure for the
generators and checks in this repository.
"""
from __future__ import annotations

from typing import Iterator


class Q(str):
    """A string atom that must be written back inside double quotes."""


def parse(text: str) -> list:
    """Parse one top-level S-expression; return the top-level list."""
    stack: list[list] = []
    result: list | None = None
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c == "(":
            new: list = []
            if stack:
                stack[-1].append(new)
            stack.append(new)
            i += 1
        elif c == ")":
            if not stack:
                raise ValueError(f"unbalanced ')' at offset {i}")
            done = stack.pop()
            if not stack:
                result = done
            i += 1
        elif c == '"':
            j = i + 1
            buf: list[str] = []
            while j < n:
                ch = text[j]
                if ch == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif ch == '"':
                    break
                else:
                    buf.append(ch)
                    j += 1
            if j >= n:
                raise ValueError(f"unterminated string at offset {i}")
            if not stack:
                raise ValueError("atom outside list")
            stack[-1].append(Q("".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            if not stack:
                raise ValueError("atom outside list")
            stack[-1].append(text[i:j])
            i = j
    if stack:
        raise ValueError("unbalanced '(' (unexpected end of input)")
    if result is None:
        raise ValueError("empty input")
    return result


def children(node: list, tag: str) -> Iterator[list]:
    """Yield direct child lists whose head atom equals ``tag``."""
    for item in node:
        if isinstance(item, list) and item and item[0] == tag:
            yield item


def child(node: list, tag: str) -> list | None:
    for item in node:
        if isinstance(item, list) and item and item[0] == tag:
            return item
    return None


def atom(value: str) -> str:
    """Format a plain atom for output, quoting it if it is not a safe bare token."""
    if value == "" or any(ch in value for ch in ' \t\r\n()"'):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return value


def dump(node, indent: int = 0) -> str:
    """Serialise a parsed node with one child per line for nested lists."""
    if isinstance(node, Q):
        return '"' + str(node).replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(node, str):
        return atom(node)
    if all(not isinstance(x, list) for x in node):
        return "(" + " ".join(dump(x) for x in node) + ")"
    pad = "\t" * indent
    inner = "\n".join(pad + "\t" + dump(x, indent + 1) for x in node)
    return "(\n" + inner + "\n" + pad + ")"


def loads(text: str) -> str:
    """Parse and re-dump (round-trip helper for checks)."""
    return dump(parse(text)) + "\n"
