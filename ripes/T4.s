.text
    addi x1, x0, 14
    addi x2, x0, 3
    sub  x3, x1, x2
    andi x3, x3, 255
    beq  x3, x1, poison1
    add  x3, x3, x2
    andi x3, x3, 255
    beq  x3, x1, logic
    addi x3, x0, 99
logic:
    and  x2, x1, x2
    or   x2, x2, x3
    jal  x0, done
poison1:
    addi x1, x0, 99
done:
    addi x17, x0, 10
    ecall
