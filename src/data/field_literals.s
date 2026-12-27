# AI-assisted GR8E69 reconstruction adapted from kyleckroeger's propdat.cpp
# and EAGL field declarations (CC0). See docs/InitializedData.md.

# Only the previously unowned runs. Keep the existing trigger and renderer
# literals in their original source units, including identical spellings.
.macro begin addr
    .section .rodata.pool_\addr,"a",@progbits
    .globl pool_\addr
    .type pool_\addr,@object
pool_\addr:
.endm

.macro identifiers fields:vararg
    .irp field,\fields
        .asciz "\field"
        .balign 4
    .endr
.endm

.macro finish addr
    .size pool_\addr,.-pool_\addr
.endm

begin 802a67e8
    identifiers ProximityType, Proximity1, Proximity2, Proximity3, Retrigger, NonVisDestruct, Team
    identifiers TypeFlags, RetriggerTime, NonVisDestructTime, Script, Group
finish 802a67e8

begin 802a688c
    identifiers ChildScript, ChildStartMethod, IncomingStartState, szChildStartMethod
    identifiers OnPlayerEnterProximity, OnPlayerExitProximity, OnEnemyEnterProximity
    identifiers OnEnemyExitProximity, OnActivateByPlayer, OnActivateByEnemy, HitPoints, DumpCount
    identifiers Dump, Accuracy, RateOfFire, TrackingDelay, Aggression, Dodge, ReactionDelay
    identifiers PathTraversal, PathID, AttackDistance, Uniform, WeaponSlot1, WeaponSlot2, WeaponSlot3
    identifiers Gear1, Gear2, Head, PowerUpCount
finish 802a688c

.macro names addr, fields:vararg
    begin \addr
    identifiers \fields
    finish \addr
.endm

# The UV identifier repeats in distinct renderer pools.
.irp addr, 802b8950, 802b8b9c, 802b8e4c, 802b90bc, 802b9364, 802b9670, 802b991c
    names \addr, UV
.endr
.irp addr, 802b9b64, 802b9e08, 802ba1e8, 802ba404, 802ba67c, 802ba8ec, 802babb8
    names \addr, UV
.endr
.irp addr, 802badd8, 802baff8, 802bb214, 802bb484, 802bb6d0, 802bb8b4, 802bbb30
    names \addr, UV
.endr
names 802bbca8, UV

names 802b936c, UV2
names 802b93a0, GeomName_Texture2
names 802b9408, GeomName_MatAnim2
names 802ba8f4, UV2
names 802ba914, Texture2
names 802ba968, GeomName_MatAnim2
names 802bb67c, PalletMatrix, Weights
names 802bb860, PalletMatrix, Weights
