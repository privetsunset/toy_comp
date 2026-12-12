import inspect
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Concatenate, overload


@dataclass(frozen=True)
class Label:
    name: str


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class Reg:
    id: int


@dataclass(frozen=True)
class Const:
    value: int


type Operand = Label | Var | Reg | Const


@dataclass(frozen=True)
class Instr:
    operator: str
    operands: tuple[Operand, ...] = tuple()

    def __post_init__(self):
        if len(self.operands) > 3:
            raise ValueError("Instruction cannot have more than 3 operands")


type Statement = Label | Instr


# Partially type-erased callback to execute instruction with `State` execution context.
type Execute[State] = Callable[Concatenate[State, ...], Label | None]


class InstructionHandler[State]:
    """Description of specific instruction.

    Includes operator name, operands format, and execution callback.
    """

    __operator: str
    __operands_format: tuple[type[Operand], ...]
    __execute: Execute[State]

    def __init__(self, operator: str, execute: Execute[State]):
        params = list(inspect.signature(execute).parameters.values())
        if len(params) > 4:
            raise InstructionHandlerError(
                f"'{operator}' instruction handler has more than 4 parameters"
            )

        operands_format: list[type[Operand]] = []
        for pos, param in list(enumerate(params))[1:]:
            annotation = param.annotation
            if annotation is inspect.Parameter.empty:
                raise InstructionHandlerError(
                    f"'{operator}' instruction handler has no type annotation for parameter at position {pos}"
                )

            if annotation not in (Label, Var, Const, Reg):
                raise InstructionHandlerError(
                    f"'{operator}' instruction handler has invalid type annotation for parameter at position {pos}"
                )
            operands_format.append(annotation)

        self.__operator = operator
        self.__operands_format = tuple(operands_format)
        self.__execute = execute

    @property
    def operator(self) -> str:
        return self.__operator

    @property
    def operands_format(self) -> tuple[type[Operand], ...]:
        return self.__operands_format

    @property
    def execute(self) -> Execute[State]:
        return self.__execute


@dataclass(frozen=True)
class InstructionHandlerDecorator:
    """Type-safe ``InstructionHandler`` factory."""

    operator: str

    @overload
    def __call__[State](
        self,
        execute: Callable[[State], Label | None],
    ) -> InstructionHandler[State]: ...

    @overload
    def __call__[State, A: Operand](
        self,
        execute: Callable[[State, A], Label | None],
    ) -> InstructionHandler[State]: ...

    @overload
    def __call__[State, A: Operand, B: Operand](
        self,
        execute: Callable[[State, A, B], Label | None],
    ) -> InstructionHandler[State]: ...

    @overload
    def __call__[State, A: Operand, B: Operand, C: Operand](
        self,
        execute: Callable[[State, A, B, C], Label | None],
    ) -> InstructionHandler[State]: ...

    def __call__[State](self, execute: Execute[State]) -> InstructionHandler[State]:
        return InstructionHandler(self.operator, execute)


def instruction_handler(op: str) -> InstructionHandlerDecorator:
    return InstructionHandlerDecorator(op)


class ArchDescription[State]:
    """Descripttion of specific architecture.

    Defines execution context and a registry of instruction handlers.
    """

    __create_state: Callable[[], State]
    __instr_handlers: dict[str, InstructionHandler[State]]

    def __init__(
        self,
        create_state: Callable[[], State],
        instr_handlers: list[InstructionHandler[State]],
    ):
        self.__create_state = create_state
        self.__instr_handlers = {}
        for handler in instr_handlers:
            if handler.operator in self.__instr_handlers:
                raise InstructionHandlerError(
                    f"Multiple handlers for operator '{handler.operator}' are registered"
                )
            self.__instr_handlers[handler.operator] = handler

    @property
    def create_state(self) -> Callable[[], State]:
        return self.__create_state

    def get_handler(self, op: str) -> InstructionHandler[State] | None:
        return self.__instr_handlers.get(op, None)


class Program[State]:
    """Validated, ready to execute program for specific architecture."""

    __instructions: list[Instr]
    __label_to_instruction: dict[str, int]
    __arch: ArchDescription[State]

    def __init__(self, statements: list[Statement], arch: ArchDescription[State]):
        self.__arch = arch
        self.__label_to_instruction = {}
        self.__instructions = []

        for statement in statements:
            if isinstance(statement, Label):
                if statement.name in self.__label_to_instruction:
                    raise MultipleLabelDefinitionsError(statement)
                self.__label_to_instruction[statement.name] = len(self.__instructions)
            else:
                self.__instructions.append(statement)

        for instruction in self.__instructions:
            for arg in instruction.operands:
                if (
                    isinstance(arg, Label)
                    and self.__label_to_instruction.get(arg.name, None) is None
                ):
                    raise UndefinedLabelError(arg)

            handler = arch.get_handler(instruction.operator)
            if handler is None:
                raise UnknownOperator(instruction.operator)
            _validate_operands(instruction, handler.operands_format)

    def run(self) -> State:
        state = self.__arch.create_state()
        pc = 0
        while pc < len(self.__instructions):
            instr = self.__instructions[pc]
            handler = self.__arch.get_handler(instr.operator)
            assert handler is not None
            jump_to = handler.execute(state, *instr.operands)
            if jump_to is None:
                pc += 1
            else:
                pc = self.__label_to_instruction[jump_to.name]
        return state


def _validate_operands(instruction: Instr, args_format: Sequence[type[Operand]]):
    expected_size = len(args_format)
    actual_size = len(instruction.operands)
    if actual_size != expected_size:
        raise OperandCountError(
            op=instruction.operator,
            required_size=expected_size,
            actual_size=actual_size,
        )

    for pos, arg_and_expected_type in enumerate(
        zip(instruction.operands, args_format, strict=True)
    ):
        arg, expected_type = arg_and_expected_type
        if type(arg) is not expected_type:
            raise OperandTypeMismatchError(
                op=instruction.operator,
                arg_pos=pos,
                required_type=expected_type,
                actual_type=type(arg),
            )


class ProgramError(Exception):
    pass


class MultipleLabelDefinitionsError(ProgramError):
    label: Label

    def __init__(self, label: Label):
        self.label = label
        super().__init__(f"Label '{label.name}' is defined multiple times")


class UndefinedLabelError(ProgramError):
    label: Label

    def __init__(self, label: Label):
        self.label = label
        super().__init__(f"Label '{label.name}' is not defined")


class UnknownOperator(ProgramError):
    operator: str

    def __init__(self, operator: str):
        self.operator = operator
        super().__init__(f"Unknown operator '{operator}'")


class OperandCountError(ProgramError):
    op: str
    required_size: int
    actual_size: int

    def __init__(self, op: str, required_size: int, actual_size: int):
        self.op = op
        self.required_size = required_size
        self.actual_size = actual_size

        super().__init__(
            f"Operation '{self.op}' requires {self.required_size} arguments, "
            f"but {self.actual_size} was provided"
        )


class OperandTypeMismatchError(ProgramError):
    op: str
    arg_pos: int
    required_type: type[Operand]
    actual_type: type[Operand]

    def __init__(
        self,
        op: str,
        arg_pos: int,
        required_type: type[Operand],
        actual_type: type[Operand],
    ):
        self.op = op
        self.arg_pos = arg_pos
        self.required_type = required_type
        self.actual_type = actual_type

        super().__init__(
            f"Operation '{self.op}' requires argument of type '{self.required_type}' "
            f"at position {self.arg_pos}, but argument of type '{self.actual_type}' was provided"
        )


class InstructionHandlerError(Exception):
    pass
