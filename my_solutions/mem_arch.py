from .arch_shared import CommonState
from .core import ArchDescription, Const, Label, Var, instruction_handler


@instruction_handler("LI")
def _LI(state: CommonState, var: Var, imm: Const):
    state.set_var(var, imm.value)


@instruction_handler("MOV")
def _MOV(state: CommonState, dst: Var, src: Var):
    state.set_var(dst, state.get_var(src))


@instruction_handler("ADD")
def _ADD(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) + state.get_var(src2))


@instruction_handler("SUB")
def _SUB(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) - state.get_var(src2))


@instruction_handler("MUL")
def _MUL(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) * state.get_var(src2))


@instruction_handler("EQ")
def _EQ(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) == state.get_var(src2))


@instruction_handler("LT")
def _LT(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) < state.get_var(src2))


@instruction_handler("LE")
def _LE(state: CommonState, dst: Var, src1: Var, src2: Var):
    state.set_var(dst, state.get_var(src1) <= state.get_var(src2))


@instruction_handler("JZ")
def _JZ(state: CommonState, label: Label, src: Var) -> Label | None:
    if not state.get_var(src):
        return label


@instruction_handler("OUT")
def _OUT(state: CommonState, src: Var):
    state.output.append(state.get_var(src))


@instruction_handler("JMP")
def _JMP(_: CommonState, label: Label) -> Label:
    return label


MEMORY_ARCH_DESCRIPTION = ArchDescription(
    lambda: CommonState(),
    [_LI, _MOV, _ADD, _SUB, _MUL, _EQ, _LT, _LE, _JZ, _OUT, _JMP],
)
