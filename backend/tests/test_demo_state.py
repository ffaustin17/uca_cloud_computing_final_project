"""Protect credential identity and prevent simultaneous or redirected seeding."""

import pytest

from timesheet_lab.demo.data_cli import load_state, state_lock


def test_private_state_reuses_credentials_and_rejects_another_target(tmp_path):
    path = tmp_path / "private.json"
    first = load_state(path, "test_fixture", 6397, "http://127.0.0.1:8080/api")
    original = path.read_bytes()
    assert load_state(path, "test_fixture", 6397, "http://127.0.0.1:8080/api") == first
    assert len({item["password"] for item in first["personas"].values()}) == 3
    for namespace, seed, url in (
        ("another_fixture", 6397, "http://127.0.0.1:8080/api"),
        ("test_fixture", 42, "http://127.0.0.1:8080/api"),
        ("test_fixture", 6397, "http://127.0.0.1:8000"),
    ):
        with pytest.raises(ValueError):
            load_state(path, namespace, seed, url)
        assert path.read_bytes() == original


def test_simultaneous_seed_is_rejected_and_lock_is_released(tmp_path):
    path = tmp_path / "private.json"
    with state_lock(path):
        with pytest.raises(FileExistsError):
            with state_lock(path):
                raise AssertionError("Second owner must not enter")
    with state_lock(path):
        assert path.with_suffix(".json.lock").exists()


@pytest.mark.parametrize(
    "url",
    [
        "http://operator:secret@localhost",
        "http://:secret@localhost",
        "http://localhost/?token=value",
        "file:///tmp/fixture",
    ],
)
def test_credentials_and_non_http_urls_are_rejected(tmp_path, url):
    path = tmp_path / "private.json"
    with pytest.raises(ValueError):
        load_state(path, "test_fixture", 6397, url)
    assert not path.exists()


def test_size_check_missing_state_does_not_create_evidence_or_private_file(tmp_path, monkeypatch):
    from timesheet_lab.demo.size_check import main

    private = tmp_path / "artifacts/private.json"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "sys.argv", ["size-check", "--state-file", str(private), "--output", str(private)]
    )
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    assert not private.exists()
