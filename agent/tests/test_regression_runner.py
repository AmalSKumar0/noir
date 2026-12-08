import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from noir.cli import app
from noir.commands import regression as runner
from noir.utils.test_detector import resolve_test_command


@pytest.mark.parametrize(("case", "code", "expected"), [
    ("", 0, "passed"),
    ('<failure message="AssertionError: Noir expectation mismatch"/>', 1, "failed"),
    ('<failure message="unexpected fixture assertion"/>', 1, "error"),
    ("<skipped/>", 0, "error"),
    ('<error message="teardown failed"/>', 1, "error"),
])
def test_classify(tmp_path, case, code, expected):
    report = tmp_path / "results.xml"
    report.write_text(f'<testsuite><testcase name="test_rule">{case}</testcase></testsuite>')
    assert runner.classify(report, "test_rule", code)[0] == expected


def test_execute_in_workspace_with_spaces(tmp_path):
    workspace = tmp_path / "project with spaces"
    bin_dir = workspace / ".venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").symlink_to(sys.executable)
    command = resolve_test_command("python -m pytest -q", workspace)
    assert shlex.split(command)[0] == str(bin_dir / "python")
    # Use the installed pytest entry point so the child inherits the test environment.
    (bin_dir / "pytest").symlink_to(Path(sys.executable).parent / "pytest")
    test = workspace / "test_pilot.py"
    test.write_text('def test_rule():\n    assert False, "Noir expectation mismatch"\n')
    result, message = runner.execute(resolve_test_command("pytest -q", workspace), test, "test_rule")
    assert result == "failed", message
    assert "Noir expectation mismatch" in message


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    file = tmp_path / "test_approved.py"
    file.write_text("def test_rule():\n    pass\n")
    return file


def invoke(file):
    return CliRunner().invoke(app, ["regression", "1", "0", "2", str(file), "--command", "pytest"])


@pytest.mark.parametrize("config", [None, "{", "{}", "null"])
def test_unconnected_workspace(workspace, config):
    if config is not None:
        Path(".noir").mkdir()
        Path(".noir/config.json").write_text(config)
    result = invoke(workspace)
    assert result.exit_code == 2
    assert "noir connect" in result.output


def test_no_git_revision(workspace):
    Path(".noir").mkdir()
    Path(".noir/config.json").write_text('{"project_id": "PILOT"}')
    result = invoke(workspace)
    assert result.exit_code == 2
    assert "Git working tree" in result.output


def test_approved_run_records_result(workspace, monkeypatch):
    Path(".noir").mkdir()
    Path(".noir/config.json").write_text(json.dumps({"project_id": "PILOT"}))
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(["git", "-c", "user.name=Pilot", "-c", "user.email=pilot@example.org",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "pilot"], check=True)
    digest = hashlib.sha256(workspace.read_bytes()).hexdigest()
    client = Mock()
    client.send_request_to_backend.side_effect = [
        {"approval": {"digest": digest, "source": workspace.read_text()}}, {"id": 12}]
    monkeypatch.setattr(runner, "ApiClient", lambda: client)
    monkeypatch.setattr(runner, "execute", lambda *args: ("passed", "matched"))
    result = invoke(workspace)
    assert result.exit_code == 0, result.output
    post = client.send_request_to_backend.call_args
    assert post.args == ("/project/PILOT/faults/1/test-drafts/0/pilot/", "POST")
    assert post.kwargs["data"]["digest"] == digest
    assert post.kwargs["data"]["status"] == "passed"
    assert post.kwargs["data"]["dirty"] is False
