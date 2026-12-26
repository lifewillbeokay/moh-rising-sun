"""Independent numeric, layout and relocation checks for generated data."""
import json
import math
import struct
import tempfile
import unittest
from pathlib import Path

from test_executable_boundaries import ROOT, auxiliary, unique_labels
from formats import Elf32
from initialized_data import dependencies, inventory
from tool_runner import run

BUILD = ROOT / "build/reconstruction/data"


def original_bytes(image, address, size):
    section, = [s for s in image.sections if s["flags"] & 2 and
                s["address"] <= address < address + size <= s["address"] + s["size"]]
    start = address - section["address"]
    return image.contents(section)[start:start + size]


class NumericDataInventory(unittest.TestCase):
    def test_audio_pad_and_platform_objects(self):
        # Run in public CI, where the original executables are absent.
        config = ROOT / "config/GR8E69"
        files = json.loads((config / "project.json").read_text())["units"]
        rows = inventory(ROOT, [json.loads((config / name).read_text()) for name in files])
        for group, count, size in (("audio_tables", 6, 1228), ("pad", 7, 248), ("platform", 3, 32)):
            objects = rows[group].values()
            self.assertEqual(len(objects), count)
            self.assertEqual(sum(row["size"] for row in objects), size)
            self.assertTrue(all(row["symbol"] and row["section"] in (".data", ".sdata") for row in objects))


class DerivedInitializers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (BUILD / "gains/compiled.elf").exists():
            raise unittest.SkipTest("Requires a local reconstruction")
        config = ROOT / "config/GR8E69"
        files = json.loads((config / "project.json").read_text())["units"]
        cls.rows = inventory(ROOT, [json.loads((config / name).read_text()) for name in files])

    def test_compressor_and_pitch_against_real_exponentials(self):
        # The source uses integer recurrences. Check each position directly.
        expected = []
        for row in range(21):
            start, end = (row, 10) if row <= 10 else (row - 10, row - 11)
            for i in range(1, 161):
                attenuation_db = 0.4 * ((160 - i) * start + i * end) / 160
                expected.append(math.floor(32768 * 10 ** (-attenuation_db / 20)))
        gains = BUILD / "gains"
        self.assertEqual((gains / "__AXCompressorTable.bin").read_bytes(), struct.pack(">3360H", *expected))
        pitch = bytes(min(255, int(256 * (2 ** (i / 256) - 1))) for i in range(1, 257))
        self.assertEqual((gains / "sndcents.bin").read_bytes(), pitch)
        codes = [float(c * (4096 >> shift)) for shift in range(16)
                 for c in (*range(8), *range(-8, 0))]
        self.assertEqual((gains / "_3Snd.xatablef.bin").read_bytes(), struct.pack(">256f", *codes))

    def test_mixer_copies_cover_only_unrouted_outputs(self):
        routes = (BUILD / "routing/mapchannel.bin").read_bytes()
        copies = (BUILD / "routing/tablecopyto.bin").read_bytes()
        for inputs in range(1, 7):
            for outputs in range(1, 7):
                offset = ((inputs - 1) * 6 + outputs - 1) * 6
                active = [x - 1 for x in routes[offset:offset + 6] if x]
                self.assertEqual(len(active), len(set(active)))
                self.assertTrue(all(0 <= x < outputs for x in active))
                if inputs == outputs:
                    self.assertEqual(active, list(range(inputs)))
                if inputs > outputs:
                    self.assertFalse(active)
                limit = 5 if outputs == 6 and 1 < inputs < 6 else outputs
                used = set(active)
                for src in range(6):
                    start = (offset + src) * 6
                    row = copies[start:start + 6]
                    for dst in row[:row.index(255)]:
                        self.assertTrue(src < dst < limit)
                        self.assertNotIn(dst, used)
                        self.assertEqual(src, max(i for i in active if i < dst))
                        used.add(dst)
                    self.assertEqual(set(row[row.index(255):]), {255})
                self.assertEqual(used, set(range(limit)) if inputs <= outputs else set())

    def test_microtalk_prefixes_and_residuals(self):
        # Expand each prefix, in consumption order, over all unused high bits.
        audio = BUILD / "audio_tables"
        lookup = (audio / "_3Snd.index_table.bin").read_bytes()
        records = list(struct.iter_unpack(">IIf", (audio / "_3Snd.decode_table.bin").read_bytes()))
        self.assertEqual(len(records), 29)
        self.assertEqual(set(lookup), set(range(29)))
        for row in range(2):
            escape = "1" * (7 - row)
            leaves = {"00": (0, 0), escape + "0": (1, 0), escape + "1": (0, 0)}
            for magnitude in range(1, 7):
                if magnitude == 1:
                    negative, positive = ("01", "10") if row == 0 else ("010", "011")
                else:
                    prefix = "1" * (magnitude - row) + "0"
                    negative, positive = prefix + "0", prefix + "1"
                leaves[negative] = (int(magnitude > 1), -magnitude)
                leaves[positive] = (int(magnitude > 1), magnitude)
            seen = set()
            for bits, (next_row, residual) in leaves.items():
                for window in range(int(bits[::-1], 2), 256, 1 << len(bits)):
                    self.assertNotIn(window, seen)
                    seen.add(window)
                    index = lookup[256 * row + window]
                    self.assertEqual(records[index], (next_row, len(bits), residual))
                    if bits.startswith(escape):
                        self.assertEqual(index, row + 2 * int(bits[-1]))
            self.assertEqual(len(seen), 256)

    def test_audio_coefficients(self):
        audio = BUILD / "audio_tables"
        levels = struct.unpack(">64f", (audio / "_3Snd.coeff_table.bin").read_bytes())
        self.assertEqual((levels[0], levels[32]), (0, 0))
        self.assertTrue(all(a < b for a, b in zip(levels[1:], levels[2:])))
        self.assertEqual(levels[1:32], tuple(-x for x in levels[:32:-1]))
        xa = struct.unpack(">8f", (audio / "_3Snd.xafilterf.bin").read_bytes())
        self.assertEqual([x * 64 for x in xa], [0, 60, 115, 98, 0, 0, -52, -55])

    def test_pad_messages_and_impulses(self):
        pad = BUILD / "pad"

        def message(action):
            value = 0xffffffff
            for c in ("Pad_" + action).upper().encode("ascii"):
                value = (value + (value << 5) + c) & 0xffffffff
            return value

        actions = ["Accept", "Back", "Start", "LTrigger", "RTrigger"] + [f"Button{i}" for i in range(10)]
        for table, suffix in (("PadButtonHash", ""), ("PadReleasedHash", "_Released")):
            expected = [0] * 4 + [message(action + suffix) for action in actions]
            self.assertEqual((pad / (table + ".bin")).read_bytes(), struct.pack(">19I", *expected))
        held = [message(action + "_Held") for action in actions[3:5]]
        self.assertEqual((pad / "PadButtonHeldHash.bin").read_bytes(), struct.pack(">2I", *held))

        directions = ["Up", "UpRight", "Right", "DownRight", "Down", "DownLeft", "Left", "UpLeft"]
        messages = struct.unpack(">8I", (pad / "FEDirection_Message.bin").read_bytes())
        self.assertEqual(list(messages), [message(d) for d in directions])
        cardinal = ["Up", "Down", "Left", "Right"]
        impulses = list(struct.iter_unpack(">BBH", (pad / "ImpulseDir.bin").read_bytes()))
        self.assertEqual(sorted(d for _, _, d in impulses), list(range(8)))
        for i, (first, second, direction) in enumerate(impulses):
            self.assertEqual(second == 255, i >= 4)
            name = cardinal[first] + ("" if second == 255 else cardinal[second])
            self.assertEqual(directions[direction], name)

    def test_video_mode_geometry_and_filter(self):
        for row in self.rows["video_modes"].values():
            mode = (BUILD / "video_modes" / (row["label"] + ".bin")).read_bytes()
            standard, fb, efb, xfb, x, y, width, height = struct.unpack_from(">I7H", mode)
            self.assertEqual((fb, efb, xfb), (width, height, height))
            self.assertEqual(width + 2 * x, 720)
            self.assertEqual(height + 2 * y, 574 if standard == 4 else 480)
            self.assertEqual(mode[26:50], bytes([6]) * 24)
            taps = mode[50:57]
            self.assertEqual(taps, taps[::-1])
            self.assertEqual(sum(taps), 64)

    def test_newlib_rejects_a_wrong_stream_offset(self):
        obj = Elf32((BUILD / "reentrancy/compiled.o").read_bytes())
        rows = self.rows["reentrancy"]
        self.assertEqual(dependencies(obj, rows, {}), {})
        reloc, = [s for s in obj.sections if s["name"] == ".rela.data.impure_data"]
        damaged = bytearray(obj.data)
        struct.pack_into(">i", damaged, reloc["offset"] + 8, 0)
        with self.assertRaisesRegex(ValueError, "Newlib state pointer"):
            dependencies(Elf32(damaged), rows, {})

    def test_independent_companion_layout(self):
        image = auxiliary("MOH3RDC.ELF")
        labels = unique_labels(image)
        for group in ("gains", "routing", "video_modes", "audio_tables", "pad", "platform"):
            for row in self.rows[group].values():
                symbol = labels[row["symbol"]]
                self.assertEqual(symbol["size"], row["size"])
                expected = original_bytes(image, symbol["address"], row["size"])
                self.assertEqual((BUILD / group / (row["label"] + ".bin")).read_bytes(), expected)

        # Relocate the same object to the three addresses in the second
        # image. The C locale has no sized symbol, so follow its pointer.
        state = labels["impure_data"]["address"]
        locale, = struct.unpack(">I", original_bytes(image, state + 52, 4))
        places = {".rodata.pool_802bfeb0": locale, ".data.impure_data": state,
                  ".sdata._impure_ptr": labels["_impure_ptr"]["address"]}
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            script = [f"{name} {address:#x} : {{ *({name}) }}" for name, address in places.items()]
            (work / "layout.ld").write_text("SECTIONS {\n" + "\n".join(script) + "\n}\n")
            run([ROOT / "build/tools/powerpc-eabi-ld", "-T", "layout.ld", "-o", "test.elf",
                 BUILD / "reentrancy/compiled.o"], work, work / "link.log")
            linked = Elf32((work / "test.elf").read_bytes())
            for name, address in places.items():
                section, = [s for s in linked.sections if s["name"] == name]
                self.assertEqual(section["address"], address)
                self.assertEqual(linked.contents(section), original_bytes(image, address, section["size"]))
