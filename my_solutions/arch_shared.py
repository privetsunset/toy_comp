from .core import Var


class CommonState:
    variables: dict[str, int]
    output: list[int]

    def __init__(self):
        self.variables = {}
        self.output = []

    def get_var(self, var: Var) -> int:
        return self.variables.get(var.name, 0)

    def set_var(self, var: Var, value: int):
        self.variables[var.name] = value
