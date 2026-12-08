.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x2c300140
.4byte 0xa233012b # msettyp
li t1, 0x14300108
.4byte 0xa233042b # msettyp
la t2, input_0
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653012b # mmove32.m.x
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
li a0, 0x10
csrr t1, 0x800
la t2, ztt_initial_status
sw t1, 0(t2)
.globl ztt_target
ztt_target:
.4byte 0x7a25042b # mpack.ew.x
la t2, state_1
csrr t1, 0x800
sd t1, 0(t2)
la t2, state_2
csrr t1, 0xcc4
sd t1, 0(t2)
la t2, state_3
csrr t1, 0xcc5
sd t1, 0(t2)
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
.4byte 0x00000000, 0xbff80000, 0x00000000, 0x40040000, 0x00000000, 0x400c0000, 0x00000000, 0xc0120000, 0x00000000, 0x40160000, 0x00000000, 0x401a0000, 0x00000000, 0xc01e0000, 0x00000000, 0x40210000
.balign 16
.globl input_1
input_1:
.4byte 0x00000000, 0x40230000, 0x00000000, 0xc0250000, 0x00000000, 0x40270000, 0x00000000, 0x40290000, 0x00000000, 0xc02b0000, 0x00000000, 0x402d0000, 0x00000000, 0x402f0000, 0x00000000, 0xc0308000
.balign 16
.globl input_2
input_2:
.4byte 0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c, 0x1b140d06, 0x37302922, 0x534c453e, 0x6f68615a, 0x1e171009, 0x3a332c25, 0x564f4841, 0x726b645d, 0x211a130c, 0x3d362f28, 0x59524b44, 0x756e6760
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
