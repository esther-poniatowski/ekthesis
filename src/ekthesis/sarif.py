"""
Serialization of the findings of a check as one SARIF 2.1.0 log, in the findings profile of the
gate Elenchos.

The profile fixes the subset of SARIF that a producer writes, so that the gate Elenchos can build a
stable identity for each finding from its tool, rule, resource, locus and discriminator. The log
holds one run, whose results map the fields of each finding as follows:

- `rule` onto `ruleId`, and `severity` onto `level`, always written;
- `message` onto `message.text`;
- `record` onto the artifact location, relative to the root and based on `SRCROOT`, and `position`
  onto its region: the node of the finding, or its closest existing ancestor for an absent field,
  and no region when that node is the whole record;
- the record and the locus of the finding onto the name of the single logical location,
  `<resource>#<locus>`: the resource is `id:<identifier>` when the record declares an identifier,
  `path:<path>` otherwise, and the locus is the JSON Pointer of the field, absent or not, empty
  for the whole record;
- `discriminator` onto `partialFingerprints["discriminator/v1"]`, when it is non-empty.

A run holding a record that fails `schema-conformance` or `schema-layout` is incomplete, whatever
the contract of the record, since no other rule of its contract reads that record. It then holds one
invocation, whose `executionSuccessful` is false and which holds one notification of level `error`
per such record. A run that checks nothing, because the schemas or the registries of `ekthesis`
cannot be read, holds the same failed invocation, with one notification stating the error, and no
results. A complete run holds no invocation, which the profile leaves optional.
The gate alone writes `fingerprints` and `suppressions`, so the log holds neither.

Functions
---------
repository_path(path, root) -> str
    Path of a record relative to the root, in POSIX form.
logical_name(resource, locus) -> str
    Name of a logical location, joining a resource and a locus.
sarif_log(reports, root, stopped) -> dict
    SARIF log of the reports of a check, or of a check that could not start.

Attributes
----------
SARIF_SCHEMA : str
    URI of the SARIF 2.1.0 schema of errata 01.
"""

from collections.abc import Iterable
from pathlib import Path
from urllib.parse import quote

from . import __version__
from .check import RecordReport
from .findings import Finding
from .rules import RULES

SARIF_SCHEMA = (
    "https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/schemas/sarif-schema-2.1.0.json"
)

TOOL_NAME = "ekthesis"
"""Name of the driver, the first component of the identity of each finding."""

URI_BASE = "SRCROOT"
"""Base of every artifact URI, standing for the root of the consumer repository."""

COLUMN_KIND = "unicodeCodePoints"
"""Unit in which a region counts its columns."""

JsonObject = dict[str, object]


def repository_path(path: Path, root: Path) -> str:
    """
    Return the path of the record `path` relative to `root`, in POSIX form.

    Parameters
    ----------
    path : Path
        Path of a record, absolute or relative to the working directory.
    root : Path
        Root of the repository.

    Returns
    -------
    str
        Relative path, with no leading `/` or `./` and no `.` or `..` segment.

    Raises
    ------
    ValueError
        If the record lies outside `root`.
    """
    return path.resolve().relative_to(root.resolve()).as_posix()


def logical_name(resource: str, locus: str) -> str:
    """
    Return the name of a logical location, `<resource>` or `<resource>#<locus>`.

    The resource escapes `%` as `%25` and `#` as `%23`, so that the name splits at its first `#`;
    the locus is written as is.

    Examples
    --------
    >>> logical_name("path:docs/notes#old.yml", "/ideas/0")
    'path:docs/notes%23old.yml#/ideas/0'
    >>> logical_name("id:poster", "")
    'id:poster'
    """
    escaped = resource.replace("%", "%25").replace("#", "%23")
    return f"{escaped}#{locus}" if locus else escaped


def sarif_log(
    reports: Iterable[RecordReport], root: Path, stopped: str | None = None
) -> JsonObject:
    """
    Return the SARIF log of the reports of one check, as a JSON object.

    Parameters
    ----------
    reports : Iterable[RecordReport]
        Report of each checked record, in the order of the check.
    root : Path
        Root of the repository, against which the path of each record is written.
    stopped : str, optional
        Why the check could not start; the log then holds a failed run without results, and
        `reports` is not read.

    Returns
    -------
    dict
        Log holding one run of the driver `ekthesis`.

    Raises
    ------
    ValueError
        If a record lies outside `root`.
    """
    if stopped is not None:
        failed = _failed_run([stopped])
        return {"version": "2.1.0", "$schema": SARIF_SCHEMA, "runs": [failed]}
    reports = list(reports)
    results = [
        _result(finding, _resource(report, root), repository_path(report.path, root))
        for report in reports
        for finding in report.findings
    ]
    partial = [report for report in reports if report.stopping_rule is not None]
    run = _failed_run([_stopped_text(report, root) for report in partial]) if partial else _run()
    run["results"] = results
    return {"version": "2.1.0", "$schema": SARIF_SCHEMA, "runs": [run]}


def _run() -> JsonObject:
    """Return a run of the driver `ekthesis` without invocation and without results."""
    return {"tool": {"driver": _driver()}, "columnKind": COLUMN_KIND}


def _failed_run(notifications: list[str]) -> JsonObject:
    """Return a run declared incomplete by one failed invocation, with one notification of level
    `error` per text of `notifications`, as the profile requires."""
    invocation: JsonObject = {
        "executionSuccessful": False,
        "toolExecutionNotifications": [
            {"level": "error", "message": {"text": text}} for text in notifications
        ],
    }
    return {"tool": {"driver": _driver()}, "invocations": [invocation], "columnKind": COLUMN_KIND}


def _driver() -> JsonObject:
    """Describe the driver `ekthesis`, with every rule of the check."""
    return {
        "name": TOOL_NAME,
        "version": __version__,
        "rules": [
            {
                "id": rule.identifier,
                "shortDescription": {"text": rule.summary},
                "defaultConfiguration": {"level": str(rule.severity)},
            }
            for rule in RULES
        ],
    }


def _stopped_text(report: RecordReport, root: Path) -> str:
    """State the rule that stopped the check of a record, and the rules skipped on it."""
    return (
        f"{repository_path(report.path, root)} fails the rule {report.stopping_rule}, "
        f"so {_skipped_text(report)}"
    )


def _skipped_text(report: RecordReport) -> str:
    """State the rules skipped on a record that breaks its schema."""
    if report.skipped:
        return f"the rules {", ".join(report.skipped)} were skipped on it"
    return "no other rule was applied to it"


def _resource(report: RecordReport, root: Path) -> str:
    """Return the resource of a record: its declared identifier, or else its relative path."""
    if report.identifier is not None:
        return f"id:{report.identifier}"
    return f"path:{repository_path(report.path, root)}"


def _result(finding: Finding, resource: str, path: str) -> JsonObject:
    """Return the SARIF result of `finding`, in a record of given resource and relative path."""
    physical: JsonObject = {
        "artifactLocation": {"uri": quote(path, safe="/"), "uriBaseId": URI_BASE}
    }
    if finding.position is not None:
        physical["region"] = {
            "startLine": finding.position.line,
            "startColumn": finding.position.column,
        }
    result: JsonObject = {
        "ruleId": finding.rule,
        "level": str(finding.severity),
        "message": {"text": finding.message},
        "locations": [
            {
                "physicalLocation": physical,
                "logicalLocations": [{"name": logical_name(resource, finding.locus().pointer())}],
            }
        ],
    }
    if finding.discriminator:
        result["partialFingerprints"] = {"discriminator/v1": finding.discriminator}
    return result
