# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

LOAD_DATA = 0
LOAD_CLK  = 1
LOAD_EN   = 2


def logic_to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


async def pulse_load_clk(dut, cycles_low=1):
    ui = logic_to_int(dut.ui_in.value)
    dut.ui_in.value = ui & ~(1 << LOAD_CLK) & 0xFF
    await ClockCycles(dut.clk, cycles_low)
    ui = logic_to_int(dut.ui_in.value)
    dut.ui_in.value = (ui | (1 << LOAD_CLK)) & 0xFF
    await ClockCycles(dut.clk, 1)
    ui = logic_to_int(dut.ui_in.value)
    dut.ui_in.value = ui & ~(1 << LOAD_CLK) & 0xFF
    await ClockCycles(dut.clk, 1)


async def shift_frame(dut, frame: int):
    for bit in range(31, -1, -1):
        value = (frame >> bit) & 1
        ui = logic_to_int(dut.ui_in.value)
        ui = (ui & ~(1 << LOAD_DATA) & ~(1 << LOAD_CLK)) | (value << LOAD_DATA)
        dut.ui_in.value = ui & 0xFF
        await ClockCycles(dut.clk, 2)

        dut.ui_in.value = (ui | (1 << LOAD_CLK)) & 0xFF
        await ClockCycles(dut.clk, 2)


async def load_program(dut, words):
    dut.ui_in.value = 1 << LOAD_EN
    await ClockCycles(dut.clk, 2)

    # halt, write all 64 words, then run from address 0
    frames = [0xC0000000]
    padded = words + [0] * (64 - len(words))
    frames += [(addr << 16) | word for addr, word in enumerate(padded)]
    frames += [0xC0000007]
    for f in frames:
        await shift_frame(dut, f)

    dut.ui_in.value = 0


@cocotb.test()
async def test_load_and_run(dut):
    """Load a minimal program and verify uo_out follows the loaded instructions."""
    dut._log.info("Start")

    clock = Clock(dut.clk, 20, unit="ns")
    cocotb.start_soon(clock.start())

    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)

    prog = [
        0x057F,  # mov OUT, 0x3F
        0x0540,  # mov OUT, 0
    ]

    await load_program(dut, prog)

    try:
        dut._log.info(f"mem0={dut.user_project.u_mem.mem[0].value}")
        dut._log.info(f"mem1={dut.user_project.u_mem.mem[1].value}")
    except Exception as e:
        dut._log.info(f"peek failed: {e}")

    seen = []
    for _ in range(140):  # two passes through the 64-word memory
        await ClockCycles(dut.clk, 1)
        value = logic_to_int(dut.uo_out.value)
        if not seen or seen[-1] != value:
            seen.append(value)
            dut._log.info(f"uo_out = {value:#04x}")

    dut._log.info(f"uo_out sequence: {[hex(v) for v in seen]}")
    assert 0x3F in seen, f"never saw 0x3f, saw {[hex(v) for v in seen]}"
    assert seen[-1] == 0x00, f"expected to end at 0x00, got {hex(seen[-1])}"


@cocotb.test()
async def test_environment_smoke(dut):
    clock = Clock(dut.clk, 20, unit="ns")
    cocotb.start_soon(clock.start())

    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)

    dut.ui_in.value = 0xA5
    dut.uio_in.value = 0x5A
    await ClockCycles(dut.clk, 2)

    dut._log.info(f"smoke: uo_out={logic_to_int(dut.uo_out.value):#04x} "
                  f"uio_out={logic_to_int(dut.uio_out.value):#04x} "
                  f"uio_oe={logic_to_int(dut.uio_oe.value):#04x}")
