; SPI master, mode 0, MSB first, full duplex, 1.25 MHz SCK at 50 MHz.
; MOSI uo[0], SCK uo[1], CS_n uo[2], MISO ui[4].
; Sends 0xA6 once, then shows the received byte on uio[6:0].
.equ MOSI, 0
.equ SCK, 1<<1
.equ CS,  1<<2
        mov OUT, #CS            ; deselected, SCK low
        mov UIO, #0
        mov OE, #0x7F
        mov PINSEL, #MOSI
        mov SEL, #4             ; sample MISO
        mov SH_LOAD, #0xA6
        mov CNT_SET, #8
        mov TMR_DIV, #19        ; half period 20 clocks
        wait
        mov OUT_CLR, #CS
bit:    mov OUT_BIT, SH_MSB     ; change data while SCK is low
        wait
        mov OUT_SET, #SCK       ; rising edge: both sides sample
        mov SH_SHL, SEL         ; MISO in at the bottom, next MOSI bit to the top
        wait
        mov OUT_CLR, #SCK
        mov CNT_DEC, #0
        if nz jmp bit
        wait
        mov OUT_SET, #CS
        mov UIO, SH_BYTE
done:   jmp done
