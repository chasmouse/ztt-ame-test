.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x40000020
.4byte 0xa233002b # msettyp
la t2, input_0
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653002b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
.globl ztt_target
ztt_target:
.4byte 0xa3c2002b # mmov.m.a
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
.4byte 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063, 0x00000063
