; Exercise every instruction, taken/not-taken branches and jump
ADDI R1, R0, 14
ADDI R2, R0, 3
SUB R3, R1, R2
BEQ R3, R1, poison1
ADD R3, R3, R2
BEQ R3, R1, logic
ADDI R3, R0, 99
logic: AND R2, R1, R2
OR R2, R2, R3
J done
poison1: ADDI R1, R0, 99
done: HALT
