# AI-assisted reconstruction from kyleckroeger's sprite, file and card units.
# See docs/InitializedData.md for the source references and matching checks.

# GX primitive selectors in sprite order. See dolphin/gx/GXEnum.h.
.section .data.eaglPrimType,"aw",@progbits
.globl eaglPrimType
.type eaglPrimType,@object
eaglPrimType:
    .long 0xb8, 0xa8, 0xb0  # points, lines, line strip
    .long 0x90, 0x98, 0xa0  # triangles, triangle strip, triangle fan
.size eaglPrimType,.-eaglPrimType

.section .sdata.ReadFileThreadStackSize,"aw",@progbits
.globl ReadFileThreadStackSize
.type ReadFileThreadStackSize,@object
ReadFileThreadStackSize:
    .long 8 * 1024
.size ReadFileThreadStackSize,.-ReadFileThreadStackSize

.section .sdata._Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE,"aw",@progbits
.globl _Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE
.type _Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE,@object
_Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE:
    .long 8 * 1024
.size _Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE,.-_Q26Realmc8GCDriver.MEMCARD_SECTOR_SIZE
