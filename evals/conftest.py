"""
conftest.py — shared pytest fixture `system` for the SC evals.

The `system` fixture provides the interface the eval cases assert against:
a Product Registry, an Approval Queue, the agents, the Factory adapter,
the scheduler and the trace store. It is a STUB until the executor is
built; fill in the real wiring as the executor lands.
"""
import pytest


class _StubSystem:
    """Placeholder interface. Replace each method with the real wiring."""
    def __init__(self):
        raise NotImplementedError(
            "The `system` fixture is a stub. Implement it from the "
            "operator executor (agents, registry, policy engine, trace "
            "store, factory adapter) before running the SC evals."
        )


@pytest.fixture
def system():
    return _StubSystem()