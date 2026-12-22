.text
    addi x1, x0, 6
    addi x2, x0, 7
    addi x3, x0, 0
loop:
    beq  x2, x0, done
    add  x3, x3, x1
    andi x3, x3, 255
    addi x2, x2, -1
    andi x2, x2, 255
    jal  x0, loop
done:
    addi x17, x0, 10
    ecall
