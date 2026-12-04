"""SK-03 brain-query: the search helper ranks and cites the right notes."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def brain_search():
    spec = importlib.util.spec_from_file_location("brain_search", ROOT / "scripts" / "brain_search.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def vault(tmp_path):
    write(tmp_path / "brain/resources/quota.md",
          "---\ntitle: Quota buckets\nrequirements: [NFR-02]\nsource: s\n---\n\n"
          "Search has its own quota bucket.\nQuota resets at midnight Pacific.\n")
    write(tmp_path / "brain/resources/oauth.md",
          "---\ntitle: OAuth expiry\nrequirements: [NFR-03]\nsource: s\n---\n\n"
          "Testing-mode refresh tokens expire after seven days.\n")
    write(tmp_path / "brain/resources/note-template.md", "---\ntitle: quota\n---\nquota quota\n")
    return tmp_path


def test_best_note_ranks_first_with_cited_line_numbers(brain_search, vault):
    results = brain_search.search("When does the quota reset?", vault)
    assert results[0]["path"] == "brain/resources/quota.md"
    numbers = [n for n, _ in results[0]["lines"]]
    assert 8 in numbers  # "Quota resets at midnight Pacific." is line 8 of the file
    assert all(r["path"] != "brain/resources/note-template.md" for r in results)


def test_requirement_id_matches_frontmatter(brain_search, vault):
    assert brain_search.search("NFR-03", vault)[0]["path"] == "brain/resources/oauth.md"


def test_ranking_is_deterministic(brain_search, vault):
    query = "quota oauth tokens"
    assert brain_search.search(query, vault) == brain_search.search(query, vault)


def test_short_exact_note_beats_long_partial_matches(brain_search, tmp_path):
    write(tmp_path / "brain/resources/quota-buckets.md",
          "---\ntitle: YouTube quota buckets\nrequirements: [NFR-02]\nsource: s\n---\n\n"
          "search.list permits 100 calls per day. Each search page costs one search call.\n")
    for number in range(5):
        write(tmp_path / f"brain/resources/long-partial-{number}.md",
              f"---\ntitle: Long partial note {number}\nsource: s\n---\n\n"
              + ("Search pages are discussed here. " * 80))

    results = brain_search.search(
        "How many search.list calls are available per day, and what does one search page cost?",
        tmp_path,
        top=3,
    )

    assert results[0]["path"] == "brain/resources/quota-buckets.md"


def test_unanswerable_question_reports_no_notes(brain_search, vault, capsys):
    assert brain_search.main(["Which podcast app do we use?", "--root", str(vault)]) == 1
    assert "does not answer" in capsys.readouterr().out


def test_cli_prints_wikilinks(brain_search, vault, capsys):
    assert brain_search.main(["quota bucket", "--root", str(vault)]) == 0
    assert "[[brain/resources/quota]]" in capsys.readouterr().out
