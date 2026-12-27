# AI-assisted GR8E69 reconstruction adapted from kyleckroeger's propdat.cpp
# and EAGL field declarations (CC0). See docs/InitializedData.md.

.macro begin label
    .section .data.\label,"aw",@progbits
    .globl \label
    .type \label,@object
\label:
.endm

.macro finish label
    .size \label,.-\label
.endm

# LegacyFieldInfo (name pointer, type, byte offset, mask). The mechanic
# and enemy descriptors share three names, even where the offsets differ.

begin s_coreFields
    .long trigger_eRuntimeBinding,                   4,  12, -1
    .long pool_802a67e8_ProximityType,               2,  44, -1
    .long pool_802a67e8_Proximity1,                  6,  46, -1
    .long pool_802a67e8_Proximity2,                  6,  48, -1
    .long pool_802a67e8_Proximity3,                  6,  50, -1
    .long pool_802a67e8_Retrigger,                   0,  52,  1
    .long pool_802a67e8_NonVisDestruct,              0,  52,  2
    .long pool_802a67e8_Team,                        1,  53, -1
    .long pool_802a67e8_TypeFlags,                   2,  54, -1
    .long trigger_ID,                                2,  56, -1
    .long pool_802a67e8_RetriggerTime,               2,  58, -1
    .long pool_802a67e8_NonVisDestructTime,          2,  60, -1
    .long pool_802a67e8_Script,                      7,  64, -1
    .long pool_802a67e8_Group,                       8,  68, -1
    .long trigger_ChildType,                         4,  72, -1
    .long pool_802a688c_ChildScript,                 7,  76, -1
    .long pool_802a688c_ChildStartMethod,            3,  80, -1
    .long pool_802a688c_IncomingStartState,          3,  80, -1
    .long pool_802a688c_szChildStartMethod,          7,  84, -1
    .long pool_802a688c_OnPlayerEnterProximity,      8,  88, -1
    .long pool_802a688c_OnPlayerExitProximity,       8,  92, -1
    .long pool_802a688c_OnEnemyEnterProximity,       8,  96, -1
    .long pool_802a688c_OnEnemyExitProximity,        8, 100, -1
    .long pool_802a688c_OnActivateByPlayer,          8, 104, -1
    .long pool_802a688c_OnActivateByEnemy,           8, 108, -1
finish s_coreFields

begin s_mechanicFields
    .long pool_802a688c_HitPoints,                   1, 112, -1
    .long pool_802a688c_DumpCount,                   1, 113, -1
    .long pool_802a688c_Dump,                        4, 116, -1
finish s_mechanicFields

begin s_enemyFields
    .long pool_802a688c_HitPoints,                   1, 112, -1
    .long pool_802a688c_DumpCount,                   1, 113, -1
    .long pool_802a688c_Accuracy,                    1, 115, -1
    .long pool_802a688c_RateOfFire,                  1, 116, -1
    .long pool_802a688c_TrackingDelay,               1, 117, -1
    .long pool_802a688c_Aggression,                  1, 119, -1
    .long pool_802a688c_Dodge,                       1, 120, -1
    .long pool_802a688c_ReactionDelay,               1, 121, -1
    .long pool_802a688c_PathTraversal,               1, 122, -1
    .long pool_802a688c_PathID,                      2, 132, -1
    .long pool_802a688c_AttackDistance,              6, 138, -1
    .long pool_802a688c_Dump,                        4, 144, -1
    .long pool_802a688c_Uniform,                     4, 148, -1
    .long pool_802a688c_WeaponSlot1,                 4, 152, -1
    .long pool_802a688c_WeaponSlot2,                 4, 156, -1
    .long pool_802a688c_WeaponSlot3,                 4, 160, -1
    .long pool_802a688c_Gear1,                       4, 164, -1
    .long pool_802a688c_Gear2,                       4, 168, -1
    .long pool_802a688c_Head,                        4, 172, -1
finish s_enemyFields

begin s_powerupFields
    .long pool_802a688c_PowerUpCount,                1, 112, -1
finish s_powerupFields

# Select a specific occurrence of each identifier. The same text in
# another renderer's literal pool has a different address.
.macro fields pool, names:vararg
    .irp name,\names
        .long pool_\pool\()_\name
    .endr
.endm

.macro end_names label
    .long 0
    finish \label
.endm

begin Moh3_Cpt_Color_FieldNames
    fields 802b86f8, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, State, Offset
    fields 802b86f8, GeomName_ActiveLights, GeomName_ComputationIndex
end_names Moh3_Cpt_Color_FieldNames

begin Moh3_Cpt_Texture1_FieldNames
    fields 802b8898, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b8950, UV
    fields 802b8954, State, GeomName_Texture, Offset, RenderFlags, GeomName_ActiveLights
    fields 802b8954, GeomName_MatAnim0, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture1_FieldNames

begin Moh3_Cpt_Texture1Lightmap_FieldNames
    fields 802b8ae4, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b8b9c, UV
    fields 802b8ba0, UV1, State, GeomName_Texture, GeomName_Texture1, Offset, RenderFlags
    fields 802b8ba0, GeomName_ActiveLights, GeomName_MatAnim0, GeomName_MatAnim1
    fields 802b8ba0, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture1Lightmap_FieldNames

begin Moh3_Cpt_Texture1Envmap_FieldNames
    fields 802b8d94, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b8e4c, UV
    fields 802b8e50, State, GeomName_Texture, GeomName_Texture1, Offset, RenderFlags
    fields 802b8e50, GeomName_ActiveLights, GeomName_MatAnim0, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture1Envmap_FieldNames

begin Moh3_Cpt_Texture2_FieldNames
    fields 802b9004, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b90bc, UV
    fields 802b90c0, UV1, State, GeomName_Texture, GeomName_Texture1, Offset, RenderFlags
    fields 802b90c0, GeomName_ActiveLights, GeomName_MatAnim0, GeomName_MatAnim1
    fields 802b90c0, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture2_FieldNames

begin Moh3_Cpt_Texture2Lightmap_FieldNames
    fields 802b92ac, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b9364, UV
    fields 802b9368, UV1
    fields 802b936c, UV2
    fields 802b9370, State, GeomName_Texture, GeomName_Texture1
    fields 802b93a0, GeomName_Texture2
    fields 802b93b4, Offset, RenderFlags, GeomName_ActiveLights, GeomName_MatAnim0
    fields 802b93b4, GeomName_MatAnim1
    fields 802b9408, GeomName_MatAnim2
    fields 802b941c, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture2Lightmap_FieldNames

begin Moh3_Cpt_Texture2Envmap_FieldNames
    fields 802b95b8, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b9670, UV
    fields 802b9674, UV1, State, GeomName_Texture, GeomName_Texture1, Offset, RenderFlags
    fields 802b9674, GeomName_ActiveLights, GeomName_MatAnim0, GeomName_MatAnim1
    fields 802b9674, GeomName_ComputationIndex
end_names Moh3_Cpt_Texture2Envmap_FieldNames

begin Moh3_Cpt_Falloff_Texture1_FieldNames
    fields 802b9864, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b991c, UV
    fields 802b9920, State, GeomName_Texture, Offset, RenderFlags, GeomName_ActiveLights
    fields 802b9920, GeomName_MatAnim0, GeomName_ComputationIndex
end_names Moh3_Cpt_Falloff_Texture1_FieldNames

begin Moh3_Cpt_Falloff_Texture2_FieldNames
    fields 802b9aac, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b9b64, UV
    fields 802b9b68, UV1, State, GeomName_Texture, GeomName_Texture1, Offset, RenderFlags
    fields 802b9b68, GeomName_ActiveLights, GeomName_MatAnim0, GeomName_MatAnim1
    fields 802b9b68, GeomName_ComputationIndex
end_names Moh3_Cpt_Falloff_Texture2_FieldNames

begin Moh3_Cpt_Falloff_Texture1Envmap_FieldNames
    fields 802b9d50, Parameters, MVMatrix, ViewMatrix, Lights, Coordinates, Colours, Normals
    fields 802b9e08, UV
    fields 802b9e0c, State, GeomName_Texture, Offset, RenderFlags, GeomName_ActiveLights
    fields 802b9e0c, GeomName_MatAnim0, GeomName_ComputationIndex
end_names Moh3_Cpt_Falloff_Texture1Envmap_FieldNames

begin Moh3_Msh_Color_FieldNames
    fields 802b9fa8, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, State
    fields 802b9fa8, ComputationIndex
end_names Moh3_Msh_Color_FieldNames

begin Moh3_Msh_Texture1_FieldNames
    fields 802ba128, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802ba1e8, UV
    fields 802ba1ec, State, Texture, RenderFlags, ComputationIndex, GeomName_MatAnim0
end_names Moh3_Msh_Texture1_FieldNames

begin Moh3_Msh_Texture1Lightmap_FieldNames
    fields 802ba344, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802ba404, UV
    fields 802ba408, UV1, State, Texture, Texture1, RenderFlags, ComputationIndex, GeomName_MatAnim0
    fields 802ba408, GeomName_MatAnim1
end_names Moh3_Msh_Texture1Lightmap_FieldNames

begin Moh3_Msh_Texture2_FieldNames
    fields 802ba5bc, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802ba67c, UV
    fields 802ba680, UV1, State, Texture, Texture1, RenderFlags, ComputationIndex, GeomName_MatAnim0
    fields 802ba680, GeomName_MatAnim1
end_names Moh3_Msh_Texture2_FieldNames

begin Moh3_Msh_Texture2Lightmap_FieldNames
    fields 802ba82c, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802ba8ec, UV
    fields 802ba8f0, UV1
    fields 802ba8f4, UV2
    fields 802ba8f8, State, Texture, Texture1
    fields 802ba914, Texture2
    fields 802ba920, RenderFlags, ComputationIndex, GeomName_MatAnim0, GeomName_MatAnim1
    fields 802ba968, GeomName_MatAnim2
end_names Moh3_Msh_Texture2Lightmap_FieldNames

begin Moh3_Msh_Texture1Envmap_FieldNames
    fields 802baaf8, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802babb8, UV
    fields 802babbc, State, Texture, RenderFlags, ComputationIndex, GeomName_MatAnim0
end_names Moh3_Msh_Texture1Envmap_FieldNames

begin Moh3_Msh_Texture2Envmap_FieldNames
    fields 802bad18, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802badd8, UV
    fields 802baddc, State, Texture, RenderFlags, ComputationIndex, GeomName_MatAnim0
end_names Moh3_Msh_Texture2Envmap_FieldNames

begin Moh3_Msh_Falloff_Texture1_FieldNames
    fields 802baf38, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802baff8, UV
    fields 802baffc, State, Texture, RenderFlags, ComputationIndex, GeomName_MatAnim0
end_names Moh3_Msh_Falloff_Texture1_FieldNames

begin Moh3_Msh_Falloff_Texture2_FieldNames
    fields 802bb154, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802bb214, UV
    fields 802bb218, UV1, State, Texture, Texture1, RenderFlags, ComputationIndex, GeomName_MatAnim0
    fields 802bb218, GeomName_MatAnim1
end_names Moh3_Msh_Falloff_Texture2_FieldNames

begin Moh3_Msh_Falloff_Texture1Envmap_FieldNames
    fields 802bb3c4, Parameters, MVMatrix, ViewMatrix, LightSources, Coordinates, Colours, Normals
    fields 802bb484, UV
    fields 802bb488, State, Texture, RenderFlags, ComputationIndex, GeomName_MatAnim0
end_names Moh3_Msh_Falloff_Texture1Envmap_FieldNames

begin Moh3_Skin_LitTextureObjectFog_FieldNames
    fields 802bb5ec, Parameters
    fields 802bb67c, PalletMatrix, Weights
    fields 802bb694, MVMatrix, ViewMatrix, LightSources, Coordinates, Normals
    fields 802bb6d0, UV
    fields 802bb6d4, Texture, State
end_names Moh3_Skin_LitTextureObjectFog_FieldNames

begin Moh3_PlayerSkin_LitTextureObjectFog_FieldNames
    fields 802bb7d0, Parameters
    fields 802bb860, PalletMatrix, Weights
    fields 802bb878, MVMatrix, ViewMatrix, LightSources, Coordinates, Normals
    fields 802bb8b4, UV
    fields 802bb8b8, Texture, State
end_names Moh3_PlayerSkin_LitTextureObjectFog_FieldNames

begin SingleDrawGouraud_FieldNames
    fields 802bb9b8, Parameters, MVMatrix, Coordinates, Colours, State
end_names SingleDrawGouraud_FieldNames

begin SingleDrawTexture_FieldNames
    fields 802bbac8, Parameters, MVMatrix, Coordinates, Colours
    fields 802bbb30, UV
    fields 802bbb34, Texture, State
end_names SingleDrawTexture_FieldNames

begin Particle_FieldNames
    fields 802bbc14, Parameters, MVMatrix, ViewMatrix, Coordinates, Normals
    fields 802bbca8, UV
    fields 802bbcac, Texture, State
end_names Particle_FieldNames
