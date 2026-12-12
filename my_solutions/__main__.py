import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .arch_shared import CommonState
from .asm import parse_program
from .core import ArchDescription, Program
from .mem_arch import MEMORY_ARCH_DESCRIPTION
from .reg_arch import REGISTER_ARCH_DESCRIPTION
from .stack_arch import STACK_ARCH_DESCRIPTION


def numeric_output(x: int) -> str:
    return str(x) + "\n"


@dataclass
class ProgramDescriptor[T: CommonState]:
    filename: str
    arch: ArchDescription[T]
    output_to_string: Callable[[int], str]


def build_program_descriptors() -> list[ProgramDescriptor[CommonState]]:
    pairs = [
        ("carpet", chr),
        ("fact", numeric_output),
        ("fib", numeric_output),
        ("mandelbrot", chr),
        ("primes", numeric_output),
        ("sierpinski", chr),
    ]

    descriptors: list[ProgramDescriptor] = []

    for base, policy in pairs:
        descriptors.append(
            ProgramDescriptor(
                f"{base}_mem.asm",
                MEMORY_ARCH_DESCRIPTION,
                policy,
            ),
        )
        descriptors.append(
            ProgramDescriptor(
                f"{base}_reg.asm",
                REGISTER_ARCH_DESCRIPTION,
                policy,
            ),
        )
        descriptors.append(
            ProgramDescriptor(
                f"{base}_stack.asm",
                STACK_ARCH_DESCRIPTION,
                policy,
            ),
        )

    return descriptors


if len(sys.argv) != 2:
    raise Exception("Expected single argument")

program_descriptors = build_program_descriptors()
filename = sys.argv[1]
program_descriptor = next(
    (d for d in program_descriptors if d.filename == filename), None
)

if program_descriptor is None:
    raise Exception(f"Unknown assembly file '{filename}'")

script_dir = Path(__file__).resolve().parent
asm_path = script_dir / "../asm" / filename
assembly = asm_path.read_text(encoding="utf-8")

program = Program(parse_program(assembly), program_descriptor.arch)
state = program.run()

print("".join(map(program_descriptor.output_to_string, state.output)), end="")
