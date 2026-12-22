; Logic and subtraction
ADDI R1, R0, 0x3C
ADDI R2, R0, 0x0F
AND R3, R1, R2
SUB R1, R1, R2
OR R3, R3, R1
HALT
