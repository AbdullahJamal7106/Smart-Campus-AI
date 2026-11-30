# CSP Scheduler module - Member 2
from modules.logic_kb import clean_location

SLOTS = ["09:00-10:00", "10:00-11:00", "11:00-12:00", "12:00-13:00"]

# room names are the campus graph names so the search module can route to them
ROOMS = ["AI_Lab", "Science_Block", "Seminar_Room"]
URGENT_ROOM = "Medical_Center"

SESSIONS = ["G1", "G2", "G3", "G4", "G5", "G6"]

# pairs that cannot share a slot (same edges as the CSP diagram)
DIFFERENT_SLOT = [
    ("G1", "G2"), ("G1", "G4"), ("G2", "G4"),
    ("G3", "G5"), ("G3", "G6"), ("G5", "G6"),
    ("G1", "G3"),   # examiner clash
    ("G2", "G5"),   # supervisor clash
]

# first one must be in an earlier slot than the second
BEFORE = [("G4", "G3")]


def ok_together(var_a, val_a, var_b, val_b):
    # checks the constraints between two sessions that have a slot and room each
    slot_a, room_a = val_a
    slot_b, room_b = val_b

    if slot_a == slot_b and room_a == room_b:
        return False

    if (var_a, var_b) in DIFFERENT_SLOT or (var_b, var_a) in DIFFERENT_SLOT:
        if slot_a == slot_b:
            return False

    if (var_a, var_b) in BEFORE:
        if SLOTS.index(slot_a) >= SLOTS.index(slot_b):
            return False
    if (var_b, var_a) in BEFORE:
        if SLOTS.index(slot_b) >= SLOTS.index(slot_a):
            return False

    return True


def make_domains(session, room):
    # every session starts with all slot/room pairs, the requested one can be limited to one room
    domains = {}
    for name in SESSIONS:
        domains[name] = [(s, r) for s in SLOTS for r in ROOMS]
    if room in ROOMS or room == URGENT_ROOM:
        domains[session] = [(s, room) for s in SLOTS]
    return domains


def forward_check(var, value, assignment, domains):
    # removes values from the other sessions that clash with this choice, None if one runs empty
    new_domains = {}
    for name in domains:
        new_domains[name] = list(domains[name])
    new_domains[var] = [value]

    for other in new_domains:
        if other == var or other in assignment:
            continue
        new_domains[other] = [v for v in new_domains[other] if ok_together(var, value, other, v)]
        if len(new_domains[other]) == 0:
            return None
    return new_domains


def pick_variable(assignment, domains):
    # MRV, take the unassigned session with the fewest values left
    best = None
    for name in domains:
        if name in assignment:
            continue
        if best is None or len(domains[name]) < len(domains[best]):
            best = name
    return best


def backtrack(assignment, domains):
    if len(assignment) == len(domains):
        return dict(assignment)

    var = pick_variable(assignment, domains)
    for value in domains[var]:
        new_domains = forward_check(var, value, assignment, domains)
        if new_domains is None:
            continue
        assignment[var] = value
        answer = backtrack(assignment, new_domains)
        if answer is not None:
            return answer
        del assignment[var]
    return None


def run_csp(request, logic_result=None):
    # builds the schedule and gives back the room and slot for the requesting session
    output = {
        "assigned": False,
        "reason": "",
        "room": None,
        "slot": None,
        "full_schedule": {},
    }

    # scheduler must never run for a request the logic module rejected
    if logic_result is not None and not logic_result.get("allowed", False):
        output["reason"] = "Not scheduled, request was rejected by the logic module"
        return output

    try:
        session = str(request.get("session", "G1")).strip().upper()
        request_type = str(request.get("request_type", "")).strip()
        raw_room = str(request.get("resource") or "").strip()
    except AttributeError:
        output["reason"] = "Request is not valid"
        return output

    if session not in SESSIONS:
        output["reason"] = "Unknown session " + session
        return output

    # urgent requests go to the medical center unless a room was asked for
    room = ""
    if raw_room != "":
        room = clean_location(raw_room)
        if room is None:
            output["reason"] = "Unknown campus location: " + raw_room
            return output
    elif request_type == "Urgent_Service_Request":
        room = URGENT_ROOM

    if room != "" and room not in ROOMS and room != URGENT_ROOM:
        output["reason"] = room + " cannot be scheduled, rooms are: " + ", ".join(ROOMS)
        return output

    schedule = backtrack({}, make_domains(session, room))

    if schedule is None:
        output["reason"] = "No conflict free schedule exists for " + session
        if room != "":
            output["reason"] += " in " + room
        return output

    slot, assigned_room = schedule[session]
    output["assigned"] = True
    output["reason"] = session + " placed at " + slot + " in " + assigned_room
    output["room"] = assigned_room
    output["slot"] = slot
    output["full_schedule"] = schedule
    return output
