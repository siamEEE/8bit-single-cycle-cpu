.text
    addi x1, x0, 60
    addi x2, x0, 15
    and  x3, x1, x2
    sub  x1, x1, x2
    andi x1, x1, 255
    or   x3, x3, x1
done:
    addi x17, x0, 10
    ecall
