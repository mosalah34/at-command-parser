"""Parse and build AT command lines.

Modems, cellular radios and a lot of Bluetooth modules speak AT commands. The
grammar is small but the edge cases are real: a query, a test, a set with quoted
parameters that may contain commas, and an empty parameter. This package parses a
line into those parts and builds a line back, so a driver can check a command
before it sends it.

Pure Python, no dependencies.
"""

from .parser import AtError, Command, build, parse

__all__ = ["Command", "AtError", "parse", "build"]

__version__ = "0.1.0"
