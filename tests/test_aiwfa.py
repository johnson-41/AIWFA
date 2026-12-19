#!/usr/bin/env python3
"""AIWFA v2.4 单元测试与冒烟测试（标准库 unittest）。"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

import aiwfa_config as cfg  # noqa: E402
import check_workspace as check  # noqa: E402


def run_py(script: str, args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=str(cwd or REPO),
        capture_output=True,
        text=True,
    )


class ConfigTests(unittest.TestCase):
    def test_shared_keep_threshold(self) -> None:
        self.assertEqual(cfg.LOG_KEEP_ROWS, 10)
        self.assertEqual(cfg.VERSION, "v2.4")

    def test_startup_prompt_is_shared(self) -> None:
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        skill = (REPO / "skill" / "aiwfa" / "SKILL.md").read_text(encoding="utf-8")
        combined = (REPO / "AIWFA.md").read_text(encoding="utf-8")
        self.assertIn(cfg.STARTUP_PROMPT, readme)
        self.assertIn(cfg.STARTUP_PROMPT, skill)
        self.assertIn(cfg.STARTUP_PROMPT, combined)
        self.assertNotIn("启动任何任务前", combined)


class SyncAndRepoCheckTests(unittest.TestCase):
    def test_sync_check(self) -> None:
        res = run_py("sync_aiwfa.py", ["--check"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_repo_check(self) -> None:
        res = run_py("check_workspace.py", ["--repo-root", str(REPO)])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_lite_principles_align(self) -> None:
        full = check.extract_full_principles((REPO / "workspace" / "工程的原则.md").read_text(encoding="utf-8"))
        lite = check.extract_lite_principles((REPO / "lite" / "rules" / "aiwfa-core.md").read_text(encoding="utf-8"))
        expected = list(enumerate(cfg.ENGINEERING_PRINCIPLE_TITLES, start=1))
        self.assertEqual(full, expected)
        self.assertEqual(lite, expected)


class InitAndSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="aiwfa-test-")
        self.ws = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_init_dry_run_writes_nothing(self) -> None:
        res = run_py("init_workspace.py", ["--target", str(self.ws), "--dry-run"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((self.ws / "Workspace").exists())
        self.assertFalse((self.ws / "项目的台账.md").exists())

    def test_init_creates_standard_workspace_and_check_passes(self) -> None:
        res = run_py("init_workspace.py", ["--target", str(self.ws)])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for rel in cfg.REQUIRED_WORKSPACE_DIRS:
            self.assertTrue((self.ws / rel).exists(), rel)
        for name in cfg.CORE_DOCS + cfg.ON_DEMAND_DOCS:
            self.assertTrue((self.ws / "Workspace" / name).is_file(), name)
        self.assertTrue((self.ws / "项目的台账.md").is_file())
        self.assertTrue((self.ws / "理解的日志.md").is_file())
        check_res = run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo"],
        )
        self.assertEqual(check_res.returncode, 0, check_res.stdout + check_res.stderr)

    def test_init_does_not_overwrite(self) -> None:
        first = run_py("init_workspace.py", ["--target", str(self.ws), "--skip-check"])
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        marker = self.ws / "项目的台账.md"
        marker.write_text("KEEP-ME\n", encoding="utf-8")
        second = run_py("init_workspace.py", ["--target", str(self.ws), "--skip-check"])
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual(marker.read_text(encoding="utf-8"), "KEEP-ME\n")

    def test_new_project_dry_run_has_no_lock_side_effect(self) -> None:
        init = run_py("init_workspace.py", ["--target", str(self.ws), "--skip-check"])
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        lock = self.ws / "Workspace" / ".aiwfa.lock"
        if lock.exists():
            lock.unlink()
        res = run_py(
            "new_project.py",
            ["项目财务预算", "--workspace", str(self.ws), "--dry-run"],
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse(lock.exists())
        self.assertFalse((self.ws / "Workspace" / "Project" / "Project-001-项目财务预算").exists())

    def test_new_project_archive_and_structural_gate(self) -> None:
        init = run_py("init_workspace.py", ["--target", str(self.ws), "--skip-check"])
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        created = run_py(
            "new_project.py",
            ["项目财务预算", "--workspace", str(self.ws), "--type", "交付型", "--mode", "思考", "--privacy", "L2"],
        )
        self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
        bg = self.ws / "Workspace" / "Project" / "Project-001-项目财务预算" / "背景情况.md"
        self.assertTrue(bg.is_file())

        log = self.ws / "理解的日志.md"
        rows = [
            "| 日期 | 项目 | 条目 | 我的理解 | 用户确认 | 结论或修正 |",
            "|---|---|---|---|---|---|",
        ]
        for i in range(1, 13):
            rows.append(f"| 2026-12-{i:02d} | Project-001 | 复核-{i:02d} | 示例理解 {i:02d} | 1 准确 | 按此推进 |")
        log.write_text("# 理解的日志\n\n" + "\n".join(rows) + "\n", encoding="utf-8")

        warn = run_py("check_workspace.py", ["--workspace", str(self.ws), "--skip-repo"])
        self.assertEqual(warn.returncode, 0, warn.stdout + warn.stderr)
        self.assertIn("保留门槛 10 条", warn.stdout)
        strict = run_py("check_workspace.py", ["--workspace", str(self.ws), "--skip-repo", "--strict"])
        self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)

        archived = run_py("archive_ledgers.py", ["--workspace", str(self.ws)])
        self.assertEqual(archived.returncode, 0, archived.stdout + archived.stderr)
        kept = [
            ln for ln in log.read_text(encoding="utf-8").splitlines()
            if ln.startswith("| 2026-")
        ]
        self.assertEqual(len(kept), 10)
        archive_files = list((self.ws / "Workspace" / "LedgerArchive").glob("理解的日志_*.md"))
        self.assertTrue(archive_files)
        mode = archive_files[0].stat().st_mode
        self.assertEqual(mode & stat.S_IWUSR, 0)

        bad = self.ws / "Workspace" / "Project" / "坏名字"
        bad.mkdir()
        failed = run_py("check_workspace.py", ["--workspace", str(self.ws), "--skip-repo"])
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertIn("非规范项目目录名", failed.stdout)


class BaselineAndContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="aiwfa-base-")
        self.ws = Path(self.tmp.name)
        init = run_py("init_workspace.py", ["--target", str(self.ws), "--skip-check"])
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_v24_contracts_present_after_init(self) -> None:
        res = run_py("check_workspace.py", ["--workspace", str(self.ws), "--skip-repo"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("全部 8 项体检", res.stdout)

    def test_missing_contract_fails(self) -> None:
        agent = self.ws / "Workspace" / "agent.md"
        agent.write_text(agent.read_text(encoding="utf-8").replace("负面清单优先", "优先"), encoding="utf-8")
        res = run_py("check_workspace.py", ["--workspace", str(self.ws), "--skip-repo"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("v2.4 契约缺失", res.stdout)

    def test_baseline_allows_old_debt_and_blocks_new(self) -> None:
        bad = self.ws / "Workspace" / "Project" / "坏名字"
        bad.mkdir()
        baseline = self.ws / "check_baseline.json"
        written = run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo", "--write-baseline", str(baseline)],
        )
        self.assertEqual(written.returncode, 0, written.stdout + written.stderr)
        self.assertTrue(baseline.is_file())

        allowed = run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo", "--baseline", str(baseline)],
        )
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        self.assertIn("历史欠账仍在基线内", allowed.stdout)

        worse = self.ws / "Workspace" / "Project" / "另一个坏名"
        worse.mkdir()
        blocked = run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo", "--baseline", str(baseline)],
        )
        self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
        self.assertIn("非规范项目目录名", blocked.stdout)

    def test_baseline_ratchet_warns_and_tightens(self) -> None:
        bad = self.ws / "Workspace" / "Project" / "坏名字"
        bad.mkdir()
        baseline = self.ws / "check_baseline.json"
        run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo", "--write-baseline", str(baseline)],
        )
        bad.rmdir()
        warned = run_py(
            "check_workspace.py",
            ["--workspace", str(self.ws), "--skip-repo", "--baseline", str(baseline)],
        )
        self.assertEqual(warned.returncode, 0, warned.stdout + warned.stderr)
        self.assertIn("历史欠账已减少", warned.stdout)
        tightened = run_py(
            "check_workspace.py",
            [
                "--workspace",
                str(self.ws),
                "--skip-repo",
                "--baseline",
                str(baseline),
                "--tighten-baseline",
            ],
        )
        self.assertEqual(tightened.returncode, 0, tightened.stdout + tightened.stderr)
        payload = baseline.read_text(encoding="utf-8")
        self.assertNotIn("坏名字", payload)

    def test_write_baseline_dry_run_writes_nothing(self) -> None:
        bad = self.ws / "Workspace" / "Project" / "坏名字"
        bad.mkdir()
        baseline = self.ws / "check_baseline.json"
        res = run_py(
            "check_workspace.py",
            [
                "--workspace",
                str(self.ws),
                "--skip-repo",
                "--write-baseline",
                str(baseline),
                "--dry-run",
            ],
        )
        self.assertFalse(baseline.exists())
        self.assertIn("未落盘", res.stdout)


class MeasureTests(unittest.TestCase):
    def test_measure_cold_start_runs(self) -> None:
        res = run_py("measure_cold_start.py", ["--json"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("full_unarchived_bytes", res.stdout)
        self.assertIn("full_archived_bytes", res.stdout)
        self.assertIn("lite_core_bytes", res.stdout)


if __name__ == "__main__":
    unittest.main()
