.equ SCL, 1<<2
.equ SDA, 1<<3
    mov  UIO, #0
    mov  PINSEL, #3<<3       ; OE_BIT acts on uio[3] = SDA
    mov  TMR_DIV, #250-1     ; half an SCL period
    mov  SCR0, #0xA0         ; address + W
    mov  SCR1, #0x3C         ; data
    mov  FLAG, #0            ; flag = second byte is being sent
    wait
    mov  OE_SET, #SDA        ; START: SDA falls while SCL is high
    wait
    mov  OE_SET, #SCL
    mov  SH_LOAD, SCR0
byte:
    mov  CNT_SET, #8
bit:
    mov  OE_BIT, ~SH_MSB     ; pull low for 0, release for 1
    mov  SEL, #8+2           ; watch SCL
    wait
    mov  OE_CLR, #SCL
    if   s0 jmp high          ; clock stretching: wait until SCL really rose
    mov  TMR_DIV, #250-1     ; full high time from here
    mov  SH_SHL, #0
    wait
    mov  OE_SET, #SCL
    mov  CNT_DEC, #0
    if   nz jmp bit
    mov  OE_CLR, #SDA        ; release SDA for the ACK slot
    wait
    mov  OE_CLR, #SCL
ahigh:
    if   s0 jmp ahigh
    mov  TMR_DIV, #250-1
    wait
    mov  SEL, #8+3           ; read SDA just before SCL falls
    if   s1 mov OUT_SET, #1<<5
    mov  OE_SET, #SCL
    mov  SEL, #18            ; flag
    if   s1 jmp stop
    mov  FLAG, #1
    mov  SH_LOAD, SCR1
    jmp  byte
stop:
    mov  OE_SET, #SDA
    mov  SEL, #8+2
    wait
    mov  OE_CLR, #SCL
shigh:
    if   s0 jmp shigh         ; the target may stretch here too
    mov  TMR_DIV, #250-1
    wait
    mov  OE_CLR, #SDA        ; STOP: SDA rises while SCL is high
done:
    jmp  done