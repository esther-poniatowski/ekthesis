"""
Errors raised by `ekthesis` when its own resources are defective.

A defect of a checked record is reported as a finding, not raised. The check also reports a schema
whose annotations it cannot read as a finding of the rule `schema-layout`, on each record of its
contract, so that the error ends no run.

Classes
-------
ResourceError
    A packaged or supplied schema or registry cannot be read.
"""


class ResourceError(Exception):
    """A schema or a registry cannot be read, or breaks the form that the check expects."""
