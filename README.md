# Cocotb testbench: Move-Only Protocol Emulator

This directory contains the cocotb testbench for `tt_um_protocol_emulator`,
the reprogrammable MOVE-only protocol core described in the project
architecture. The testbench drives the Tiny Tapeout pins, loads a 16-bit
instruction program through the boot loader, and checks the resulting GPIO
behaviour.

The architecture uses a 64-word x 16-bit program memory, one 16-bit MOVE
instruction format, guard-predicated execution, and functional-unit ports
instead of a conventional register file.

## Architecture and loader pin map

| Pin | Loader function | Runtime function |
|-----|-----------------|------------------|
| `ui_in[0]` | `load_data` | `GPIO.in[0]` |
| `ui_in[1]` | `load_clk` | `GPIO.in[1]` |
| `ui_in[2]` | `load_en` | `GPIO.in[2]` |
| `ui_in[3]` | unused | `GPIO.in[3]`, suggested UART RX |
| `ui_in[4]` | unused | `GPIO.in[4]`, suggested SPI MISO |
| `ui_in[5]` | unused | `GPIO.in[5]`, suggested I2C SDA |
| `ui_in[6]` | unused | `GPIO.in[6]`, suggested I2C SCL |
| `ui_in[7]` | unused | `GPIO.in[7]` / edge-detect input |
| `uo_out[7:0]` | unused | `GPIO.out[7:0]` |
| `uio[7:0]` | unused | GPIO output, output-enable, or input |

The loader is active while `ui_in[2]` (`load_en`) is high. The core is held
at program address zero while loading. Instructions are shifted into
`ui_in[0]` (`load_data`) MSB-first, with a rising edge on `ui_in[1]`
(`load_clk`) for every bit. Each completed 16-bit word is written to the next
program-memory address. A falling edge on `load_en` releases the core and
starts execution from address zero.

## Instruction format used by the tests

Format M is a 16-bit MOVE with an optional guard:

```text
[15]      = 0
[14:12]   = guard
[11:7]    = destination port
[6]       = 1 for immediate
[5:0]     = immediate value
```

The test program uses destination port `0x0D`, `GPIO.out`:

```text
0x06FF  # GPIO.out <- 0x3F
0x0680  # GPIO.out <- 0x00
```

This is currently a Week 1 RTL subset. The boot loader, 64-word program
memory, current program counter, GPIO output, and test encodings are modeled;
the complete timer, shift, counter, edge, host-FIFO, and guard/port
implementations remain work in progress.

## Prerequisites

Install Python 3.12 or newer, Icarus Verilog, Make, cocotb, and pytest.

On Windows PowerShell:

```powershell
winget install --exact --id ezwinports.make
winget install --exact --id Icarus.Verilog
py -m pip install -r requirements.txt
```

Restart the terminal after installation so the updated `PATH` is available.
Open Git Bash if Make reports a missing Unix shell command.

## Run the RTL simulation

From the repository root:

```powershell
cd test
make -B
```

On Windows, if Make cannot find `bash`, `python`, or the Icarus Verilog tools,
run the test with the same explicit environment used by cocotb:

```powershell
$env:PATH = "C:\iverilog\bin;C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python312;C:\Users\$env:USERNAME\AppData\Local\Programs\Python\Python312\Scripts;C:\Program Files\Git\usr\bin;$env:PATH"
make SHELL='C:/Program Files/Git/bin/bash.exe' PYTHON_BIN=python -B
```

The Makefile includes `../src/project.v`, `../src/prog_mem.v`, and `tb.v`.
RTL build output is written to `sim_build/rtl/`; test results are written to
`results.xml`.

## Run a gate-level simulation

Harden the design first, then copy the final Verilog netlist to:

```text
test/gate_level_netlist.v
```

Set `PDK_ROOT` when required for the IHP standard-cell models, then run:

```sh
make -B GATES=yes
```

Gate-level build output is written to `sim_build/gl/`.

## Waveforms

The default simulation writes an FST waveform:

```text
test/tb.fst
```

View it with GTKWave:

```sh
gtkwave tb.fst tb.gtkw
```

Or view it with Surfer:

```sh
surfer tb.fst
```

For a VCD waveform instead of FST, update `tb.v` to use
`$dumpfile("tb.vcd")`, and run:

```sh
make -B FST=
```

This generates `tb.vcd` instead of `tb.fst`.
