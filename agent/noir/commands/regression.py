"""Execute one reviewed pytest test inside the connected project."""
import hashlib
import platform
import json
from pathlib import Path
from typing import Annotated
import shlex
import subprocess
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET

import typer

from noir.api.client import ApiClient
from noir.utils.test_detector import find_test_files


def classify(report, name, exit_code):
    if report.exists():
        try:
            cases = ET.parse(report).findall(".//testcase")
        except ET.ParseError:
            cases = []
        if len(cases) == 1 and cases[0].get("name") == name:
            case = cases[0]
            error = case.find("error")
            failure = case.find("failure")
            if error is not None:
                return "error", error.get("message") or "Fixture or teardown error."
            if failure is not None:
                message = failure.get("message") or "Test execution failed."
                if exit_code == 1 and "Noir expectation mismatch" in message:
                    return "failed", message
                return "error", message
            if exit_code == 0 and case.find("skipped") is None:
                return "passed", "The observed value matched the approved expectation."
    return "error", f"pytest exited with code {exit_code} without one completed assertion."


def execute(command, file, name):
    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory) / "result.xml"
        args = [*shlex.split(command), f"{file}::{name}", f"--junitxml={report}"]
        try:
            process = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=300)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return "error", str(exc)
        status, detail = classify(report, name, process.returncode)
        if status == "error" and not report.exists():
            detail += "\n" + (process.stderr or process.stdout)[-1000:]
        return status, detail


def regression(
    experiment: int, criterion: int, revision: int, file: Path = typer.Argument(..., exists=True, dir_okay=False),
    command: str = typer.Option("", help="Override the project's pytest command, e.g. 'python -m pytest'."),
    requirement: Annotated[bool, typer.Option("--requirement", help="Use a requirement ID as the first argument.")] = False,
    environment: Annotated[str, typer.Option(help="Comparable environment label, e.g. ci-linux-py314.")] = "",
    series: Annotated[str, typer.Option(help="Shared CI job identifier across retry attempts.")] = "",
    attempt: Annotated[int, typer.Option(min=1, max=10000)] = 1,
):
    """Run a downloaded, approved draft test and record its result."""
    if attempt > 1 and not series:
        raise typer.BadParameter("Supply --series when recording a retry.")
    try:
        config = json.loads(Path(".noir/config.json").read_text(encoding="utf-8"))
        project_id = config["project_id"]
        if type(project_id) not in (int, str) or not str(project_id).strip():
            raise ValueError("Missing project identifier")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise typer.BadParameter("Run noir connect in this workspace to configure the project.") from exc
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.PIPE).strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], text=True, stderr=subprocess.PIPE).strip())
    except (OSError, subprocess.CalledProcessError) as exc:
        raise typer.BadParameter("Run from a Git working tree with at least one commit and Git installed.") from exc
    source = "requirements" if requirement else "faults"
    endpoint = f"/project/{project_id}/{source}/{experiment}/test-drafts/{criterion}/pilot/"
    client = ApiClient()
    approval = client.send_request_to_backend(endpoint + f"?revision={revision}", "GET")["approval"]
    if not approval or hashlib.sha256(file.read_bytes()).hexdigest() != approval["digest"]:
        raise typer.BadParameter("The file must match the approved test for this revision.")
    command = command or find_test_files(Path("."))[1] or "pytest"
    argv = shlex.split(command)
    if not argv or not (Path(argv[0]).stem in ("pytest", "py.test") or argv[1:3] == ["-m", "pytest"]):
        raise typer.BadParameter("Select a pytest entry point with --command.")
    name = approval["source"].split("(", 1)[0].removeprefix("def ")
    start = time.monotonic()
    status, output = execute(command, file.resolve(), name)
    result = {"intent": "record", "revision": revision, "digest": approval["digest"], "commit": commit,
              "dirty": dirty, "request_id": str(uuid.uuid4()), "duration_ms": int((time.monotonic()-start)*1000),
              "status": status, "output": output[:3000]}
    result["environment"] = environment or f"{platform.system()}-{platform.machine()}-python-agent-{platform.python_version()}"
    result["attempt"] = attempt
    if series:
        result["series"] = series
    typer.echo(f"{status.upper()} {commit[:12]}: {output}")
    saved = client.send_request_to_backend(endpoint, "POST", data=result)
    typer.echo(f"Recorded Noir run #{saved['id']}.")
    raise typer.Exit(0 if status == "passed" else 1 if status == "failed" else 2)
