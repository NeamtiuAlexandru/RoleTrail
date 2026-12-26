from applications.models import Status

NEXT = {
    Status.DISCOVERED: {Status.SHORTLISTED},
    Status.SHORTLISTED: {Status.CV_GENERATED},
    Status.CV_GENERATED: {Status.READY_TO_APPLY},
    Status.READY_TO_APPLY: {Status.APPLIED},
    Status.APPLIED: {Status.INTERVIEW, Status.REJECTED},
}


def validate(current: Status, target: Status, confirmed: bool = False) -> None:
    if target not in NEXT.get(current, set()):
        raise ValueError(f"Invalid transition {current} -> {target}")
    if target == Status.APPLIED and confirmed is not True:
        raise ValueError("Confirm manual submission first")
