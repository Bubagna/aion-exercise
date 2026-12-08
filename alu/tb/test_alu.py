"""cocotb testbench for the 16-bit ALU in rtl/alu.sv.

Timing scheme: inputs are driven and the output is checked on the falling edge
of the clock. The register samples on the rising edge in between, so the value
checked at a falling edge belongs to the inputs driven one falling edge earlier.
This is how the one-cycle latency is accounted for.
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

CLK_PERIOD_NS = 10
MASK = 0xFFFF
N_RANDOM = 5000

OP_ADD = 0b000
OP_SUB = 0b001
OP_MUL = 0b010
OP_AND = 0b011
OP_OR = 0b100
OP_XOR = 0b101
OP_NAMES = {
    OP_ADD: "ADD",
    OP_SUB: "SUB",
    OP_MUL: "MUL",
    OP_AND: "AND",
    OP_OR: "OR",
    OP_XOR: "XOR",
    0b110: "op 110 (unused)",
    0b111: "op 111 (unused)",
}

# Operand pairs chosen to hit carries, borrows, signed overflow and the upper
# half of the product, which are the cases where a 16-bit result differs from
# the mathematical one.
CORNER_OPERANDS = [
    (0x0000, 0x0000),
    (0xFFFF, 0xFFFF),
    (0xFFFF, 0x0001),  # ADD wraps to 0
    (0x0000, 0x0001),  # SUB borrows: 0xFFFF
    (0x7FFF, 0x0001),  # signed overflow on ADD
    (0x8000, 0x8000),  # ADD and MUL lose the top bits
    (0x8000, 0x0001),  # signed overflow on SUB
    (0x0100, 0x0100),  # MUL result 0x10000 keeps only 0x0000
    (0x00FF, 0xFF00),
    (0xAAAA, 0x5555),
    (0x0001, 0xFFFF),
    (0x1234, 0x0000),
]


def model(a, b, op):
    """Python reference model of the ALU.

    Python integers have no fixed width, so every arithmetic result is masked
    to 16 bits to match the hardware register.
    """
    if op == OP_ADD:
        return (a + b) & MASK
    if op == OP_SUB:
        return (a - b) & MASK
    if op == OP_MUL:
        return (a * b) & MASK
    if op == OP_AND:
        return a & b
    if op == OP_OR:
        return a | b
    if op == OP_XOR:
        return a ^ b
    return 0


def read_result(dut):
    value = dut.result_o.value
    assert value.is_resolvable, f"result_o has X/Z bits: {value}"
    return value.to_unsigned()


def drive(dut, a, b, op):
    dut.a_i.value = a
    dut.b_i.value = b
    dut.op_i.value = op


async def start_and_reset(dut):
    """Start the clock, hold reset for two cycles and release it."""
    Clock(dut.clk_i, CLK_PERIOD_NS, unit="ns").start()
    drive(dut, 0, 0, OP_ADD)
    dut.rst_ni.value = 0
    await FallingEdge(dut.clk_i)
    await FallingEdge(dut.clk_i)
    got = read_result(dut)
    assert got == 0, f"result_o not cleared by reset: 0x{got:04x}"
    dut.rst_ni.value = 1


async def run_vectors(dut, vectors):
    """Apply one (a, b, op) per cycle and check each result one cycle later."""
    pending = None
    for a, b, op in vectors:
        await FallingEdge(dut.clk_i)
        if pending is not None:
            check(dut, *pending)
        drive(dut, a, b, op)
        if pending is not None:
            await check_still_registered(dut, *pending)
        pending = (a, b, op)
    await FallingEdge(dut.clk_i)
    if pending is not None:
        check(dut, *pending)


def check(dut, a, b, op):
    got = read_result(dut)
    expected = model(a, b, op)
    assert got == expected, (
        f"{OP_NAMES[op]} a=0x{a:04x} b=0x{b:04x}: "
        f"result_o=0x{got:04x}, expected 0x{expected:04x}"
    )


async def check_still_registered(dut, a, b, op):
    """New inputs must not reach result_o before the next rising edge.

    Without this check a purely combinational ALU would pass, because at the
    falling edge it shows the result of the inputs that are still applied.
    """
    await Timer(1, unit="ns")
    got = read_result(dut)
    expected = model(a, b, op)
    assert got == expected, (
        f"result_o changed to 0x{got:04x} before the rising edge "
        f"(expected it to hold 0x{expected:04x}): output is not registered"
    )


@cocotb.test()
async def test_reset(dut):
    """Reset clears the output, also when it held a non-zero value."""
    await start_and_reset(dut)

    # Load 0xFFFF first: checking for 0 right after power-up would not prove
    # that reset clears anything.
    await run_vectors(dut, [(0xFFFF, 0x0000, OP_OR)])
    assert read_result(dut) == 0xFFFF

    # Reset is asynchronous: the output must drop before the next rising edge,
    # which is half a period away.
    drive(dut, 0xFFFF, 0x0000, OP_OR)
    dut.rst_ni.value = 0
    await Timer(1, unit="ns")
    got = read_result(dut)
    assert got == 0, f"asynchronous reset did not clear result_o: 0x{got:04x}"

    # While reset is held, a rising edge must not load the inputs.
    await RisingEdge(dut.clk_i)
    await FallingEdge(dut.clk_i)
    got = read_result(dut)
    assert got == 0, f"result_o loaded 0x{got:04x} while reset was active"


@cocotb.test()
async def test_corner_cases(dut):
    """Every operation, including the unused codes, on the corner operands."""
    await start_and_reset(dut)
    vectors = [(a, b, op) for op in OP_NAMES for a, b in CORNER_OPERANDS]
    await run_vectors(dut, vectors)


@cocotb.test()
async def test_random(dut):
    """Random operands and op codes, one per cycle.

    cocotb seeds `random` and prints the seed at start-up, so a failing run
    can be repeated with COCOTB_RANDOM_SEED=<seed>.
    """
    await start_and_reset(dut)
    vectors = [
        (random.randrange(1 << 16), random.randrange(1 << 16), random.randrange(8))
        for _ in range(N_RANDOM)
    ]
    await run_vectors(dut, vectors)
