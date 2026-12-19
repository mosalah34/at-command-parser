# at-command-parser

Parse and build AT command lines, in pure Python.

Modems, cellular radios and plenty of Bluetooth modules speak AT commands. The
grammar is small, but the edge cases are not: a query ends in `?`, a test ends in
`=?`, a set carries comma-separated parameters, a parameter may be quoted because
it contains a comma or a space, and an empty parameter is legal. Getting those
right once is cheaper than getting them wrong in every driver.

No dependencies, Python 3.8+.

## What is in the box

| Module | Purpose |
| --- | --- |
| `at_parser/parser.py` | `Command`, `AtError`, `parse`, `build` |

## The four forms

| Form | Line | Meaning |
| --- | --- | --- |
| exec | `AT+CGMR` | run the command |
| read | `AT+CFG?` | ask for the current value |
| test | `AT+CFG=?` | ask what the command accepts |
| set | `AT+CFG=1,2` | set values, comma separated |

## Quick start

```python
from at_parser import AtError, build, parse

command = parse('AT+NAME="sensor node, one",7\r\n')
print(command.name)     # +NAME
print(command.kind)     # set
print(command.params)   # ('sensor node, one', '7')

print(build("+CFG", ("1", "2")))        # AT+CFG=1,2
print(build("+CFG", (), "read"))        # AT+CFG?
print(str(command))                     # AT+NAME="sensor node, one",7
```

## The rules it applies

- A line must start with `AT`, in any case. The command name is upper-cased and
  may contain letters, digits and `+ - _ . #`.
- A trailing CR/LF is stripped, and outer whitespace is ignored.
- `?` must end the line, and `=?` must be the whole tail. Anything else after the
  name is an error rather than a guess.
- Parameters are split on commas outside quotes. Unquoted parameters are trimmed;
  quoted ones are kept exactly, with `\"` for a quote and `\\` for a backslash.
- `AT+CFG=` is one empty parameter, not zero parameters, which is how most modems
  read it. `build` writes an empty parameter the same way.
- A backslash or a `?` in an unquoted parameter is rejected, because it is almost
  always a quoting mistake.
- `build` quotes a parameter when it contains a comma, a quote, a backslash or any
  whitespace, so `build` then `parse` returns what you started with.

`Command.raw` keeps the line as it arrived, without the line ending, which is what
a log wants.

## Example output

`python examples/demo.py`:

```
Parsed lines
  line                                name    form  params
  'AT'                                ""      exec  -
  'AT+CGMR'                           +CGMR   exec  -
  'AT+CFG?'                           +CFG    read  -
  'AT+CFG=?'                          +CFG    test  -
  'AT+CFG=1,2,3'                      +CFG    set   ('1', '2', '3')
  'AT+NAME="sensor node, one",7'      +NAME   set   ('sensor node, one', '7')
  'AT+CFG= 5 , 6'                     +CFG    set   ('5', '6')
  'at+cfg=1\r\n'                      +CFG    set   ('1')

Rejected lines
  'XT+CFG'                      a command must start with AT, got 'XT+CFG'
  'AT+CFG?x'                    unexpected '?x' after the command name
  'AT+CFG="open'                unterminated quoted parameter
  'AT+CF@G=1'                   invalid character '@' in command name

Built lines
  AT+CGMR                          -> exec -
  AT+CFG?                          -> read -
  AT+CFG=?                         -> test -
  AT+CFG=1,2,3                     -> set ('1', '2', '3')
  AT+NAME="sensor node, one",7     -> set ('sensor node, one', '7')
  AT+NAME=                         -> set ('')
```

The commands are made up for the example. The run is deterministic: fixed input,
no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers all four forms, quoted parameters with commas, escapes, empty
parameters, case folding and whitespace, `raw` handling, the rejected shapes
(missing `AT`, text after `?`, unterminated quote, invalid name character, stray
backslash or `?` in a value), `build` round trips, when `build` quotes, and the
validation on both sides.

## Notes and limits

- Syntax only. There is no table of standard commands, no validation that `+CFG`
  takes three parameters, and no response parsing. Those belong to the driver,
  which knows its modem.
- Responses are not handled. `OK`, `ERROR`, `+CFG: 1,2` and the rest of the
  result-code grammar are a different parser.
- A line is assumed to be one command. Sending several commands joined with
  semicolons is not supported, and a line that arrives split across reads has to
  be reassembled before it gets here.
- Nothing here has been run against a real modem, and no claims are made about
  how a particular vendor's firmware will read an edge case like an empty
  parameter.

## Layout

```
at_parser/           package
tests/               pytest suite
examples/demo.py     the run above
```
