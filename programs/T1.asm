; Sum 5 + 4 + 3 + 2 + 1
ADDI R1, R0, 5
ADDI R3, R0, 0
loop: BEQ R1, R0, done
ADD R3, R3, R1
ADDI R1, R1, -1
J loop
done: HALT
