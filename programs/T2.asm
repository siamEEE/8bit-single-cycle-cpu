; Multiply 6 by 7 using repeated addition
ADDI R1, R0, 6
ADDI R2, R0, 7
ADDI R3, R0, 0
loop: BEQ R2, R0, done
ADD R3, R3, R1
ADDI R2, R2, -1
J loop
done: HALT
