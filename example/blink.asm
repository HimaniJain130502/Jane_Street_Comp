; Week 2 (aaa) first program: square wave on uo[5] (GPO / scope trigger).
; Half period is exactly 100 clocks: 250 kHz at 50 MHz.
        mov TMR_DIV, #99
loop:   wait
        mov OUT_SET, #1<<5
        wait
        mov OUT_CLR, #1<<5
        jmp loop
