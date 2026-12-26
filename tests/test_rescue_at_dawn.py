"""Reproduce the US GameCube Mission 10 evidence. See docs/research/rescue-at-dawn.md.

AI-assisted. The optional retail checks read local files and never export game data.
"""

import hashlib
import os
import re
import struct
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from mac_port.disc import Disc, builtin, string_at, u32

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from audit import load_target


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(disc, path):
    offset, size = disc.files[path]
    if size > 64 * 1024 * 1024:
        raise ValueError(f"Unexpected size for {path}")
    return disc.image.read(offset, size)


def archive(data):
    """Index the two VIV variants used here. Keep only one archive in memory."""
    if data.startswith(b"\xc0\xfb") and len(data) >= 6:
        pos, width, count = 6, 3, int.from_bytes(data[4:6], "big")
    elif data.startswith(b"BIGF") and len(data) >= 16:
        pos, width, count = 16, 4, int.from_bytes(data[8:12], "big")
    else:
        raise ValueError("Unknown VIV header")
    first = len(data)
    entries = {}
    for _ in range(count):
        if pos + 2 * width >= first:
            raise ValueError("Truncated VIV directory")
        start = int.from_bytes(data[pos : pos + width], "big")
        pos += width
        size = int.from_bytes(data[pos : pos + width], "big")
        pos += width
        first = min(first, start)
        end = data.index(b"\0", pos, first)
        name = data[pos:end].decode("ascii")
        if not name or name in entries or start + size > len(data):
            raise ValueError(f"Invalid VIV member {name!r}")
        entries[name] = data[start : start + size]
        pos = end + 1
    return entries


def english(files, group, stem):
    """Preserve row order and duplicate IDs. English lengths include the NUL."""
    ids = files[f"{group}@{stem}.als"].decode("ascii").splitlines()
    base = f"{group}@ENGLISH@{stem}"
    lengths = files[base + ".off"]
    data = files[base + ".str"]
    if len(lengths) != 2 * (1 + len(ids)):
        raise ValueError("Mismatched alias and length tables")
    count, *sizes = struct.unpack(f"<{len(ids) + 1}H", lengths)
    if count != len(ids) or sum(sizes) != len(data):
        raise ValueError("Mismatched string count or total length")
    rows = []
    pos = 0
    for key, size in zip(ids, sizes):
        value = data[pos : pos + size]
        if not value.endswith(b"\0") or b"\0" in value[:-1]:
            raise ValueError(f"Bad string boundary at {key}")
        rows.append((key, value[:-1].decode("latin-1")))
        pos += size
    return rows


def placements(data):
    """BPD v13 object headers and string indices, including co-op and multiplayer."""
    if u32(data, 0) != 13:
        raise ValueError("Expected BPD v13")
    base = u32(data, 84)
    names = [string_at(data, base + u32(data, base + 4 + 4 * i)) for i in range(u32(data, 80))]
    pos = u32(data, 72)
    for _ in range(u32(data, 76)):
        name, kind, size = struct.unpack_from("<III", data, pos)
        if size < 60 or pos + size > len(data):
            raise ValueError("Invalid BPD record")
        yield names[name], names[kind], names, data[pos : pos + size]
        pos += size
    if pos != u32(data, 64):
        raise ValueError("Unexpected end of BPD objects")


def code_blocks(data):
    """CBS has one or more little-endian word arrays followed by padding."""
    if not data.startswith(b"BSSCRIPTFILETAG"):
        raise ValueError("Expected CBS")
    pos = 104
    for _ in range(u32(data, 100)):
        size = 4 * u32(data, pos)
        pos += 4
        if pos + size > len(data):
            raise ValueError("Truncated CBS block")
        yield data[pos : pos + size]
        pos += size
    if data[pos:] != b"PADDING PADDING\0":
        raise ValueError("Unexpected CBS trailer")


class ReaderTests(unittest.TestCase):
    def test_directory_widths_and_bounds(self):
        for width, head in [(3, b"\xc0\xfb\0\x0a\0\1"), (4, struct.pack(">4sIII", b"BIGF", 28, 1, 26))]:
            start = len(head) + 2 * width + 2
            data = head + start.to_bytes(width, "big") + (2).to_bytes(width, "big") + b"x\0ok"
            self.assertEqual(archive(data), {"x": b"ok"})
            with self.assertRaises(ValueError):
                archive(data[:-1])
        with self.assertRaises(ValueError):
            archive(b"unknown")

    def test_duplicates_and_wrong_boundaries(self):
        files = {"g@t.als": b"a\r\na\r\n", "g@ENGLISH@t.str": b"x\0yy\0",
                 "g@ENGLISH@t.off": struct.pack("<3H", 2, 2, 3)}
        self.assertEqual(english(files, "g", "t"), [("a", "x"), ("a", "yy")])
        files["g@ENGLISH@t.off"] = struct.pack("<3H", 2, 3, 2)
        with self.assertRaises(ValueError):
            english(files, "g", "t")

    def test_multiple_code_blocks(self):
        data = b"BSSCRIPTFILETAG".ljust(100, b"\0") + struct.pack("<5I", 2, 1, 7, 1, 8)
        self.assertEqual([u32(b, 0) for b in code_blocks(data + b"PADDING PADDING\0")], [7, 8])
        with self.assertRaises(ValueError):
            list(code_blocks(data[:-1]))


class RescueAtDawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [os.environ.get(f"MOHRS_DISC{i}") for i in (1, 2)]
        if not all(paths):
            raise unittest.SkipTest("Set both MOHRS_DISC1 and MOHRS_DISC2 to verify the retail evidence")
        _, cls.elf = load_target()
        cls.discs = [Disc(path, i, cls.elf.data) for i, path in enumerate(paths, 1)]

    def shared(self, path):
        data = read(self.discs[0], path)
        self.assertEqual(digest(data), digest(read(self.discs[1], path)), path)
        return data

    def symbol_bytes(self, name):
        (symbol,) = (s for s in self.elf.symbols() if s["name"] == name)
        section = self.elf.sections[symbol["section"]]
        start = symbol["address"] - section["address"]
        return self.elf.contents(section)[start : start + symbol["size"]]

    def test_campaign_route(self):
        table = self.symbol_bytes("s_nextLevel")
        self.assertEqual(table.hex(), "000b03040507000809000002")
        shell = archive(self.shared("DATA/SHELL/shell.viv"))
        for prefix, mode, stages in [("Level", 1, [1, 11, 2, 3, 4, 5, 7, 8, 9]),
                                     ("CoopLevel", 5, [1, 11, 2, 3, 4, 5, 7, 8])]:
            # HandlerMapOverlay changes the successor of 8 in co-op.
            route = bytearray(table)
            route[8] = 0 if mode == 5 else 9
            self.assertEqual([route[i] for i in stages], stages[1:] + [0])
            name = prefix + "10.fng"
            self.assertTrue(name.encode() + b"\0" in self.elf.data, name)
            self.assertNotIn(name, set(shell))
            self.assertEqual({k for k in shell if re.fullmatch(prefix + r"\d+\.fng", k)},
                             {f"{prefix}{n:02}.fng" for n in stages})
            for disc in self.discs:
                self.assertFalse(any(k.lower().startswith(f"data/{mode}/{mode}_10/") for k in disc.files))
            for n in stages:
                self.assertTrue(any(f"DATA/{mode}/{mode}_{n}/comp.viv" in d.files for d in self.discs))

    def test_loading_and_movie_stubs(self):
        solo, coop = (self.shared(f"DATA/LOADING/{i}/load{i}_10.gsh") for i in (1, 5))
        self.assertEqual(digest(solo), "499bafed2ab3ffecf5c790d9651ebc7aafe870b2b947364449b15f056ddab51a")
        self.assertEqual(digest(coop), "00db34064b5f05ca37dabc802da5ce3479814b9c8e5c9c1424f5ed8a984d9ed8")
        self.assertEqual([i for i, (a, b) in enumerate(zip(solo, coop)) if a != b], [0x46278])
        self.assertEqual(solo[0x30:0x38].hex(), "19046020028001c0")
        palette = struct.unpack_from(">256H", solo, 0x46060)
        self.assertGreaterEqual(min(palette), 0x8000)

        # Opaque RGB5A3 palette, CI8 tiles of 8x4. Hash row-major RGBA in memory.
        def expand(c):
            return (c << 3) | (c >> 2)

        rgba = [bytes((expand((p >> 10) & 31), expand((p >> 5) & 31), expand(p & 31), 255))
                for p in palette]
        pixels = hashlib.sha256()
        for y in range(448):
            row = 0x40 + (y // 4) * 80 * 32 + (y % 4) * 8
            for x in range(row, row + 80 * 32, 32):
                pixels.update(b"".join(rgba[index] for index in solo[x:x+8]))
        self.assertEqual(pixels.hexdigest(), "21a5ec4c81daf3677570db73f3d6fb42d6b0e63bab12ce7d2c55d898c5894072")
        for disc in self.discs:
            self.assertFalse(any(k.lower().endswith(("/lv_10in.mad", "/lv_10out.mad")) for k in disc.files))
        for ext in ("loc", "stf"):
            intro, outro = (self.shared(f"DATA/LOCALIZE/{part}/1_10.{ext}") for part in ("INTRO", "OUTRO"))
            self.assertEqual(digest(intro), digest(outro))
            self.assertEqual(len(intro), 544 if ext == "loc" else 175)
            if ext == "loc":
                self.assertEqual(u32(intro, 12), 13)
                for offset in struct.unpack_from("<13I", intro, 16):
                    self.assertEqual(intro[offset:offset+4], b"LOCL")
                    self.assertFalse(intro[offset+32:offset+u32(intro, offset+4)].strip(b" \0"))

    def test_localization(self):
        shared = self.shared("DATA/LOCALIZE/Global.viv")
        self.assertEqual(digest(shared), "3631d0b0de265b8de140324f9f320621fd0e3762d62809ca03bfc913b412b282")
        global_files = archive(shared)
        shell = global_files["Global@ENGLISH@shell.loc"].splitlines()
        for label, name in [("MISSION9_TEXT", "Supercarrier Sabotage"),
                            ("MISSION10_TEXT", "Rescue at Dawn"), ("RESCUE_AT_DAWN", "Rescue at Dawn")]:
            i = shell.index(b"[LABEL] " + label.encode())
            self.assertEqual(shell[i + 5], b"[ENGLISH] " + name.encode())
        prompts = english(global_files, "Global", "prompts")
        self.assertEqual(prompts[235], ("LandmarkStamp1_10", "Philippines"))
        self.assertEqual(prompts[247], ("TimeStamp1_10", ""))
        objectives = [k for k, _ in prompts if k.startswith("1_10Objective")]
        suffixes = ("InfiltrateCamp OpenMainGate RescuePOW0 RescuePOW1 RescuePOW2 RescuePOW3 "
                    "RescueBrother EliminateCommanderShima DestroyPlane GetOutOfPlane RescuedEdwinRose")
        self.assertEqual(objectives, ["1_10Objective" + s for s in suffixes.split()])
        self.assertEqual([k for k, _ in prompts[952:963]], objectives)
        rows = []
        expected = {
            "1": "311084d630edd802406ece5c4f9a38ae1084241331b1d5879f09eccc397d4903",
            "5": "76720826e2295e840b1fc348dd6f2702dd28edfc3157e2b64138743f97970155",
        }
        for mode, sha in expected.items():
            data = self.shared(f"DATA/LOCALIZE/{mode}.viv")
            self.assertEqual(digest(data), sha)
            files = archive(data)
            stem = mode + "_10"
            languages = {k.split("@")[1] for k in files if k.endswith(f"@{stem}.str")}
            self.assertEqual(len(languages), 13)
            self.assertEqual(languages, {k.split("@")[1] for k in files if k.endswith(f"@{stem}.off")})
            lines = english(files, mode, stem)
            self.assertEqual(len(lines), 56)
            self.assertEqual(len(files[f"{mode}@{stem}.als"]), 1603)
            self.assertEqual(len(files[f"{mode}@ENGLISH@{stem}.str"]), 5290 if mode == "1" else 5284)
            self.assertEqual(len(set(k for k, _ in lines)), 54)
            self.assertEqual(lines[23], lines[24])
            self.assertEqual(lines[45], lines[46])
            self.assertIn("cemetery", lines[3][1])
            self.assertIn("disable the alarm", lines[3][1])
            self.assertEqual(lines[41][0], "Shima_PutHimInCar_3095")
            self.assertIn("Cabanatuan", lines[52][1])
            self.assertEqual(lines[55][0], "Griffin_ShimasDead_3119")
            rows.append(lines)
        solo, coop = rows
        self.assertEqual([i for i in range(56) if solo[i] != coop[i]], [37])
        self.assertEqual(solo[37][0], "Prisoner2_YouLookLikeAGuy_3090")
        self.assertEqual(solo[37][0], coop[37][0])
        self.assertEqual(solo[37][1].replace("kinda ", ""), coop[37][1])

    def archives(self, suffix):
        for disc in self.discs:
            for path in disc.files:
                if path.endswith(suffix):
                    yield path.split("/")[2], archive(read(disc, path))

    def test_environment_search(self):
        # Scope the negative result to explicit markers in names and stored bytes.
        markers = (b"1_10_", b"5_10_", b"m10l_", b"level_10/", b"cabanatuan",
                   b"rescue_at_dawn", b"luzon", b"seaplane", b"holodeck", b"sweatbox")
        counts = Counter()
        archives = members = 0
        for stage, files in self.archives(".viv"):
            archives += 1
            members += len(files)
            for key, data in files.items():
                ext = key.rsplit(".", 1)[-1]
                if ext not in {"msh", "gsh", "cpt", "cdb", "rtc", "csf", "o", "col"}:
                    continue
                counts[ext] += 1
                name = key.lower().encode()
                lower = data.lower()
                for marker in markers:
                    if marker in name or marker in lower:
                        self.fail(f"Inspect {stage}/{key} for {marker!r}")
        self.assertEqual((archives, members), (95, 18307))
        self.assertEqual(counts, dict(msh=1607, gsh=2155, cpt=460, cdb=460,
                                      rtc=432, csf=2572, o=1082, col=84))

    def test_animation_references(self):
        paths = set()
        sources = defaultdict(set)
        occurrences = 0
        for stage, files in self.archives("/level.viv"):
            if stage == "5_5":
                self.assertEqual(len(files["M10L_012.aso"]), 2280)
                self.assertEqual(digest(files["M10L_012.aso"]),
                                 "cf27ad03c3d2f8e9f722852e142ac812de513e5b09d3713c203f714537271368")
            for name, data in files.items():
                if not name.endswith(".aso"):
                    continue
                for path in re.findall(rb"Gags/level_10/[^\0]+", data):
                    self.assertRegex(path, rb"^Gags/level_10/M10L_\d{3}/Animations/M10\d{4}_")
                    occurrences += 1
                    paths.add(path)
                    sources[name].add(stage)
        self.assertEqual((occurrences, len(paths)), (84, 17))
        self.assertEqual(sources, {
            "M10L_012.aso": {"5_1", "5_2", "5_3", "5_4", "5_5", "5_7", "5_8"},
            "m05l_008.aso": {"1_5", "5_5"}, "m05l_011.aso": {"1_5", "5_5"},
            "m05l_013.aso": {"1_5", "5_5"}, "m07l_023.aso": {"1_7", "5_7"},
            "m07l_027.aso": {"1_7"}, "m08l_009.aso": {"5_8"},
        })
        self.assertIn(b"Gags/level_10/M10L_012/Animations/M101202_Donny_intocar_tiedHands", paths)
        self.assertEqual({int(p.split(b"/")[-1][1:7]) for p in paths},
                         set(range(101201, 101213)) | {100301, 100402, 100403, 101902, 102001})

    def test_mechanical_reuse(self):
        door = "1_10_seaplaneHolodeckattatch.mvd"
        left, right = "M109005_Truck_Explode_Left.mvd", "M109006_Truck_Explode_Right.mvd"
        sources = defaultdict(set)
        hashes = defaultdict(set)
        for stage, files in self.archives("/mvd.viv"):
            for name in (door, left, right):
                if name in files:
                    self.assertEqual(len(files[name]), 80 if name == door else 6416)
                    sources[name].add(stage)
                    hashes[name].add(digest(files[name]))
        self.assertEqual(sources, {door: {"1_5", "5_5", "1_7", "5_7"},
                                   left: {"1_7", "5_7"}, right: {"1_7", "5_7"}})
        self.assertTrue(all(len(values) == 1 for values in hashes.values()))
        for stage in ("1_7", "5_7"):
            files = archive(read(self.discs[1], f"DATA/{stage[0]}/{stage}/level.viv"))
            self.assertIn("1_07_JapaneseTruck.msh", set(files))
            objects = {name: (kind, names, obj) for name, kind, names, obj in placements(files[stage + "_P.bpd"])}
            kind, names, obj = objects["JPAQ_IMech_AnimatedSuperDestructMech_Truck"]
            self.assertEqual(kind, "AnimatedSuperDestructMech")
            self.assertTrue(names[u32(obj, 0x40)].endswith("1_07_JapaneseTruck.crp"))
            for offset, motion in [(0xc0, left), (0xc8, right)]:
                self.assertEqual(names[u32(obj, offset)], "Mechanics\\1\\10\\" + motion)
            kind, names, obj = objects["A_P_mech_teleporter"]
            self.assertEqual(kind, "AnimatedPlayerMech")
            self.assertTrue(names[u32(obj, 0x40)].endswith("1_10_seaplane_holodeck_door.crp"))

    def test_alarm_evidence(self):
        # Resolve the seven call slots by ELF symbols, then check every level's table.
        names = {s["address"]: s["name"] for s in self.elf.symbols() if s["name"].startswith("BIFunc_")}
        table = self.symbol_bytes("g_BIFCRCArray")
        slots = {}
        for slot, (crc, address) in enumerate(struct.iter_unpack(">II", table)):
            if "Alarm" in names.get(address, ""):
                slots[slot] = crc
        self.assertEqual(list(slots), list(range(409, 416)))
        patterns = {s: struct.pack("<I", builtin(s)) for s in slots}
        objects = scripts = blocks = levels = npcs = 0
        alarm_objects = []
        for stage, files in self.archives("/level.viv"):
            levels += 1
            bif = files["bsbifunc.dat"]
            for slot, crc in slots.items():
                entry = 20 + 16 * slot
                self.assertEqual(u32(bif, entry + 4), crc)
                self.assertEqual(u32(bif, entry + 8) & 0xffff, slot)
            for name, kind, _, obj in placements(files[stage + "_P.bpd"]):
                objects += 1
                if "alarm" in (name + kind).lower():
                    coords = tuple(round(v, 2) for v in struct.unpack_from("<3f", obj, 48))
                    alarm_objects.append((stage, name, kind, coords))
            if "NPC.cbs" in files:
                npcs += 1
                self.assertIn(b"M032202_Jsoldier_pulling_alarm_switch", files["Alarm.aso"])
            for key, data in files.items():
                if not key.endswith(".cbs"):
                    continue
                scripts += 1
                hits = Counter()
                for block in code_blocks(data):
                    blocks += 1
                    for slot, pattern in patterns.items():
                        start = block.find(pattern)
                        while start >= 0:
                            if start % 4 == 0:
                                hits[slot] += 1
                            start = block.find(pattern, start + 1)
                expected = {411: 3, 412: 1, 413: 6, 414: 5} if key == "NPC.cbs" else {}
                self.assertEqual(hits, expected, (stage, key))
        self.assertEqual((levels, objects, scripts, blocks, npcs), (28, 24315, 2238, 2543, 19))
        self.assertCountEqual(alarm_objects, [
            (stage, f"SoundDefTrigger_Alarm Box {i}", "SoundDefTrigger", coords)
            for stage in ("1_1", "5_1")
            for i, coords in enumerate(((0.78, -5.12, 0.55), (-33.17, 1.85, 1.07)), 1)
        ])
