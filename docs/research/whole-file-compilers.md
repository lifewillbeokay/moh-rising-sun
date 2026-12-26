# Compiler findings from whole source files

Thanks to [kyleckroeger](https://github.com/kyleckroeger) for sharing his
[whole-file reconstruction][notes] in [issue #143][issue]. Combining fragments
exposes decisions that are hard to see in isolation. For example, an optimizer
can change the order of functions while leaving every function the same size.

We checked selected examples from [Kyle’s revision `0d49bf5c`][revision]
against the pinned US GameCube `MOH3RDVD.ELF`. The settings below reproduce
specific results. The original compiler release and command lines remain
unknown. This repository keeps the [existing unit profiles][project].

## Global constructors and destructors

The original symbol table has 134 defined functions starting with
`_GLOBAL_.I.` and none starting with `_GLOBAL_.D.`. The two words in
`.dtors` are the sentinels `-1` and `0`. There are no function pointers
between them.

To check the spelling of the SN option, compile the following as C++ with
`ngccc -O2 -G0 -fno-exceptions -S probe.cpp -o probe.s`. Add one option
at a time and inspect the generated names and sections.

```cpp
struct Guard { Guard(); ~Guard(); };
Guard g;
```

| ProDG | Extra option | Observed result |
| --- | --- | --- |
| 3.8.1 and 3.9.3 | None | Both routines and a `.dtors` entry |
| 3.9.3 | `-fno-static-dtor` | Accepted, both routines and the entry remain |
| 3.9.3 | `-fno-static-dtors` | Only the startup routine remains |
| 3.8.1 | Either spelling | Compiler rejects the option |

The final **s** matters. With the plural option, Kyle could declare the
maps in [ScriptedGag.cpp][gag] as global objects. Removing it produced
an extra exit routine and a `.dtors` entry. The executable alone cannot
tell us whether the original compiler suppressed a routine or the linker
discarded it.

## EAGL function order and inlining

Kyle found that `-O3` helps reproduce the render library. His manifests
usually express this as `-O2 -finline-functions`. We built two of his
units with each spelling and with plain `-O2`, holding the other flags,
headers, source order and link addresses fixed.

| Unit | Result with either inlining profile | Effect of plain `-O2` |
| --- | --- | --- |
| [device_cmn.cpp][device], ProDG 3.9.3 | All 644 code bytes and the data, BSS layout and constructor entry matched | All 12 function sizes stayed the same, but 11 offsets changed. The static initialization helper moved from first to eleventh. |
| [BoneMask.cpp][bone], ProDG 3.8.1 | All 524 code bytes matched across six functions | The code shrank to 444 bytes. The complement operator (`operator~`) shrank from 188 to 108 bytes. |

These checks used the [unit verifier][verifier] on each linked object.
Kyle reports mixed results for other animation files. In particular,
`CompoundChannel.cpp` and `FnRunBlender.cpp` match without the extra
inlining option in his source order. Check the whole file before changing
a library profile.

## Player math

Kyle’s [player.cpp profile][player] applies `-ffast-math` across the file,
including its template instantiations. Removing that one flag changed the
size of `CPlayerObject::BeginUpdate` from the original 12,736 bytes to
12,660. We compared 142 retained functions in the object’s main `.text`
section. With the flag, all 142 matched their original sizes. Without it,
114 did.

This experiment compared symbol sizes before linking. It excludes discarded
bodies and separate template sections. A size match alone cannot establish
instruction identity or floating-point behavior.

## EA sound sources

The fork keeps the file names recorded by the executable and explicitly
selects C++ with `-xc++` for 115 files ending in `.c` under `src/sound/ea/`.
Of those, 64 define functions with C++ mangled names present in the original.
The language of the other 51 is inferred from the library. The fork builds
`path.c` as C.

For example, [slib.c][slib] defines `iSNDcalcvol__Fi` at `0x802251e4`.
With the fork’s C++ profile, our verifier matched all 380 code bytes and
32 read-only data bytes. Compiling that source as C failed in the shared
header. Our [corresponding fragment][volume] already uses a `.cpp` extension.

## Why a rebuilt object can have a different hash

SN puts a six-character suffix after the filename in some unnamed namespace
symbols. Kyle [identified the suffix][process] as the compiler’s process
number in base 62, least significant digit first. The alphabet is
`a–z`, `A–Z`, then `0–9`. For example, `QFaaaa` decodes to 1,964.

We found 14 distinct filename and suffix pairs in the original symbols
matching `_GLOBAL_.N.<path>.cpp<suffix>`. All 12 distinct suffixes decode
to multiples of four. This is consistent with Kyle’s explanation.

In our rebuild, `skeletondata_attachpoints` and `skeletondata_cache` both
produced different object hashes. Comparing each file with the previous
verified build isolated the changes to these suffixes in `.strtab`, which
is outside the loaded image. The [existing checks][namespaces] preserve
native symbol names and still require every loaded byte to match.

## Interpreting leftover constants

Kyle’s [notes on shared strings and inline methods][notes] explain why a
file can contain constants that no surviving function references. A header
can contribute a string as the compiler reads an inline body. Several files
can emit a weak copy of a method and keep their own constants after the
linker selects a single copy of the code. Check header order, class tables
and discarded copies before assigning a constant to a new function.

The fork documents speculative stand-ins for some removed functions. A
surviving constant alone cannot establish a missing body or its name.
Those stand-ins and the fork’s template accounting stay outside this
repository’s [progress totals][progress].

[notes]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/docs/WholeFiles.md
[issue]: https://github.com/lifewillbeokay/moh-rising-sun/issues/143
[revision]: https://github.com/kyleckroeger/moh-rising-sun-decomp/tree/0d49bf5cbf8bfd32357a7289de50552b5c204963
[project]: ../../config/GR8E69/project.json
[gag]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/config/GR8E69/ai_ScriptedGag.json
[device]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/config/GR8E69/eagl_device_cmn.json
[bone]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/config/GR8E69/eagl_anim_bone_mask.json
[player]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/config/GR8E69/player.json
[slib]: https://github.com/kyleckroeger/moh-rising-sun-decomp/blob/0d49bf5cbf8bfd32357a7289de50552b5c204963/config/GR8E69/sound_slib_calcvol.json
[verifier]: ../../tools/project_build.py
[volume]: ../../src/sound/ea/slib_calcvol.cpp
[process]: https://github.com/kyleckroeger/moh-rising-sun-decomp/commit/66cddf745f3e50957805bba121511dcfe0bff377
[namespaces]: ../Progress.md#sn-unnamed-namespaces
[progress]: ../Progress.md#counting-rules
