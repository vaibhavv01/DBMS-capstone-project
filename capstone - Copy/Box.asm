// Box.asm - Capstone Part C
// Student Name: Vaibhav | Roll No: 2501420010
// Personal Number K = 10
// Box parameters:
//   Starting row : K = 10  (Screen address = SCREEN + 32 * 10 = 16704)
//   Height       : 20 rows (rows 10 to 29)
//   Width        : 16 * ((10 mod 4) + 1) = 48 pixels = 3 words from left edge
//
// Behavior:
//   While any key is pressed (RAM[KBD] != 0), draws a 48x20 black box at row 10.
//   When the key is released (RAM[KBD] == 0), clears the box so it disappears.

(MAIN_LOOP)
    // Check keyboard memory map (address 24576)
    @KBD
    D=M
    @SET_WHITE
    D;JEQ           // If no key is pressed (D == 0), draw white (0)

    // Key is pressed -> color = -1 (16 black pixels: 0xFFFF)
    @color
    M=-1
    @DRAW_BOX
    0;JMP

(SET_WHITE)
    // No key pressed -> color = 0 (16 white pixels: 0x0000)
    @color
    M=0

(DRAW_BOX)
    // Compute starting row address: SCREEN + 32 * K
    // Change @10 below to move the box vertically (e.g. during viva)
    @10
    D=A
    @row_addr
    M=D             // row_addr = K
    D=M
    M=D+M           // row_addr = 2 * K
    D=M
    M=D+M           // row_addr = 4 * K
    D=M
    M=D+M           // row_addr = 8 * K
    D=M
    M=D+M           // row_addr = 16 * K
    D=M
    M=D+M           // row_addr = 32 * K

    @SCREEN
    D=A
    @row_addr
    M=D+M           // row_addr = SCREEN + 32 * K (= 16384 + 320 = 16704)

    // Number of rows = 20
    @20
    D=A
    @rows_left
    M=D

(ROW_LOOP)
    @rows_left
    D=M
    @MAIN_LOOP
    D;JEQ           // All 20 rows processed; return to keyboard check

    // Set pointer to start of current row
    @row_addr
    D=M
    @ptr
    M=D

    // Width in words = (K mod 4) + 1 = (10 mod 4) + 1 = 3 words (48 pixels)
    @3
    D=A
    @cols_left
    M=D

(COL_LOOP)
    @cols_left
    D=M
    @NEXT_ROW
    D;JEQ           // Finished all 3 words in this row

    // Write color (0 or -1) to RAM[ptr]
    @color
    D=M
    @ptr
    A=M
    M=D

    @ptr
    M=M+1           // Next word in the same row
    @cols_left
    M=M-1
    @COL_LOOP
    0;JMP

(NEXT_ROW)
    // Advance row_addr by 32 words (one full screen row)
    @32
    D=A
    @row_addr
    M=D+M

    @rows_left
    M=M-1
    @ROW_LOOP
    0;JMP
