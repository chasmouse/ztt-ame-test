.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x40000020
.4byte 0xa213002b # asettyp
li t1, 0x40000020
.4byte 0xa23300ab # msettyp
li t1, 0x20300120
.4byte 0xa23301ab # msettyp
li t1, 0x40000020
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
.4byte 0x7f4a8118, 0xfe94fd2d, 0x7ddf7942, 0xfd29f557, 0x7c74716c, 0xfbbeed81, 0x7b096996, 0xfa53e5ab, 0x799e61c0, 0xf8e8ddd5, 0x783359ea, 0xf77dd5ff, 0x76c85214, 0xf612ce29, 0x755d4a3e, 0xf4a7c653
.balign 16
.globl input_1
input_1:
.4byte 0x00800001, 0x83009e37, 0x05813c6f, 0x8801daa5, 0x0a8278dd, 0x8d031713, 0x0f83b54b, 0x92045381, 0x1484f1b9, 0x97058fef, 0x19862e27, 0x9c06cc5d, 0x1e876a95, 0xa10808cb, 0x2388a703, 0xa6094539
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
