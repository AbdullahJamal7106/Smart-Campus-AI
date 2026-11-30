import logging
import streamlit as st

logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context").setLevel(logging.ERROR)

if "request_history" not in st.session_state:
    st.session_state["request_history"] = []

from app import (
    PRESET_PROMPTS,
    execute_unified_pipeline,
    parse_natural_language_request,
)

passed = 0
failed = 0


def report(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print("PASS -", name)
    else:
        failed += 1
        print("FAIL -", name)
    if detail:
        print("      ", detail)


def test_nlp_preprocessing_and_triage():
    print("\n--- Phase 1: NLP Entity Extraction & Request Triage ---")

    p1 = parse_natural_language_request("I am Ali, a student in AI. Book AI_Lab for session G1 from Main_Gate.")
    report(
        "Extracts student Ali, AI_Lab, G1, Main_Gate",
        p1["user"] == "Ali"
        and p1["role"] == "Student"
        and p1["resource"] == "AI_Lab"
        and p1["session"] == "G1"
        and p1["origin"] == "Main_Gate",
        f"user={p1['user']}, role={p1['role']}, venue={p1['resource']}, session={p1['session']}, origin={p1['origin']}",
    )
    report(
        "Classifies combined booking + navigation as Full_Service_Request",
        p1["request_type"] == "Full_Service_Request" and p1["priority"] == "High (P2)",
        f"type={p1['request_type']}, priority={p1['priority']}",
    )

    p2 = parse_natural_language_request("DrKhan here, instructor for AI. Schedule Seminar_Room for G3 starting from Admin_Block.")
    report(
        "Detects Instructor DrKhan and Seminar_Room from Admin_Block",
        p2["user"] == "DrKhan"
        and p2["role"] == "Instructor"
        and p2["resource"] == "Seminar_Room"
        and p2["origin"] == "Admin_Block"
        and p2["session"] == "G3",
        f"user={p2['user']}, role={p2['role']}, venue={p2['resource']}, origin={p2['origin']}",
    )

    p3 = parse_natural_language_request("Urgent medical help needed for student Ali from Hostel for session G4!")
    report(
        "Escalates emergency prompt to Urgent_Service_Request (Critical P1)",
        p3["request_type"] == "Urgent_Service_Request"
        and p3["priority"] == "Critical (P1)"
        and p3["resource"] == "Medical_Center"
        and p3["origin"] == "Hostel",
        f"type={p3['request_type']}, priority={p3['priority']}, venue={p3['resource']}",
    )

    p4 = parse_natural_language_request("Check if student Sara is eligible for AI course.")
    report(
        "Classifies eligibility query for Sara",
        p4["user"] == "Sara" and p4["request_type"] == "Eligibility_Check" and p4["priority"] == "Standard (P3)",
        f"user={p4['user']}, type={p4['request_type']}, priority={p4['priority']}",
    )

    p5 = parse_natural_language_request("Show walking directions to Library from Cafeteria.")
    report(
        "Classifies pure direction query as Navigation_Only (Low P4)",
        p5["request_type"] == "Navigation_Only"
        and p5["priority"] == "Low (P4)"
        and p5["origin"] == "Cafeteria"
        and p5["resource"] == "Library",
        f"type={p5['request_type']}, origin={p5['origin']} -> {p5['resource']}",
    )

    p6 = parse_natural_language_request("Book lab1 for g2")
    report(
        "Normalizes 'lab1' alias to AI_Lab and lowercase 'g2' to G2",
        p6["resource"] == "AI_Lab" and p6["session"] == "G2",
        f"venue={p6['resource']}, session={p6['session']}",
    )


def test_standalone_member1_modules():
    print("\n--- Phase 2 & 3: Standalone ANN & Router Modules (Optional Check) ---")
    try:
        from modules import ann_model, preprocessing, router
        report("Imported preprocessing, router, and ann_model modules", True)
        if hasattr(preprocessing, "extract_features"):
            vec = preprocessing.extract_features({"user": "Ali", "role": "Student", "request_type": "Urgent_Service_Request"})
            report("Feature vector generated for ANN", vec is not None and len(vec) > 0)
        if hasattr(ann_model, "predict_priority"):
            pred = ann_model.predict_priority("Urgent medical emergency")
            report("ANN priority prediction returned", pred is not None)
        if hasattr(router, "route_request"):
            routed = router.route_request({"request_type": "Navigation_Only"})
            report("Control-flow router returned module plan", routed is not None)
    except ImportError:
        print("      Standalone modules/ann_model.py or router.py not separate (integrated directly in app.py)")


def test_end_to_end_pipeline():
    print("\n--- Phase 4: Unified Command Center End-to-End Integration ---")
    st.session_state["request_history"] = []

    req_ali = parse_natural_language_request(PRESET_PROMPTS["Ali · Full Service (AI_Lab + Route)"])
    out_ali = execute_unified_pipeline(req_ali)
    ali_route = out_ali["card"].get("route")
    ali_cost = out_ali["route"]["total_cost"] if out_ali.get("route") else "None"
    report(
        "Full pipeline approves Ali, assigns AI_Lab slot, and computes 3D route",
        out_ali["card"]["status"] == "APPROVED"
        and out_ali["csp"] is not None
        and out_ali["csp"]["assigned"] is True
        and out_ali["csp"]["room"] == "AI_Lab"
        and ali_route is not None,
        f"status={out_ali['card']['status']}, slot={out_ali['card']['assignment']}, cost={ali_cost}",
    )

    req_urgent = parse_natural_language_request(PRESET_PROMPTS["Urgent Medical Emergency"])
    out_urgent = execute_unified_pipeline(req_urgent)
    urgent_route = out_urgent["card"].get("route")
    urgent_path = urgent_route["path"] if urgent_route else "None"
    report(
        "Urgent medical pipeline routes Ali from Hostel to Medical_Center",
        out_urgent["card"]["status"] == "APPROVED"
        and out_urgent["csp"] is not None
        and out_urgent["csp"]["room"] == "Medical_Center"
        and urgent_route is not None
        and urgent_path.endswith("Medical_Center"),
        f"status={out_urgent['card']['status']}, assignment={out_urgent['card']['assignment']}, path={urgent_path}",
    )

    req_blocked = parse_natural_language_request(PRESET_PROMPTS["Unauthorized Lab Booking (Blocked Demo)"])
    out_blocked = execute_unified_pipeline(req_blocked)
    report(
        "Unauthorized request (Sara -> AI_Lab) is REJECTED before CSP & Navigation",
        out_blocked["card"]["status"] == "REJECTED"
        and out_blocked["csp"] is None
        and out_blocked["route"] is None,
        f"status={out_blocked['card']['status']}, reason={out_blocked['logic']['reason']}",
    )

    req_staff = parse_natural_language_request(PRESET_PROMPTS["Raza · Staff Science Block Booking"])
    out_staff = execute_unified_pipeline(req_staff)
    staff_route = out_staff["card"].get("route")
    staff_path = staff_route["path"] if staff_route else "None"
    report(
        "Staff Raza booking Science_Block from Library succeeds",
        out_staff["card"]["status"] == "APPROVED"
        and out_staff["csp"] is not None
        and out_staff["csp"]["room"] == "Science_Block"
        and staff_route is not None
        and staff_path.startswith("Library"),
        f"assignment={out_staff['card']['assignment']}, path={staff_path}",
    )


def test_analytics_audit_log():
    print("\n--- Bonus Phase: Analytics & Request History Audit Log ---")
    history = st.session_state.get("request_history", [])
    report("Audit log recorded all 4 pipeline executions", len(history) == 4, f"logged_entries={len(history)}")

    required_cols = {
        "Timestamp", "User", "Role", "Request Type", "Priority",
        "Venue", "Session", "Slot", "Gatekeeper", "Walk Cost", "Algorithm",
    }
    has_schema = len(history) > 0 and required_cols.issubset(set(history[0].keys()))
    report("Audit log entries match Dashboard DataFrame schema", has_schema)

    approved_count = sum(1 for row in history if row["Gatekeeper"] == "Approved")
    blocked_count = sum(1 for row in history if row["Gatekeeper"] == "Blocked")
    report(
        "Gatekeeper outcome counts match (3 Approved, 1 Blocked)",
        approved_count == 3 and blocked_count == 1,
        f"approved={approved_count}, blocked={blocked_count}",
    )


if __name__ == "__main__":
    test_nlp_preprocessing_and_triage()
    test_standalone_member1_modules()
    test_end_to_end_pipeline()
    test_analytics_audit_log()
    print("\n" + "=" * 45)
    print(f"Member 1 Test Summary -> Passed: {passed} | Failed: {failed}")
    print("=" * 45)