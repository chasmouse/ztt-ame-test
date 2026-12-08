.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x40000020
.4byte 0xa23300ab # msettyp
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
.4byte 0xb653042b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
li a0, 0x100000004
.globl ztt_target
ztt_target:
.4byte 0x6415042b # mcolbcast.ew.x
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
.4byte 0xffffffff, 0x00000002, 0x00000003, 0xfffffffc, 0x00000005, 0x00000006, 0xfffffff9, 0x00000008, 0x00000009, 0xfffffff6, 0x0000000b, 0x0000000c, 0xfffffff3, 0x0000000e, 0x0000000f, 0xfffffff0
.balign 16
.globl input_1
input_1:
.4byte 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff
