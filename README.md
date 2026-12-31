# Move-Only Protocol Emulator

A reprogrammable protocol chip for Tiny Tapeout (IHP CMOS5L). Its only instruction is a
guarded `mov`. Timer, counter, shift register, sampler and GPIO hang off numbered ports.

- [docs/isa.md](docs/isa.md): instruction set, timing rules, loader frames, change log
- [docs/plan.md](docs/plan.md): status and schedule
- [docs/ai_usage.md](docs/ai_usage.md): AI disclosure

| File | Contents |
|---|---|
| `src/project.v` | pins, input synchronisers, wiring |
| `src/loader.v` | serial loader, run/halt |
| `src/prog_mem.v` | 64 x 16 program memory |
| `src/core.v` | PC, decoder, guards, source mux, stall |
| `src/timer.v` `counter.v` `shift_reg.v` `gpio.v` | functional units |
| `tools/asm.py` | assembler |
| `tools/model.py` | cycle-accurate Python model |
| `examples/` | blink, UART TX, SPI mode 0, I2C write |

## Pins

| Pin | Use | Fixed in hardware? |
|---|---|---|
| `ui[0]` `ui[1]` `ui[2]` | `LD_DATA`, `LD_CLK`, `LD_EN` | yes |
| `ui[3]` | UART RX | no |
| `ui[4]` | SPI MISO | no |
| `ui[7:5]` | general inputs | no |
| `uo[0]` `uo[1]` `uo[2]` `uo[3]` | SPI MOSI, SCK, CS0_n, CS1_n | no |
| `uo[4]` | UART TX | no |
| `uo[5]` | general output, scope trigger | no |
| `uo[7:6]` | general outputs, slow signals | no |
| `uio[2]` `uio[3]` | I2C SCL, SDA (open drain) | no |
| `uio[0]` `uio[1]` `uio[6:4]` | general I/O | no |
| `uio[7]` | reserved for `LD_DOUT`, held as an input | yes |

Guarded immediates are 6 bits wide, so they reach pins 0 to 5 only. Keep timing-critical
signals there.

## Run the tests

Needs Icarus Verilog, Make and Python 3.11 or newer.

```sh
pip install -r test/requirements.txt
python test/unit/run_units.py            # each module alone
python -m pytest test/unit/test_asm.py   # assembler
cd test && make -B                       # whole chip
```

`make -B LOCKSTEP=200 SEED=1` runs a longer random comparison of the chip with the Python
model. `make -B GATES=yes` uses `test/gate_level_netlist.v` and needs `PDK_ROOT`.

On Windows, if Make cannot find its tools:

```powershell
$env:PATH = "C:\iverilog\bin;C:\Program Files\Git\usr\bin;$env:PATH"
make SHELL='C:/Program Files/Git/bin/bash.exe' PYTHON_BIN=python -B
```

View waveforms with `gtkwave tb.fst tb.gtkw`.
