import pytest
from applications.models import Status
from applications.state_machine import NEXT, validate


def test_transitions():
    for source in Status:
        for target in Status:
            if target in NEXT.get(source, set()):
                validate(source, target, True)
            else:
                with pytest.raises(ValueError):
                    validate(source, target, True)
    with pytest.raises(ValueError):
        validate(Status.READY_TO_APPLY, Status.APPLIED)
