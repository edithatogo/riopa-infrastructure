"""Real measurement and data-only publication boundaries; no provider calls."""

import copy
import hashlib
import importlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import coverage
import pytest
import yaml
from jsonschema import Draft202012Validator, ValidationError

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/validate.yml"
SOURCE = "src/riopa_provenance/choice.py"


def _receipt_schema():
    schema = json.loads((ROOT / "schemas/codecov-publication-receipt.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def test_schema_example_is_explicitly_synthetic_and_structurally_valid():
    value = json.loads((ROOT / "examples/codecov-publication-receipt.json").read_text())
    _receipt_schema().validate(value)
    assert value["source_sha"] == "0" * 40
    assert value["source_files"][0]["path"] == "src/riopa_provenance/example.py"


def test_receipt_schema_has_the_exact_bounded_integer_domain():
    counter = Draft202012Validator(_receipt_schema().schema["$defs"]["counter"])
    counter.validate(2**63 - 1)
    with pytest.raises(ValidationError):
        counter.validate(2**63)


def _workflow():
    return yaml.safe_load(WORKFLOW.read_text())


def _publisher():
    jobs = _workflow()["jobs"]
    assert "coverage_publish" in jobs, "the successful native artifact needs a publisher"
    return jobs["coverage_publish"]


def test_native_profile_remains_complete_and_branch_aware():
    job = _workflow()["jobs"]["tests"]
    assert job["strategy"]["matrix"] == {"python-version": ["3.14"]}
    steps = {step["name"]: step for step in job["steps"]}
    command = steps["Run branch-aware tests"]["run"]
    assert command == (
        "uv run pytest --cov=riopa_provenance --cov-branch --cov-report=term-missing "
        "--cov-report=xml:coverage-${{ matrix.python-version }}.xml "
        "--cov-report=json:coverage-${{ matrix.python-version }}.json --cov-fail-under=90"
    )
    assert steps["Install locked environment"]["run"] == (
        "uv sync --extra dev --extra spatial --extra preservation --frozen"
    )
    assert steps["Verify deterministic research objects"]["run"] == "scripts/ci_reproducibility.sh"
    assert steps["Run bounded Rust conformance model"]["run"].endswith(" --locked")
    assert steps["Upload coverage evidence"]["with"]["path"].splitlines() == [
        "coverage-${{ matrix.python-version }}.xml",
        "coverage-${{ matrix.python-version }}.json",
        "conformance-parity.json",
    ]


def test_publisher_workflow_keeps_tokenless_read_only_permissions():
    job = _publisher()
    assert job["permissions"] == {"contents": "read"}
    assert "environment" not in job
    assert set(job["needs"]) == {"quality", "tests"}
    assert "github.event.pull_request.head.repo.full_name == github.repository" in job["if"]
    assert "github.ref == 'refs/heads/main'" in job["if"]
    assert not any("checkout@" in step.get("uses", "") for step in job["steps"])
    upload = next(step for step in job["steps"] if "codecov-action@" in step.get("uses", ""))
    assert upload["uses"] == "codecov/codecov-action@303a32d7a59b442fa8d48b6a1cc6825c09c847a5"
    options = upload["with"]
    assert options["use_oidc"] is False and "token" not in options
    assert "CODECOV_TOKEN" not in yaml.safe_dump(job)
    assert options["version"] == "v11.3.2" and options["plugins"] == "noop"
    for name in ("disable_search", "disable_file_fixes", "fail_ci_if_error"):
        assert options[name] is True
    assert options["files"] == "${{ env.CODECOV_ARTIFACT_DIR }}/coverage.xml"
    assert options["working-directory"] == options["root_dir"] == "${{ env.CODECOV_NETWORK_DIR }}"
    assert options["override_commit"] == "${{ needs.tests.outputs.source_sha }}"
    assert options["override_branch"] == "${{ github.head_ref || github.ref_name }}"
    assert options["override_pr"] == "${{ github.event.pull_request.number || '' }}"
    assert options["slug"] == "edithatogo/riopa-infrastructure"


def test_publisher_destination_repository_is_explicit():
    assert "github.repository == 'edithatogo/riopa-infrastructure'" in _publisher()["if"]


def test_publisher_workflow_binds_exact_artifact_and_literal_verifier():
    job = _publisher()
    producer = _workflow()["jobs"]["tests"]
    assert (
        producer["outputs"]["artifact_id"] == "${{ steps.coverage_artifact.outputs.artifact-id }}"
    )
    download = next(step for step in job["steps"] if "download-artifact@" in step.get("uses", ""))
    assert download["with"]["artifact-ids"] == "${{ needs.tests.outputs.artifact_id }}"
    assert download["with"]["digest-mismatch"] == "error"
    assert "name" not in download["with"] and "github-token" not in download["with"]
    verifier = next(step for step in job["steps"] if step.get("id") == "verify_coverage")
    assert "python -I - <<'PY'" in verifier["run"]
    for forbidden in ("eval(", "exec(", "pickle", "importlib", "subprocess", "os.system"):
        assert forbidden not in verifier["run"]
    assert "scripts/" not in verifier["run"]


def test_existing_policy_still_rejects_non_release_oidc(tmp_path):
    from scripts.check_workflow_policy import workflow_policy_errors

    job = copy.deepcopy(_publisher())
    job["permissions"]["id-token"] = "write"
    document = _workflow()
    document["jobs"] = {"coverage_publish": job}
    target = tmp_path / ".github/workflows"
    target.mkdir(parents=True)
    # The source loader's YAML-1.2 treatment of `on` is intentionally preserved.
    text = WORKFLOW.read_text()
    assert "pull_request_target" not in text
    document.pop(True, None)
    document["on"] = {"push": {"branches": ["main"]}}
    (target / "validate.yml").write_text(yaml.safe_dump(document))
    errors = workflow_policy_errors(tmp_path)
    assert any("protected environment" in error for error in errors)
    assert any("not tag-gated" in error for error in errors)


@pytest.fixture
def measurement(tmp_path):
    root = tmp_path / "source with spaces"
    package = root / "src/riopa_provenance"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('"""Ordinary synthetic fixture."""\n')
    (package / "choice.py").write_text(
        "def choose(value):\n    if value:\n        return 7\n    return 9\n\nchoose(True)\n"
    )
    (package / "unused.py").write_text("def unused():\n    return 11\n")
    (root / "pyproject.toml").write_text("[tool.coverage.report]\nprecision = 2\n")
    (root / "uv.lock").write_text(
        f'[[package]]\nname = "coverage"\nversion = "{coverage.__version__}"\n'
    )
    for args in (
        ["init", "-q"],
        ["config", "core.autocrlf", "false"],
        ["config", "user.name", "Synthetic fixture"],
        ["config", "user.email", "fixture@example.invalid"],
        ["add", "."],
        ["commit", "-qm", "ordinary fixture"],
    ):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root).decode().strip()
    env = {key: value for key, value in os.environ.items() if not key.startswith("COVERAGE_")}
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import coverage,runpy; "
                "c=coverage.Coverage(data_file='.coverage',config_file='pyproject.toml',"
                "source=['src/riopa_provenance'],branch=True); "
                "c.start(); runpy.run_path('src/riopa_provenance/choice.py'); c.stop(); c.save(); "
                "c.json_report(outfile='coverage-3.14.json'); "
                "c.xml_report(outfile='coverage-3.14.xml')"
            ),
        ],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
    )
    return root, commit


def _export(measurement, output):
    exporter = importlib.import_module("scripts.prepare_codecov_report")
    root, commit = measurement
    return exporter.export_report(
        root, output, expected_commit=commit, run_id="123", run_attempt="2"
    )


def test_real_database_preserves_partial_missed_and_empty_files(measurement, tmp_path):
    active = coverage.Coverage.current()
    output = tmp_path / "artifact"
    receipt = _export(measurement, output)
    _receipt_schema().validate(receipt)
    assert coverage.Coverage.current() is active
    assert receipt["source_sha"] == measurement[1]
    assert receipt["totals"]["files"] == 3
    assert receipt["totals"]["num_branches"] == 2
    assert receipt["totals"]["covered_branches"] == 1
    files = {item["path"]: item for item in receipt["source_files"]}
    assert files["src/riopa_provenance/__init__.py"]["executable_lines"] == 0
    xml = ET.fromstring((output / "coverage.xml").read_bytes())
    classes = {item.get("filename"): item for item in xml.findall(".//class")}
    assert set(classes) == set(files)
    assert all(
        line.get("hits") == "0"
        for line in classes["src/riopa_provenance/unused.py"].findall("./lines/line")
    )
    assert any(
        line.get("condition-coverage") == "50% (1/2)"
        for line in classes[SOURCE].findall("./lines/line")
    )
    assert (
        receipt["report"]["sha256"]
        == hashlib.sha256((output / "coverage.xml").read_bytes()).hexdigest()
    )


@pytest.mark.parametrize("fault", ["future_version", "extra_property", "boolean", "traversal"])
def test_receipt_v1_schema_rejects_incompatible_contracts(measurement, tmp_path, fault):
    receipt = _export(measurement, tmp_path / "artifact")
    if fault == "future_version":
        receipt["schema_version"] = 2
    elif fault == "extra_property":
        receipt["execute"] = "untrusted"
    elif fault == "boolean":
        receipt["totals"]["covered_lines"] = True
    elif fault == "traversal":
        receipt["source_files"][0]["path"] = "src/riopa_provenance/../outside.py"
    with pytest.raises(ValidationError):
        _receipt_schema().validate(receipt)


@pytest.mark.parametrize(
    "fault",
    [
        "omit",
        "hit",
        "branch",
        "summary",
        "version",
        "boolean",
        "alias",
        "source",
        "untracked",
        "database",
    ],
)
def test_export_refuses_changed_or_incomplete_measurement(measurement, tmp_path, fault):
    root, _ = measurement
    report = root / "coverage-3.14.json"
    value = json.loads(report.read_text())
    item = value["files"][SOURCE]
    if fault == "omit":
        del value["files"]["src/riopa_provenance/unused.py"]
    elif fault == "hit":
        item["executed_lines"].append(item["missing_lines"].pop())
    elif fault == "branch":
        item["executed_branches"][0][1] = 6
    elif fault == "summary":
        value["totals"]["covered_lines"] += 1
    elif fault == "version":
        value["meta"]["version"] = "0.0.1"
    elif fault == "boolean":
        item["executed_lines"][0] = True
    elif fault == "alias":
        value["files"]["./" + SOURCE] = value["files"].pop(SOURCE)
    elif fault == "source":
        (root / SOURCE).write_text((root / SOURCE).read_text() + "# changed\n")
    elif fault == "untracked":
        (root / "src/riopa_provenance/untracked.py").write_text("value = 1\n")
    elif fault == "database":
        (root / ".coverage").unlink()
    report.write_text(json.dumps(value))
    output = tmp_path / "rejected"
    with pytest.raises((ValueError, OSError)):
        _export(measurement, output)
    assert not output.exists()


def test_export_refuses_duplicate_json_and_existing_destination(measurement, tmp_path):
    root, _ = measurement
    output = tmp_path / "artifact"
    output.mkdir()
    (output / "preserved.txt").write_text("keep")
    with pytest.raises(ValueError):
        _export(measurement, output)
    assert (output / "preserved.txt").read_text() == "keep"
    (root / "coverage-3.14.json").write_text('{"files":{},"files":{}}')
    with pytest.raises(ValueError, match="duplicate"):
        _export(measurement, tmp_path / "other")


@pytest.mark.parametrize("name", ["pyproject.toml", "uv.lock"])
def test_export_refuses_configuration_changed_during_analysis(
    measurement, tmp_path, monkeypatch, name
):
    original = coverage.Coverage.json_report

    def change_after_report(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        path = measurement[0] / name
        path.write_text(path.read_text() + "# changed during analysis\n")
        return result

    monkeypatch.setattr(coverage.Coverage, "json_report", change_after_report)
    output = tmp_path / "rejected"
    with pytest.raises(ValueError, match="tested Git tree"):
        _export(measurement, output)
    assert not output.exists()


@pytest.mark.parametrize("query_fails", [False, True])
def test_export_closes_version_database_on_success_and_failure(
    measurement, tmp_path, monkeypatch, query_fails
):
    original = sqlite3.connect
    opened = []

    class ObservedConnection:
        def __init__(self, connection):
            self.connection = connection
            self.closed = False

        def __enter__(self):
            self.connection.__enter__()
            return self

        def __exit__(self, *args):
            return self.connection.__exit__(*args)

        def execute(self, query):
            if query_fails:
                raise sqlite3.DatabaseError("synthetic version query failure")
            return self.connection.execute(query)

        def close(self):
            self.closed = True
            self.connection.close()

    def connect(*args, **kwargs):
        connection = original(*args, **kwargs)
        if kwargs.get("uri") is True and str(args[0]).endswith("?mode=ro"):
            observed = ObservedConnection(connection)
            opened.append(observed)
            return observed
        return connection

    monkeypatch.setattr(
        importlib.import_module("scripts.prepare_codecov_report"),
        "sqlite3",
        SimpleNamespace(connect=connect),
    )
    try:
        if query_fails:
            with pytest.raises(sqlite3.DatabaseError, match="synthetic version query failure"):
                _export(measurement, tmp_path / "artifact")
        else:
            _export(measurement, tmp_path / "artifact")
        assert len(opened) == 1 and opened[0].closed
    finally:
        for item in opened:
            item.connection.close()


def _verify(output, receipt, tmp_path):
    step = next(step for step in _publisher()["steps"] if step.get("id") == "verify_coverage")
    code = step["run"].split("python -I - <<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
    empty = tmp_path / "empty network"
    empty.mkdir(exist_ok=True)
    env = dict(
        os.environ,
        CODECOV_ARTIFACT_DIR=str(output),
        CODECOV_NETWORK_DIR=str(empty),
        EXPECTED_SOURCE_SHA=receipt["source_sha"],
        EXPECTED_SOURCE_TREE=receipt["source_tree"],
        EXPECTED_REPORT_SHA256=hashlib.sha256((output / "coverage.xml").read_bytes()).hexdigest(),
        EXPECTED_RECEIPT_SHA256=hashlib.sha256((output / "receipt.json").read_bytes()).hexdigest(),
        EXPECTED_RUN_ID="123",
        EXPECTED_RUN_ATTEMPT="2",
    )
    return subprocess.run(
        [sys.executable, "-I", "-"], input=code, text=True, env=env, cwd=empty, capture_output=True
    )


def test_actual_inline_verifier_accepts_only_the_data_bundle(measurement, tmp_path):
    output = tmp_path / "artifact"
    receipt = _export(measurement, output)
    result = _verify(output, receipt, tmp_path)
    assert result.returncode == 0, result.stderr
    sentinel = tmp_path / "must-not-run"
    (output / "payload.py").write_text(f"from pathlib import Path;Path({str(sentinel)!r}).touch()")
    result = _verify(output, receipt, tmp_path)
    assert result.returncode != 0 and not sentinel.exists()


@pytest.mark.parametrize(
    "fault",
    ["root_attribute", "class_attribute", "text", "source_element", "line_child", "comment"],
)
def test_actual_inline_verifier_rejects_unexpected_xml(measurement, tmp_path, fault):
    output = tmp_path / "artifact"
    receipt = _export(measurement, output)
    xml = ET.fromstring((output / "coverage.xml").read_bytes())
    if fault == "root_attribute":
        xml.set("unrelated", "fictional extra content")
    elif fault == "class_attribute":
        xml.find(".//class").set("unrelated", "fictional extra content")
    elif fault == "text":
        xml.find(".//class").text = "fictional extra content"
    elif fault == "source_element":
        ET.SubElement(xml.find("sources"), "unrelated").text = "fictional extra content"
    elif fault == "line_child":
        ET.SubElement(xml.find(".//line"), "unrelated").text = "fictional extra content"
    elif fault == "comment":
        xml.append(ET.Comment("fictional extra content"))
    raw = ET.tostring(xml, encoding="utf-8", xml_declaration=True) + b"\n"
    (output / "coverage.xml").write_bytes(raw)
    receipt["report"].update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
    (output / "receipt.json").write_text(json.dumps(receipt))
    assert _verify(output, receipt, tmp_path).returncode != 0


@pytest.mark.parametrize(
    "fault",
    [
        "commit",
        "tree",
        "attempt",
        "report_digest",
        "source_path",
        "extra_key",
        "line_bound",
        "network",
        "symlink",
    ],
)
def test_actual_inline_verifier_rejects_tampered_data(measurement, tmp_path, fault):
    output = tmp_path / "artifact"
    original = _export(measurement, output)
    receipt = copy.deepcopy(original)
    if fault in {"commit", "tree"}:
        receipt["source_" + ("sha" if fault == "commit" else "tree")] = "0" * 40
    elif fault == "attempt":
        receipt["run_attempt"] = "1"
    elif fault == "report_digest":
        receipt["report"]["sha256"] = "0" * 64
    elif fault == "source_path":
        receipt["source_files"][0]["path"] = "../outside.py"
    elif fault == "extra_key":
        receipt["run_python"] = "raise SystemExit(0)"
    elif fault == "line_bound":
        next(item for item in receipt["source_files"] if item["path"] == SOURCE)["source_lines"] = 1
    elif fault == "network":
        empty = tmp_path / "empty network"
        empty.mkdir()
        (empty / "decoy.py").write_text("value = 1\n")
    elif fault == "symlink":
        raw = (output / "coverage.xml").read_bytes()
        (tmp_path / "outside.xml").write_bytes(raw)
        (output / "coverage.xml").unlink()
        (output / "coverage.xml").symlink_to(tmp_path / "outside.xml")
    (output / "receipt.json").write_text(json.dumps(receipt))
    assert _verify(output, original, tmp_path).returncode != 0


def test_literal_workspace_setup_handles_spaces_and_refuses_reuse(tmp_path):
    step = next(step for step in _publisher()["steps"] if step.get("id") == "coverage_paths")
    runner = tmp_path / "runner with spaces"
    runner.mkdir()
    envfile = tmp_path / "env file"
    envfile.write_text("EXISTING=kept\n")
    env = dict(os.environ, RUNNER_TEMP=str(runner), GITHUB_ENV=str(envfile))
    args = ["bash", "--noprofile", "--norc", "-euo", "pipefail", "-c", step["run"]]
    assert subprocess.run(args, env=env, capture_output=True).returncode == 0
    values = dict(line.split("=", 1) for line in envfile.read_text().splitlines())
    assert values["EXISTING"] == "kept"
    network = Path(values["CODECOV_NETWORK_DIR"])
    assert not list(network.iterdir())
    assert Path(values["CODECOV_ARTIFACT_DIR"]) != network
    assert subprocess.run(args, env=env, capture_output=True).returncode != 0
