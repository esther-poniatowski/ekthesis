"""
Serialization of the findings of a check as one SARIF 2.1.0 log, in the findings profile of the
gate Elenchos.

The profile fixes the subset of SARIF that a producer writes, so that the gate Elenchos can build a
stable identity for each finding from its tool, rule, resource, locus and discriminator. The writer
of the package `elenchos_profile` builds the log in the canonical form of the profile, from one
finding of the profile per finding of the check:

- `rule` gives the rule, and `severity` the level;
- `message` gives the message;
- the record gives the resource: `id:<identifier>` when the record declares an identifier, with the
  path of the record relative to the root as its file, and `path:<path>` otherwise;
- the JSON Pointer of the field of the finding, present or absent, gives the locus, and the whole
  record takes the empty locus;
- `position` gives the region: the node of the finding, or its closest existing ancestor for an
  absent field, and no region when that node is the whole record;
- `discriminator` gives the discriminator.

A record that the check cannot read yields a result of `target/unreadable-record`, a rule of the
namespace that the profile reserves for a target left unanalyzed. A record that breaks its schema
skips the other rules of its contract, since its findings of `schema-conformance` locate it. Both
records keep the run complete. A run holding a record that fails `schema-layout` is incomplete,
since the check cannot read the schema of its contract, an input that the check declares. The
invocation of such a run fails, with one notification of level `error` per such record. When the
schemas or the registries of `ekthesis` cannot be read, the check reads no record. Its run fails
with one notification stating the error, and holds no results. The gate alone writes
`fingerprints` and `suppressions`, so the log holds neither.

Functions
---------
repository_path(path, root) -> str
    Path of a record relative to the root, in POSIX form.
sarif_log(reports, root, stopped) -> dict
    SARIF log of the reports of a check, or of a check that could not start.

Attributes
----------
TOOL : elenchos_profile.Tool
    Driver `ekthesis`, with every rule of the check.
"""

from collections.abc import Iterable
from pathlib import Path
from typing import Any, Literal

import elenchos_profile as profile

from . import __version__
from .check import RecordReport
from .findings import Finding, Severity
from .rules import RULES

TOOL_NAME = "ekthesis"
"""Name of the driver, the first component of the identity of each finding."""

_LEVELS: dict[Severity, Literal["error", "warning"]] = {
    Severity.ERROR: "error",
    Severity.WARNING: "warning",
}
"""Level of the profile for each severity of a finding."""

TOOL = profile.Tool(
    name=TOOL_NAME,
    version=__version__,
    rules=[profile.Rule(rule.identifier, rule.summary, _LEVELS[rule.severity]) for rule in RULES],
)
"""Driver `ekthesis`, with every rule of the check, its summary and its severity as default level.

:meta hide-value:
"""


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


def sarif_log(
    reports: Iterable[RecordReport], root: Path, stopped: str | None = None
) -> dict[str, Any]:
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
        Log holding one run of the driver `ekthesis`, in the canonical form of the profile. The
        function `elenchos_profile.log_text` writes its text.

    Raises
    ------
    ValueError
        If a record lies outside `root`.
    """
    if stopped is not None:
        return profile.build_log(TOOL, [], profile.Incomplete([stopped], begun=False))
    reports = list(reports)
    findings = [
        _finding(finding, report, root) for report in reports for finding in report.findings
    ]
    partial = [
        _stopped_text(report, root) for report in reports if report.incomplete_rule is not None
    ]
    outcome: profile.Complete | profile.Incomplete = (
        profile.Incomplete(partial) if partial else profile.Complete()
    )
    return profile.build_log(TOOL, findings, outcome)


def _stopped_text(report: RecordReport, root: Path) -> str:
    """State the rule that stopped the check of a record, and the rules skipped on it."""
    return (
        f"{repository_path(report.path, root)} fails the rule {report.incomplete_rule}, "
        f"so {_skipped_text(report)}"
    )


def _skipped_text(report: RecordReport) -> str:
    """State the rules skipped on a record that breaks its schema."""
    if report.skipped:
        return f"the rules {", ".join(report.skipped)} were skipped on it"
    return "no other rule was applied to it"


def _finding(finding: Finding, report: RecordReport, root: Path) -> profile.Finding:
    """Return the finding of the profile for `finding`, in the record of `report`."""
    path = repository_path(report.path, root)
    position = finding.position
    return profile.Finding(
        rule_id=finding.rule,
        message=finding.message,
        resource=f"id:{report.identifier}" if report.identifier is not None else f"path:{path}",
        locus=finding.locus().pointer(),
        file=path if report.identifier is not None else None,
        region=None if position is None else profile.Region(position.line, position.column),
        level=_LEVELS[finding.severity],
        discriminator=finding.discriminator,
    )
