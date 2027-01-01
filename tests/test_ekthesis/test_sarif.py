"""Tests of the SARIF output of the check, against the findings profile of Elenchos."""

import copy
import json
import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml
from anagraphe_read import parse_field_path
from elenchos_profile import identities, log_text, violations
from typer.testing import CliRunner

from ekthesis.check import Checker
from ekthesis.cli import app
from ekthesis.errors import ResourceError
from ekthesis.layout import FieldPath
from ekthesis.resources import Resources, packaged_resources
from ekthesis.rules import RULES
from ekthesis.sarif import sarif_log

from .defective_schema import DEFECTS, defective_schema
from .other_contract import OTHER_CONTRACT, contract_without_rules

FIXTURES = Path(__file__).parent / "fixtures"
RECORDS = [
    "valid.yml",
    *sorted(f"planted/{path.name}" for path in (FIXTURES / "planted").iterdir()),
]

LINE = re.compile(r": (?P<severity>error|warning) \[(?P<rule>[^\]]+)\] ")
"""Severity and rule of a line of the text output."""

JsonObject = dict[str, object]


def run_check(*arguments: str) -> tuple[int, str]:
    """Run `ekthesis check` with `arguments`, and return its exit code and its output."""
    result = CliRunner().invoke(app, ["check", *arguments])
    return result.exit_code, result.output


def sarif(*paths: str) -> JsonObject:
    """Return the SARIF log that `ekthesis check --format sarif` writes for `paths`."""
    _, output = run_check("--format", "sarif", *paths)
    log: JsonObject = json.loads(output)
    return log


def single_run(log: JsonObject) -> JsonObject:
    """Return the single run of `log`."""
    runs: list[Any] = log["runs"]  # type: ignore[assignment]
    [run] = runs
    found: JsonObject = run
    return found


def results(log: JsonObject) -> list[JsonObject]:
    """Return the results of the single run of `log`."""
    found: list[JsonObject] = single_run(log)["results"]  # type: ignore[assignment]
    return found


def region(result: JsonObject) -> object:
    """Return the region of the physical location of `result`, `None` when it holds none."""
    physical: dict[str, object] = result["locations"][0]["physicalLocation"]  # type: ignore[index]
    return physical.get("region")


def logical_name(result: JsonObject) -> str:
    """Return the name of the logical location of `result`."""
    name: str = result["locations"][0]["logicalLocations"][0]["name"]  # type: ignore[index]
    return name


def discriminator(result: JsonObject) -> str:
    """Return the discriminator of `result`, empty when it holds none."""
    partial: dict[str, str] = result.get("partialFingerprints", {})  # type: ignore[assignment]
    return partial.get("discriminator/v1", "")


@pytest.fixture(name="in_fixtures")
def fixture_in_fixtures(monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run from the directory of the fixtures, the root against which paths are written."""
    monkeypatch.chdir(FIXTURES)
    return FIXTURES


# --- Conversion of field paths ---------------------------------------------------------------------


def decode_pointer(pointer: str) -> list[str]:
    """Split a JSON Pointer into its reference tokens, as RFC 6901 evaluates it."""
    return [token.replace("~1", "/").replace("~0", "~") for token in pointer.split("/")[1:]]


@pytest.mark.parametrize(
    ("segments", "pointer"),
    [
        ((), ""),
        (("relations", 2, "target"), "/relations/2/target"),
        (("ideas", 0), "/ideas/0"),
        (("a/b",), "/a~1b"),
        (("m~n",), "/m~0n"),
        (("~1",), "/~01"),
        (("/~",), "/~1~0"),
        (("a.b", "[c]"), "/a.b/[c]"),
        (("",), "/"),
        (("0",), "/0"),
        (("⏫", "gloss"), "/⏫/gloss"),
    ],
)
def test_field_path_converts_to_pointer(segments: tuple[str | int, ...], pointer: str) -> None:
    """A field path converts to the JSON Pointer that designates the same node."""
    path = FieldPath(segments)
    assert path.pointer() == pointer
    assert decode_pointer(path.pointer()) == [str(segment) for segment in segments]


@pytest.mark.parametrize(
    ("segments", "text"),
    [
        ((), ""),
        (("relations", 2, "target"), "relations[2].target"),
        (("labels", "a.b"), 'labels["a.b"]'),
        (("labels", "two words"), 'labels["two words"]'),
        (("labels", 'say "hi"'), 'labels["say \\"hi\\""]'),
        (("",), '[""]'),
    ],
)
def test_field_path_prints_as_anagraphe_prints_it(
    segments: tuple[str | int, ...], text: str
) -> None:
    """A field path prints as the field-path specification of Anagraphe prints it, which parses
    the text back into the same segments."""
    assert str(FieldPath(segments)) == text
    assert parse_field_path(text) == segments


# --- Conformance to the profile --------------------------------------------------------------------


@pytest.mark.parametrize("record", RECORDS)
def test_log_of_each_record_conforms_to_the_profile(in_fixtures: Path, record: str) -> None:
    """The log of each fixture conforms, and holds one result per finding of the text output."""
    log = sarif(record)
    assert violations(log) == []
    runs: list[Any] = log["runs"]  # type: ignore[assignment]
    [run] = runs
    assert run["tool"]["driver"]["name"] == "ekthesis"
    assert [rule["id"] for rule in run["tool"]["driver"]["rules"]] == [
        rule.identifier for rule in RULES
    ]
    _, text = run_check(record)
    lines = text.splitlines()[:-1]
    assert [(result["ruleId"], result["level"]) for result in results(log)] == [
        LINE.search(line).group("rule", "severity") for line in lines  # type: ignore[union-attr]
    ]


@pytest.mark.parametrize("record", RECORDS)
def test_results_of_a_log_have_distinct_identities(in_fixtures: Path, record: str) -> None:
    """No two results share the identity that Elenchos builds from their rule, resource, locus
    and discriminator, so that no ordinal tells them apart."""
    log = sarif(record)
    found = identities(log)
    assert len(found) == len(results(log))
    assert len(set(found)) == len(found)


@pytest.mark.parametrize("record", RECORDS)
def test_sarif_output_keeps_the_exit_code(in_fixtures: Path, record: str) -> None:
    """The exit code does not depend on the output format."""
    assert run_check("--format", "sarif", record)[0] == run_check(record)[0]


def test_text_format_is_the_default(in_fixtures: Path) -> None:
    """The option `--format text` writes the default output."""
    assert run_check("--format", "text", *RECORDS) == run_check(*RECORDS)


def test_result_maps_each_field_of_its_finding(in_fixtures: Path) -> None:
    """A finding maps onto its rule, level, message, file, region and logical location."""
    [result] = results(sarif("planted/registry-membership.yml"))
    assert result["ruleId"] == "registry-membership"
    assert result["level"] == "error"
    assert result["message"] == {
        "text": "anecdote belongs to no entry of the registry authored-kinds"
    }
    locations: list[Any] = result["locations"]  # type: ignore[assignment]
    [location] = locations
    lines = (FIXTURES / "planted" / "registry-membership.yml").read_text().splitlines()
    line = next(number for number, text in enumerate(lines, 1) if "anecdote" in text)
    assert location["physicalLocation"] == {
        "artifactLocation": {"uri": "planted/registry-membership.yml", "uriBaseId": "SRCROOT"},
        "region": {"startLine": line, "startColumn": lines[line - 1].index("anecdote") + 1},
    }
    assert logical_name(result) == "id:valid-poster#/ideas/3/kind"
    assert "partialFingerprints" not in result
    assert "suppressions" not in result


def test_column_counts_code_points(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A column counts each Unicode code point before the node once."""
    text = (
        (FIXTURES / "valid.yml")
        .read_text()
        .replace(
            "  - id: kitchens\n    statement: Home kitchens often combine several recipes.\n"
            "    kind: motivation\n",
            '  - {id: kitchens, statement: "Recettes 🌄 familières", kind: anecdote}\n',
        )
    )
    assert "anecdote" in text
    (tmp_path / "record.yml").write_text(text, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    [result] = [
        result
        for result in results(sarif("record.yml"))
        if result["ruleId"] == "registry-membership"
    ]
    line = next(line for line in text.splitlines() if "anecdote" in line)
    region = result["locations"][0]["physicalLocation"]["region"]  # type: ignore[index]
    assert region["startColumn"] == line.index("anecdote") + 1


def test_finding_on_the_whole_record_has_no_region(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreadable record yields a result on the whole file, with the empty locus."""
    (tmp_path / "record.yml").write_text("ideas: [unclosed\n")
    monkeypatch.chdir(tmp_path)
    log = sarif("record.yml")
    assert violations(log) == []
    [result] = results(log)
    assert "region" not in result["locations"][0]["physicalLocation"]  # type: ignore[index]
    assert logical_name(result) == "path:record.yml"


# --- Resource and discriminator --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("_schema: 'ekthesis:unknown@1'\n", "path:notes%231/record%25.yml#/_schema"),
        ("_schema: 'ekthesis:exposition@3'\n", "path:notes%231/record%25.yml"),
    ],
)
def test_record_without_identifier_uses_its_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, name: str
) -> None:
    """A record that declares no identifier is named by its escaped repository-relative path."""
    (tmp_path / "notes#1").mkdir()
    (tmp_path / "notes#1" / "record%.yml").write_text(text)
    monkeypatch.chdir(tmp_path)
    log = sarif("notes#1/record%.yml")
    assert violations(log) == []
    names = {logical_name(result).split("#/")[0] for result in results(log)}
    assert names == {name.split("#/")[0]}
    uris = {
        result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]  # type: ignore[index]
        for result in results(log)
    }
    assert uris == {"notes%231/record%25.yml"}


def test_missing_fields_keep_their_pointers_and_take_the_region_of_their_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two missing properties of one item have two loci, and the region of that item."""
    record = yaml.safe_load((FIXTURES / "valid.yml").read_text())
    del record["ideas"][2]["id"], record["ideas"][2]["statement"]
    text = yaml.safe_dump(record)
    (tmp_path / "record.yml").write_text(text)
    monkeypatch.chdir(tmp_path)
    log = sarif("record.yml")
    assert violations(log) == []
    found = [result for result in results(log) if "#/ideas/2/" in logical_name(result)]
    assert sorted(logical_name(result) for result in found) == [
        "id:valid-poster#/ideas/2/id",
        "id:valid-poster#/ideas/2/statement",
    ]
    assert {discriminator(result) for result in found} == {"required"}
    lines = text.splitlines()
    line = next(number for number, item in enumerate(lines, 1) if item == "- kind: illustration")
    assert [region(result) for result in found] == [{"startLine": line, "startColumn": 3}] * 2


@pytest.mark.parametrize(
    ("removed", "name"),
    [("ideas", "id:valid-poster#/ideas"), ("_schema", "path:record.yml#/_schema")],
)
def test_missing_field_of_the_root_has_no_region(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, removed: str, name: str
) -> None:
    """A missing field whose closest existing ancestor is the whole record takes no region."""
    record = yaml.safe_load((FIXTURES / "valid.yml").read_text())
    del record[removed]
    (tmp_path / "record.yml").write_text(yaml.safe_dump(record))
    monkeypatch.chdir(tmp_path)
    log = sarif("record.yml")
    assert violations(log) == []
    [result] = [result for result in results(log) if logical_name(result) == name]
    assert region(result) is None


# --- Completeness of the run -----------------------------------------------------------------------


def test_record_breaking_its_schema_keeps_the_run_complete(in_fixtures: Path) -> None:
    """A record that breaks its schema skips the rules of its contract, and its findings of
    `schema-conformance` locate it, so the run is complete and the other records keep their
    results."""
    log = sarif("valid.yml", "planted/schema-conformance.yml", "planted/registry-membership.yml")
    assert violations(log) == []
    assert single_run(log)["invocations"] == [{"executionSuccessful": True}]
    assert {"schema-conformance", "registry-membership"} <= {
        result["ruleId"] for result in results(log)
    }


def test_unreadable_record_is_reported_as_a_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record that cannot be read yields one result of `target/unreadable-record` at level
    `error`, the other records keep their results, and the run is complete."""
    for name in ("valid.yml", "planted/registry-membership.yml"):
        (tmp_path / Path(name).name).write_text((FIXTURES / name).read_text())
    (tmp_path / "broken.yml").write_text("ideas: [unclosed\n")
    monkeypatch.chdir(tmp_path)
    alone = {result["ruleId"] for result in results(sarif("registry-membership.yml"))}
    log = sarif("valid.yml", "registry-membership.yml", "broken.yml")
    assert violations(log) == []
    assert single_run(log)["invocations"] == [{"executionSuccessful": True}]
    [unread] = [result for result in results(log) if result["ruleId"] == "target/unreadable-record"]
    assert (logical_name(unread), unread["level"]) == ("path:broken.yml", "error")
    others = {result["ruleId"] for result in results(log)} - {"target/unreadable-record"}
    assert others == alone


def test_record_of_any_contract_breaking_its_schema_keeps_the_run_complete(
    tmp_path: Path,
) -> None:
    """A record of a contract that no rule reads keeps the run complete when it breaks its schema,
    since its findings of `schema-conformance` locate it."""
    path = tmp_path / "record.yml"
    path.write_text(f"_schema: '{OTHER_CONTRACT}'\nvalue: 1\n")
    reports = Checker(contract_without_rules(tmp_path)).reports([path])
    log = sarif_log(reports, tmp_path)
    assert violations(log) == []
    assert single_run(log)["invocations"] == [{"executionSuccessful": True}]
    assert {result["ruleId"] for result in results(log)} == {"schema-conformance"}


@pytest.mark.parametrize("record", [path for path in RECORDS if "schema-conformance" not in path])
def test_run_applying_every_rule_declares_a_successful_invocation(
    in_fixtures: Path, record: str
) -> None:
    """A complete run declares one successful invocation, as the writer writes every run."""
    assert single_run(sarif(record))["invocations"] == [{"executionSuccessful": True}]


@pytest.mark.parametrize("defect", DEFECTS)
def test_schema_that_the_check_cannot_read_makes_the_run_incomplete(
    tmp_path: Path, defect: str
) -> None:
    """A record whose schema the check cannot read makes the run incomplete, and the notification
    names the rule `schema-layout` and the rules skipped on the record."""
    path = tmp_path / "record.yml"
    path.write_text((FIXTURES / "valid.yml").read_text())
    log = sarif_log(Checker(defective_schema(defect)).reports([path]), tmp_path)
    assert violations(log) == []
    assert [result["ruleId"] for result in results(log)] == ["schema-layout"]
    invocations: list[Any] = single_run(log)["invocations"]  # type: ignore[assignment]
    [invocation] = invocations
    assert invocation["executionSuccessful"] is False
    [notification] = invocation["toolExecutionNotifications"]
    assert notification["message"]["text"].startswith(
        "record.yml fails the rule schema-layout, so the rules unique-identifiers,"
    )


def test_check_without_resources_writes_a_failed_run(
    in_fixtures: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    A check that cannot read the resources of ekthesis checks no record: the SARIF log holds a
    failed run whose notification states the error, and no results, and the exit status is 3, of an
    environment that prevented the command.

    The text format writes the error, with the same exit status.
    """

    def unreadable() -> Resources:
        raise ResourceError("planted defect of a schema")

    monkeypatch.setattr("ekthesis.cli.packaged_resources", unreadable)
    code, output = run_check("--format", "sarif", "valid.yml")
    log: JsonObject = json.loads(output)
    assert code == 3
    assert violations(log) == []
    run = single_run(log)
    assert "results" not in run
    invocations: list[Any] = run["invocations"]  # type: ignore[assignment]
    [invocation] = invocations
    assert invocation["executionSuccessful"] is False
    [notification] = invocation["toolExecutionNotifications"]
    assert notification["message"]["text"].endswith("planted defect of a schema")
    # The expected text comes from the writer, from the reason of the stop alone: a text read back
    # from the output would keep any order of its members.
    assert output == log_text(sarif_log([], in_fixtures, stopped=notification["message"]["text"]))
    code, output = run_check("valid.yml")
    assert code == 3
    assert "error: cannot read the resources of ekthesis" in output


# --- Output file -----------------------------------------------------------------------------------


def test_output_option_writes_the_log_to_a_file(in_fixtures: Path, tmp_path: Path) -> None:
    """The option `--output` writes to a file, in missing directories, what stdout would hold."""
    target = tmp_path / "build" / "ekthesis.sarif"
    code, output = run_check("--format", "sarif", "--output", str(target), *RECORDS)
    assert output == ""
    assert target.read_text(encoding="utf-8") == run_check("--format", "sarif", *RECORDS)[1]
    assert code == run_check(*RECORDS)[0]


def test_sarif_output_holds_the_text_of_the_writer(in_fixtures: Path, tmp_path: Path) -> None:
    """The standard output and the file of `--output` hold the canonical text of the writer, in
    UTF-8. The expected text comes from the reports of the check, not from the output read back."""
    reports = Checker(packaged_resources()).reports([Path(record) for record in RECORDS])
    expected = log_text(sarif_log(reports, in_fixtures))
    assert run_check("--format", "sarif", *RECORDS)[1] == expected
    target = tmp_path / "ekthesis.sarif"
    run_check("--format", "sarif", "--output", str(target), *RECORDS)
    assert target.read_bytes() == expected.encode("utf-8")


def test_short_output_option_writes_the_text_lines_to_a_file(
    in_fixtures: Path, tmp_path: Path
) -> None:
    """The option `-o` writes the text lines to a file, as the standard output would hold them."""
    target = tmp_path / "build" / "findings.txt"
    code, output = run_check("-o", str(target), *RECORDS)
    assert output == ""
    assert (code, target.read_text(encoding="utf-8")) == run_check(*RECORDS)


def test_record_outside_the_working_directory_is_refused(in_fixtures: Path, tmp_path: Path) -> None:
    """A record outside the root has no repository-relative path, and the command refuses it."""
    (tmp_path / "record.yml").write_text((FIXTURES / "valid.yml").read_text())
    code, _ = run_check("--format", "sarif", str(tmp_path / "record.yml"))
    assert code == 2


# --- Root ------------------------------------------------------------------------------------------


def _artifact_uri(log: JsonObject) -> str:
    """Return the URI of the first artifact location of the single run of `log`."""
    location = results(log)[0]["locations"][0]["physicalLocation"]  # type: ignore[index]
    uri: str = location["artifactLocation"]["uri"]  # type: ignore[index]
    return uri


def test_root_option_and_variable_set_the_root_of_the_paths(
    in_fixtures: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`-r`, `--root` and `EKTHESIS_ROOT` replace the working directory, the option first."""
    record = "planted/unique-identifiers.yml"
    expected = _artifact_uri(sarif(record))
    for option in ("-r", "--root"):
        monkeypatch.delenv("EKTHESIS_ROOT", raising=False)
        log = json.loads(run_check("--format", "sarif", option, "planted", record)[1])
        assert _artifact_uri(log) == expected.replace("planted/", "", 1)
    monkeypatch.setenv("EKTHESIS_ROOT", str(FIXTURES / "planted"))
    assert _artifact_uri(sarif(record)) == expected.replace("planted/", "", 1)
    log = json.loads(run_check("--format", "sarif", "--root", ".", record)[1])
    assert _artifact_uri(log) == expected


def test_record_outside_the_root_option_is_refused(in_fixtures: Path) -> None:
    """A record outside the root named by `--root` is a usage error."""
    code, _ = run_check("--format", "sarif", "--root", "planted", "valid.yml")
    assert code == 2


def test_short_version_option_prints_the_version() -> None:
    """The option `-v` prints the version, as `--version` does."""
    for option in ("-v", "--version"):
        result = CliRunner().invoke(app, [option])
        assert result.exit_code == 0
        assert result.output.strip()


# --- Known failures of the validator ---------------------------------------------------------------


def _drop_level(log: JsonObject) -> None:
    del results(log)[0]["level"]


def _add_suppressions(log: JsonObject) -> None:
    results(log)[0]["suppressions"] = []


def _duplicate_location(log: JsonObject) -> None:
    locations: list[object] = results(log)[0]["locations"]  # type: ignore[assignment]
    locations.append(copy.deepcopy(locations[0]))


def _break_pointer(log: JsonObject) -> None:
    logical = results(log)[0]["locations"][0]["logicalLocations"][0]  # type: ignore[index]
    logical["name"] = "id:valid-poster#/ideas~2/kind"


def _unversioned_key(log: JsonObject) -> None:
    results(log)[0]["partialFingerprints"] = {"discriminator": "x"}


def _drop_column_kind(log: JsonObject) -> None:
    del single_run(log)["columnKind"]


def _drop_rules(log: JsonObject) -> None:
    del single_run(log)["tool"]["driver"]["rules"]  # type: ignore[index]


def _gate_driver(log: JsonObject) -> None:
    single_run(log)["tool"]["driver"]["name"] = "elenchos"  # type: ignore[index]


def _drop_results(log: JsonObject) -> None:
    del single_run(log)["results"]


def _null_results(log: JsonObject) -> None:
    single_run(log)["results"] = None


def _path_without_file(log: JsonObject) -> None:
    location = results(log)[0]["locations"][0]  # type: ignore[index]
    location["logicalLocations"][0]["name"] = "path:planted/registry-membership.yml"
    del location["physicalLocation"]


def _path_beside_its_file(log: JsonObject) -> None:
    logical = results(log)[0]["locations"][0]["logicalLocations"][0]  # type: ignore[index]
    logical["name"] = "path:planted/other.yml#/ideas/3/kind"


def _error_in_successful_run(log: JsonObject) -> None:
    single_run(log)["invocations"] = [
        {
            "executionSuccessful": True,
            "toolExecutionNotifications": [{"level": "error", "message": {"text": "stopped"}}],
        }
    ]


def _silent_failure(log: JsonObject) -> None:
    single_run(log)["invocations"] = [{"executionSuccessful": False}]


def _error_without_text(log: JsonObject) -> None:
    single_run(log)["invocations"] = [
        {"executionSuccessful": False, "toolExecutionNotifications": [{"level": "error"}]}
    ]


def _two_invocations(log: JsonObject) -> None:
    single_run(log)["invocations"] = [{"executionSuccessful": True}] * 2


@pytest.mark.parametrize(
    "plant",
    [
        _drop_level,
        _add_suppressions,
        _duplicate_location,
        _break_pointer,
        _unversioned_key,
        _drop_column_kind,
        _drop_rules,
        _gate_driver,
        _drop_results,
        _null_results,
        _path_without_file,
        _path_beside_its_file,
        _error_in_successful_run,
        _silent_failure,
        _error_without_text,
        _two_invocations,
    ],
)
def test_validator_rejects_a_planted_violation(
    in_fixtures: Path, plant: Callable[[JsonObject], None]
) -> None:
    """The check of the profile by Elenchos fires on each planted violation of an otherwise
    conforming log of ekthesis, so that a conforming verdict is not vacuous."""
    log = sarif("planted/registry-membership.yml")
    assert violations(log) == []
    plant(log)
    assert violations(log) != []
