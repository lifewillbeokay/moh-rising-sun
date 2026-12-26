# AI-assisted reconstruction using kyleckroeger's FEngine and FEButtonMap.
# The uppercase names are inferred inputs to FEHashUpper. See docs/InitializedData.md.
.macro table label
    .section .data.\label,"aw",@progbits
    .globl \label
    .type \label,@object
\label:
.endm

# GAS reads character literals before expanding macros. Define the ASCII
# values for the three groups of characters used in these message names.
.set .Lcode,65
.irpc letter,ABCDEFGHIJKLMNOPQRSTUVWXYZ
    .set .Lascii_\letter,.Lcode
    .set .Lcode,.Lcode + 1
.endr
.irpc digit,0123456789
    .set .Lascii_\digit,48 + \digit
.endr
.set .Lascii__,95

.macro message key, suffix
    .set .Lhash,0xffffffff
    .irpc letter,PAD_\key\()\suffix
        .set .Lhash,(33 * .Lhash + .Lascii_\letter) & 0xffffffff
    .endr
    .long .Lhash
.endm

table FEDirection_Message
    .irp direction,UP,UPRIGHT,RIGHT,DOWNRIGHT,DOWN,DOWNLEFT,LEFT,UPLEFT
        message \direction
    .endr
.size FEDirection_Message,.-FEDirection_Message

table PassWrapMode
    .long 3, 1, 1, 2, 2
.size PassWrapMode,.-PassWrapMode

table _7FEngine.SysGUID
    .long 1
.size _7FEngine.SysGUID,.-_7FEngine.SysGUID

# Check diagonals first. A second input of 255 selects a cardinal direction.
.macro impulse first, second, direction
    .byte \first, \second
    .short \direction
.endm
table ImpulseDir
    impulse 0,   2, 7
    impulse 0,   3, 1
    impulse 1,   2, 5
    impulse 1,   3, 3
    impulse 0, 255, 0
    impulse 2, 255, 6
    impulse 1, 255, 4
    impulse 3, 255, 2
.size ImpulseDir,.-ImpulseDir

.macro buttons suffix
    .long 0, 0, 0, 0  # directions use FEDirection_Message
    .irp key,ACCEPT,BACK,START,LTRIGGER,RTRIGGER
        message \key,\suffix
    .endr
    .irpc n,0123456789
        message BUTTON\n,\suffix
    .endr
.endm

table PadButtonHash
    buttons
.size PadButtonHash,.-PadButtonHash

table PadButtonHeldHash
    message LTRIGGER_HELD
    message RTRIGGER_HELD
.size PadButtonHeldHash,.-PadButtonHeldHash

table PadReleasedHash
    buttons _RELEASED
.size PadReleasedHash,.-PadReleasedHash
