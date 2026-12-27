"""Assemble reviewed GR8E69 data objects independently of the code units.

The original supplies comparison evidence only. Placement comes from the
manifests. Field pointers resolve to identifiers in source-built sections.
"""
import json
import re
import struct

from formats import Elf32
from tool_runner import run, sha256

# All initialized, non-executable sections in the US DVD target.
# Start, size and ELF flags, checked against the pinned image at build time.
SECTIONS = {
    ".ctors": (0x802959a0, 544, 3),
    ".dtors": (0x80295bc0, 8, 2),
    ".rodata": (0x80295be0, 178834, 2),
    ".data": (0x802c1680, 181880, 3),
    ".sdata": (0x80451220, 3308, 3),
    ".sdata2": (0x804527a0, 3614, 3),
}
LISTS = {".ctors.ctor_count": (0x802959a0, 4), ".ctors.ctor_end": (0x80295bbc, 4),
         ".dtors.dtor_list": (0x80295bc0, 8)}

# Keep these embedded payloads on the user's disc. Only their extents are
# public. Test both code-unit and standalone initializers against the spans.
PRIVATE_PAYLOADS = (
    (0x802c5d94, 2048),   # icon
    (0x802c6594, 6144),   # banner
    (0x802c7fc0, 16464),  # loader texture
    (0x802ce360, 16464),  # renderer texture
    (0x802d3360, 7408),   # font
    (0x802d8ae0, 7872),   # DSP program
)


def inventory(root, units):
    """Check declared ownership, including existing code-unit data ranges."""
    config = root / "config/GR8E69/initialized_data.json"
    sources = json.loads(config.read_text())
    occupied = []
    for unit in units:
        for s in unit["sections"]:
            if s.get("shared_from") or s.get("target_name", s["name"]) not in SECTIONS:
                continue
            start = int(s["address"], 16)
            occupied.append((start, start + s["size"]))
    result = {}
    for key, objects in sources.items():
        if not re.fullmatch(r"[a-z][a-z0-9_]*", key) or not objects:
            raise ValueError("Invalid data source identifier")
        source = root / "src/data" / (key + ".s")
        if not source.is_file() or re.search(r"\.(?:incbin|include)\b", source.read_text(), re.I):
            raise ValueError("Expected self-contained data source")
        rows = {}
        for name, spec in objects.items():
            section, _, label = name[1:].partition(".")
            # GNU as reserves .sdata2 for read-only input. The GR8E69
            # linker made it writable, so use a neutral input name.
            section = ".sdata2" if section == "rwconst" else "." + section
            if (not name.startswith(".") or section not in SECTIONS or
                    not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", label) or len(spec) not in (2, 3)):
                raise ValueError("Invalid data section or label")
            start, size = int(spec[0], 16), spec[1]
            symbol = spec[2] if len(spec) == 3 else label
            base, length, _ = SECTIONS[section]
            if type(size) is not int or not base <= start < start + size <= base + length:
                raise ValueError("Invalid data extent")
            if symbol is None:
                if (LISTS.get(name) != (start, size) and
                        (name != f".rodata.pool_{start:08x}" or start % 4 or size % 4)):
                    raise ValueError("Unrecognized unnamed data range")
            elif not isinstance(symbol, str) or not symbol:
                raise ValueError("Invalid data symbol")
            occupied.append((start, start + size))
            rows[name] = dict(label=label, section=section, address=start, size=size, symbol=symbol)
        result[key] = rows
    occupied.sort()
    for address, size in PRIVATE_PAYLOADS:
        if any(start < address + size and address < end for start, end in occupied):
            raise ValueError("Source overlaps a private disc payload")
    if any(a[1] > b[0] for a, b in zip(occupied, occupied[1:])):
        raise ValueError("Overlapping initialized data ownership")
    return result


def data_counts(units, receipts):
    """Count each generated initializer once, separately from code and BSS."""
    emitted = sum(s["size"] for u in units for s in u["sections"]
                  if not s.get("shared_from") and s.get("target_name", s["name"]) in SECTIONS)
    standalone = sum(item["size"] for item in receipts.values())
    return dict(total=sum(size for _, size, _ in SECTIONS.values()), source=emitted + standalone)


def check_receipts(root, units, receipts):
    """Public export can verify the inventory and metadata without a disc."""
    definitions = inventory(root, units)
    if set(receipts) != set(definitions):
        raise ValueError("Missing or extra initialized data unit")
    for name, rows in definitions.items():
        receipt = receipts[name]
        if (receipt.get("objects") != len(rows) or
                receipt.get("size") != sum(row["size"] for row in rows.values()) or
                any(not re.fullmatch(r"[0-9a-f]{64}", receipt.get(k, ""))
                    for k in ("object_sha256", "linked_sha256"))):
            raise ValueError("Invalid initialized data receipt")


def check_sections(image, rows, linked):
    """Require one complete STT_OBJECT per input and output section."""
    sections = [s for s in image.sections if s["flags"] & 2 and s["size"]]
    if linked and any(s["type"] in (4, 9) and s["size"] for s in image.sections):
        raise ValueError("Unresolved data relocations")
    if (image.kind != (2 if linked else 1) or len(sections) != len(rows) or
            {s["name"] for s in sections} != set(rows)):
        raise ValueError("Unexpected data section inventory")
    symbols = {}
    for symbol in image.symbols():
        if symbol["type"] == 2:
            raise ValueError("Function in data object")
        if symbol["section"] and symbol["section"] < len(image.sections) and symbol["type"] != 3:
            symbols.setdefault(symbol["section"], []).append(symbol)
    for section in sections:
        row = rows[section["name"]]
        address = row["address"] if linked else 0
        expected = dict(name=row["label"], type=1, binding=1, address=address,
                        section=section["index"], size=row["size"])
        if (section["type"] != 1 or section["flags"] != SECTIONS[row["section"]][2] or
                section["size"] != row["size"] or section["address"] != address or
                symbols.get(section["index"]) != [expected]):
            raise ValueError(f"Data object extent, flags or symbol differs: {section['name']}")


def literal_offsets(raw):
    """Walk complete aligned strings, rejecting unidentified words and fill."""
    literals = []
    pos = 0
    while pos < len(raw):
        end = raw.find(b"\0", pos)
        if end <= pos or not re.fullmatch(rb"[\t\n\r -~]+", raw[pos:end]):
            raise ValueError("Invalid literal in read-only pool")
        literals.append((pos, raw[pos:end].decode("ascii")))
        pos = (end + 4) & ~3
        if pos > len(raw) or any(raw[end:pos]):
            raise ValueError("Nonzero literal padding")
    return literals


def field_identifiers(units, directory, pools):
    """Name unique string starts within each verified pool, never suffixes."""
    targets = {}
    for prefix, base, literals in pools:
        for offset, text in literals:
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text):
                name = prefix + "_" + text
                targets[name] = None if name in targets else base + offset

    # These three strings already belong to a verified code unit. Use its
    # manifest for placement and its linked sections for the spelling.
    unit, = [u for u in units if u["id"] == "trigger_identity"]
    image = Elf32((directory / "units/trigger_identity/compiled.elf").read_bytes())
    for suffix, text in (("binding_name", "eRuntimeBinding"), ("child_type", "ChildType"), ("id_name", "ID")):
        name = ".rodata." + suffix
        row, = [s for s in unit["sections"] if s["name"] == name]
        section, = [s for s in image.sections if s["name"] == name]
        address = int(row["address"], 16)
        if (row.get("target_name") != ".rodata" or row.get("shared_from") or address % 4 or
                section["address"] != address or section["size"] != row["size"] or
                literal_offsets(image.contents(section)) != [(0, text)]):
            raise ValueError("Invalid trigger field identifier")
        targets["trigger_" + text] = address
    return {name: address for name, address in targets.items() if address is not None}


def field_slots(rows, eagl, original):
    """Reference words for comparison only. The linker uses field_identifiers."""
    counts = {".data.s_coreFields": 25, ".data.s_mechanicFields": 3,
              ".data.s_enemyFields": 19, ".data.s_powerupFields": 1}
    widths = {name.replace("_FieldSizes", "_FieldNames"): row["size"] for name, row in eagl.items()
              if name.endswith("_FieldSizes")}
    if set(rows) != counts.keys() | widths.keys():
        raise ValueError("Incomplete field table inventory")
    data, = [s for s in original.sections if s["name"] == ".data"]
    raw = original.contents(data)
    slots = {}
    for name, row in rows.items():
        # One pointer per LegacyFieldInfo, or one per width followed by NULL.
        if name in counts:
            stride, length, trailer = 16, 16 * counts[name], 0
        else:
            stride, length, trailer = 4, widths[name], 4
        if row["size"] != length + trailer or length % 4 or row["symbol"] != row["label"]:
            raise ValueError(f"Unexpected field table layout: {name}")
        start = row["address"] - data["address"]
        for offset in range(0, length, stride):
            slots[name, offset] = struct.unpack_from(">I", raw, start + offset)[0]
    return slots


def dependencies(obj, rows, functions, *, fields=(), identifiers=None):
    """Require one native ADDR32 relocation per reviewed pointer slot."""
    check_sections(obj, rows, False)
    symbols = list(obj.symbols())
    targets = {}
    slots = set()
    field_pointers = dict(fields)
    local = {}
    for name, row in rows.items():
        if name.startswith(".data._vt."):
            slots.update((name, i) for i in range(12, row["size"] - 8, 8))
        if name == ".data.g_BIFCRCArray":
            slots.update((name, i) for i in range(4, row["size"], 8))
        if name == ".data.impure_data":
            # The three FILE objects are members of the 32-bit Newlib state.
            for i in range(3):
                local[name, 4 + i * 4] = (name, 484 + i * 96)
            local[name, 52] = (".rodata.pool_802bfeb0", 0)
        if name == ".sdata._impure_ptr":
            local[name, 0] = (".data.impure_data", 0)
    for section in obj.sections:
        if section["type"] not in (4, 9):
            continue
        if (section["type"] != 4 or section["entry_size"] != 12 or section["size"] % 12 or
                section["info"] >= len(obj.sections) or section["link"] >= len(obj.sections) or
                obj.sections[section["link"]]["type"] != 2):
            raise ValueError("Unexpected data relocation table")
        owner = obj.sections[section["info"]]
        raw = obj.contents(owner)
        if owner["name"].endswith("_FieldNames") and raw[-4:] != bytes(4):
            raise ValueError("Missing field table terminator")
        for offset, info, addend in struct.iter_unpack(">IIi", obj.contents(section)):
            slot = owner["name"], offset
            if (info & 255 != 1 or info >> 8 >= len(symbols)
                    or raw[offset:offset + 4] != bytes(4)):
                raise ValueError("Invalid data pointer relocation")
            sym = symbols[info >> 8]
            if slot in local:
                target, displacement = local.pop(slot)
                if (target not in rows or addend != displacement or sym["type"] != 1 or
                        sym["name"] != rows[target]["label"] or not 0 < sym["section"] < len(obj.sections)
                        or obj.sections[sym["section"]]["name"] != target):
                    raise ValueError("Invalid Newlib state pointer relocation")
                continue
            if slot in field_pointers:
                expected = field_pointers.pop(slot)
                name = sym["name"]
                if (addend or sym["section"] or sym["binding"] != 1 or sym["type"] != 0 or
                        not identifiers or identifiers.get(name) != expected):
                    raise ValueError(f"Invalid field pointer relocation: {name}")
                targets[name] = identifiers[name]
                continue
            if slot not in slots or addend:
                raise ValueError("Invalid data pointer relocation")
            slots.remove(slot)
            name = sym["name"]
            if (sym["section"] or sym["binding"] != 1 or name not in functions
                    or not re.fullmatch(r"[A-Za-z_.$][A-Za-z0-9_.$]*", name)):
                raise ValueError(f"Unverified function pointer: {name}")
            targets[name] = functions[name]
    undefined = {s["name"] for s in symbols if s["name"] and not s["section"]}
    if slots or local or field_pointers or set(targets) != undefined:
        raise ValueError("Missing data relocation or extra dependency")
    return targets


def verify(original, linked, rows, symbols):
    check_sections(linked, rows, True)
    pools = []
    sections = {s["name"]: s for s in original.sections}
    for s in linked.sections:
        if s["name"] not in rows:
            continue
        row = rows[s["name"]]
        start, size = row["address"], row["size"]
        target = sections[row["section"]]
        offset = start - target["address"]
        if (target["flags"] != s["flags"] or target["type"] != 1 or offset < 0 or
                offset + size > target["size"] or
                original.contents(target)[offset:offset+size] != linked.contents(s)):
            raise ValueError(f"Linked initialized data differs: {s['name']}")
        overlaps = [v for v in symbols[target["index"]] if
                    v["address"] < start + size and start < v["address"] + v["size"]]
        if row["symbol"] is None:
            if overlaps:
                raise ValueError("Unnamed data overlaps an original object")
            if row["section"] == ".rodata":
                pools.append((row["label"], start, literal_offsets(linked.contents(s))))
        elif (len(overlaps) != 1 or overlaps[0]["type"] != 1 or overlaps[0]["name"] != row["symbol"]
              or overlaps[0]["address"] != start or overlaps[0]["size"] != size):
            raise ValueError(f"Original data symbol differs: {s['name']}")
    return pools


def data_units(root, original, units, directory, tools=None):
    """Build locally or reverify existing artifacts during snapshot capture."""
    actual = {s["name"]: (s["address"], s["size"], s["flags"]) for s in original.sections
              if s["type"] == 1 and s["flags"] & 6 == 2}
    if actual != SECTIONS:
        raise ValueError("Initialized section layout differs from GR8E69")
    definitions = inventory(root, units)
    functions = {f["name"]: int(f["address"], 16) for u in units for f in u["functions"] if f["binding"] == 1}
    symbols = {s["index"]: [] for s in original.sections}
    for symbol in original.symbols():
        if symbol["size"] and symbol["section"] in symbols:
            symbols[symbol["section"]].append(symbol)
    receipts, blobs = {}, []
    # Resolve the field tables only after their source pools pass verification.
    pools = []
    for key in sorted(definitions, key=lambda name: name == "field_tables"):
        rows = definitions[key]
        work = directory / "data" / key
        if tools:
            work.mkdir(parents=True, exist_ok=True)
            source = root / "src/data" / (key + ".s")
            run([tools / "powerpc-eabi-as", source, "-o", "compiled.o"], work, work / "assemble.log")
        obj = Elf32((work / "compiled.o").read_bytes())
        if key == "field_tables":
            targets = dependencies(obj, rows, functions, fields=field_slots(rows, definitions["eagl"], original),
                                   identifiers=field_identifiers(units, directory, pools))
        else:
            targets = dependencies(obj, rows, functions)
        if tools:
            script = [f"{name} = {addr:#x};" for name, addr in sorted(targets.items())]
            script.append("SECTIONS {")
            for name, row in sorted(rows.items(), key=lambda x: x[1]["address"]):
                script.append(f"  {name} {row['address']:#x} : {{ *({name}) }}")
            (work / "data.ld").write_text("\n".join(script) + "\n}\n")
            run([tools / "powerpc-eabi-ld", "-T", "data.ld", "compiled.o", "-o", "compiled.elf"],
                work, work / "link.log")
        linked = Elf32((work / "compiled.elf").read_bytes())
        verified_pools = verify(original, linked, rows, symbols)
        if key in ("literals", "field_literals"):
            pools.extend(verified_pools)
        for s in linked.sections:
            if s["name"] not in rows:
                continue
            row = rows[s["name"]]
            path = work / (row["label"] + ".bin")
            if tools:
                path.write_bytes(linked.contents(s))
            elif path.read_bytes() != linked.contents(s):
                raise ValueError("Initialized data blob differs from linked section")
            blobs.append(dict(unit="data_" + key, source_section=s["name"], section=row["section"],
                              address=row["address"], size=row["size"], type=1, path=str(path)))
        receipts[key] = dict(objects=len(rows), size=sum(r["size"] for r in rows.values()),
                             object_sha256=sha256(work / "compiled.o"), linked_sha256=sha256(work / "compiled.elf"))
    return receipts, blobs
