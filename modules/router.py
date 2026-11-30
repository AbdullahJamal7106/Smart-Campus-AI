# router.py - Member 1: Central Request Router (Control-Flow Pipeline)
import os
import sys

# Ensures sibling imports work whether run from app.py or directly
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from modules.preprocessing import preprocess_request
from modules.ann_model import predict_priority
from modules.logic_kb import check_request
from modules.csp_scheduler import run_csp
from modules.search_nav import find_route
from modules.response_layer import build_final_response, plan_route_to_assignment


def route_request(raw_input):
    """
    Central control-flow router:
    1. Cleans and validates raw input via Preprocessing.
    2. Selects the exact module pipeline based on request_type.
    3. Executes ANN, Logic/KB, CSP, and Search in strict dependency order.
    4. Aggregates results via Member 3's Final Response Layer.
    """
    clean_req, error_msg = preprocess_request(raw_input)
    if error_msg:
        return {
            "clean_request": None,
            "ann_result": None,
            "kb_result": None,
            "csp_result": None,
            "route_result": None,
            "final_response": {
                "status": "Error",
                "explanation": f"Input validation failed: {error_msg}"
            },
            "modules_executed": ["Preprocessing (Failed)"]
        }

    req_type = clean_req["request_type"]
    ann_result = None
    kb_result = None
    csp_result = None
    route_result = None
    modules_executed = ["Input & Preprocessing", "Request Router"]

    # Pipeline 1: Navigation_Only -> goes straight to Search
    if req_type == "Navigation_Only":
        modules_executed.append("Search & Navigation")
        route_result = find_route(
            clean_req["source"],
            clean_req["destination"],
            route_preference=clean_req["route_preference"]
        )

    # Pipeline 2: Eligibility_Check -> goes to Logic / KB only
    elif req_type == "Eligibility_Check":
        modules_executed.append("Logic / Knowledge Base")
        kb_result = check_request(clean_req)

    # Pipeline 3: Booking_or_Scheduling -> Logic / KB gatekeeper -> CSP Scheduler
    elif req_type == "Booking_or_Scheduling":
        modules_executed.append("Logic / Knowledge Base")
        kb_result = check_request(clean_req)
        if kb_result.get("allowed"):
            modules_executed.append("CSP Scheduler")
            csp_result = run_csp(clean_req, kb_result)

    # Pipeline 4: Urgent_Service_Request -> ANN -> Logic / KB -> CSP Scheduler
    elif req_type == "Urgent_Service_Request":
        modules_executed.append("ANN Priority Module")
        ann_result = predict_priority(clean_req["ann_features"])

        modules_executed.append("Logic / Knowledge Base")
        kb_result = check_request(clean_req)

        if kb_result.get("allowed"):
            modules_executed.append("CSP Scheduler")
            csp_result = run_csp(clean_req, kb_result)

    # Pipeline 5: Full_Service_Request -> ANN -> Logic / KB -> CSP -> Search
    elif req_type == "Full_Service_Request":
        modules_executed.append("ANN Priority Module")
        ann_result = predict_priority(clean_req["ann_features"])

        modules_executed.append("Logic / Knowledge Base")
        kb_result = check_request(clean_req)

        if kb_result.get("allowed"):
            modules_executed.append("CSP Scheduler")
            csp_result = run_csp(clean_req, kb_result)

            if csp_result.get("assigned") and clean_req.get("route_guidance_needed", True):
                modules_executed.append("Search & Navigation")
                route_result, _ = plan_route_to_assignment(
                    csp_result,
                    source=clean_req["source"],
                    route_guidance_needed=True
                )

    # Final Response Aggregation (Member 3)
    modules_executed.append("Final Response Layer")
    final_response = build_final_response(
        request_type=req_type,
        ann_result=ann_result,
        kb_result=kb_result,
        csp_result=csp_result,
        route_result=route_result
    )

    return {
        "clean_request": clean_req,
        "ann_result": ann_result,
        "kb_result": kb_result,
        "csp_result": csp_result,
        "route_result": route_result,
        "final_response": final_response,
        "modules_executed": modules_executed
    }


# End-to-end integration test across all 3 group members' modules
if __name__ == "__main__":
    print("=== TEST 1: Full Service Request (Ali booking AI_Lab from Main_Gate) ===")
    res1 = route_request({
        "user": "Ali",
        "role": "Student",
        "request_type": "Full_Service_Request",
        "course": "AI",
        "resource": "AI_Lab",
        "source": "Main_Gate",
        "severity": 0.85,
        "time_sensitivity": 0.8,
        "crowd_level": 0.5,
        "distance": 0.6,
        "is_eligible": True
    })
    print("Modules Run:", " -> ".join(res1["modules_executed"]))
    print("Status:     ", res1["final_response"].get("status"))
    print("Priority:   ", res1["ann_result"])
    print("Logic/KB:   ", res1["kb_result"])
    print("CSP Slot:   ", res1["csp_result"].get("reason"))
    print("Route Path: ", res1["route_result"].get("path"))

    print("\n=== TEST 2: Rejected Request (Sara trying to book AI_Lab) ===")
    res2 = route_request({
        "user": "Sara",
        "role": "Student",
        "request_type": "Full_Service_Request",
        "course": "AI",
        "resource": "AI_Lab",
        "source": "Hostel"
    })
    print("Modules Run:", " -> ".join(res2["modules_executed"]))
    print("Status:     ", res2["final_response"].get("status"))
    print("Reason:     ", res2["kb_result"].get("reason"))