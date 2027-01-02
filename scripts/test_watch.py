import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dev
import sql_diff
import watch


OK = "ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0"


class WatchTests(unittest.TestCase):
    def test_upstream_preserves_last_success_and_tracks_changed_issues(self):
        item = dict(number=33, state="open", comments=0, updated_at="first")
        release = dict(tag_name="v0.0.28")
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch.sp, "check_output", return_value="blood 0.0.28 (local)"), \
                patch.object(watch, "blood_api", side_effect=[release, [item], TimeoutError("offline"),
                             dict(tag_name="v0.0.29"), [dict(item, state="closed", comments=1)]]):
            path = Path(folder) / "upstream.json"
            self.assertEqual(watch.check_upstream(), 3600)
            self.assertFalse(json.loads(path.read_text())["version_differs"])
            self.assertEqual(watch.check_upstream(), 300)
            failed = json.loads(path.read_text())
            self.assertEqual(failed["error"], "offline")
            self.assertEqual(failed["issues"]["33"][0], "open")
            self.assertEqual(watch.check_upstream(), 3600)
            fresh = json.loads(path.read_text())
            self.assertNotIn("error", fresh)
            self.assertTrue(fresh["version_differs"])
            self.assertEqual(fresh["last_change"]["issues"], [33])

    def test_scope_covers_staged_and_new_files_and_widens_on_deletion(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(dev.subprocess, "check_output") as git:
            root = Path(folder)
            (root / "pkg").mkdir()
            for path in ("a", "b"):
                (root / f"pkg/{path}.blood").touch()
            git.side_effect = [b"pkg/a.blood\0", b"pkg/b.blood\0"]
            self.assertEqual(dev.scope("pkg/t_tests.blood", root),
                             ["pkg/a.blood", "pkg/b.blood", "pkg/t_tests.blood"])
            git.side_effect = [b"pkg/gone.blood\0", b""]
            self.assertEqual(dev.scope("pkg/t_tests.blood", root), [])

    def test_incomplete_results(self):
        self.assertTrue(dev.passed(0, OK))
        self.assertFalse(dev.passed(1, OK))
        for output in ("", "superseded\n" + OK, OK + "\n" + OK, OK.replace("=1", "=0"),
                       OK.replace("skipped=0", "skipped=1"), OK.replace("refused=0", "refused=1")):
            self.assertFalse(dev.passed(0, output))
        self.assertFalse(watch.complete("wire", 0, OK.replace("executed=1", "executed=0")))
        self.assertFalse(watch.complete("postgres", 0, "build complete"))
        summary = "15 statements in 12 scripts, 0 scripts differ {}"
        self.assertTrue(watch.complete("postgres", 0, "0 statements took too long\n" + summary))
        self.assertFalse(watch.complete("postgres", 0, "1 statements took too long\n" + summary))
        self.assertFalse(watch.complete("postgres", 0, "ours: 2 without an answer\n" + summary))

    def test_postgres_batches_are_bounded_and_replayable(self):
        scripts = sql_diff.make(99, 12, "sample")
        self.assertEqual(len(scripts), 12)
        self.assertEqual(scripts, sql_diff.make(99, 12, "sample"))
        self.assertNotEqual(scripts, sql_diff.make(100, 12, "sample"))
        self.assertGreater(len(sql_diff.make(99, 12)), 12)
        self.assertNotEqual(watch.failure_key("postgres", "  ours:  err XX001 catalog"),
                            watch.failure_key("postgres", "  ours:  err 22012 division"))

    def test_named_cases(self):
        for _, path, name in watch.TARGETS:
            if path:
                lines = (dev.ROOT / path).read_text(encoding="utf8").splitlines()
                cases = [line for line in lines if line.startswith('test "') and name in line]
                self.assertEqual(len(cases), 1, name)
                self.assertIn("seed: u64", cases[0])

    def test_timeout_retains_recovery_seed_and_command(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch, "execute", side_effect=TimeoutError("batch exceeded its wall clock limit")) as run:
            result = watch.batch(2, "a" * 40)
            self.assertEqual(result["result"], "error")
            self.assertIn("wall clock limit", result["error"])
            self.assertEqual(result["target"], "recovery")
            self.assertEqual(result["commit"], "a" * 40)
            self.assertEqual(result["command"], run.call_args.args[0])
            self.assertEqual(result["command"][-2:], ["--seed", str(result["seed"])])

    def test_replay_timeout_keeps_original_failure(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch, "execute", side_effect=[(1, "assert mismatch"), TimeoutError("replay timed out")]):
            result = watch.batch(2, "a" * 40)
            self.assertEqual(result["result"], "failed")
            report = json.loads((Path(folder) / "failures" / result["incident"]).read_text())
            self.assertEqual(report["output"], "assert mismatch")
            self.assertEqual(report["replay_error"], "replay timed out")
            self.assertFalse(report["reproduced"])

    def test_replay_and_duplicate_reports(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch, "execute", return_value=(1, "assert mismatch at a.blood:45 seed=8\n  original: bt1_TEST")) as run:
            result = watch.batch(0, "a" * 40)
            self.assertEqual(result["result"], "failed")
            self.assertTrue(result["reproduced"])
            self.assertEqual(run.call_args.args[0][-2:], ["--replay", "bt1_TEST"])
            watch.batch(0, "b" * 40)
            reports = list((Path(folder) / "failures").glob("*.json"))
            self.assertEqual(len(reports), 1)
            self.assertEqual(json.loads(reports[0].read_text())["commit"], "a" * 40)

    def test_fuzzer_replays_exact_reduced_tape_with_engine(self):
        tape = "bt1_60_plpgsql.blocks with a few tokens changed are read or refused_0_12_z2_7_0"
        frame = "  stack:\n  plpgsql:plpgsql.Reader.query"
        first = (f"  original: bt1_60_plpgsql.blocks with a few tokens changed_0_1\r\n"
                 f"  reduced: {tape}\r\n  rerun: blood test --replay '{tape}' --engine vm\r\n{frame}")
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch, "execute", side_effect=[(1, first), (1, frame)]) as run:
            result = watch.batch(0, "a" * 40)
            self.assertTrue(result["reproduced"])
            self.assertEqual(run.call_args.args[0], ["blood", "--no-color", "test", "--replay", tape, "--engine", "vm"])

    def test_no_reproduction_if_second_run_passes(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(watch, "STATE", Path(folder)), \
                patch.object(watch, "TREE", dev.ROOT), patch.object(watch, "compiler", return_value="blood"), \
                patch.object(watch, "execute", side_effect=[(1, "assert mismatch"), (0, OK)]) as run:
            result = watch.batch(2, "a" * 40)
            self.assertFalse(result["reproduced"])
            self.assertEqual(run.call_args_list[0].args, run.call_args_list[1].args)


if __name__ == "__main__":
    unittest.main()
