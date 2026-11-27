"""Minimal, dependency-free template engine for screen layouts.

Syntax
  {{key}}                  escaped value
  {{&key}}                 raw value (also: any key ending in `_html` is raw)
  {{$slot._suffix}}        indirect lookup: ctx[ctx['slot'] + '_suffix']
  {{#if key}}..{{else}}..{{/if}}   conditional (keys may be indirect); innermost-first, nestable
  {{> partials/x.html a=1 b=@var}} include a partial with extra params (@var = value of ctx[var])
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from bapsla.config import TEMPLATES

_INCLUDE = re.compile(r"\{\{>\s*([\w./-]+)((?:\s+[\w-]+=[^\s}]+)*)\s*\}\}")
_IF = re.compile(r"\{\{#if\s+([\w$.-]+)\s*\}\}((?:(?!\{\{#if).)*?)\{\{/if\}\}", re.S)
_VAR = re.compile(r"\{\{(&?)\s*([\w$.-]+)\s*\}\}")


def _lookup(ctx: dict, key: str):
    if key.startswith("$"):
        base, _, suffix = key[1:].partition(".")
        target = ctx.get(base)
        return ctx.get(f"{target}{suffix}") if target is not None else None
    return ctx.get(key)


def render_string(text: str, ctx: dict, depth: int = 0) -> str:
    if depth > 8:
        raise RecursionError("Template include depth exceeded")

    def inc(m: re.Match) -> str:
        params = dict(p.split("=", 1) for p in m.group(2).split())
        params = {k: (ctx.get(v[1:], "") if v.startswith("@") else v) for k, v in params.items()}
        return render_string((TEMPLATES / m.group(1)).read_text(encoding="utf-8"), {**ctx, **params}, depth + 1)

    text = _INCLUDE.sub(inc, text)

    def cond(m: re.Match) -> str:
        yes, _, no = m.group(2).partition("{{else}}")
        return yes if _lookup(ctx, m.group(1)) else no

    while _IF.search(text):
        text = _IF.sub(cond, text)

    def var(m: re.Match) -> str:
        key = m.group(2)
        val = _lookup(ctx, key)
        if val is None:
            return ""
        resolved = key if not key.startswith("$") else f"{ctx.get(key[1:].partition('.')[0])}{key.partition('.')[2]}"
        raw = m.group(1) == "&" or resolved.endswith("_html")
        return str(val) if raw else html.escape(str(val))

    return _VAR.sub(var, text)


def render_file(path: Path, ctx: dict) -> str:
    return render_string(path.read_text(encoding="utf-8"), ctx)
