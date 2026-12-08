.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x2c300140
.4byte 0xa233012b # msettyp
li t1, 0x14300110
.4byte 0xa23303ab # msettyp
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
.4byte 0xb653022b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_3
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65302ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_4
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65303ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
csrr t1, 0x800
la t2, ztt_initial_status
sw t1, 0(t2)
.globl ztt_target
ztt_target:
.4byte 0xa2d103ab # mconv.ew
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
.4byte 0xbe53832b # mmove32.x.m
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
.4byte 0x00000002, 0x3ff00200, 0xfffffffe, 0x3ff001ff, 0x00000002, 0x40000200, 0xfffffffe, 0x400001ff, 0x00000002, 0x3fe00200, 0xfffffffe, 0x3fe001ff, 0x00000004, 0x3ff00600, 0xfffffffc, 0x3ff005ff
.balign 16
.globl input_1
input_1:
.4byte 0x00000002, 0x3feffe00, 0xfffffffe, 0x3feffdff, 0x00000002, 0x40100200, 0xfffffffe, 0x401001ff, 0x00000006, 0x3ff00200, 0x00000001, 0x3ff00200, 0xffffffff, 0x3ff001ff, 0x00000000, 0x3ff00200
.balign 16
.globl input_2
input_2:
.4byte 0x00000002, 0x3ff80200, 0xfffffffe, 0x3ff801ff, 0x00000002, 0x3ff00200, 0xfffffffe, 0x3ff001ff, 0x00000002, 0x40000200, 0xfffffffe, 0x400001ff, 0x00000002, 0x3fe00200, 0xfffffffe, 0x3fe001ff
.balign 16
.globl input_3
input_3:
.4byte 0x00000004, 0x3ff00600, 0xfffffffc, 0x3ff005ff, 0x00000002, 0x3feffe00, 0xfffffffe, 0x3feffdff, 0x00000002, 0x40100200, 0xfffffffe, 0x401001ff, 0x00000006, 0x3ff00200, 0x00000001, 0x3ff00200
.balign 16
.globl input_4
input_4:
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
