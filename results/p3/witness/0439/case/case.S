.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x20300110
.4byte 0xa213002b # asettyp
li t1, 0x20300110
.4byte 0xa23300ab # msettyp
li t1, 0x14300110
.4byte 0xa23301ab # msettyp
li t1, 0x20300110
.4byte 0xa233042b # msettyp
la t2, input_0
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65300ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_1
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65301ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_2
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653042b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
.4byte 0xa3d0802b # mmov.a.m
csrr t1, 0x800
la t2, ztt_initial_status
sw t1, 0(t2)
.globl ztt_target
ztt_target:
.4byte 0xa3d1802b # mmov.a.m
la t2, state_1
csrr t1, 0x800
sd t1, 0(t2)
la t2, state_2
csrr t1, 0xcc4
sd t1, 0(t2)
la t2, state_3
csrr t1, 0xcc5
sd t1, 0(t2)
.4byte 0xa3c0042b # mmov.m.a
la t2, output_0
li t0, 0
li t3, 16
2:
.4byte 0xbe54032b # mmove32.x.m
sw t1, 0(t2)
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
csrr t0, 0xcc3
andi t0, t0, 1
beqz t0, 3f
.4byte 0xa4a0002b # ame.release
3:
li a0, 0
ret
1:
li a0, 2
ret
.data
.balign 16
.globl input_0
input_0:
.4byte 0x83370081, 0x882505ef, 0x8d130add, 0x92010fcb, 0x976f14b9, 0x9c5d19a7, 0xa14b1e95, 0xa6392383, 0xab2728f1, 0xb0152ddf, 0xb50332cd, 0xba7137bb, 0xbf5f3ca9, 0xc44d4197, 0xc93b4685, 0xce294bf3
.balign 16
.globl input_1
input_1:
.4byte 0x9a370401, 0xc2a52c6f, 0xeb1354dd, 0x9b81054b, 0xc3ef2db9, 0xe85d5627, 0x98cb0695, 0xc1392f03, 0xe9a75771, 0x9a1507df, 0xc2832c4d, 0xeaf154bb, 0x9b5f0529, 0xc3cd2d97, 0xe83b5605, 0x98a90673
.balign 16
.globl input_2
input_2:
.4byte 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff
.balign 16
.globl ztt_initial_status
ztt_initial_status:
.4byte 0x00000000
.balign 8
.globl state_1
state_1:
.8byte 0
.balign 8
.globl state_2
state_2:
.8byte 0
.balign 8
.globl state_3
state_3:
.8byte 0
.balign 16
.globl output_0
output_0:
.4byte 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000
