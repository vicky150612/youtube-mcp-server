"""SK-02 brain-refine: the audit script finds seeded vault problems.

The seeded vault holds a duplicate, a broken link, an unfiled note and a note
with missing metadata. The refined vault is the recorded output of a
brain-refine run on it (docs/testing/README.md) and must audit clean.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "tests" / "fixtures" / "brain_refine_eval"


@pytest.fixture(scope="module")
def brain_audit():
    spec = importlib.util.spec_from_file_location("brain_audit", ROOT / "scripts" / "brain_audit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_seeded_vault_reports_every_planted_problem(brain_audit):
    report = brain_audit.audit(EVAL / "seeded")
    assert report["errors"]["broken_links"] == [
        {"file": "brain/projects/demo/plan.md", "target": "brain/resources/oauth-expiry"}]
    assert report["errors"]["metadata"] == [{"file": "brain/stray-idea.md", "missing": ["issues"]}]
    duplicates = report["warnings"]["duplicates"]
    assert len(duplicates) == 1
    assert set(duplicates[0]["files"]) == {"brain/inbox/quota-notes.md",
                                           "brain/resources/youtube-api/quota-limits.md"}
    assert report["warnings"]["unfiled"] == ["brain/stray-idea.md"]
    assert report["warnings"]["inbox"] == ["brain/inbox/quota-notes.md"]
    assert "brain/resources/youtube-api/oauth-testing-expiry.md" in report["warnings"]["orphans"]


def test_seeded_vault_fails_and_refined_vault_passes(brain_audit, capsys):
    assert brain_audit.main(["--root", str(EVAL / "seeded")]) == 1
    assert "FAIL broken_links: 1" in capsys.readouterr().out
    assert brain_audit.main(["--root", str(EVAL / "refined")]) == 0
    assert "FAIL" not in capsys.readouterr().out


def test_refined_vault_has_no_findings_and_logs_the_run(brain_audit):
    report = brain_audit.audit(EVAL / "refined")
    assert not any(report["errors"].values())
    assert not any(report["warnings"].values())
    log = (EVAL / "refined" / "brain" / "log.md").read_text(encoding="utf-8")
    assert "brain-refine (SK-02)" in log


def test_repository_vault_has_no_errors(brain_audit):
    report = brain_audit.audit(ROOT)
    assert not any(report["errors"].values()), report["errors"]


def test_missing_brain_directory_is_reported(brain_audit, tmp_path, capsys):
    assert brain_audit.main(["--root", str(tmp_path)]) == 2
    assert "no brain/ directory" in capsys.readouterr().out
