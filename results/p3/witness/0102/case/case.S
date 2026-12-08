.text
.globl ztt_generated
ztt_generated:
.4byte 0xa49002ab # ame.acquire
andi t0, t0, 1
beqz t0, 1f
li t1, 0x40000040
.4byte 0xa233012b # msettyp
li t1, 0x20000008
.4byte 0xa23305ab # msettyp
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
.4byte 0xb653032b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_5
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65303ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_6
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb653042b # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_7
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65304ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
la t2, input_8
li t0, 0
li t3, 16
2:
lw t1, 0(t2)
.4byte 0xb65305ab # mmove32.m.x
addi t0, t0, 1
addi t2, t2, 4
blt t0, t3, 2b
csrr t1, 0x800
la t2, ztt_initial_status
sw t1, 0(t2)
.globl ztt_target
ztt_target:
.4byte 0xa2d105ab # mconv.ew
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
.4byte 0xbe55832b # mmove32.x.m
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
.4byte 0x00000000, 0x00000000, 0x00000001, 0x00000000, 0xffffffff, 0xffffffff, 0xffffffff, 0x7fffffff, 0x00000000, 0x80000000, 0xfffffffe, 0x7fffffff, 0x00000001, 0x80000000, 0x00000002, 0x00000000
.balign 16
.globl input_1
input_1:
.4byte 0xfffffffe, 0xffffffff, 0xffffffff, 0x3fffffff, 0x00000000, 0xc0000000, 0x00000003, 0x00000000, 0xfffffffd, 0xffffffff, 0xfffffff8, 0x7fffffff, 0x00000007, 0x80000000, 0xfffffffc, 0xffffffff
.balign 16
.globl input_2
input_2:
.4byte 0x00000004, 0x00000000, 0x00000005, 0x00000000, 0xfffffffb, 0xffffffff, 0xffffffff, 0x1fffffff, 0x00000000, 0xe0000000, 0x00000006, 0x00000000, 0xfffffffa, 0xffffffff, 0x00000007, 0x00000000
.balign 16
.globl input_3
input_3:
.4byte 0xfffffff9, 0xffffffff, 0xffffffff, 0x0fffffff, 0x00000000, 0xf0000000, 0x00000008, 0x00000000, 0xfffffff8, 0xffffffff, 0x00000009, 0x00000000, 0xfffffff7, 0xffffffff, 0xffffffff, 0x07ffffff
.balign 16
.globl input_4
input_4:
.4byte 0x00000000, 0xf8000000, 0x7f4a7c1c, 0x9e3779b9, 0xfe94f831, 0x3c6ef372, 0x7ddf7446, 0xdaa66d2c, 0xfd29f05b, 0x78dde6e5, 0x7c746c70, 0x1715609f, 0xfbbee885, 0xb54cda58, 0x7b09649a, 0x53845412
.balign 16
.globl input_5
input_5:
.4byte 0xfa53e0af, 0xf1bbcdcb, 0x799e5cc4, 0x8ff34785, 0xf8e8d8d9, 0x2e2ac13e, 0x783354ee, 0xcc623af8, 0xf77dd103, 0x6a99b4b1, 0x76c84d18, 0x08d12e6b, 0xf612c92d, 0xa708a824, 0x755d4542, 0x454021de
.balign 16
.globl input_6
input_6:
.4byte 0xf4a7c157, 0xe3779b97, 0x73f23d6c, 0x81af1551, 0xf33cb981, 0x1fe68f0a, 0x72873596, 0xbe1e08c4, 0xf1d1b1ab, 0x5c55827d, 0x711c2dc0, 0xfa8cfc37, 0xf066a9d5, 0x98c475f0, 0x6fb125ea, 0x36fbefaa
.balign 16
.globl input_7
input_7:
.4byte 0xeefba1ff, 0xd5336963, 0x6e461e14, 0x736ae31d, 0xed909a29, 0x11a25cd6, 0x6cdb163e, 0xafd9d690, 0xec259253, 0x4e115049, 0x6b700e68, 0xec48ca03, 0xeaba8a7d, 0x8a8043bc, 0x6a050692, 0x28b7bd76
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
