## How it works

A small processor with one instruction: a guarded move from a source port to a
destination port. Timer, counter, shift register, pin sampler and GPIO sit on those ports
and do the work. A program of up to 64 sixteen-bit words turns the chip into a UART, SPI
or I2C interface. A different program makes it something else, with no change to the chip.

Every instruction takes one clock. `TMR_WAIT` stalls until the next timer tick, so pin
edges land on exact clock counts.

The program is loaded over three pins with 32-bit frames that any SPI mode 0 controller
can send. After reset the core is halted until the host sends RUN. The instruction set,
port numbers and frame format are in [isa.md](isa.md).

## How to test

1. Clock the design at 50 MHz and pulse `rst_n`.
2. Make the loader frames: `python tools/asm.py examples/blink.asm --frames -o blink.txt`
3. Send each 32-bit word MSB first on `ui[0]`, with a rising edge on `ui[1]` per bit and
   `ui[2]` high throughout. Keep the bit clock at or below 12.5 MHz.
4. `uo[5]` toggles at 250 kHz.

`uart_tx.asm` sends "UK" repeatedly at 115200 baud on `uo[4]`.

## External hardware

None for blink and UART. I2C needs pull-up resistors to 3.3 V on `uio[2]` and `uio[3]`.
