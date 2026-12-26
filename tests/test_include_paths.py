"""Compiler commands must not depend on where the project lies."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import project_build
from project_build import compile_unit, include_flags


class IncludePaths(unittest.TestCase):
    unit = dict(id="empty_output", source="", compiler_version="3.9.3", compiler_flags=["-O2"],
                include_dirs=["include/game", "include/newlib"])

    def test_flags_are_the_same_in_any_folder(self):
        flags = set()
        for root in ("/a", "/home/someone/a much longer folder/project"):
            with mock.patch.object(project_build, "ROOT", Path(root)):
                flags.add(tuple(include_flags(self.unit, Path(root) / "build/reconstruction/units/name")))
        self.assertEqual(flags, {("-I../../../../include/game", "-I../../../../include/newlib")})

    def test_success_without_code_is_an_error(self):
        """SN's tools can report success after writing only a file header."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.cpp"
            source.write_text("int one() { return 1; }\n")
            work = Path(folder) / "work"
            work.mkdir()
            tool = Path(folder) / "tools"
            tool.mkdir()
            (tool / "ngcas.exe").touch()
            compilers = {name: (tool, tool / "wrapper") for name in ("ProDG/3.8.1", "ProDG/3.9.3")}
            output = work / "compiled.s"
            header = '\t.file\t"x.TMP"\ngcc2_compiled.:\n\t.ident\t"GCC: (GNU) 2.95.3"\n'
            for content in (None, "", header):
                with self.subTest(content=content), mock.patch.object(project_build, "run") as run:
                    if content is not None:
                        run.side_effect = lambda *args, **kwargs: output.write_text(content)
                    with self.assertRaisesRegex(RuntimeError, r"wrote no code.*compile\.log"):
                        compile_unit(dict(self.unit, source=str(source)), None, tool, compilers, work)
                    run.assert_called_once()
                    self.assertEqual(run.call_args.kwargs, {"attempts": 3, "fresh_output": output})

    def test_sn_assembler_retries_but_codewarrior_runs_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.cpp"
            source.touch()
            work = root / "work"
            work.mkdir()
            (root / "ngcas.exe").touch()
            compilers = {name: (root, root / "wrapper") for name in ("ProDG/3.8.1", "ProDG/3.9.3", "GC/1.2.5n")}
            unit = dict(self.unit, source=str(source))
            with mock.patch.object(project_build, "run") as run:
                def compile_only(args, *rest, **kwargs):
                    if args[1].name == "ngccc.exe":
                        (work / "compiled.s").write_text("\t.text\n")
                    else:
                        raise RuntimeError("stop at next tool")
                run.side_effect = compile_only
                with self.assertRaisesRegex(RuntimeError, "stop at next tool"):
                    compile_unit(unit, None, root, compilers, work)
                self.assertEqual(run.call_args.args[0][1].name, "ngcas.exe")
                self.assertEqual(run.call_args.kwargs, {"attempts": 3, "fresh_output": work / "compiled.o"})
                with self.assertRaisesRegex(RuntimeError, "stop at next tool"):
                    compile_unit(dict(unit, compiler_family="GC", compiler_version="1.2.5n"),
                                 None, root, compilers, work)
                self.assertEqual(run.call_args.args[0][1].name, "mwcceppc.exe")
                self.assertEqual(run.call_args.kwargs, {})


if __name__ == "__main__":
    unittest.main()
