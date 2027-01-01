import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import slot_check


class SlotChecks(unittest.TestCase):
    def test_instrumentation_only_changes_the_temporary_copy(self):
        store = slot_check.STORE
        paths = [store / "store.blood", store / "recover.blood", slot_check.CHECKS,
                 Path("pkg/faultdisk/fault.blood")]
        originals = {p: (slot_check.ROOT / p).read_bytes() for p in paths}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            slot_check.prepare(root)
            self.assertFalse((root / slot_check.CHECKS).exists())
            self.assertEqual((root / store / "slot_checks.blood").read_bytes(), originals[slot_check.CHECKS])
            self.assertEqual((root / paths[0]).read_text(encoding="utf-8").count("check_slots("), 2)
            self.assertEqual((root / paths[1]).read_text(encoding="utf-8").count("check_slots("), 2)
            self.assertEqual((root / paths[3]).read_bytes(), originals[paths[3]])
        for p in paths:
            self.assertEqual((slot_check.ROOT / p).read_bytes(), originals[p])

    def test_insertion_requires_an_unambiguous_match(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "sample.blood"
            p.write_bytes(b"one\none\n")
            for pattern in ("missing", "one"):
                with self.subTest(pattern=pattern), self.assertRaises(RuntimeError):
                    slot_check.insert(p, pattern, "hook\n")
            self.assertEqual(p.read_bytes(), b"one\none\n")

    def test_selects_seed_and_tape_cases_by_qualified_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            p = root / "pkg/store/unit_tests.blood"
            p.parent.mkdir(parents=True)
            p.write_text('namespace store.node\n\ntest "plain" {}\ntest "first" (seed: u64) {}\n'
                         'test "second" (seed: u64, mut tape: std.Tape) {}\n', encoding="utf-8")
            self.assertEqual(list(slot_check.selections(root, ["store"], None)),
                             [("store", [("pkg/store/unit_tests.blood", "store.node.first"),
                                        ("pkg/store/unit_tests.blood", "store.node.second")])])
            self.assertEqual(list(slot_check.selections(root, ["store"], ["second"])),
                             [("store", [("pkg/store/unit_tests.blood", "store.node.second")])])
            p.write_text('test "new syntax" (seed: i32) {}', encoding="utf-8")
            with self.assertRaises(RuntimeError):
                list(slot_check.selections(root, ["store"], None))

    def test_a_typo_in_one_selector_fails_the_whole_command(self):
        args = ["slot_check.py", "--list", "--package", "store", "-k", "store.", "-k", "no such test"]
        with patch.object(slot_check.sys, "argv", args), contextlib.redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit) as exc:
            slot_check.main()
        self.assertEqual(exc.exception.code, 2)

    def test_incomplete_run_cannot_pass(self):
        chosen = [("x.blood", "store.first"), ("x.blood", "store.second")]
        ok = "ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0"
        for text in (ok.replace("skipped=0", "skipped=1"), ok.replace("2", "1"), "superseded\n" + ok, ""):
            with self.subTest(output=text), patch.object(subprocess, "run") as command, \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                command.side_effect = [subprocess.CompletedProcess([], 0, s) for s in ("", "", text)]
                slot_check.run("blood", Path("."), chosen, 3)


if __name__ == "__main__":
    unittest.main()
