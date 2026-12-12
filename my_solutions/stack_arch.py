from .arch_shared import CommonState
from .core import ArchDescription, Const, Label, Var, instruction_handler


class StackState(CommonState):
    stack: list[int]

    def __init__(self):
        super().__init__()
        self.stack = []

    def push(self, value: int):
        self.stack.append(value)

    def pop(self) -> int:
        if not self.stack:
            raise Exception("Stack is empty")
        return self.stack.pop()


@instruction_handler("PUSH")
def _PUSH(state: StackState, imm: Const):
    state.push(imm.value)


@instruction_handler("LD")
def _LD(state: StackState, src: Var):
    state.push(state.get_var(src))


@instruction_handler("ST")
def _ST(state: StackState, dst: Var):
    state.set_var(dst, state.pop())


@instruction_handler("ADD")
def _ADD(state: StackState):
    state.push(state.pop() + state.pop())


@instruction_handler("SUB")
def _SUB(state: StackState):
    second = state.pop()
    first = state.pop()
    state.push(first - second)


@instruction_handler("MUL")
def _MUL(state: StackState):
    state.push(state.pop() * state.pop())


@instruction_handler("EQ")
def _EQ(state: StackState):
    state.push(state.pop() == state.pop())


@instruction_handler("LT")
def _LT(state: StackState):
    second = state.pop()
    first = state.pop()
    state.push(first < second)


@instruction_handler("LE")
def _LE(state: StackState):
    second = state.pop()
    first = state.pop()
    state.push(first <= second)


@instruction_handler("JZ")
def _JZ(state: StackState, label: Label) -> Label | None:
    if not state.pop():
        return label


@instruction_handler("OUT")
def _OUT(state: StackState):
    state.output.append(state.pop())


@instruction_handler("JMP")
def _JMP(_: StackState, label: Label) -> Label:
    return label


STACK_ARCH_DESCRIPTION = ArchDescription(
    lambda: StackState(),
    [_PUSH, _LD, _ST, _ADD, _SUB, _MUL, _EQ, _LT, _LE, _JZ, _OUT, _JMP],
)
