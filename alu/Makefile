# Usage:
#   make sim   [SIM=icarus|verilator]   run the cocotb testbench in batch mode
#   make waves [SIM=icarus|verilator]   run with waveform dump and open it in Surfer
#                                       (WAVE_VIEWER=gtkwave to use GTKWave instead)
#   make clean

SIM ?= icarus
WAVE_VIEWER ?= surfer
TOPLEVEL_LANG = verilog

VERILOG_SOURCES = $(CURDIR)/rtl/alu.sv
COCOTB_TOPLEVEL = alu
COCOTB_TEST_MODULES = test_alu

# cocotb lives in the local virtual environment. macOS make 3.81 does not pass
# exported variables to $(shell), so the PATH is also put into SHELL.
VENV = $(CURDIR)/.venv
export PATH       := $(VENV)/bin:$(PATH)
SHELL             := env PATH=$(PATH) /bin/bash
export PYTHONPATH := $(CURDIR)/tb:$(PYTHONPATH)

# one build directory per simulator, so switching SIM does not need a clean
SIM_BUILD = sim_build_$(SIM)

ifeq ($(SIM),verilator)
  EXTRA_ARGS += -Wno-fatal
  # on my Mac the Xcode linker is older than the SDK of the Command Line Tools
  ifneq ($(wildcard /Library/Developer/CommandLineTools/usr/bin/ld),)
    export DEVELOPER_DIR := /Library/Developer/CommandLineTools
  endif
  WAVE_FILE   = dump.vcd
  WAVE_FLAGS  = VERILATOR_TRACE=1
else
  WAVE_FILE   = $(SIM_BUILD)/$(COCOTB_TOPLEVEL).fst
  WAVE_FLAGS  = WAVES=1
endif

include $(shell cocotb-config --makefiles)/Makefile.sim

.PHONY: waves
waves:
	rm -rf $(SIM_BUILD)
	$(MAKE) sim SIM=$(SIM) $(WAVE_FLAGS)
	$(WAVE_VIEWER) $(WAVE_FILE) &

clean::
	rm -rf sim_build_* results.xml dump.vcd __pycache__ tb/__pycache__
