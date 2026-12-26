# GR8E69 audio decoder and mixer parameters. No audio samples.
# AI-assisted reconstruction using kyleckroeger's mtdecf.cpp, eaxadecf.cpp
# and sfxrevc.c (including the CC0 Frontline work). See docs/InitializedData.md.
.macro table label
    .section .data.\label,"aw",@progbits
    .globl \label
    .type \label,@object
\label:
.endm

# MicroTalk uses six bits for the first four coefficients and five bits
# plus 16 for the others. The 31 nonzero levels are reflected around 32.
table _3Snd.coeff_table
    .float  0.000000, -0.996776, -0.990327, -0.983879, -0.977431, -0.970982, -0.964534, -0.958085
    .float -0.951637, -0.930754, -0.904960, -0.879167, -0.853373, -0.827579, -0.801786, -0.775992
    .float -0.750198, -0.724405, -0.698611, -0.670635, -0.619048, -0.567460, -0.515873, -0.464286
    .float -0.412698, -0.361111, -0.309524, -0.257937, -0.206349, -0.154762, -0.103175, -0.051587
    .float  0.000000,  0.051587,  0.103175,  0.154762,  0.206349,  0.257937,  0.309524,  0.361111
    .float  0.412698,  0.464286,  0.515873,  0.567460,  0.619048,  0.670635,  0.698611,  0.724405
    .float  0.750198,  0.775992,  0.801786,  0.827579,  0.853373,  0.879167,  0.904960,  0.930754
    .float  0.951637,  0.958085,  0.964534,  0.970982,  0.977431,  0.983879,  0.990327,  0.996776
.size _3Snd.coeff_table,.-_3Snd.coeff_table

# Expand both variable-length codebooks into eight-bit lookups for readsamples.
# Bits arrive low end first. A run of ones, a zero and a sign bit select
# a pair in decode_table. The longest prefixes select the escape records.
table _3Snd.index_table
    .irp row,0,1
        .set .Lbits,0
        .rept 256
            .if (.Lbits & 3) == 0
                .byte 4                         # zero
            .elseif (\row == 0) && ((.Lbits & 3) != 3)
                .byte 5 + (.Lbits & 1)          # -1 or +1 in row 0
            .elseif (\row == 1) && ((.Lbits & 3) == 2)
                .byte 7 + ((.Lbits >> 2) & 1)   # -1 or +1 in row 1
            .else
                .set .Lones,0
                .rept 7 - \row
                    .set .Lones,.Lones + ((.Lbits >> .Lones) & 1)
                .endr
                .if .Lones == (7 - \row)
                    .byte \row + 2 * ((.Lbits >> .Lones) & 1)
                .else
                    .set .Lmagnitude,.Lones + \row
                    .set .Lsign,(.Lbits >> (.Lones + 1)) & 1
                    .byte 1 + 4 * .Lmagnitude + 2 * \row + .Lsign
                .endif
            .endif
            .set .Lbits,.Lbits + 1
        .endr
    .endr
.size _3Snd.index_table,.-_3Snd.index_table

# Each record holds next row, bits consumed, and a floating-point residual.
.macro entry next, bits, value
    .long \next, \bits
    .float \value
.endm
.macro pair next, bits, magnitude
    entry \next, \bits, -\magnitude
    entry \next, \bits,  \magnitude
.endm
table _3Snd.decode_table
    entry 1, 8, 0.0   # extended magnitudes
    entry 1, 7, 0.0
    entry 0, 8, 0.0   # runs of zeros
    entry 0, 7, 0.0
    entry 0, 2, 0.0
    pair 0, 2, 1
    pair 0, 3, 1
    .irp magnitude,2,3,4,5,6
        pair 1, (\magnitude+2), \magnitude
        pair 1, (\magnitude+1), \magnitude
    .endr
.size _3Snd.decode_table,.-_3Snd.decode_table

# EA-XA predictors for the previous two samples, in multiples of 1/64.
table _3Snd.xafilterf
    .float 0.0, 0.9375, 1.796875, 1.53125
    .float 0.0, 0.0,   -0.8125,  -0.859375
.size _3Snd.xafilterf,.-_3Snd.xafilterf

# Allocation and module sizes indexed by the effect type in SNDMIXI_initfx.
table filtersizetable
    .long 32, 40, 88, 88, 88, 64, 32, 52, 36, 40
.size filtersizetable,.-filtersizetable

table filtermodsizetable
    .long 4, 8, 4, 4, 8, 8, 4, 8, 4, 4
.size filtermodsizetable,.-filtermodsizetable
