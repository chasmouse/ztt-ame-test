.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x40000080
.4byte 0xa233022b # msettyp
li t1, 0x15700110
.4byte 0xa23306ab # msettyp
la t2, input_0
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653022b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_1
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65302ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_2
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653032b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_3
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65303ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_4
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653042b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_5
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65304ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_6
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653052b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_7
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65305ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_8
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65306ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
csrr t1, 0x800
la t2, ztt_initial_status
sw t1, 0(t2)
.globl ztt_target
ztt_target:
.4byte 0xa2d206ab # mconv.ew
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
.4byte 0xbe56832b # mmove32.x.m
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
.4byte 0x00030000, 0x00000100, 0x00000000, 0x00000000, 0x00030001, 0x00000100, 0x00000000, 0x00000000, 0x0002ffff, 0x00000100, 0x00000000, 0x00000000, 0x00050000, 0x00000100, 0x00000000, 0x00000000
.balign 16
.globl input_1
input_1:
.4byte 0x00050001, 0x00000100, 0x00000000, 0x00000000, 0x0004ffff, 0x00000100, 0x00000000, 0x00000000, 0x00000001, 0x400000c0, 0x00000000, 0x00000000, 0x00000002, 0x400000c0, 0x00000000, 0x00000000
.balign 16
.globl input_2
input_2:
.4byte 0x00280000, 0x00000000, 0x00000100, 0x00000000, 0x00281000, 0x00000000, 0x00000100, 0x00000000, 0x0027f000, 0x00000000, 0x00000100, 0x00000000, 0x00480000, 0x00000000, 0x00000100, 0x00000000
.balign 16
.globl input_3
input_3:
.4byte 0x00481000, 0x00000000, 0x00000100, 0x00000000, 0x0047f000, 0x00000000, 0x00000100, 0x00000000, 0xffffffff, 0x8000017f, 0x00000000, 0x00000000, 0x00001006, 0x00000000, 0x00000000, 0x00000000
.balign 16
.globl input_4
input_4:
.4byte 0x0000100a, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x80000000, 0x00000000, 0x00000000, 0x00000000, 0x00000000, 0x00003000, 0x00000010, 0x00000000, 0x00000000, 0x00000000, 0x00000000
.balign 16
.globl input_5
input_5:
.4byte 0x00000001, 0x00000000, 0x00000000, 0x00000000, 0xfffd0000, 0xfffffeff, 0xffffffff, 0xffffffff, 0xfffcffff, 0xfffffeff, 0xffffffff, 0xffffffff, 0xfffd0001, 0xfffffeff, 0xffffffff, 0xffffffff
.balign 16
.globl input_6
input_6:
.4byte 0xfffb0000, 0xfffffeff, 0xffffffff, 0xffffffff, 0xfffaffff, 0xfffffeff, 0xffffffff, 0xffffffff, 0xfffb0001, 0xfffffeff, 0xffffffff, 0xffffffff, 0xffffffff, 0xbfffff3f, 0xffffffff, 0xffffffff
.balign 16
.globl input_7
input_7:
.4byte 0xfffffffe, 0xbfffff3f, 0xffffffff, 0xffffffff, 0xffd80000, 0xffffffff, 0xfffffeff, 0xffffffff, 0xffd7f000, 0xffffffff, 0xfffffeff, 0xffffffff, 0xffd81000, 0xffffffff, 0xfffffeff, 0xffffffff
.balign 16
.globl input_8
input_8:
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
