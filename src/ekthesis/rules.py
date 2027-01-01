"""
Rules checked on an argument record and on a constraints record, one function per rule.

The first rule binds a record to its schema and validates it. The other rules read a record that
conforms to its schema, through the layout of that schema; each rule yields its findings. A
constraints record is checked by the rule on the identifiers of each of its collections, and by the
rule that keeps the identifiers of its units distinct across its collections. Anagraphe checks that
each value of a field declaring `x-units` names an item of the collections that the field admits,
so no rule of ekthesis checks those values. The rules on audience records are stated in
`ekthesis.audiences`, and the rule on a scope table in `ekthesis.scope_table`; this module gathers
every rule, and the rules applied to each contract.

Classes
-------
BoundRecord
    Record that conforms to its schema, with the layout and the registries that the rules read.

Functions
---------
schema_conformance(path, record, catalog)
    The record names a known contract and validates against its schema.
schema_layout(path, contract, error)
    The schema of the contract of the record declares the layout that the check reads.
distinct_keys(path, node)
    No mapping of the record repeats a key, read from its node tree.
unique_identifiers(record)
    The items of each collection have distinct identifiers.
unique_units(record)
    No two items of different collections of a record share an identifier.
registry_membership(record)
    Every value of a registry field belongs to its registry.
authored_relations(record)
    In an exposition bound to its sources, every relation with an authored idea is admitted.
relation_requirements(record)
    A relation between two referenced ideas that requires a recorded relation is unverified.

Attributes
----------
EXPOSITION_CONTRACT : str
    The contract that an argument record follows.
EXPOSITION_CONTRACTS : tuple of str
    The contracts of an argument record that the check reads: the current one, and each earlier
    version retained until every record has migrated.
CONSTRAINTS_CONTRACT : str
    The contract that a constraints record follows.
CONSTRAINTS_CONTRACTS : tuple of str
    The contracts of a constraints record that the check reads, the current one alone.
CONSTRAINTS_RULES : tuple of Rule
    The rules applied to a constraints record that conforms to its schema.
CONTRACT_RULES : Mapping of str to tuple of Rule
    The rules applied to a record of each contract once it conforms to its schema.
RULES : tuple of Rule
    Every rule of `ekthesis`, with its summary and the severity of its findings: the rule on a
    record that cannot be read, the rules on the schema of a record, the rules on argument
    records, the rule on the units of a constraints record, the rules on audience records, and the
    rules on a scope table.
RECORD_RULES : tuple of callables
    The rules applied to an argument record that conforms to its schema, in order.
LAYOUT_RULES : Mapping of str to tuple of callables
    The rules read through the layout of its schema, applied to a conforming record of each
    contract, in order: `RECORD_RULES` for an argument record, and the rules on identifiers and
    units for a constraints record.
"""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator, ValidationError  # type: ignore[import-untyped]  # no stubs in the environment
import yaml

from .audiences import AUDIENCE_CONTRACTS, AUDIENCE_RULES
from .errors import ResourceError
from .exposition import RELATION_SOURCE, Exposition, Idea
from .findings import Finding, Position, Rule, Severity
from .layout import FieldPath, SchemaLayout
from .positions import repeated_keys
from .resources import BINDING_FIELD, RelationKind, Registries, RhetoricalRelation, SchemaCatalog
from .scope_table import SCOPE_TABLE_CURRENT, SCOPE_TABLE_DERIVABLE

EXPOSITION_CONTRACT = "ekthesis:exposition@4"
EXPOSITION_CONTRACTS: tuple[str, ...] = (
    EXPOSITION_CONTRACT,
    "ekthesis:exposition@3",
    "ekthesis:exposition@1",
)
CONSTRAINTS_CONTRACT = "ekthesis:constraints@1"
CONSTRAINTS_CONTRACTS: tuple[str, ...] = (CONSTRAINTS_CONTRACT,)

SCHEMA_CONFORMANCE = Rule(
    "schema-conformance",
    "The record names a known contract and validates against its schema.",
    Severity.ERROR,
)
TARGET_UNREADABLE_RECORD = Rule(
    "target/unreadable-record",
    "The file of the record can be read and parsed as YAML, so that the check can analyze it.",
    Severity.ERROR,
)
SCHEMA_LAYOUT = Rule(
    "schema-layout",
    "The schema of the contract of the record declares the layout that the check reads.",
    Severity.ERROR,
)
DISTINCT_KEYS = Rule(
    "distinct-keys",
    "No mapping of the record repeats a key, whose earlier value the YAML parser drops.",
    Severity.ERROR,
)
UNIQUE_IDENTIFIERS = Rule(
    "unique-identifiers",
    "The items of each collection have distinct identifiers.",
    Severity.ERROR,
)
UNIQUE_UNITS = Rule(
    "unique-units",
    "No two items of different collections of a record share an identifier.",
    Severity.ERROR,
)
REGISTRY_MEMBERSHIP = Rule(
    "registry-membership",
    "Every value of a registry field belongs to its registry.",
    Severity.ERROR,
)
AUTHORED_RELATIONS = Rule(
    "authored-relations",
    "In an exposition bound to its sources, every relation with an authored idea is admitted.",
    Severity.ERROR,
)
RELATION_REQUIREMENTS = Rule(
    "relation-requirements",
    "A relation between two referenced ideas that requires a recorded relation is unverified.",
    Severity.WARNING,
)


@dataclass(frozen=True)
class BoundRecord:
    """
    Record that conforms to its schema.

    Attributes
    ----------
    path : Path
        Path of the record file.
    data : object
        Record parsed from YAML.
    layout : SchemaLayout
        Layout of the schema of the record.
    registries : Registries
        Registries against which the record is checked.
    """

    path: Path
    data: object
    layout: SchemaLayout
    registries: Registries

    def finding(self, rule: Rule, field: FieldPath, message: str) -> Finding:
        """Build a finding of `rule` located at `field` of this record."""
        return Finding(rule.identifier, self.path, field, rule.severity, message)

    def idea_definition(self) -> str:
        """Name of the definition of the ideas: the one collection that the `x-units` of the
        source of a relation admits."""
        source = self.layout.role(RELATION_SOURCE)
        for pattern, definitions in self.layout.references:
            if pattern == source and len(definitions) == 1:
                return definitions[0]
        raise ResourceError("the source of a relation names the items of no single collection")

    def exposition(self) -> Exposition:
        """Read the ideas and the relations of the record."""
        return Exposition.read(self.data, self.layout, self.idea_definition())


def distinct_keys(path: Path, node: yaml.Node | None) -> Iterator[Finding]:
    """
    Report each key that a mapping of the record repeats, at the repeated key.

    The rule reads the node tree of the record, since the parsed value keeps the last of two
    equal keys alone. It applies to every record, whatever its contract.
    """
    for at, earlier, later in repeated_keys(node):
        yield Finding(
            DISTINCT_KEYS.identifier,
            path,
            at,
            DISTINCT_KEYS.severity,
            f"the key {at.segments[-1]} repeats the key of line {earlier.start_mark.line + 1}; "
            "the YAML parser keeps this value and drops the earlier one",
            discriminator=str(later.start_mark.line + 1),
            position=Position(later.start_mark.line + 1, later.start_mark.column + 1),
        )


def schema_layout(path: Path, contract: str | None, error: ResourceError) -> Finding:
    """
    Return the finding of a record whose schema the check cannot read.

    The schema of the contract of the record declares the layout of the record by its annotations,
    such as the identifier of the record and the roles of its fields. A schema that breaks the form
    of these annotations stops the check of the record, and the record skips the rules of its
    contract. The other records of the run are still checked.

    Parameters
    ----------
    path : Path
        Path of the record file.
    contract : str or None
        Contract that the record names.
    error : ResourceError
        Error raised while reading the schema of that contract.
    """
    return Finding(
        SCHEMA_LAYOUT.identifier,
        path,
        FieldPath(),
        SCHEMA_LAYOUT.severity,
        f"the check cannot read the schema of {contract}: {error}",
    )


def schema_conformance(path: Path, record: object, catalog: SchemaCatalog) -> Iterator[Finding]:
    """
    Yield a finding when `record` names no known contract, or breaks the schema of its contract.

    Parameters
    ----------
    path : Path
        Path of the record file.
    record : object
        Record parsed from YAML.
    catalog : SchemaCatalog
        Schemas indexed by contract identifier.
    """
    rule = SCHEMA_CONFORMANCE
    contract = record.get(BINDING_FIELD) if isinstance(record, Mapping) else None
    if not isinstance(contract, str):
        yield Finding(
            rule.identifier,
            path,
            FieldPath((BINDING_FIELD,)),
            rule.severity,
            f"the record names no contract in its field {BINDING_FIELD}",
        )
        return
    schema = catalog.get(contract)
    if schema is None:
        yield Finding(
            rule.identifier,
            path,
            FieldPath((BINDING_FIELD,)),
            rule.severity,
            f"no schema of ekthesis binds the contract {contract}",
        )
        return
    validator = Draft202012Validator(schema, registry=catalog.registry())
    for error in sorted(validator.iter_errors(record), key=lambda error: list(error.path)):
        yield Finding(
            rule.identifier,
            path,
            FieldPath(tuple(error.path)),
            rule.severity,
            error.message,
            str(error.validator),
            absent=_absent_property(error),
        )


def _absent_property(error: ValidationError) -> str | None:
    """
    Name the property whose absence a validation error reports, or return `None`.

    The keyword `required` yields one error per missing property, located at the object that lacks
    it; the property is read from the required list, and the message only selects which entry the
    error reports. The other keywords concern a node that the record holds.
    """
    required = error.validator_value
    if error.validator != "required" or not isinstance(error.instance, Mapping):
        return None
    if not isinstance(required, list):
        return None
    missing = (
        name
        for name in required
        if isinstance(name, str)
        and name not in error.instance
        and error.message.startswith(f"{name!r} ")
    )
    return next(missing, None)


def unique_identifiers(record: BoundRecord) -> Iterator[Finding]:
    """Yield a finding for each item whose identifier repeats an earlier item of its collection."""
    for collection in record.layout.collections.values():
        first: dict[object, FieldPath] = {}
        for path, item in collection.items.select(record.data):
            for _, identifier in collection.identifier.select(item):
                if identifier in first:
                    yield record.finding(
                        UNIQUE_IDENTIFIERS,
                        path,
                        f"the identifier {identifier} repeats that of {first[identifier]}",
                    )
                else:
                    first[identifier] = path


def unique_units(record: BoundRecord) -> Iterator[Finding]:
    """
    Yield a finding for each item whose identifier repeats an item of another collection.

    Each identified item of a record is a unit under ADR 0006 of Anagraphe, and the units of one
    record share one namespace, so a logical target naming a shared identifier is ambiguous.
    Anagraphe reports such a unit only through a target that names it, as `ambiguous-unit`, so the
    rule reports it where the record declares it. The first item of an identifier keeps it, in the
    order of the collections of the layout; a repeat within one collection is left to
    `unique_identifiers`, so that one defect yields one finding.
    """
    first: dict[object, tuple[str, FieldPath]] = {}
    for name, collection in record.layout.collections.items():
        for path, item in collection.items.select(record.data):
            for _, identifier in collection.identifier.select(item):
                if identifier not in first:
                    first[identifier] = (name, path)
                elif first[identifier][0] != name:
                    yield record.finding(
                        UNIQUE_UNITS,
                        path,
                        f"the identifier {identifier} repeats that of the unit "
                        f"{first[identifier][1]}, in the one namespace of the units of a record",
                    )


def registry_membership(record: BoundRecord) -> Iterator[Finding]:
    """Yield a finding for each value of a registry field that its registry does not hold."""
    for registry_field in record.layout.registries:
        registry = registry_field.registry
        admitted = record.registries.identifiers(registry)
        if admitted is None:
            raise ResourceError(f"the schema names the unknown registry {registry}")
        for path, value in registry_field.select(record.data):
            if value not in admitted:
                yield record.finding(
                    REGISTRY_MEMBERSHIP,
                    path,
                    f"{value} belongs to no entry of the registry {registry}",
                )


def authored_relations(record: BoundRecord) -> Iterator[Finding]:
    """
    Yield a finding for each relation with an authored idea outside the two admitted forms.

    The rule applies to an exposition bound to its sources. A relation with an authored idea is
    admitted when it is a presentational relation that requires no recorded relation, or when its
    source is an authored idea of a kind that the relation admits and its target is referenced.
    """
    exposition = record.exposition()
    if not exposition.source_bound:
        return
    for relation in exposition.relations:
        source, target = exposition.ideas.get(relation.source), exposition.ideas.get(
            relation.target
        )
        entry = record.registries.relations.get(relation.name)
        if source is None or target is None or entry is None:
            continue
        if (source.authored or target.authored) and not _admitted(entry, source, target):
            yield record.finding(
                AUTHORED_RELATIONS,
                relation.path,
                f"the relation {relation.name} from {_describe(source)} "
                f"to {_describe(target)} takes no admitted form: a presentational relation "
                "other than an evidence or an antithesis, or an authored source of a kind "
                "that the relation admits, toward a referenced idea",
            )


def relation_requirements(record: BoundRecord) -> Iterator[Finding]:
    """
    Yield a warning for each relation between referenced ideas that requires a recorded one.

    The registry of relations states the class that each relation requires. The sources record
    their own relations, and the check reads no source, so the author verifies such a relation in
    the sources, and the rule reports it as unverified.
    """
    exposition = record.exposition()
    for relation in exposition.relations:
        source = exposition.ideas.get(relation.source)
        target = exposition.ideas.get(relation.target)
        entry = record.registries.relations.get(relation.name)
        if source is None or target is None or entry is None or entry.requires is None:
            continue
        if source.authored or target.authored:
            continue
        yield record.finding(
            RELATION_REQUIREMENTS,
            relation.path,
            f"unverified: the relation {relation.name} requires a recorded {entry.requires} "
            f"from {_describe(source)} to {_describe(target)} in their sources, "
            "which ekthesis does not read",
        )


def _admitted(entry: RhetoricalRelation, source: Idea, target: Idea) -> bool:
    """Whether a relation with an authored idea takes one of the admitted forms."""
    if entry.kind is RelationKind.PRESENTATIONAL and entry.requires is None:
        return True
    return (
        source.authored and not target.authored and source.kind in entry.admitted_authored_sources
    )


def _describe(idea: Idea) -> str:
    """Name `idea` with its provenance and its declared kind, for a message."""
    if idea.authored:
        return f"the authored {idea.kind} {idea.identifier}"
    if idea.kind is not None:
        return f"the referenced {idea.kind} {idea.identifier}"
    return f"the referenced idea {idea.identifier}"


EXPOSITION_RULES: tuple[Rule, ...] = (
    UNIQUE_IDENTIFIERS,
    REGISTRY_MEMBERSHIP,
    AUTHORED_RELATIONS,
    RELATION_REQUIREMENTS,
)

CONSTRAINTS_RULES: tuple[Rule, ...] = (UNIQUE_IDENTIFIERS, UNIQUE_UNITS)

CONTRACT_RULES: Mapping[str, tuple[Rule, ...]] = {
    **{contract: EXPOSITION_RULES for contract in EXPOSITION_CONTRACTS},
    **{contract: AUDIENCE_RULES for contract in AUDIENCE_CONTRACTS},
    **{contract: CONSTRAINTS_RULES for contract in CONSTRAINTS_CONTRACTS},
}

RULES: tuple[Rule, ...] = (
    TARGET_UNREADABLE_RECORD,
    SCHEMA_CONFORMANCE,
    SCHEMA_LAYOUT,
    DISTINCT_KEYS,
    *EXPOSITION_RULES,
    UNIQUE_UNITS,
    *AUDIENCE_RULES,
    SCOPE_TABLE_CURRENT,
    SCOPE_TABLE_DERIVABLE,
)

RECORD_RULES: tuple[Callable[[BoundRecord], Iterator[Finding]], ...] = (
    unique_identifiers,
    registry_membership,
    authored_relations,
    relation_requirements,
)

LAYOUT_RULES: Mapping[str, tuple[Callable[[BoundRecord], Iterator[Finding]], ...]] = {
    **{contract: RECORD_RULES for contract in EXPOSITION_CONTRACTS},
    **{contract: (unique_identifiers, unique_units) for contract in CONSTRAINTS_CONTRACTS},
}
