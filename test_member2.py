# tests for member 2 modules, run this from the project root folder
from modules.logic_kb import kb, check_request
from modules.csp_scheduler import run_csp, DIFFERENT_SLOT, BEFORE, SLOTS, ROOMS

passed = 0
failed = 0


def report(name, ok):
    # prints PASS or FAIL for one test and keeps the count
    global passed, failed
    if ok:
        passed += 1
        print("PASS -", name)
    else:
        failed += 1
        print("FAIL -", name)


def make_request(user, role, request_type, course="AI", resource=""):
    return {"user": user, "role": role, "request_type": request_type,
            "course": course, "resource": resource}


def test_gatekeeper():
    print("\n--- Phase 2: gatekeeper ---")
    cases = [
        ("Ali eligible for AI", make_request("Ali", "student", "Eligibility_Check"), True),
        ("Sara not eligible for AI", make_request("Sara", "student", "Eligibility_Check"), False),
        ("Ali can use AI_Lab", make_request("Ali", "student", "Booking_or_Scheduling", resource="AI_Lab"), True),
        ("Lab1 name still works", make_request("Ali", "student", "Booking_or_Scheduling", resource="Lab1"), True),
        ("Name typed as 'ai lab' works", make_request("Ali", "student", "Booking_or_Scheduling", resource="ai lab"), True),
        ("Sara cannot use AI_Lab", make_request("Sara", "student", "Booking_or_Scheduling", resource="AI_Lab"), False),
        ("DrKhan can use AI_Lab", make_request("DrKhan", "instructor", "Booking_or_Scheduling", resource="AI_Lab"), True),
        ("Raza can book Science_Block", make_request("Raza", "staff", "Booking_or_Scheduling", resource="Science_Block"), True),
        ("Raza can book Seminar_Room", make_request("Raza", "staff", "Booking_or_Scheduling", resource="Seminar_Room"), True),
        ("Raza cannot use AI_Lab", make_request("Raza", "staff", "Booking_or_Scheduling", resource="AI_Lab"), False),
        ("Raza cannot book Cafeteria", make_request("Raza", "staff", "Booking_or_Scheduling", resource="Cafeteria"), False),
        ("Unknown location rejected", make_request("Raza", "staff", "Booking_or_Scheduling", resource="Narnia"), False),
        ("Ali is not staff", make_request("Ali", "staff", "Urgent_Service_Request"), False),
        ("Unknown user rejected", make_request("Nobody", "student", "Eligibility_Check"), False),
        ("Unknown role rejected", make_request("Ali", "visitor", "Eligibility_Check"), False),
        ("Unknown request type rejected", make_request("Ali", "student", "Free_Pizza"), False),
        ("Booking without resource rejected", make_request("Ali", "student", "Booking_or_Scheduling"), False),
        ("Navigation needs no check", make_request("Sara", "student", "Navigation_Only"), True),
        ("Urgent request from known user", make_request("Sara", "student", "Urgent_Service_Request"), True),
        ("Full service for Ali", make_request("Ali", "student", "Full_Service_Request", resource="AI_Lab"), True),
        ("Full service for Sara", make_request("Sara", "student", "Full_Service_Request", resource="AI_Lab"), False),
        ("Missing fields rejected", {"user": "Ali"}, False),
        ("None request rejected", None, False),
    ]
    for name, request, expected in cases:
        result = check_request(request)
        report(name, result["allowed"] == expected)
        print("      ", result["reason"])


def test_blocked_before_scheduler():
    print("\n--- Phase 4: illegal requests never reach the scheduler ---")
    illegal = [
        ("Sara booking AI_Lab", make_request("Sara", "student", "Booking_or_Scheduling", resource="AI_Lab")),
        ("Nobody booking Science_Block", make_request("Nobody", "staff", "Booking_or_Scheduling", resource="Science_Block")),
        ("Raza booking AI_Lab", make_request("Raza", "staff", "Booking_or_Scheduling", resource="AI_Lab")),
        ("Sara full service", make_request("Sara", "student", "Full_Service_Request", resource="AI_Lab")),
        ("Unknown user urgent", make_request("Nobody", "student", "Urgent_Service_Request")),
    ]
    for name, request in illegal:
        result = check_request(request)
        schedule = run_csp(request, result)
        blocked = (not result["allowed"]) and (not schedule["assigned"]) and schedule["full_schedule"] == {}
        report(name + " stopped", blocked)
        print("      ", schedule["reason"])


def schedule_is_valid(schedule):
    # goes through every constraint again on the finished schedule
    for a, b in DIFFERENT_SLOT:
        if schedule[a][0] == schedule[b][0]:
            return False
    for a, b in BEFORE:
        if SLOTS.index(schedule[a][0]) >= SLOTS.index(schedule[b][0]):
            return False
    return len(set(schedule.values())) == len(schedule)


def test_scheduler():
    print("\n--- Phase 3: CSP scheduler ---")
    request = make_request("Ali", "student", "Booking_or_Scheduling", resource="AI_Lab")
    result = check_request(request)
    schedule = run_csp(request, result)
    report("schedule found for approved request", schedule["assigned"])
    report("all constraints hold", schedule_is_valid(schedule["full_schedule"]))
    report("room is AI_Lab", schedule["room"] == "AI_Lab")
    print("       G1 ->", schedule["slot"], schedule["room"])

    request = make_request("Raza", "staff", "Booking_or_Scheduling", resource="Seminar_Room")
    request["session"] = "G3"
    result = check_request(request)
    schedule = run_csp(request, result)
    report("G3 placed in Seminar_Room", schedule["assigned"] and schedule["room"] == "Seminar_Room")
    report("all constraints hold for G3 request", schedule_is_valid(schedule["full_schedule"]))

    request = make_request("Sara", "student", "Urgent_Service_Request")
    schedule = run_csp(request, check_request(request))
    report("urgent request goes to Medical_Center", schedule["assigned"] and schedule["room"] == "Medical_Center")
    report("urgent schedule keeps constraints", schedule_is_valid(schedule["full_schedule"]))

    schedule = run_csp(make_request("Ali", "student", "Booking_or_Scheduling", resource="Cafeteria"))
    report("room that is not bookable handled", schedule["assigned"] is False)

    schedule = run_csp({"session": "G9"})
    report("unknown session handled", schedule["assigned"] is False)

    schedule = run_csp(None)
    report("empty request handled", schedule["assigned"] is False)


def test_rule_toggle():
    print("\n--- Rule inspector toggle ---")
    request = make_request("Ali", "student", "Eligibility_Check")
    kb.set_rule("R1", False)
    report("Ali rejected when R1 is off", check_request(request)["allowed"] is False)
    kb.set_rule("R1", True)
    report("Ali allowed again when R1 is on", check_request(request)["allowed"] is True)
    report("unknown rule name returns False", kb.set_rule("R99", False) is False)


def test_member3_format():
    print("\n--- Output format and member 3 response layer ---")
    request = make_request("Ali", "student", "Full_Service_Request", resource="AI_Lab")
    kb_result = check_request(request)
    csp_result = run_csp(request, kb_result)

    report("kb result has allowed and reason", "allowed" in kb_result and "reason" in kb_result)
    report("csp result has assigned, room and slot",
           all(key in csp_result for key in ("assigned", "room", "slot", "reason")))
    report("csp room is a campus graph name", csp_result["room"] in ROOMS)

    try:
        from modules.response_layer import build_final_response, plan_route_to_assignment
    except ImportError:
        print("      response_layer.py not found, member 3 checks skipped")
        return

    ann_result = {"priority": "High", "confidence": 0.81}

    route, note = plan_route_to_assignment(csp_result, source="Hostel")
    response = build_final_response("Full_Service_Request", ann_result=ann_result,
                                    kb_result=kb_result, csp_result=csp_result, route_result=route)
    report("full service completes", response["status"] == "Completed")
    report("route ends at the assigned room", response["route"] is not None and
           response["route"]["path"].endswith(csp_result["room"]))
    print("      ", response["assignment"], "|", response["route"]["path"] if response["route"] else note)

    request = make_request("Raza", "staff", "Booking_or_Scheduling", resource="Science_Block")
    kb_result = check_request(request)
    response = build_final_response("Booking_or_Scheduling", kb_result=kb_result,
                                    csp_result=run_csp(request, kb_result))
    report("booking completes", response["status"] == "Completed")

    request = make_request("Ali", "student", "Urgent_Service_Request")
    kb_result = check_request(request)
    response = build_final_response("Urgent_Service_Request", ann_result={"priority": "Critical", "confidence": 0.93},
                                    kb_result=kb_result, csp_result=run_csp(request, kb_result))
    report("urgent completes", response["status"] == "Completed")
    report("urgent assigned to Medical_Center", "Medical_Center" in str(response["assignment"]))

    request = make_request("Sara", "student", "Booking_or_Scheduling", resource="AI_Lab")
    kb_result = check_request(request)
    response = build_final_response("Booking_or_Scheduling", kb_result=kb_result)
    report("rejected request shows Rejected", response["status"] == "Rejected")

    request = make_request("Ali", "student", "Eligibility_Check")
    response = build_final_response("Eligibility_Check", kb_result=check_request(request))
    report("eligibility check completes", response["status"] == "Completed")


test_gatekeeper()
test_blocked_before_scheduler()
test_scheduler()
test_rule_toggle()
test_member3_format()

print("\nPassed:", passed, " Failed:", failed)
