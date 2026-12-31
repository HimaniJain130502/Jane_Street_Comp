"""Pin-level helpers shared by the tests. Nothing here looks inside the design,
so every test also runs on the gate-level netlist."""
import sys
from pathlib import Path

from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from asm import assemble                                          # noqa: E402
from isa import CMD_CTL, CMD_WRITE, START, frame, program_frames   # noqa: E402

CLK_NS = 20                                # 50 MHz
LD_DATA, LD_CLK, LD_EN = 1, 2, 4           # ui_in masks


class Chip:
    """Inputs change on the falling clock edge, so there are no races."""

    def __init__(self, dut):
        self.dut = dut
        self.ui = 0

    async def reset(self):
        d = self.dut
        Clock(d.clk, CLK_NS, unit="ns").start()
        d.ena.value, d.ui_in.value, d.uio_in.value, d.rst_n.value = 1, 0, 0, 0
        await ClockCycles(d.clk, 5)
        await FallingEdge(d.clk)
        d.rst_n.value = 1
        await self.clocks(4)

    async def clocks(self, n=1):
        for _ in range(n):
            await FallingEdge(self.dut.clk)

    def set_ui(self, mask, on):
        self.ui = self.ui | mask if on else self.ui & ~mask
        self.dut.ui_in.value = self.ui

    async def send_bits(self, value, nbits=32, half=2):
        for i in reversed(range(nbits)):
            self.set_ui(LD_DATA, value >> i & 1)
            await self.clocks(half)
            self.set_ui(LD_CLK, True)
            await self.clocks(half)
            self.set_ui(LD_CLK, False)

    async def send(self, *frames, half=2):
        self.set_ui(LD_EN, True)
        await self.clocks(half)
        for f in frames:
            await self.send_bits(f, half=half)
        await self.clocks(half)
        self.set_ui(LD_EN, False)
        await self.clocks(4)

    async def load(self, source, half=2):
        words = assemble(source) if isinstance(source, str) else source
        await self.send(*program_frames(words), half=half)

    async def load_example(self, name):
        await self.load((ROOT / "examples" / name).read_text(encoding="utf-8"))

    @property
    def uo(self):
        return int(self.dut.uo_out.value)

    @property
    def uio(self):
        return int(self.dut.uio_out.value)

    @property
    def oe(self):
        return int(self.dut.uio_oe.value)

    async def wait_uo(self, bit, level, limit=20000):
        """Clocks until uo_out[bit] == level."""
        for n in range(limit):
            if self.uo >> bit & 1 == level:
                return n
            await self.clocks()
        raise AssertionError(f"uo_out[{bit}] never became {level}")
