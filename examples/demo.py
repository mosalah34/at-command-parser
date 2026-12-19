"""Parse a handful of AT command lines and build a couple back.

The commands are made up for the example; the forms are the usual ones.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from at_parser import AtError, build, parse

LINES = [
    "AT",
    "AT+CGMR",
    "AT+CFG?",
    "AT+CFG=?",
    "AT+CFG=1,2,3",
    'AT+NAME="sensor node, one",7',
    "AT+CFG= 5 , 6",
    "at+cfg=1\r\n",
]

BAD_LINES = [
    "XT+CFG",
    "AT+CFG?x",
    'AT+CFG="open',
    "AT+CF@G=1",
]


def show_params(params):
    if not params:
        return "-"
    return "(" + ", ".join(repr(p) for p in params) + ")"


def main():
    print("Parsed lines")
    print("  line                                name    form  params")
    for line in LINES:
        command = parse(line)
        print(
            "  %-34s  %-6s  %-5s %s"
            % (repr(line), command.name or '""', command.kind, show_params(command.params))
        )
    print()

    print("Rejected lines")
    for line in BAD_LINES:
        try:
            parse(line)
        except AtError as error:
            print("  %-28s  %s" % (repr(line), error))
    print()

    print("Built lines")
    built = [
        build("+CGMR", (), "exec"),
        build("+CFG", (), "read"),
        build("+CFG", (), "test"),
        build("+CFG", ("1", "2", "3")),
        build("+NAME", ("sensor node, one", "7")),
        build("+NAME", ("",)),
    ]
    for line in built:
        parsed = parse(line)
        print("  %-32s -> %s %s" % (line, parsed.kind, show_params(parsed.params)))


if __name__ == "__main__":
    main()
