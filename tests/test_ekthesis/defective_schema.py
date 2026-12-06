"""Schemas of argument records whose annotations the check cannot read, for the tests of the rule
`schema-layout`."""

import copy

from ekthesis.resources import Resources, SchemaCatalog, packaged_resources

DEFECTIVE_CONTRACT = "ekthesis:exposition@3"
"""Contract whose schema `defective_schema` breaks."""

DEFECTS = ("two-sources", "no-source")
"""Defects of the schema: a role declared by two fields, which the layout of the schema rejects,
and a role declared by no field, which a rule of the contract requires."""


def defective_schema(defect: str) -> Resources:
    """Return the packaged resources, with the schema of `DEFECTIVE_CONTRACT` broken by `defect`."""
    packaged = packaged_resources()
    schemas = copy.deepcopy(dict(packaged.schemas.schemas))
    relation = schemas[DEFECTIVE_CONTRACT]["$defs"]["relation"]["properties"]
    if defect == "two-sources":
        relation["target"]["x-role"] = "relation-source"
    else:
        del relation["source"]["x-role"]
    catalog = SchemaCatalog(schemas, packaged.schemas.references)
    return Resources(catalog, packaged.registries)
