"""AT command parsing and building.

The four forms, using ``AT+CFG`` as the example:

===========  ===============  ==========================================
Form         Line             Meaning
===========  ===============  ==========================================
exec         ``AT+CFG``       run the command
read         ``AT+CFG?``      ask for the current value
test         ``AT+CFG=?``     ask what the command accepts
set          ``AT+CFG=1,2``   set values, comma separated
===========  ===============  ==========================================

Parameters may be double quoted, which is how a value with a comma or a space
gets through. Inside quotes, ``\\"`` is a quote and ``\\\\`` is a backslash.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Tuple

KINDS = ("exec", "read", "test", "set")
_NAME_EXTRA = "+-_.#"
_RESERVED = "=?,"


class AtError(ValueError):
    """Raised for a line that is not a valid AT command."""


@dataclass(frozen=True)
class Command:
    """One parsed command line."""

    name: str
    kind: str
    params: Tuple[str, ...] = ()
    raw: str = ""

    def __str__(self) -> str:
        return build(self.name, self.params, self.kind)


def _check_name(name: str) -> str:
    if not name:
        return ""
    for char in name:
        if not (char.isalnum() or char in _NAME_EXTRA):
            raise AtError("invalid character %r in command name" % (char,))
    return name


def _parse_params(text: str) -> Tuple[str, ...]:
    if text == "":
        return ("",)
    params = []
    buffer = []
    quoted = False
    in_quotes = False
    index = 0
    while index < len(text):
        char = text[index]
        if in_quotes:
            if char == "\\":
                if index + 1 >= len(text):
                    raise AtError("a quoted parameter ends with a backslash")
                escape = text[index + 1]
                if escape not in '"\\':
                    raise AtError("invalid escape \\%s" % (escape,))
                buffer.append(escape)
                index += 2
                continue
            if char == '"':
                in_quotes = False
                index += 1
                if index < len(text) and text[index] != ",":
                    raise AtError("text after a closing quote: %r" % text[index:])
                continue
            buffer.append(char)
            index += 1
            continue
        if char == '"':
            if buffer:
                raise AtError("a quote may only open a parameter")
            in_quotes = True
            quoted = True
            index += 1
            continue
        if char == ",":
            value = "".join(buffer)
            params.append(value if quoted else value.strip())
            buffer = []
            quoted = False
            index += 1
            continue
        if char == "\\":
            raise AtError("a backslash must be inside a quoted parameter")
        if char == "?":
            raise AtError("a query mark must end the line, not appear in a value")
        buffer.append(char)
        index += 1
    if in_quotes:
        raise AtError("unterminated quoted parameter")
    value = "".join(buffer)
    params.append(value if quoted else value.strip())
    return tuple(params)


def parse(line: str) -> Command:
    """Parse one AT command line, ignoring a trailing CR/LF."""
    if not isinstance(line, str):
        raise TypeError("line must be a string")
    text = line.strip("\r\n").strip()
    if not text:
        raise AtError("empty line")
    if text[:2].upper() != "AT":
        raise AtError("a command must start with AT, got %r" % (text,))
    rest = text[2:]
    index = 0
    while index < len(rest):
        char = rest[index]
        if char in _RESERVED or char == '"' or char.isspace():
            break
        index += 1
    name = _check_name(rest[:index])
    tail = rest[index:]
    if tail == "":
        return Command(name=name.upper(), kind="exec", params=(), raw=text)
    if tail == "?":
        return Command(name=name.upper(), kind="read", params=(), raw=text)
    if tail == "=?":
        return Command(name=name.upper(), kind="test", params=(), raw=text)
    if tail.startswith("="):
        return Command(
            name=name.upper(), kind="set", params=_parse_params(tail[1:]), raw=text
        )
    raise AtError("unexpected %r after the command name" % (tail,))


def _encode_param(value: str) -> str:
    text = str(value)
    if text == "":
        return ""
    needs_quotes = (
        "," in text
        or '"' in text
        or "\\" in text
        or any(char.isspace() for char in text)
    )
    if not needs_quotes:
        return text
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return '"%s"' % escaped


def build(name: str, params: Iterable[str] = (), kind: str = "set") -> str:
    """Build a command line. The inverse of :func:`parse` for valid input."""
    if kind not in KINDS:
        raise ValueError("kind must be one of %s" % ", ".join(KINDS))
    name = _check_name(name.upper())
    params = tuple(str(p) for p in params)
    base = "AT" + name
    if kind == "exec":
        if params:
            raise ValueError("an exec command takes no parameters")
        return base
    if kind == "read":
        if params:
            raise ValueError("a read command takes no parameters")
        return base + "?"
    if kind == "test":
        if params:
            raise ValueError("a test command takes no parameters")
        return base + "=?"
    return base + "=" + ",".join(_encode_param(p) for p in params)
