# SPDX-License-Identifier: Apache-2.0
"""One directed test per module. Run with: python test/unit/run_units.py"""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge


async def start(dut, **inputs):
    Clock(dut.clk, 20, unit="ns").start()
    for name, v in inputs.items():
        getattr(dut, name).value = v
    dut.rst_n.value = 0
    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def pulse(dut, *names, wdata=0):
    """Hold the named strobes high for exactly one clock."""
    dut.wdata.value = wdata
    for n in names:
        getattr(dut, n).value = 1
    await FallingEdge(dut.clk)
    for n in names:
        getattr(dut, n).value = 0


@cocotb.test()
async def counter(dut):
    await start(dut, clr=0, set_we=0, dec=0, wdata=0)
    assert dut.zero.value == 1
    await pulse(dut, "set_we", wdata=3)
    for want in (2, 1, 0, 255):
        await pulse(dut, "dec")
        assert dut.count.value == want and dut.zero.value == (want == 0)
    await FallingEdge(dut.clk)
    assert dut.count.value == 255, "must hold with no strobe"
    await pulse(dut, "clr")
    assert dut.count.value == 0


@cocotb.test()
async def shift_reg(dut):
    await start(dut, clr=0, load=0, shl=0, shr=0, wdata=0)
    q = 0xA5
    await pulse(dut, "load", wdata=q)
    for _ in range(200):
        op, v = random.choice(["shl", "shr", "load"]), random.getrandbits(8)
        await pulse(dut, op, wdata=v)
        b = v & 1
        q = {"shl": (q << 1 | b) & 255, "shr": q >> 1 | b << 7, "load": v}[op]
        assert dut.q.value == q


@cocotb.test()
async def gpio(dut):
    strobes = [f"{r}_{o}" for r in ("out", "uio", "oe") for o in ("we", "set", "clr")]
    strobes += ["pinsel_we", "out_bit", "oe_bit"]
    await start(dut, clr=0, wdata=0, **{s: 0 for s in strobes})
    st, sel = {"out": 0, "uio": 0, "oe": 0}, 0
    for _ in range(600):
        s, v = random.choice(strobes), random.getrandbits(8)
        await pulse(dut, s, wdata=v)
        reg, op = s.split("_")
        if s == "pinsel_we":
            sel = v & 63
        elif op == "bit":
            n = sel & 7 if reg == "out" else sel >> 3
            st[reg] = st[reg] & ~(1 << n) | (v & 1) << n
        else:
            st[reg] = {"we": v, "set": st[reg] | v, "clr": st[reg] & ~v}[op]
        assert (dut.out.value, dut.uio.value, dut.oe.value) == tuple(st.values())


@cocotb.test()
async def timer(dut):
    await start(dut, clr=0, run=1, div_we=0, ctl_we=0, wdata=0, consume=0)

    async def ticks(n):
        """Clocks between ticks when every tick is used at once."""
        gaps, t = [], 0
        while len(gaps) < n:
            t += 1
            dut.consume.value = dut.avail.value
            if dut.avail.value == 1:
                gaps.append(t)
                t = 0
            await FallingEdge(dut.clk)
        dut.consume.value = 0
        return gaps

    assert dut.avail.value == 0, "stopped until first configured"
    for div, psc in ((0, 0), (1, 0), (433, 0), (4, 3), (1, 7)):
        await pulse(dut, "ctl_we", wdata=psc)
        await pulse(dut, "div_we", wdata=div)
        assert await ticks(4) == [(div + 1) << psc] * 4

    # A late wait still finds its tick, and the next one stays on the grid.
    await pulse(dut, "ctl_we", wdata=0)
    await pulse(dut, "div_we", wdata=9)
    for _ in range(14):
        await FallingEdge(dut.clk)
    assert await ticks(2) == [1, 5]

    # One-shot gives a single tick.
    await pulse(dut, "ctl_we", wdata=8)
    assert await ticks(1) == [10]
    for _ in range(50):
        assert dut.avail.value == 0
        await FallingEdge(dut.clk)


@cocotb.test()
async def loader(dut):
    await start(dut, ld_data=0, ld_clk=0, ld_en=0)
    writes = []

    async def send(word, n=32):
        for i in reversed(range(n)):
            for ck in (0, 0, 1, 1):
                dut.ld_data.value, dut.ld_clk.value = word >> i & 1, ck
                await FallingEdge(dut.clk)

    async def watch():                      # mem_we lasts one clock
        while True:
            await RisingEdge(dut.clk)
            if dut.mem_we.value == 1:
                writes.append((int(dut.mem_addr.value), int(dut.mem_data.value)))

    cocotb.start_soon(watch())
    dut.ld_en.value = 1
    await FallingEdge(dut.clk)
    await send(5 << 16 | 0xBEEF)
    await send(63 << 16 | 0x1234)
    await send(64 << 16 | 0xDEAD)           # out of range: dropped
    assert writes == [(5, 0xBEEF), (63, 0x1234)]
    await send(3 << 30 | 1)
    assert dut.run.value == 1
    await send(1 << 16 | 0xAAAA)            # running: dropped
    await send(3 << 30)
    assert dut.run.value == 0 and len(writes) == 2
    await send(0x1FFFF, n=17)               # partial frame thrown away
    dut.ld_en.value = 0
    await FallingEdge(dut.clk)
    dut.ld_en.value = 1
    await FallingEdge(dut.clk)
    await send(7 << 16 | 0x00FF)
    assert writes[2:] == [(7, 0x00FF)]
