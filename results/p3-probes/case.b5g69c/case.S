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
.4byte 0x00000000, 0x3fe00000, 0x00000000, 0x3ff80000, 0x00000000, 0x40040000, 0x00000000, 0xbfe00000, 0x00000000, 0xbff80000, 0x00000000, 0xc0040000, 0x00000000, 0x400c0000, 0x00000000, 0xc00c0000
.balign 16
.globl input_1
input_1:
.4byte 0x00000000, 0x3ff7fc00, 0x00000000, 0x3fe00800, 0x00000000, 0x4003fe00, 0x00000000, 0xc0040200, 0x00000000, 0x3ff00000, 0x00000000, 0xbff00000, 0x00000000, 0x3fd00000, 0x00000000, 0xbfe80000
.balign 16
.globl input_2
input_2:
.4byte 0x00000000, 0x40120000, 0x00000000, 0xc0120000, 0x00000000, 0x401e0000, 0x00000000, 0xc01e0000, 0x00000000, 0x3fdff000, 0x00000000, 0xbfdff000, 0x00000000, 0x3ff00800, 0x00000000, 0xbff00800
.balign 16
.globl input_3
input_3:
.4byte 0xf0000000, 0x3ff7ffff, 0xf29406b3, 0x4003ffff, 0xe0000000, 0x3fdfffff, 0xf0000000, 0xbff7ffff, 0x20365653, 0x3fe00000, 0x1ad7f29b, 0x3ff80000, 0x00000000, 0x3ff00200, 0x00000000, 0x3ff00180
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
