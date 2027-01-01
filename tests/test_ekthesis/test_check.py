"""Tests of the check of argument records, on one valid record and one planted record per rule."""

from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from ekthesis.check import Checker
from ekthesis.cli import app
from ekthesis.findings import Finding, Severity
from ekthesis.layout import FieldPath
from ekthesis.resources import packaged_resources
from ekthesis.rules import CONTRACT_RULES

from .defective_schema import DEFECTIVE_CONTRACT, DEFECTS, defective_schema
from .other_contract import OTHER_CONTRACT, contract_without_rules

FIXTURES = Path(__file__).parent / "fixtures"
PLANTED = {
    "schema-conformance": Severity.ERROR,
    "distinct-keys": Severity.ERROR,
    "unique-identifiers": Severity.ERROR,
    "registry-membership": Severity.ERROR,
    "authored-relations": Severity.ERROR,
    "relation-requirements": Severity.WARNING,
}


@pytest.fixture(name="checker", scope="module")
def fixture_checker() -> Checker:
    """Checker reading the packaged schemas and registries."""
    return Checker(packaged_resources())


def test_valid_record_has_no_finding(checker: Checker) -> None:
    """The valid record passes every rule."""
    assert checker.check_record(FIXTURES / "valid.yml") == []


@pytest.mark.parametrize("rule", sorted(PLANTED))
def test_planted_record_fails_its_rule_alone(checker: Checker, rule: str) -> None:
    """Each planted record yields findings of its own rule only, at the severity of that rule."""
    findings = checker.check_record(FIXTURES / "planted" / f"{rule}.yml")
    assert findings, f"the planted record of {rule} yields no finding"
    assert {finding.rule for finding in findings} == {rule}
    assert {finding.severity for finding in findings} == {PLANTED[rule]}


@pytest.mark.parametrize(
    ("rule", "field"),
    [
        ("distinct-keys", "exposition.title"),
        ("unique-identifiers", "parts[1]"),
        ("registry-membership", "ideas[3].kind"),
        ("authored-relations", "relations[0]"),
        ("relation-requirements", "relations[2]"),
    ],
)
def test_finding_locates_the_planted_field(checker: Checker, rule: str, field: str) -> None:
    """Each finding names the field path of the planted defect."""
    findings = checker.check_record(FIXTURES / "planted" / f"{rule}.yml")
    assert [str(finding.field) for finding in findings] == [field]


def _planted(name: str) -> dict[str, Any]:
    """Return the planted record of the rule `name`, parsed from YAML."""
    record: dict[str, Any] = yaml.safe_load((FIXTURES / "planted" / f"{name}.yml").read_text())
    return record


def _check(checker: Checker, record: dict[str, Any], tmp_path: Path) -> list[Finding]:
    """Check `record`, written into a folder of its own."""
    path = tmp_path / "planted" / "record.yml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(yaml.safe_dump(record, sort_keys=False))
    return checker.check_record(path)


def test_kind_of_a_referenced_idea_lies_outside_the_registry_of_authored_kinds(
    checker: Checker, tmp_path: Path
) -> None:
    """The registry of authored kinds binds an authored idea only, so a referenced idea states the
    kind of its unit freely, and an authored idea of that kind still fails the registry."""
    record = _planted("registry-membership")
    record["ideas"][3]["kind"] = "motivation"
    assert record["ideas"][0]["kind"] not in packaged_resources().registries.authored_kinds
    assert not _check(checker, record, tmp_path)
    record["ideas"][3]["kind"] = record["ideas"][0]["kind"]
    [finding] = _check(checker, record, tmp_path)
    assert (finding.rule, str(finding.field)) == ("registry-membership", "ideas[3].kind")


def test_referenced_idea_with_an_authored_kind_stays_referenced(
    checker: Checker, tmp_path: Path
) -> None:
    """A referenced idea is told from an authored one by its source, whatever kind it states."""
    record = _planted("relation-requirements")
    record["ideas"][0]["kind"] = "illustration"
    record["relations"][2]["relation"] = "elaboration"
    findings = _check(checker, record, tmp_path)
    assert [(finding.rule, str(finding.field)) for finding in findings] == [
        ("relation-requirements", "relations[2]")
    ]
    assert "the referenced illustration dough-ratio" in findings[0].message


@pytest.mark.parametrize(
    ("field", "value", "locus"),
    [
        ("kind", None, "ideas[0]"),
        ("unit", "ans.dough.slow-rise", "ideas[0]"),
    ],
)
def test_referenced_idea_states_its_kind_and_names_no_unit(
    checker: Checker, tmp_path: Path, field: str, value: str | None, locus: str
) -> None:
    """Since ekthesis:exposition@3, the contract requires the kind of a referenced idea, and drops
    the unit of an export."""
    record = _valid()
    if value is None:
        del record["ideas"][0][field]
    else:
        record["ideas"][0][field] = value
    findings = _check(checker, record, tmp_path)
    assert {finding.rule for finding in findings} == {"schema-conformance"}
    assert {str(finding.field) for finding in findings} == {locus}


def test_record_names_no_export(checker: Checker, tmp_path: Path) -> None:
    """Since ekthesis:exposition@3, the contract drops the exports of a record."""
    record = _valid()
    record["exposition"]["exports"] = ["[Export of the project](../exports/dough.yml)"]
    [finding] = _check(checker, record, tmp_path)
    assert (finding.rule, str(finding.field)) == ("schema-conformance", "exposition")


def test_retained_version_is_checked_by_the_rules_of_an_argument_record(checker: Checker) -> None:
    """A record of ekthesis:exposition@1 is checked until it migrates: an idea naming a unit, and a
    referenced idea stating no kind, are referenced, and a relation between them is unverified. Its
    links name a file that does not exist, and no rule resolves them, since Anagraphe checks the
    destination of each link."""
    findings = checker.check_record(FIXTURES / "retained" / "exposition-v1.yml")
    assert [(finding.rule, str(finding.field)) for finding in findings] == [
        ("relation-requirements", "relations[2]")
    ]
    assert findings[0].severity is Severity.WARNING


@pytest.mark.parametrize("fixture", ["valid.yml", "retained/exposition-v1.yml"])
@pytest.mark.parametrize(
    ("audience", "valid"),
    [
        ({"id": "bread-bakers"}, True),
        ({"repository": "lab", "id": "bread-bakers"}, True),
        ("[Readers](https://example.org/audience.yml)", False),
        ({"id": "bread-bakers", "unit": "knowledge"}, False),
        ({"repository": "lab"}, False),
    ],
)
def test_audience_is_a_logical_target_of_an_audience_record(
    checker: Checker, tmp_path: Path, fixture: str, audience: object, valid: bool
) -> None:
    """
    Under every version of the contract, the audience is the logical target of a record, naming no
    unit; a link is rejected.

    Ekthesis resolves no target: `anagraphe targets check` reports a target naming no record, or a
    record of another contract than `ekthesis:audience`, which the field declares.
    """
    record: dict[str, Any] = yaml.safe_load((FIXTURES / fixture).read_text())
    record["exposition"]["audience"] = audience
    findings = {(f.rule, str(f.field)) for f in _check(checker, record, tmp_path)}
    expected = {("schema-conformance", "exposition.audience")}
    assert {f for f in findings if f[0] == "schema-conformance"} == (set() if valid else expected)
    for contract in ("ekthesis:exposition@4", "ekthesis:exposition@3", "ekthesis:exposition@1"):
        schema = packaged_resources().schemas.schemas[contract]
        field = schema["$defs"]["exposition"]["properties"]["audience"]
        assert field["x-target-contract"] == ["ekthesis:audience"]


RETAINED = "retained/exposition-v1.yml"
LINK = "[Notes](https://example.org/notes.md)"


@pytest.mark.parametrize(
    ("fixture", "field", "value", "valid"),
    [
        ("valid.yml", "glossary", {"id": "project-glossary"}, True),
        ("valid.yml", "glossary", {"repository": "lab", "id": "shared-glossary"}, True),
        ("valid.yml", "glossary", "[Glossary](../../glossary.yml)", False),
        ("valid.yml", "glossary", {"id": "project-glossary", "unit": "term"}, False),
        (RETAINED, "glossary", {"id": "project-glossary"}, True),
        (RETAINED, "glossary", "[Glossary](../../glossary.yml)", False),
        (RETAINED, "venue-constraints", {"id": "constraints_submission_2030-05_venue"}, True),
        (RETAINED, "venue-constraints", LINK, True),
        (RETAINED, "venue-constraints", {"id": "constraints", "unit": "size"}, False),
        (RETAINED, "exports", [{"id": "project-export"}], True),
        (RETAINED, "exports", ["[Export](../../export.yml)"], False),
        (RETAINED, "exports", [{"id": "project-export", "unit": "rise"}], False),
    ],
)
def test_reference_to_another_record_is_a_logical_target(
    checker: Checker, tmp_path: Path, fixture: str, field: str, value: object, valid: bool
) -> None:
    """
    The glossary, a constraints record and each export are named by logical targets naming no
    unit; a note of constraints keeps its link, since it is no record.

    Ekthesis resolves no target: `anagraphe targets check` reports a target naming no record, or a
    record of another contract than the one that the field declares.
    """
    record: dict[str, Any] = yaml.safe_load((FIXTURES / fixture).read_text())
    record["exposition"][field] = value
    findings = {(f.rule, str(f.field)) for f in _check(checker, record, tmp_path)}
    located = f"exposition.{field}" + ("[0]" if field == "exports" else "")
    conformance = {f for f in findings if f[0] == "schema-conformance"}
    assert conformance == (set() if valid else {("schema-conformance", located)})


@pytest.mark.parametrize(
    ("contract", "field", "contracts"),
    [
        ("ekthesis:exposition@4", ("glossary",), ["onomasia:glossary"]),
        ("ekthesis:exposition@3", ("glossary",), ["onomasia:glossary"]),
        ("ekthesis:exposition@3", ("venue-constraints", "oneOf", 0), ["ekthesis:constraints"]),
        ("ekthesis:exposition@1", ("glossary",), ["onomasia:glossary"]),
        ("ekthesis:exposition@1", ("venue-constraints", "oneOf", 0), ["ekthesis:constraints"]),
        ("ekthesis:exposition@1", ("exports", "items"), ["ekthesis:export"]),
    ],
)
def test_target_declares_the_contract_of_its_record(
    contract: str, field: tuple[str | int, ...], contracts: list[str]
) -> None:
    """Each target names the contract of its record without a version, since no rule of Ekthesis
    reads the record through the field."""
    node: Any = packaged_resources().schemas.schemas[contract]["$defs"]["exposition"]["properties"]
    for key in field:
        node = node[key]
    assert node["x-target-contract"] == contracts


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        ({"id": "project-export", "unit": "slow-rise"}, True),
        ({"repository": "lab", "id": "project-export", "unit": "slow-rise"}, True),
        ("ans.dough.slow-rise", False),
        ({"id": "project-export"}, False),
    ],
)
def test_unit_of_an_export_is_a_logical_target(
    checker: Checker, tmp_path: Path, value: object, valid: bool
) -> None:
    """
    An idea of the retained contract names a unit of an export by a logical target naming that
    unit, typed by the contract of an export, in place of the dotted identifier of the unit.

    Ekthesis resolves no target: `anagraphe targets check` reports a target naming no unit of an
    export record.
    """
    record: dict[str, Any] = yaml.safe_load((FIXTURES / RETAINED).read_text())
    [index] = [i for i, idea in enumerate(record["ideas"]) if idea["id"] == "slow-rise"]
    record["ideas"][index]["unit"] = value
    findings = {(f.rule, str(f.field)) for f in _check(checker, record, tmp_path)}
    conformance = {f for f in findings if f[0] == "schema-conformance"}
    assert conformance == (set() if valid else {("schema-conformance", f"ideas[{index}].unit")})
    schema = packaged_resources().schemas.schemas["ekthesis:exposition@1"]
    assert schema["$defs"]["idea"]["properties"]["unit"]["x-target-contract"] == ["ekthesis:export"]


def _valid() -> dict[str, Any]:
    """Return the valid record, with its links rewritten from the folder of the planted records."""
    text = (FIXTURES / "valid.yml").read_text().replace("(sources/", "(../sources/")
    record: dict[str, Any] = yaml.safe_load(text)
    return record


def test_record_not_bound_to_sources_admits_any_relation_with_an_authored_idea(
    checker: Checker, tmp_path: Path
) -> None:
    """The admitted forms bind only an exposition bound to its sources."""
    record = yaml.safe_load((FIXTURES / "planted" / "authored-relations.yml").read_text())
    record["exposition"]["source-bound"] = False
    path = tmp_path / "record.yml"
    path.write_text(yaml.safe_dump(record))
    findings = checker.check_record(path)
    assert "authored-relations" not in {finding.rule for finding in findings}


def test_unknown_contract_is_reported(checker: Checker, tmp_path: Path) -> None:
    """A record naming an unknown contract fails the schema rule at its binding field."""
    path = tmp_path / "record.yml"
    path.write_text("_schema: 'ekthesis:unknown@1'\n")
    [finding] = checker.check_record(path)
    assert (finding.rule, str(finding.field)) == ("schema-conformance", "_schema")


def test_record_of_a_contract_without_rules_is_checked_against_its_schema(
    tmp_path: Path,
) -> None:
    """A contract that no rule reads binds its records to its schema alone."""
    checker = Checker(contract_without_rules(tmp_path))
    path = tmp_path / "record.yml"
    path.write_text(f"_schema: '{OTHER_CONTRACT}'\n")
    assert checker.check_record(path) == []
    path.write_text(f"_schema: '{OTHER_CONTRACT}'\nvalue: 1\n")
    [finding] = checker.check_record(path)
    assert finding.rule == "schema-conformance"


def test_unreadable_record_is_reported(checker: Checker, tmp_path: Path) -> None:
    """A record that is no YAML yields the rule on an unanalyzed target, on the whole record."""
    path = tmp_path / "record.yml"
    path.write_text("ideas: [unclosed\n")
    [finding] = checker.check_record(path)
    assert (finding.rule, str(finding.field)) == ("target/unreadable-record", "")


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("valid.yml", 0),
        ("planted/relation-requirements.yml", 0),
        ("planted/registry-membership.yml", 1),
    ],
)
def test_command_exits_non_zero_on_a_blocking_finding(name: str, code: int) -> None:
    """The command fails on an error, and passes on a warning alone."""
    result = CliRunner().invoke(app, ["check", str(FIXTURES / name)])
    assert result.exit_code == code, result.output


def test_a_repeated_key_is_located_at_its_second_occurrence(checker: Checker) -> None:
    """The finding of a repeated key names the line and the column of the key that replaces the
    earlier value."""
    (finding,) = checker.check_record(FIXTURES / "planted" / "distinct-keys.yml")
    assert finding.position is not None
    assert (finding.position.line, finding.position.column) == (7, 3)
    assert "line 5" in finding.message


def test_an_audience_record_repeating_a_key_is_reported(checker: Checker, tmp_path: Path) -> None:
    """An audience record whose identity repeats its label yields one finding of distinct-keys,
    which the parsed value alone could not show. The record narrows no other audience, so it is
    checked alone."""
    source = FIXTURES / "audiences" / "valid" / "cooks.yml"
    record = tmp_path / source.name
    record.write_text(
        source.read_text(encoding="utf-8").replace(
            "  label: cooks\n",
            "  label: cooks\n  label: kitchen staff\n",
        ),
        encoding="utf-8",
    )
    findings = checker.check_record(record)
    assert [(finding.rule, str(finding.field)) for finding in findings] == [
        ("distinct-keys", "identity.label")
    ]


@pytest.mark.parametrize("defect", DEFECTS)
def test_schema_that_the_check_cannot_read_yields_a_finding(defect: str) -> None:
    """
    A schema whose annotations the check cannot read yields one error of `schema-layout` on each
    record of its contract, which skips the rules of its contract, instead of ending the run.

    The other records of the run are still checked.
    """
    checker = Checker(defective_schema(defect))
    other = FIXTURES / "constraints" / "valid" / "grouped-submission.yml"
    report, other_report = checker.reports([FIXTURES / "valid.yml", other])
    [finding] = report.findings
    assert (finding.rule, finding.field, finding.severity) == (
        "schema-layout",
        FieldPath(),
        Severity.ERROR,
    )
    assert DEFECTIVE_CONTRACT in finding.message
    assert report.stopping_rule == "schema-layout"
    assert report.skipped == tuple(rule.identifier for rule in CONTRACT_RULES[DEFECTIVE_CONTRACT])
    assert other_report.findings == ()
