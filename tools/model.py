"""Cycle-accurate reference model of the whole chip, pins in and pins out.

Written from docs/isa.md, not from the Verilog, so the lockstep test compares
two readings of the spec. One step() call is one rising clock edge.
"""
from isa import DST, SRC

D = DST
S = {v: k for k, v in SRC.items()}


class Model:
    def __init__(self, depth=64):
        self.depth = depth
        self.mem = [0] * depth
        self.coverage = set()       # (guard, taken, dst, src-kind)
        self.reset()

    def reset(self):
        self.sync = [(0, 0), (0, 0)]        # two flops on every input
        self.ck_q = self.nbits = self.shift_in = 0
        self.run = False
        self.pc = 0
        self.clear_units()

    def clear_units(self):
        self.sh = self.cnt = self.sel = self.flag = 0
        self.scr = [0, 0]
        self.out = self.uio = self.oe = self.pinsel = 0
        self.div = self.psc = 0
        self.oneshot = False
        self.left = None                    # clocks to next tick, None = stopped
        self.pend = False

    def pins(self):
        return self.out, self.uio & 0x7F, self.oe & 0x7F

    # -- core ---------------------------------------------------------------
    def sampled(self, ui, uio):
        s = self.sel
        if s < 8:
            return ui >> s & 1
        if s < 16:
            return uio >> (s - 8) & 1
        return {18: self.flag, 19: self.sh >> 7}.get(s, 0)

    def read(self, port, inv, ui, uio):
        name = S.get(port, "ZERO")
        one_bit = {"SH_LSB": self.sh & 1, "SH_MSB": self.sh >> 7,
                   "SEL": self.sampled(ui, uio)}
        if name in one_bit:
            return one_bit[name] ^ inv
        v = {"SH_BYTE": self.sh, "CNT": self.cnt, "IN": ui, "UIO_IN": uio,
             "SCR0": self.scr[0], "SCR1": self.scr[1]}.get(name, 0)
        return v ^ 0xFF if inv else v

    def restart_timer(self):
        self.left = (self.div + 1) << self.psc
        self.pend = False

    def execute(self, ui, uio):
        ins = self.mem[self.pc]
        tick_now = self.left == 1
        avail = self.pend or tick_now

        if ins >> 15:
            g, dst, v, kind = 0, ins >> 10 & 31, ins & 0x3FF, "L"
        else:
            g, dst = ins >> 12 & 7, ins >> 7 & 31
            if ins >> 6 & 1:
                v, kind = ins & 63, "imm"
            else:
                v = self.read(ins & 31, ins >> 5 & 1, ui, uio)
                kind = ("~" if ins >> 5 & 1 else "") + S.get(ins & 31, "reserved")
        s = self.sampled(ui, uio)
        ok = [True, self.cnt != 0, self.cnt == 0, avail,
              self.sh & 1 == 1, self.sh & 1 == 0, s == 1, s == 0][g]
        self.coverage.add((g, bool(ok), dst, kind))

        waiting = ok and dst == D["TMR_WAIT"]
        stall = waiting and not avail
        used = ok and g == 3 or waiting and avail

        # timer advances
        if self.left is not None:
            if tick_now:
                self.left = None if self.oneshot else (self.div + 1) << self.psc
            else:
                self.left -= 1
        self.pend = (self.pend and tick_now) if used else avail

        if not stall:
            self.pc = (self.pc + 1) % self.depth
        if ok and not stall:
            self.write(dst, v)

    def write(self, dst, v):
        b, bit = v & 0xFF, v & 1
        if dst == D["PC"]:
            self.pc = v % self.depth
        elif dst == D["TMR_DIV"]:
            self.div = v
            self.restart_timer()
        elif dst == D["TMR_CTL"]:
            self.psc, self.oneshot = v & 7, bool(v & 8)
            self.restart_timer()
        elif dst == D["SH_LOAD"]:
            self.sh = b
        elif dst == D["SH_SHL"]:
            self.sh = (self.sh << 1 | bit) & 0xFF
        elif dst == D["SH_SHR"]:
            self.sh = self.sh >> 1 | bit << 7
        elif dst == D["CNT_SET"]:
            self.cnt = b
        elif dst == D["CNT_DEC"]:
            self.cnt = (self.cnt - 1) & 0xFF
        elif D["OUT"] <= dst <= D["OE_CLR"]:
            reg = ("out", "uio", "oe")[(dst - D["OUT"]) // 3]
            old = getattr(self, reg)
            setattr(self, reg, (b, old | b, old & ~b)[(dst - D["OUT"]) % 3])
        elif dst == D["SEL"]:
            self.sel = v & 31
        elif dst in (D["SCR0"], D["SCR1"]):
            self.scr[dst - D["SCR0"]] = b
        elif dst == D["FLAG"]:
            self.flag = bit
        elif dst == D["PINSEL"]:
            self.pinsel = v & 63
        elif dst == D["OUT_BIT"]:
            n = self.pinsel & 7
            self.out = self.out & ~(1 << n) | bit << n
        elif dst == D["OE_BIT"]:
            n = self.pinsel >> 3
            self.oe = self.oe & ~(1 << n) | bit << n

    # -- one rising clock edge ----------------------------------------------
    def step(self, ui_in, uio_in):
        ui, uio = self.sync[1]
        self.sync = [(ui_in, uio_in), self.sync[0]]
        data, ck, en = ui & 1, ui >> 1 & 1, ui >> 2 & 1
        rise = ck and not self.ck_q
        self.ck_q = ck

        was_running = self.run
        if was_running:
            self.execute(ui & 0xF8, uio)

        if not en:
            self.nbits = 0
        elif rise:
            self.shift_in = (self.shift_in << 1 | data) & 0xFFFFFFFF
            self.nbits += 1
            if self.nbits == 32:
                self.nbits = 0
                self.command(self.shift_in, was_running)

    def command(self, f, running):
        cmd, addr, d = f >> 30, f >> 16 & 0x3FF, f & 0xFFFF
        if cmd == 0 and not running and addr < self.depth:
            self.mem[addr] = d
        elif cmd == 3:
            self.run = bool(d & 1)
            if d & 2:
                self.pc = 0
            if d & 4:
                self.clear_units()
