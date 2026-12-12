from collections.abc import Callable
from enum import Enum, auto

from .core import Const, Instr, Label, Operand, Reg, Var


class TextKind(Enum):
    """Text categories expected by assembler at some source position.

    Used for error reporting.
    """

    AT = auto()  # '@'
    COMMA = auto()  # ','
    COLON = auto()  # ':'
    LBRACKET = auto()  # '['
    RBRACKET = auto()  # ']'
    HASH = auto()  # '#'
    R = auto()  # 'r'
    MINUS = auto()  # '-'
    IDENTIFIER = auto()  # alphanumeric characters
    NUMBER = auto()  # non-negative decimal integer
    WHITESPACE = auto()
    EOL = auto()


class ExpectedOneOf(SyntaxError):
    line_num: int
    line_text: str
    pos: int
    expected: tuple[TextKind, ...]

    def __init__(
        self,
        line_num: int,
        line_text: str,
        pos: int,
        expected: tuple[TextKind, ...],
    ):
        self.line_num = line_num
        self.line_text = line_text
        self.pos = pos
        self.expected = expected

        categories = ", ".join(map(lambda e: f"'{e.name}'", expected))
        message = f"Expected {'one of: ' if len(expected) > 1 else ''}{categories}"

        super().__init__(
            message,
            ("<assembly>", line_num + 1, pos + 1, line_text),
        )


def _isalnum_ascii(char: str) -> bool:
    return char.isascii() and char.isalnum()


def _isnum(char: str) -> bool:
    return char.isdecimal()


def _iswhitespace(char: str) -> bool:
    return char == " " or char == "\t"


class _Cursor:
    __line: str
    __line_num: int
    __pos: int
    __curr: str | None

    def __init__(self, line: str, line_num: int):
        self.__line = line
        self.__line_num = line_num
        self.__pos = 0
        self.__update_curr()

    def __update_curr(self):
        if self.__pos < len(self.__line):
            self.__curr = self.__line[self.__pos]
        else:
            self.__curr = None

    @property
    def current(self) -> str | None:
        return self.__curr

    @property
    def pos(self) -> int:
        return self.__pos

    @property
    def line_num(self) -> int:
        return self.__line_num

    @property
    def line(self) -> str:
        return self.__line

    def shift(self):
        self.__pos += 1
        self.__update_curr()

    def skip_while(self, pred: Callable[[str], bool]) -> bool:
        start = self.pos
        while self.current is not None and pred(self.current):
            self.shift()
        return start != self.pos

    def collect_while(self, pred: Callable[[str], bool]) -> str | None:
        start = self.pos
        return self.__line[start : self.pos] if self.skip_while(pred) else None


def _expected_one_of(cursor: _Cursor, *expected: TextKind) -> ExpectedOneOf:
    return ExpectedOneOf(
        line_num=cursor.line_num,
        line_text=cursor.line,
        pos=cursor.pos,
        expected=expected,
    )


def _parse_label(cursor: _Cursor) -> Label:
    # skip '@'
    cursor.shift()
    label = cursor.collect_while(_isalnum_ascii)
    if label is None:
        raise _expected_one_of(cursor, TextKind.IDENTIFIER)
    return Label(label)


def _parse_variable(cursor: _Cursor) -> Var:
    # skip '['
    cursor.shift()
    name = cursor.collect_while(_isalnum_ascii)
    if name is None:
        raise _expected_one_of(cursor, TextKind.IDENTIFIER)
    if cursor.current != "]":
        raise _expected_one_of(cursor, TextKind.RBRACKET)
    cursor.shift()
    return Var(name)


def _parse_constant(cursor: _Cursor) -> Const:
    # skip '#'
    cursor.shift()

    neg = False
    if cursor.current == "-":
        neg = True
        cursor.shift()

    digits = cursor.collect_while(_isnum)
    if digits is None:
        expected = [TextKind.NUMBER] + ([TextKind.MINUS] if not neg else [])
        raise _expected_one_of(cursor, *expected)

    number = int(digits) * -1 if neg else int(digits)
    return Const(number)


def _parse_register(cursor: _Cursor) -> Reg:
    # skip 'r'
    cursor.shift()
    digits = cursor.collect_while(_isnum)
    if digits is None:
        raise _expected_one_of(cursor, TextKind.NUMBER)
    return Reg(int(digits))


def _parse_operand(cursor: _Cursor) -> Operand:
    match cursor.current:
        case "@":
            return _parse_label(cursor)
        case "[":
            return _parse_variable(cursor)
        case "#":
            return _parse_constant(cursor)
        case "r":
            return _parse_register(cursor)
        case _:
            raise _expected_one_of(
                cursor, TextKind.AT, TextKind.LBRACKET, TextKind.HASH, TextKind.R
            )


def _parse_label_definition(cursor: _Cursor) -> Label:
    label = _parse_label(cursor)
    if cursor.current != ":":
        raise _expected_one_of(cursor, TextKind.COLON)
    cursor.shift()
    cursor.skip_while(_iswhitespace)
    if cursor.current is not None:
        raise _expected_one_of(cursor, TextKind.WHITESPACE, TextKind.EOL)
    return label


def _parse_instruction(cursor: _Cursor) -> Instr:
    opcode = cursor.collect_while(_isalnum_ascii)
    assert opcode is not None

    if cursor.current is None:
        return Instr(opcode)

    if not cursor.skip_while(_iswhitespace):
        raise _expected_one_of(cursor, TextKind.WHITESPACE)

    operands: list[Operand] = []

    while cursor.current is not None:
        if len(operands) == 3:
            raise _expected_one_of(cursor, TextKind.EOL)

        require_comma = len(operands) != 0
        if require_comma:
            if cursor.current != ",":
                raise _expected_one_of(cursor, TextKind.COMMA, TextKind.EOL)
            cursor.shift()
            cursor.skip_while(_iswhitespace)

        operands.append(_parse_operand(cursor))
        cursor.skip_while(_iswhitespace)

    return Instr(opcode, tuple(operands))


def _parse_statement(line_num: int, line: str) -> Label | Instr | None:
    cursor = _Cursor(line, line_num)
    cursor.skip_while(_iswhitespace)

    if cursor.current is None:
        return None

    if cursor.current == "@":
        return _parse_label_definition(cursor)
    elif _isalnum_ascii(cursor.current):
        return _parse_instruction(cursor)
    else:
        raise _expected_one_of(cursor, TextKind.AT, TextKind.IDENTIFIER)


def parse_program(text: str) -> list[Label | Instr]:
    result = []
    for line_num, line in enumerate(text.split("\n")):
        statement = _parse_statement(line_num, line)
        if statement is not None:
            result.append(statement)
    return result
