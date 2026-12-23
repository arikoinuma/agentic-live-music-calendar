"""The names the worker's graph uses for its nodes and for what a node decided (PQR1-6: every module says what it is).

Enums rather than plain strings, so that a misspelled node or outcome is an error and not an edge that silently never runs.
`graph.py` wires the edges with them.
"""

from enum import StrEnum


class NodeNames(StrEnum):
    """The graph's nodes, named once so that no edge is wired to a plain string."""

    FETCH = "fetch"
    EXTRACT = "extract"
    VALIDATE = "validate"
    RECONCILE = "reconcile"
    COMMIT = "commit"
    ESCALATE = "escalate"


class NodeOutcomes(StrEnum):
    """What a node's router can decide after the node has run, which picks the next edge."""

    PASS = "pass"  # noqa: S105 - a verdict value, not a password
    RETRY = "retry"
    ESCALATE = "escalate"
