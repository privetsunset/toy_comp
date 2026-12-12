from .arch_shared import CommonState
from .core import ArchDescription, Const, Label, Reg, Var, instruction_handler


class RegState(CommonState):
    reg_file: dict[int, int]

    def __init__(self):
        super().__init__()
        self.reg_file = {}

    def get_reg(self, reg: Reg) -> int:
        return self.reg_file.get(reg.id, 0)

    def set_reg(self, reg: Reg, value: int):
        self.reg_file[reg.id] = value


@instruction_handler("LI")
def _LI(state: RegState, reg: Reg, imm: Const):
    state.set_reg(reg, imm.value)


@instruction_handler("LD")
def _LD(state: RegState, reg: Reg, var: Var):
    state.set_reg(reg, state.get_var(var))


@instruction_handler("ST")
def _ST(state: RegState, var: Var, reg: Reg):
    state.set_var(var, state.get_reg(reg))


@instruction_handler("ADD")
def _ADD(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) + state.get_reg(src2))


@instruction_handler("SUB")
def _SUB(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) - state.get_reg(src2))


@instruction_handler("MUL")
def _MUL(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) * state.get_reg(src2))


@instruction_handler("EQ")
def _EQ(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) == state.get_reg(src2))


@instruction_handler("LT")
def _LT(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) < state.get_reg(src2))


@instruction_handler("LE")
def _LE(state: RegState, dst: Reg, src1: Reg, src2: Reg):
    state.set_reg(dst, state.get_reg(src1) <= state.get_reg(src2))


@instruction_handler("JZ")
def _JZ(state: RegState, label: Label, src: Reg) -> Label | None:
    if not state.get_reg(src):
        return label


@instruction_handler("OUT")
def _OUT(state: RegState, src: Reg):
    state.output.append(state.get_reg(src))


@instruction_handler("JMP")
def _JMP(_: CommonState, label: Label) -> Label:
    return label


REGISTER_ARCH_DESCRIPTION = ArchDescription(
    lambda: RegState(),
    [_LI, _LD, _ST, _ADD, _SUB, _MUL, _EQ, _LT, _LE, _JZ, _OUT, _JMP],
)
