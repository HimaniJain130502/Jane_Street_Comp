.equ TX, 4
.equ DIV, 434-1
    mov  OUT_SET, #1<<TX     ; idle high
    mov  PINSEL, #TX
    mov  TMR_DIV, #DIV
    mov  SCR0, #0x55
    mov  SCR1, #0x4B
next:
    mov SH_LOAD, SCR0
    mov  SCR0, SCR1          ; swap the two characters for next time
    mov  SCR1, SH_BYTE
    mov  CNT_SET, #8
    wait
    mov  OUT_CLR, #1<<TX     ; start bit
bit:
    wait
    mov  OUT_BIT, SH_LSB     ; LSB first
    mov  SH_SHR, #0
    mov  CNT_DEC, #0
    if   nz jmp bit
    wait
    mov  OUT_SET, #1<<TX     ; stop bit
    jmp  next