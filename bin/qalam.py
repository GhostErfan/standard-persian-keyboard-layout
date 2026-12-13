#!/usr/bin/env python3
"""Qalam: add or remove the standard Persian keyboard layout.

The standard Persian layout is XKB's built-in ``ir`` (variant ``pes``,
ISIRI 9147) -- the same one Windows calls "Persian (Standard)". This helper
toggles that entry in the effective ``kb_layout`` assignment of
``~/.config/hypr/input.lua`` and applies the result to the running session.

It only rewrites the last (effective) ``kb_layout`` / ``kb_variant`` /
``kb_options`` lines, keeps every other line untouched, and stages the result
in a temporary file first. The staged file is parsed by Lua before it replaces
the original, so a syntax error can never leave ``input.lua`` broken.

Usage:
    qalam.py status   # JSON state, no changes
    qalam.py on       # ensure Persian (standard) is in the layout list
    qalam.py off      # remove the Persian layout
    qalam.py toggle   # flip whichever state it is in
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

PERSIAN_NAMES = ("ir", "irp")
GROUP_SWITCH_OPTION = "grp:alt_shift_toggle"

CONFIG_PATH = (
    Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    / "hypr"
    / "input.lua"
)

LAYOUT_RE = re.compile(r'(?m)^([ \t]*)kb_layout[ \t]*=[ \t]*"([^"]*)"')
VARIANT_RE = re.compile(r'(?m)^([ \t]*)kb_variant[ \t]*=[ \t]*"([^"]*)"')
OPTIONS_RE = re.compile(r'(?m)^([ \t]*)kb_options[ \t]*=[ \t]*"([^"]*)"')


class QalamError(Exception):
    """A problem worth reporting to the widget as-is."""


def last_match(pattern: re.Pattern[str], text: str) -> re.Match[str] | None:
    """Return the last assignment, which is the one Hyprland ends up using."""
    found = None
    for found in pattern.finditer(text):
        pass
    return found


def split_list(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",")] if raw else []


def pairs(layouts: str, variants: str) -> list[tuple[str, str]]:
    """Zip the two comma-separated lists, dropping empty layout slots."""
    names = split_list(layouts)
    suffixes = split_list(variants)
    suffixes += [""] * (len(names) - len(suffixes))
    return [
        (name, suffixes[index] if index < len(suffixes) else "")
        for index, name in enumerate(names)
        if name
    ]


def read_state(text: str) -> tuple[list[tuple[str, str]], re.Match[str] | None]:
    layout = last_match(LAYOUT_RE, text)
    if layout is None:
        raise QalamError(
            "no kb_layout assignment found in " + str(CONFIG_PATH)
        )
    variant = last_match(VARIANT_RE, text)
    return pairs(layout.group(2), variant.group(2) if variant else ""), layout


def is_enabled(entries: list[tuple[str, str]]) -> bool:
    return any(name in PERSIAN_NAMES for name, _ in entries)


def variant_value(entries: list[tuple[str, str]]) -> str:
    """Join the aligned variant list, dropping empty slots at the end.

    An all-empty list becomes "", so no kb_variant line is needed at all.
    """
    variants = [variant for _, variant in entries]
    while variants and not variants[-1]:
        variants.pop()
    return ",".join(variants)


def build_entries(entries: list[tuple[str, str]], want: bool) -> list[tuple[str, str]]:
    """Return the layout list with the Persian slot inserted, fixed, or removed.

    Enabled means exactly one ``ir`` entry with no variant (the default
    ``pes`` variant is the ISIRI 9147 layout). Other layouts and their
    variants are preserved in order.
    """
    result: list[tuple[str, str]] = []
    seen_persian = False

    for name, variant in entries:
        if name in PERSIAN_NAMES:
            if want and not seen_persian:
                result.append(("ir", ""))
                seen_persian = True
            continue
        result.append((name, variant))

    if want and not seen_persian:
        index = 1 if result and result[0][0] == "us" else len(result)
        result.insert(index, ("ir", ""))

    if not result:
        result.append(("us", ""))

    return result


def normalized_line(indent: str, key: str, value: str) -> str:
    return f'{indent}{key} = "{value}"'


def update_config(text: str, want: bool) -> tuple[str, list[tuple[str, str]]]:
    entries, layout = read_state(text)
    entries = build_entries(entries, want)
    layouts = ",".join(name for name, _ in entries)
    variants = variant_value(entries)
    indent = layout.group(1)

    variant = last_match(VARIANT_RE, text)
    options = last_match(OPTIONS_RE, text)

    line_end = text.find("\n", layout.end())
    if line_end < 0:
        line_end = len(text)
    tail = text[layout.end():line_end]
    code = tail.split("--", 1)[0]
    # Lua accepts "," or ";" between table fields; only add a comma when the
    # line has neither, so an existing ";" is never doubled up.
    separated = bool(re.search(r"[,;]", code))

    layout_line = normalized_line(indent, "kb_layout", layouts)
    if not separated:
        layout_line += ","

    edits: list[tuple[int, int, str]] = [
        (layout.start(), layout.end(), layout_line)
    ]
    insertions: list[tuple[str, str]] = []

    if variant is not None:
        edits.append(
            (
                variant.start(),
                variant.end(),
                normalized_line(variant.group(1), "kb_variant", variants),
            )
        )
    elif variants:
        insertions.append(("kb_variant", variants))

    if want:
        if options is None:
            insertions.append(("kb_options", GROUP_SWITCH_OPTION))
        elif "grp:" not in options.group(2):
            merged = options.group(2).strip()
            merged = f"{merged},{GROUP_SWITCH_OPTION}" if merged else GROUP_SWITCH_OPTION
            edits.append(
                (
                    options.start(),
                    options.end(),
                    normalized_line(options.group(1), "kb_options", merged),
                )
            )

    if insertions:
        # Insert after the whole layout line, not right after the closing
        # quote, so a trailing comment stays on its line. Every inserted field
        # ends with a comma, which is valid Lua even right before "}", and the
        # layout line above already has its comma (added above when missing).
        insertion = "".join(
            "\n" + normalized_line(indent, key, value) + ","
            for key, value in insertions
        )
        edits.append((line_end, line_end, insertion))

    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        text = text[:start] + replacement + text[end:]

    # Keep a single trailing newline, which is how the file already ends.
    text = text.rstrip("\n") + "\n"
    return text, entries


def lua_binary() -> str | None:
    """The Lua parser we can validate a staged config with, if any."""
    for name in ("luac", "lua", "luajit"):
        found = shutil.which(name)
        if found:
            return found
    return None


def validate_staged(path: str) -> None:
    """Refuse to replace input.lua with a file Lua cannot parse.

    ``luac -p`` only parses; for a plain ``lua`` interpreter the staged file is
    fed on stdin and loaded without being run. Validation fails closed: when no
    Lua tool can be found or started, nothing is written. Lua is a dependency
    of Hyprland, so a working Lua config always has a parser available.
    """
    lua = lua_binary()
    if lua is None:
        raise QalamError(
            "refusing to write without validation: no lua or luac binary found"
        )
    try:
        if Path(lua).name == "luac":
            result = subprocess.run(
                [lua, "-p", path],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        else:
            # loadfile() without a name reads the staged file from stdin, so
            # the path never has to be quoted into Lua source.
            parse = (
                "local f, err = loadfile()\n"
                'if not f then io.stderr:write(err, "\\n"); os.exit(1) end\n'
            )
            with open(path, "rb") as staged:
                result = subprocess.run(
                    [lua, "-e", parse],
                    stdin=staged,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
    except (OSError, subprocess.SubprocessError) as error:
        raise QalamError(f"refusing to write without validation: {error}") from error
    if result.returncode != 0:
        output = (result.stderr or result.stdout).strip().splitlines()
        detail = output[-1] if output else "Lua parse error"
        raise QalamError("refusing to write an invalid config: " + detail)


def write_atomically(text: str) -> None:
    try:
        mode = CONFIG_PATH.stat().st_mode & 0o777
    except OSError:
        mode = 0o644
    fd, temporary = tempfile.mkstemp(prefix=".input.lua.", dir=str(CONFIG_PATH.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(temporary, mode)
        validate_staged(temporary)
        os.replace(temporary, CONFIG_PATH)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def ensure_hyprland_environment() -> None:
    """hyprctl needs the instance signature; recover it if the shell lost it."""
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return
    runtime = Path(
        os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    ) / "hypr"
    try:
        candidates = sorted(path for path in runtime.iterdir() if path.is_dir())
    except OSError:
        return
    for candidate in candidates:
        if (candidate / ".socket.sock").exists():
            os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = candidate.name
            return
    if len(candidates) == 1:
        os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = candidates[0].name


def apply_live(layouts: str, variants: str) -> bool:
    """Ask the running Hyprland to use the new layout list. Best effort."""
    hyprctl = shutil.which("hyprctl") or "/usr/bin/hyprctl"
    if not os.path.exists(hyprctl):
        return False
    ensure_hyprland_environment()
    applied = True
    try:
        for key, value in (
            ("input:kb_layout", layouts),
            ("input:kb_variant", variants),
        ):
            result = subprocess.run(
                [hyprctl, "keyword", key, value],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            applied = applied and result.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
    return applied


def emit(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False))


def state_payload(entries: list[tuple[str, str]], applied: bool | None = None) -> dict:
    payload = {
        "ok": True,
        "enabled": is_enabled(entries),
        "layouts": ",".join(name for name, _ in entries),
        "variants": variant_value(entries),
    }
    if applied is not None:
        payload["applied"] = applied
    return payload


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if command not in ("status", "on", "off", "toggle"):
        raise QalamError(f"unknown command: {command}")

    if not CONFIG_PATH.is_file():
        raise QalamError(f"config not found: {CONFIG_PATH}")

    original = CONFIG_PATH.read_text(encoding="utf-8")
    entries, _ = read_state(original)

    if command == "status":
        emit(state_payload(entries))
        return 0

    want = (not is_enabled(entries)) if command == "toggle" else command == "on"
    updated, entries = update_config(original, want)

    changed = updated != original
    if changed:
        write_atomically(updated)

    layouts = ",".join(name for name, _ in entries)
    variants = variant_value(entries)
    applied = apply_live(layouts, variants) if changed else True

    emit(state_payload(entries, applied=applied))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except QalamError as error:
        emit({"ok": False, "enabled": False, "error": str(error)})
        sys.exit(2)
    except Exception as error:  # keep the widget usable, log the detail
        traceback.print_exc()
        emit({"ok": False, "enabled": False, "error": str(error)})
        sys.exit(2)
