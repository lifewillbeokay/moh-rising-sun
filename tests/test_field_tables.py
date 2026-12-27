"""Legacy property records and renderer field-name pointer arrays."""
import struct
import tempfile
import unittest
from pathlib import Path

from test_derived_initializers import original_bytes
from test_executable_boundaries import auxiliary, unique_labels
from test_initialized_data import BUILD, ROOT, manifests
from audit import load_target
from formats import Elf32
from initialized_data import dependencies, field_identifiers, field_slots, inventory, literal_offsets
from tool_runner import run


class FieldInventory(unittest.TestCase):
    def test_descriptors_and_renderer_widths(self):
        groups = inventory(ROOT, manifests())
        tables = groups["field_tables"]
        self.assertEqual(len(tables), 29)
        self.assertEqual(sum(r["size"] for r in tables.values()), 2252)
        self.assertEqual(sum(r["size"] for r in groups["field_literals"].values()), 808)
        renderers = {name: r["size"] for name, r in tables.items() if name.endswith("_FieldNames")}
        self.assertEqual(len(renderers), 25)
        for name, size in renderers.items():
            widths = groups["eagl"][name.replace("_FieldNames", "_FieldSizes")]
            self.assertEqual(size, widths["size"] + 4, name)

    def test_literal_boundaries_and_padding(self):
        self.assertEqual(literal_offsets(b"UV\0\0State\0\0\0"), [(0, "UV"), (4, "State")])
        for bad in (b"UV", b"UV\0", b"UV\0X", b"\0\0\0\0", b"UV\1\0"):
            with self.assertRaises(ValueError):
                literal_offsets(bad)


class FieldRelocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = BUILD / "data/field_tables/compiled.o"
        if not cls.path.is_file():
            raise unittest.SkipTest("Run reconstruct.py first")
        units = manifests()
        groups = inventory(ROOT, units)
        cls.rows = groups["field_tables"]
        cls.slots = field_slots(cls.rows, groups["eagl"], load_target()[1])
        cls.obj = Elf32(cls.path.read_bytes())
        cls.pools = {}
        for group in ("literals", "field_literals"):
            for row in groups[group].values():
                path = BUILD / "data" / group / (row["label"] + ".bin")
                cls.pools[row["label"]] = row["address"], path.read_bytes()
        pools = [(name, address, literal_offsets(raw)) for name, (address, raw) in cls.pools.items()]
        cls.identifiers = field_identifiers(units, BUILD, pools)

    def resolve(self, image):
        return dependencies(image, self.rows, {}, fields=self.slots, identifiers=self.identifiers)

    def test_reject_modified_field_relocations(self):
        sections = {s["name"]: s for s in self.obj.sections}
        prop = sections[".rela.data.s_coreFields"]["offset"]
        render = sections[".rela.data.Particle_FieldNames"]["offset"]
        particle = sections[".data.Particle_FieldNames"]
        end = particle["size"] - 4
        second, = struct.unpack_from(">I", self.obj.data, render + 12 + 4)
        for reason, offset, word in (
                ("addend", prop + 8, 4), ("descriptor offset", prop, 4),
                ("duplicate", render + 12, 0), ("wrong name", render + 4, second),
                ("wrong type", render + 4, second + 1), ("past last field", render, end),
                ("absolute pointer", particle["offset"], self.slots[".data.Particle_FieldNames", 0]),
                ("missing terminator", particle["offset"] + end, 1)):
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                damaged = bytearray(self.obj.data)
                struct.pack_into(">I", damaged, offset, word)
                self.resolve(Elf32(damaged))

    def test_relink_all_fields_at_companion_addresses(self):
        image = auxiliary("MOH3RDC.ELF")
        labels = unique_labels(image)
        rodata, = [s for s in image.sections if s["name"] == ".rodata"]
        raw = image.contents(rodata)

        # Find each family's displacement by a unique literal run. No pointer
        # value from the companion tables enters the test linker script.
        def displacement(anchor):
            address, text = self.pools[anchor]
            self.assertEqual(raw.count(text), 1)
            return rodata["address"] + raw.index(text) - address

        prop = displacement("pool_802a67e8")
        render = displacement("pool_802b93a0")
        self.assertNotIn(0, (prop, render))
        targets = self.resolve(self.obj)
        self.assertEqual(len(self.slots), 394)
        self.assertEqual(len(targets), 391)
        script = []
        for name, address in targets.items():
            delta = prop if name.startswith(("trigger_", "pool_802a")) else render
            moved = address + delta
            text = name.split("_", 1 if name.startswith("trigger_") else 2)[-1].encode() + b"\0"
            self.assertEqual(original_bytes(image, moved, len(text)), text)
            script.append(f"{name} = {moved:#x};")
        script.append("SECTIONS {")
        for name, row in self.rows.items():
            symbol = labels[row["symbol"]]
            self.assertEqual(symbol["size"], row["size"])
            script.append(f"  {name} {symbol['address']:#x} : {{ *({name}) }}")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "layout.ld").write_text("\n".join(script) + "\n}\n")
            run([ROOT / "build/tools/powerpc-eabi-ld", "-T", "layout.ld", "-o", "test.elf", self.path],
                work, work / "link.log")
            linked = Elf32((work / "test.elf").read_bytes())
            sections = {s["name"]: s for s in linked.sections}
            for name, row in self.rows.items():
                address = labels[row["symbol"]]["address"]
                self.assertEqual(sections[name]["address"], address)
                self.assertEqual(linked.contents(sections[name]), original_bytes(image, address, row["size"]))
