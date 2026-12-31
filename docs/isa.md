# Instruction set, v0.2

One instruction: `[if GUARD] mov DST, SRC`. It takes one clock, except `TMR_WAIT`.
Reads see the state at the start of the clock and writes land at the end.

## Formats

| Format | Bits | Use |
|---|---|---|
| M | `0 ggg ddddd 1 iiiiii` | guarded move of a 6-bit immediate, 0 to 63 |
| M | `0 ggg ddddd 0 n sssss` | guarded move from source port `s`, inverted if `n` = 1 |
| L | `1 ddddd iiiiiiiiii` | unguarded move of a 10-bit immediate |

Only `PC` and `TMR_DIV` use all 10 bits. Other ports take the low bits.
`0x0000` is a NOP. Every 16-bit word is legal.

`~` on an 8-bit source inverts all 8 bits. On a one-bit source (`SH_LSB`, `SH_MSB`,
`SEL`) it flips bit 0 only, so the result is still 0 or 1. `~ZERO` is 0xFF.

## Guards

| # | Name | True when |
|---|---|---|
| 0 | `always` | always |
| 1 / 2 | `nz` / `z` | counter is not zero / is zero |
| 3 | `tick` | a timer tick is available. Testing it uses the tick up |
| 4 / 5 | `b1` / `b0` | shift register bit 0 is 1 / 0 |
| 6 / 7 | `s1` / `s0` | the sampled signal is 1 / 0 |

`SEL` chooses the sampled signal: 0-7 `ui_in`, 8-15 `uio_in`, 16-17 mailbox status
(week 3, reads 0), 18 `FLAG`, 19 `SH_MSB`. `ui_in[2:0]` always reads 0 to programs.

## Destination ports

| # | Name | Effect |
|---|---|---|
| 0 | `NULL` | nothing |
| 1 | `PC` | jump |
| 2 | `TMR_DIV` | set divider, start a fresh period, drop any pending tick |
| 3 | `TMR_WAIT` | stall until a tick is available, then use it up |
| 4 | `TMR_CTL` | `[2:0]` prescale, `[3]` one-shot, same restart as `TMR_DIV` |
| 5 | `SH_LOAD` | load shift register |
| 6 / 7 | `SH_SHL` / `SH_SHR` | shift left / right, bit 0 of the value enters |
| 8 / 9 | `CNT_SET` / `CNT_DEC` | set counter / subtract 1 (0 wraps to 255) |
| 10 / 11 / 12 | `OUT` / `OUT_SET` / `OUT_CLR` | write / set bits of / clear bits of `uo_out` |
| 13 / 14 / 15 | `UIO` / `UIO_SET` / `UIO_CLR` | same for `uio_out` |
| 16 / 17 / 18 | `OE` / `OE_SET` / `OE_CLR` | same for `uio_oe` |
| 19 | `SEL` | choose the sampled signal |
| 20 | `HOST_TX` | week 3, no effect yet |
| 21 / 22 | `SCR0` / `SCR1` | scratch registers |
| 23 | `FLAG` | one-bit flag |
| 24 / 25 | `CRC_INIT` / `CRC_FEED` | stretch, no effect yet |
| 26 | `PINSEL` | `[2:0]` picks a `uo` pin, `[5:3]` picks a `uio` pin |
| 27 | `OUT_BIT` | `uo_out[PINSEL[2:0]]` = bit 0, other pins untouched |
| 28 | `OE_BIT` | `uio_oe[PINSEL[5:3]]` = bit 0, other pins untouched |
| 29-31 | | reserved, no effect |

## Source ports

0 `ZERO`, 1 `SH_LSB`, 2 `SH_MSB`, 3 `SH_BYTE`, 4 `CNT`, 5 `SEL` (the sampled bit),
6 `IN`, 7 `UIO_IN`, 8 `HOST_RX`\*, 9 `HOST_STAT`\*, 10 `SCR0`, 11 `SCR1`, 12 `CRC_RES`\*.
Starred and unlisted ports read 0 for now.

## Timing rules

- Tick period = `(DIV + 1) << PRESCALE` clocks. The timer is stopped after reset until
  `TMR_DIV` or `TMR_CTL` is written. A wait before that never ends.
- One unused tick is remembered. Code between two waits may take up to a full period
  without moving the following edge. Beyond that, a tick is lost.
- A guard on `TMR_WAIT` is checked again on every stalled clock. If it turns false, the
  wait ends early. `if s1 wait` is therefore "wait for a tick or for the pin to fall".
- Input pins pass through two flip-flops, so a program sees them 2 clocks late.
- The PC wraps from the last word to word 0.
- Halting freezes PC, timer and pins. They carry on from there on RUN.

## Reset

`rst_n` clears everything except program memory, whose contents are undefined at power-up.
The core stays halted until the host sends RUN. All outputs are 0 and all `uio` pins are
inputs. UART TX and SPI CS idle high, so each program should set its idle levels first.

## Loader

Same wiring as SPI mode 0: MSB first, `LD_DATA` sampled on the rising edge of `LD_CLK`,
`LD_EN` high for the whole transfer. `LD_CLK` high and low must each last at least 2 core
clocks (12.5 MHz at most with a 50 MHz core).

| Bits | Field |
|---|---|
| 31:30 | command: 00 write word, 01 and 10 reserved for the mailbox, 11 control |
| 29:26 | 0 |
| 25:16 | address |
| 15:0 | data. For control: bit 0 run, bit 1 set PC to 0, bit 2 clear units and pins |

Frames may follow each other without dropping `LD_EN`. Dropping it discards a partial
frame. Writes are ignored while the core runs, so halt first. To load: control 0, write
the words, control 7.

## Change log

**v0.2**, against the v0.1 tables in the 6-week plan. No v0.1 port number moved.

| Change | Reason |
|---|---|
| Added `PINSEL`, `OUT_BIT`, `OE_BIT` (26-28) | v0.1 could only send a data bit with a set/clear pair of guarded moves, so 0 and 1 edges came one clock apart |
| `SEL` value 19 = `SH_MSB` | `B1`/`B0` test only the LSB, but SPI and I2C send MSB first |
| `~` flips only bit 0 of one-bit sources | `~SH_MSB` used to give 0xFE or 0xFF, useless for open-drain SDA |
| `TMR_WAIT` uses a remembered tick | otherwise work that overlaps a tick costs a whole extra bit period |
| Loader frame 24 to 32 bits | 10-bit address allows more than 64 words later without a new host tool |
| `LD_EN` no longer halts the core | a mailbox byte would have frozen the running protocol |
| Core starts halted | memory powers up random and would have driven the pins |
