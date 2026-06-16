# MUL R0, %blockIdx, %blockDim 
# ADD R0, R0, %threadIdx            ; i = blockIdx*blockDim +threadIdx

# CONST R1, #0                      ; base address of pixel 
# ADD R2, R1, R0                    ; address (pixel[i])
# LDR R2, R2                        ; load pixel[i]

# CONST R9, #0 
# CONST R10, #16 
# MUL R10, R10, R10 
# CMP R2, R9 
# BRpz POS 
# ADD R2, R2, R10

# POS: 
#   CONST R3, #30                     ; constant k = 30 
#   CONST R4, #16                     ; base address of output 
#   CONST R11, #1                    ; clamp value of 255 
#   SUB R5, R10, R11 

#   ADD R6, R2, R3                    ; output = pixel[i] + k
#   CMP R6, R5                        ; compare output - 255   
#   BRnz END                           
#   ADD R6, R5, R9                   ; if output > 255 then output = 255

# END: 
#     ADD R7, R4, R0                ; else store output to global mem
#     STR R7, R6 

# RET   

import cocotb
from cocotb.triggers import RisingEdge
from .helpers.setup import setup
from .helpers.memory import Memory
from .helpers.format import format_cycle
from .helpers.logger import logger

@cocotb.test() 
async def test_brightness(dut): 
    program_memory = Memory(dut=dut, addr_bits=8, data_bits=16, channels=1, name="program") 
    program = [
        0b0101000011011110, # MUL R0, %blockIdx, %blockDim 
        0b0011000000001111, # ADD R0, R0, %threadIdx            ; i = blockIdx*blockDim +threadIdx
        0b1001000100000000, # CONST R1, #0                      ; base address of pixel
        0b0011001000010000, # ADD R2, R1, R0                    ; address (pixel[i])
        0b0111001000100000, # LDR R2, R2                        ; load pixel[i]
        0b1001100100000000, # CONST R9, #0 
        0b1001101000010000, # CONST R10, #16 
        0b0101101010101010, # MUL R10, R10, R10 
        0b0010000000101001, # CMP R2, R9 
        0b0001011000001011, # BRpz POS 
        0b0011001000101010, # ADD R2, R2, R10 
                            # POS 
        0b1001001100011110, # CONST R3, #30                     ; constant k = 30 
        0b1001010000010000, # CONST R4, #16                     ; base address of output 
        0b1001101100000001, # CONST R11, #1                    ; R11 = 1
        0b0100010110101011, # SUB R5, R10, R11                  ; R5 = 255  
        0b0011011000100011, # ADD R6, R2, R3                    ; output = pixel[i] + k 
        0b0010000001100101, # CMP R6, R5 
        0b0001110000010011, # BRnz END                        
        0b0011011001011001, # ADD R6, R5, R9                   ; if output > 255 then output = 255
                            # END: 
        0b0011011101000000, #     ADD R7, R4, R0                ; else store output to global mem
        0b1000000001110110, #     STR R7, R6 
        0b1111000000000000, # RET
    ]
    
    data_memory = Memory(dut=dut, addr_bits=8, data_bits=8,channels=4, name="data")
    data = [20,30,40,50,60,200,220,25]
    k = 30 

    threads = 8 

    await setup(
        dut=dut, 
        program_memory=program_memory, 
        program=program,
        data_memory=data_memory, 
        data=data,
        threads=threads
    )
    data_memory.display(24)

    cycles = 0
    while dut.done.value!= 1: 
        data_memory.run()
        program_memory.run()
        await cocotb.triggers.ReadOnly()
        format_cycle(dut,cycles, thread_id=0) 
        await RisingEdge(dut.clk) 
        cycles +=1 
    
    logger.info(f"Completed in {cycles} cycles")
    data_memory.display(24) 

    for i, data in enumerate(data): 
        expected = min(255, data+k) 
        result = data_memory.memory[i+16] 
        assert result == expected, (
            f"Pixel {i}: expected {expected}, actual {result} "
            f"(input={data}, k={k})"
        )
    logger.info("All brightness results correct!")