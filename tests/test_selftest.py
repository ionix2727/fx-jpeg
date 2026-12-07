import os
import subprocess
import sys
from pathlib import Path

from fxjpeg import engine, selftest

ROOT = Path(__file__).resolve().parent.parent


def test_a_working_installation_has_no_problems():
    assert selftest.problems() == []


def test_a_missing_engine_is_reported_by_level(monkeypatch):
    monkeypatch.setattr(engine, 'cjpegli_path', lambda: None)
    found = selftest.problems()
    assert [line.split(':')[0] for line in found] == ['imperceptible', 'visual', 'compact']


def test_an_engine_that_cannot_run_is_reported(monkeypatch, tmp_path):
    broken = tmp_path / 'cjpegli'
    broken.write_bytes(b'not a program')
    broken.chmod(0o755)
    monkeypatch.setattr(engine, 'cjpegli_path', lambda: str(broken))
    assert any(line.startswith('visual:') for line in selftest.problems())


def test_the_flag_checks_without_opening_a_window(tmp_path):
    log = tmp_path / 'check.log'
    run = subprocess.run([sys.executable, str(ROOT / 'main.py'), '--self-test', str(log)],
                         capture_output=True, text=True, timeout=120,
                         env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    assert run.returncode == 0, run.stderr
    assert not log.exists()


def test_a_failed_check_writes_the_log_and_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(selftest, 'problems', lambda: ['visual: lipsește motorul'])
    log = tmp_path / 'check.log'
    assert selftest.main([str(log)]) == 1
    assert 'visual: lipsește motorul' in log.read_text(encoding='utf-8')
