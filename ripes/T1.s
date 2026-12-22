# RV32I equivalent. x1/x2/x3 correspond to R1/R2/R3.
.text
    addi x2, x0, 0  # Ripes initializes sp (x2) nonzero
    addi x1, x0, 5
    addi x3, x0, 0
loop:
    beq  x1, x0, done
    add  x3, x3, x1
    andi x3, x3, 255
    addi x1, x1, -1
    andi x1, x1, 255
    jal  x0, loop
done:
    addi x17, x0, 10
    ecall
