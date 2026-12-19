import pytest

from at_parser import AtError, Command, build, parse


def test_exec_form():
    command = parse("AT")
    assert command.kind == "exec"
    assert command.name == ""
    assert command.params == ()
    assert parse("AT+CGMR").name == "+CGMR"


def test_read_and_test_forms():
    read = parse("AT+CFG?")
    assert (read.name, read.kind, read.params) == ("+CFG", "read", ())
    test = parse("AT+CFG=?")
    assert (test.name, test.kind, test.params) == ("+CFG", "test", ())


def test_set_form():
    command = parse("AT+CFG=1,2,3")
    assert command.kind == "set"
    assert command.params == ("1", "2", "3")


def test_a_quoted_parameter_can_hold_a_comma():
    command = parse('AT+NAME="my node, one",7')
    assert command.params == ("my node, one", "7")


def test_escapes_inside_quotes():
    command = parse(r'AT+NAME="a\"b"')
    assert command.params == ('a"b',)
    assert parse(r'AT+PATH="C:\\tmp"').params == ("C:\\tmp",)


def test_an_empty_set_parameter_is_one_empty_string():
    assert parse("AT+CFG=").params == ("",)
    assert parse('AT+CFG="",1').params == ("", "1")


def test_case_is_folded_and_whitespace_trimmed():
    command = parse("  at+cfg=1 \r\n")
    assert command.name == "+CFG"
    assert command.params == ("1",)


def test_unquoted_parameters_are_trimmed():
    assert parse("AT+CFG= 1 , 2 ").params == ("1", "2")


def test_raw_is_kept_without_the_line_ending():
    assert parse("AT+CFG=1\r\n").raw == "AT+CFG=1"


@pytest.mark.parametrize(
    "line",
    ["", "   ", "XT+CFG", "AT+CFG?x", "AT+CFG=1\\", 'AT+CFG="open', "AT+CF@G=1", "AT+CFG=1?2"],
)
def test_invalid_lines_are_rejected(line):
    with pytest.raises(AtError):
        parse(line)


def test_non_string_is_rejected():
    with pytest.raises(TypeError):
        parse(123)


def test_build_round_trips_through_parse():
    for name, params, kind in (
        ("", (), "exec"),
        ("+CGMR", (), "exec"),
        ("+CFG", (), "read"),
        ("+CFG", (), "test"),
        ("+CFG", ("1", "2"), "set"),
        ("+NAME", ("my node, one",), "set"),
        ("+NAME", ('a"b',), "set"),
        ("+NAME", ("",), "set"),
    ):
        line = build(name, params, kind)
        parsed = parse(line)
        assert (parsed.name, parsed.params, parsed.kind) == (name, params, kind)


def test_build_quotes_only_when_needed():
    assert build("+CFG", ("1", "2")) == "AT+CFG=1,2"
    assert build("+NAME", ("my node",)) == 'AT+NAME="my node"'
    assert build("+NAME", ("a,b",)) == 'AT+NAME="a,b"'


def test_build_validation():
    with pytest.raises(ValueError):
        build("+CFG", (), "write")
    with pytest.raises(ValueError):
        build("+CFG", ("1",), "read")
    with pytest.raises(ValueError):
        build("+CFG", ("1",), "exec")
    with pytest.raises(AtError):
        build("+C@G", ())


def test_str_returns_the_line():
    assert str(parse("at+cfg=1,2")) == "AT+CFG=1,2"
    assert str(parse("AT+CFG?")) == "AT+CFG?"
