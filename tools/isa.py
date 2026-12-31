"""ISA v0.2 tables shared by asm.py and model.py. docs/isa.md is the spec."""

GUARDS = {"always": 0, "nz": 1, "z": 2, "tick": 3, "b1": 4, "b0": 5, "s1": 6, "s0": 7}

DST = {
    "NULL": 0, "PC": 1, "TMR_DIV": 2, "TMR_WAIT": 3, "TMR_CTL": 4,
    "SH_LOAD": 5, "SH_SHL": 6, "SH_SHR": 7, "CNT_SET": 8, "CNT_DEC": 9,
    "OUT": 10, "OUT_SET": 11, "OUT_CLR": 12,
    "UIO": 13, "UIO_SET": 14, "UIO_CLR": 15,
    "OE": 16, "OE_SET": 17, "OE_CLR": 18, "SEL": 19,
    "HOST_TX": 20, "SCR0": 21, "SCR1": 22, "FLAG": 23,
    "CRC_INIT": 24, "CRC_FEED": 25,
    "PINSEL": 26, "OUT_BIT": 27, "OE_BIT": 28,
}

SRC = {
    "ZERO": 0, "SH_LSB": 1, "SH_MSB": 2, "SH_BYTE": 3, "CNT": 4, "SEL": 5,
    "IN": 6, "UIO_IN": 7, "HOST_RX": 8, "HOST_STAT": 9, "SCR0": 10,
    "SCR1": 11, "CRC_RES": 12,
}

# Ports in the tables that have no hardware until a later week.
NOT_BUILT_DST = {"HOST_TX", "CRC_INIT", "CRC_FEED"}
NOT_BUILT_SRC = {"HOST_RX", "HOST_STAT", "CRC_RES"}

CMD_WRITE, CMD_CTL = 0, 3
RUN, PC_CLR, UNIT_CLR = 1, 2, 4
HALT = 0
START = RUN | PC_CLR | UNIT_CLR     # clean start from address 0


def frame(cmd, addr=0, data=0):
    """One 32-bit loader frame, sent MSB first."""
    if not (0 <= cmd < 4 and 0 <= addr < 1024 and 0 <= data < 65536):
        raise ValueError("loader frame field out of range")
    return cmd << 30 | addr << 16 | data


def program_frames(words, depth=64):
    """Halt, write the whole memory (padded with NOP), then start cleanly."""
    if len(words) > depth:
        raise ValueError(f"program is {len(words)} words, memory is {depth}")
    padded = list(words) + [0] * (depth - len(words))
    return ([frame(CMD_CTL, data=HALT)]
            + [frame(CMD_WRITE, a, w) for a, w in enumerate(padded)]
            + [frame(CMD_CTL, data=START)])
