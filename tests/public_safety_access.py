"""Exercise account admission and isolation through the backend's signed-subject handler."""
import os
from uuid import uuid4
from operations import operate_account


def main():
    if os.environ.get("PUBLIC_SAFETY_DISPOSABLE_DATABASE") != "yes":
        raise RuntimeError("Run in a disposable qualification database.")
    admin = os.environ["POLICE_AGENCY_ADMINS"].split()[0]
    people = [str(uuid4()) for _ in range(3)]
    exercises = []
    for owner, mode in zip(people, ("operational", "training")):
        roster = dict(exercise=str(uuid4()), mode=mode, profile="District", name="Isolation "+mode,
                      staff=[dict(actor="Dispatcher",subject=owner,role="dispatcher")],units=[])
        response = operate_account(admin, "provision", {"roster":roster})
        assert response == operate_account(admin, "provision", {"roster":roster})
        exercises.append(roster["exercise"])
        operate_account(owner,"start-shift",response)
    command = dict(action="Open call",title="Isolation marker",location="Test building")
    for index, (owner, ex) in enumerate(zip(people,exercises)):
        request = {"exercise":ex,"command":command}
        assert operate_account(owner,"desk-command",request)["id"]
        state = operate_account(owner,"desk-command",{"exercise":ex,"command":{"action":"Read"}})
        assert len(state["calls"]) == 1
        for stranger in (people[1-index],people[2]):
            for operation in ("start-shift","desk-command","end-shift"):
                try:
                    operate_account(stranger,operation,request)
                except PermissionError:
                    continue
                raise AssertionError(f"{operation}: crossed agency boundary")
        assert len(operate_account(owner,"desks",{})["desks"]) == 1
        operate_account(owner,"end-shift",{"exercise":ex})
        try:
            operate_account(owner,"desk-command",request)
        except PermissionError:
            continue
        raise AssertionError("Off-duty command accepted")
    print("PASS independent training and operational agencies, actor binding, provision retry and off-duty denial")


if __name__ == "__main__":
    main()
