# 16-bit ALU with a cocotb testbench

My solution to question 2 of the AION exercise: a 16-bit ALU in SystemVerilog with registered output, cocotb testbench & Makefile to run everything.

## Files

```
rtl/alu.sv         the ALU
tb/test_alu.py     the cocotb testbench
Makefile           make sim, make waves, make clean
requirements.txt   Python packages (cocotb)
```

## Design choices

- Asynchronous reset, active low. The output goes to zero right away when `rst_ni` is set to 0 without waiting for clock.
- Op codes `110` and `111` are unused. To always have defined outputs I chose zero for them.
- In ADD, SUB & MUL only the lower 16 bits of result are kept. Carry, borrow & upper half of product are lost like in the spec. Since operands and results are all 16-bits wide in SystemVerilog, expressions evaluated on 16-bit operands automatically lose carries, borrows & products' upper halves.

## Requirements

Both simulators are supported. I tested the flow on macOS with these versions:

- Icarus Verilog 13.0 and Verilator 5.052
- Python 3.14 with cocotb 2.1 (the testbench uses the cocotb 2.x syntax, so cocotb 1.x does not work)
- Surfer 0.7 to look at the waveforms (GTKWave also works, see below)

To install cocotb in a virtual environment inside this folder:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

The Makefile uses `.venv` if it exists, if not it uses the cocotb of the system, so `cocotb-config` must be in the PATH.

## How to run

```
make sim SIM=icarus       # run the testbench in batch mode with Icarus (default)
make sim SIM=verilator    # same with Verilator
make waves                # run with waveform dump and open the result in Surfer
make waves SIM=verilator WAVE_VIEWER=gtkwave
make clean
```

All simulators use their own build folders (`sim_build_icarus` & `sim_build_verilator`) therefore switching between them does not require cleaning. `make waves` cleans the build before making waveforms. Old builds will not be able to dump waveform files because they were compiled without enabling that option. The waveform is `sim_build_icarus/alu.fst` with Icarus and `dump.vcd` with Verilator.

## Testbench

There are 3 tests, all of which pass on both simulators.

- `test_reset` first loads 0xFFFF into the output, then asserts the reset signal in the middle of a clock cycle and verifies that the output is zero within 1 nanosecond after the assertion, prior to the next rising edge, thus verifying that the reset is an asynchronous input. Finally `test_reset` verifies that if there is a rising edge while the reset is asserted the inputs do not get loaded.
- `test_corner_cases` runs each of the 8 operation codes through a list of operands that will cause a carry out, borrow, sign overflow or loss of top bits (0x0000, 0xFFFF, 0x7FFF + 1, 0 - 1, 0x0100 * 0x0100 etc.).
- `test_random` runs 5000 combinations of randomly generated operand and operation code pairs once per clock cycle.

Each of the input signals is toggled during the negative going transition of the system clock and the output signal is also read upon the negative going transition, while the register samples upon the positive going transition in between. As such, when we read the output upon a negative going transition, we are reading the state that was set by the inputs that were being applied to the circuitry on the previous cycle. This is how the test bench has implemented the one cycle delay of the registered output. Following application of new inputs to the DUT, the test bench also delays for 1 ns and verifies that the outputs have not changed yet. Without this verification, a pure combinational implementation of an ALU would also pass.

Values used to validate the results from each of these tests are obtained from a Python model of the ALU. In Python, ints do not have a fixed length, therefore to match the 16-bit results that come from hardware (i.e., ADD/SUB/MUL) we mask the Python result with `& 0xFFFF`. For example: 3 - 5 gives 0xFFFE.

When there is a mismatch the test will stop at the first one and print out the operation, the operands, the output and what was expected:

```
AssertionError: SUB a=0xffff b=0x0001: result_o=0x0002, expected 0xfffe
```

Since cocotb prints out the random seed at startup, any failed random run can be reproduced by using the same seed again (`COCOTB_RANDOM_SEED=<seed> make sim`).
