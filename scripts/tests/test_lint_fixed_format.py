import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import lint_fixed_format as lff  # noqa: E402


def codes(name: str, body: str) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_bytes(body.encode("utf-8"))
        return [f.code for f in lff.lint_file(path)]


class GenericRules(unittest.TestCase):
    def test_clean_cobol_passes(self):
        src = (
            "      * comment\n"
            "       01  CUSTOMER-RECORD.\n"
            "           05  CUST-ID                PIC 9(09).\n"
        )
        self.assertEqual(codes("OK.cpy", src), [])

    def test_tab_is_reported(self):
        self.assertIn("FF001", codes("T.cpy", "\t\t     05  CUST-ID PIC 9(09).\n"))

    def test_record_longer_than_80(self):
        self.assertEqual(codes("L.jcl", "//* " + "X" * 77 + "\n"), ["FF002"])

    def test_exactly_80_columns_is_allowed(self):
        self.assertEqual(codes("L.jcl", "//* " + "X" * 76 + "\n"), [])

    def test_tab_expansion_counts_toward_length(self):
        self.assertIn("FF002", codes("L.ctl", "\t" * 10 + "X\n"))

    def test_non_ascii_character(self):
        self.assertEqual(codes("Q.cbl", "       DISPLAY \u2018HI\u2019.\n"), ["FF003"])

    def test_crlf_line_ending(self):
        self.assertEqual(codes("C.asm", "         END\r\n"), ["FF004"])

    def test_unknown_extension_is_not_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "notes.txt").write_text("\tnot mainframe source\n")
            (Path(tmp) / "PROG.CBL").write_text("       01  X PIC X.\n")
            found = [p.name for p in lff.iter_sources([Path(tmp)])]
        self.assertEqual(found, ["PROG.CBL"])


class CobolRules(unittest.TestCase):
    def test_valid_indicators(self):
        src = "".join(f"000100{ch} TEXT\n" for ch in " *-/Dd")
        self.assertNotIn("COB001", codes("I.cbl", src))

    def test_invalid_indicator(self):
        self.assertEqual(codes("I.cbl", "000100X    MOVE A TO B.\n"), ["COB001"])

    def test_code_shifted_one_column_left(self):
        self.assertEqual(codes("S.cpy", "      01  CUSTOMER-RECORD.\n"), ["COB001"])

    def test_continuation_with_area_a_code(self):
        self.assertEqual(codes("K.cbl", "      -MORE    'TEXT'.\n"), ["COB002"])

    def test_continuation_in_area_b(self):
        self.assertEqual(codes("K.cbl", "      -    'TEXT'.\n"), [])


class JclRules(unittest.TestCase):
    def test_valid_statements(self):
        src = (
            "//CARDDEMO JOB 'X',CLASS=A\n"
            "//* comment\n"
            "//STEP05R  EXEC PGM=IEFBR14\n"
            "//STEP1.SYSIN DD DUMMY\n"
            "//         DISP=SHR\n"
            "//\n"
            "/*\n"
        )
        self.assertEqual(codes("J.jcl", src), [])

    def test_name_longer_than_eight(self):
        self.assertEqual(codes("J.jcl", "//STEPNAME9 EXEC PGM=IEFBR14\n"), ["JCL001"])

    def test_name_starting_with_digit(self):
        self.assertEqual(codes("J.prc", "//1STEP EXEC PGM=IEFBR14\n"), ["JCL001"])


class Cli(unittest.TestCase):
    def test_exit_status(self):
        quiet = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            good = Path(tmp) / "GOOD.cpy"
            good.write_text("       01  X PIC X.\n")
            self.assertEqual(lff.main([str(good)]), 0)
            bad = Path(tmp) / "BAD.cpy"
            bad.write_text("\t01  X PIC X.\n")
            self.assertEqual(lff.main([tmp]), 1)


if __name__ == "__main__":
    unittest.main()
