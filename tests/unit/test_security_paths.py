"""Security tests for path-allowlist enforcement (PRD §28.3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from bizdata_doctor.security.paths import PathNotAllowedError, validate_source_path


@pytest.fixture
def sandbox(tmp_path: Path) -> Path:
    (tmp_path / "allowed").mkdir()
    (tmp_path / "allowed" / "data.csv").write_text("a,b\n1,2\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.csv").write_text("x\n")
    return tmp_path


@pytest.mark.unit
def test_allows_file_inside_allowed_dir(sandbox):
    allowed = [str(sandbox / "allowed")]
    resolved = validate_source_path(str(sandbox / "allowed" / "data.csv"), allowed)
    assert resolved.name == "data.csv"


@pytest.mark.unit
@pytest.mark.parametrize(
    "evil",
    ["/etc/passwd", "~/.ssh/id_rsa", "../outside/secret.csv", "allowed/../outside/secret.csv"],
)
def test_rejects_unsafe_paths(sandbox, evil):
    allowed = [str(sandbox / "allowed")]
    target = evil if evil.startswith(("/", "~")) else str(sandbox / "allowed" / evil)
    with pytest.raises(PathNotAllowedError):
        validate_source_path(target, allowed)


@pytest.mark.unit
def test_rejects_symlink_escape(sandbox):
    link = sandbox / "allowed" / "link.csv"
    try:
        link.symlink_to(sandbox / "outside" / "secret.csv")
    except OSError:
        pytest.skip("symlinks not supported")
    with pytest.raises(PathNotAllowedError):
        validate_source_path(str(link), [str(sandbox / "allowed")])


@pytest.mark.unit
def test_no_allowed_dirs_rejects_everything(sandbox):
    with pytest.raises(PathNotAllowedError):
        validate_source_path(str(sandbox / "allowed" / "data.csv"), [])
