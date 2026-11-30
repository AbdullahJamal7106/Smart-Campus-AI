# response_layer.py - Member 3: Final Response Layer
# Combines results from ANN, Logic/KB, CSP and Search into one answer.
#
# Expected module outputs (agree on these keys with the team):
#   ann_result   = {"priority": "High", "confidence": 0.87}
#   kb_result    = {"allowed": True, "reason": "Student is enrolled in AI"}
#   csp_result   = {"assigned": True, "room": "AI_Lab", "slot": "10:00-11:00"}
#                  or {"assigned": False, "reason": "No free room"}
#   route_result = output of search_nav.find_route()

import os
import sys

# Lets this file import search_nav both from app.py and when run directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from search_nav import find_route


# Which module results each request type needs (from the master diagram)
REQUIRED_MODULES = {
    "Navigation_Only":        ["route"],
    "Eligibility_Check":      ["kb"],
    "Booking_or_Scheduling":  ["kb", "csp"],
    "Urgent_Service_Request": ["ann", "kb", "csp"],
    "Full_Service_Request":   ["ann", "kb", "csp"],
}


# Returns an error message for an unknown request type, otherwise None
def validate_request_type(request_type):
    if request_type not in REQUIRED_MODULES:
        return f"Unknown request type '{request_type}'. Valid types: {', '.join(REQUIRED_MODULES)}"
    return None


# Missing keys are reported instead of crashing the response
def _check_keys(module_result, required_keys, module_name):
    if not isinstance(module_result, dict):
        return f"{module_name} result is missing or not in the expected format."
    missing = [key for key in required_keys if key not in module_result]
    if missing:
        return f"{module_name} result is missing: {', '.join(missing)}."
    return None


def format_priority_section(ann_result):
    problem = _check_keys(ann_result, ["priority"], "ANN")
    if problem:
        return None, problem

    confidence = ann_result.get("confidence")
    text = ann_result["priority"]
    if isinstance(confidence, (int, float)):
        text += f" (confidence {confidence:.0%})"
    return text, None


def format_eligibility_section(kb_result):
    problem = _check_keys(kb_result, ["allowed"], "Logic/KB")
    if problem:
        return None, None, problem

    status = "Eligible" if kb_result["allowed"] else "Not eligible"
    return status, kb_result.get("reason", ""), None


def format_assignment_section(csp_result):
    problem = _check_keys(csp_result, ["assigned"], "CSP")
    if problem:
        return None, problem

    if not csp_result["assigned"]:
        return None, f"No assignment made: {csp_result.get('reason', 'no reason given')}."

    parts = [f"{key.capitalize()}: {csp_result[key]}" for key in ("room", "slot", "resource") if key in csp_result]
    return ", ".join(parts) if parts else "Assigned", None


def format_route_section(route_result):
    problem = _check_keys(route_result, ["path_found", "path", "total_cost", "algorithm"], "Search")
    if problem:
        return None, problem
    if route_result.get("error"):
        return None, route_result["error"]
    if not route_result["path_found"]:
        return None, "No walking route could be found."

    return {
        "algorithm": route_result["algorithm"],
        "path": " -> ".join(route_result["path"]),
        "roads": route_result.get("hops"),
        "walking_cost": route_result["total_cost"],
        "directions": route_result.get("directions", []),
    }, None


# Full_Service: CSP's assigned room becomes the route destination
def plan_route_to_assignment(csp_result, source, route_guidance_needed=True):
    if not route_guidance_needed:
        return None, "Route guidance not requested."
    if not isinstance(csp_result, dict) or not csp_result.get("assigned"):
        return None, "No route planned because nothing was assigned."
    if not source:
        return None, "No starting location given, so no route was planned."

    route_result = find_route(source, csp_result.get("room", ""))
    if route_result["error"]:
        return None, f"Route could not be planned: {route_result['error']}"
    return route_result, None


# Main entry point used by app.py
def build_final_response(request_type, ann_result=None, kb_result=None, csp_result=None, route_result=None):
    provided = {"ann": ann_result, "kb": kb_result, "csp": csp_result, "route": route_result}

    response = {
        "request_type": request_type,
        "status": "Completed",
        "priority": None,
        "eligibility": None,
        "assignment": None,
        "route": None,
        "explanation": [],
    }

    error = validate_request_type(request_type)
    if error:
        response["status"] = "Error"
        response["explanation"].append(error)
        return response

    missing = [name for name in REQUIRED_MODULES[request_type] if provided[name] is None]
    # CSP is skipped by the system when KB rejects, so it is not "missing" then
    if isinstance(kb_result, dict) and kb_result.get("allowed") is False and "csp" in missing:
        missing.remove("csp")
    if missing:
        response["status"] = "Incomplete"
        response["explanation"].append(f"Missing results from: {', '.join(missing)}.")

    if ann_result is not None:
        response["priority"], problem = format_priority_section(ann_result)
        if problem:
            response["explanation"].append(problem)

    if kb_result is not None:
        eligibility, reason, problem = format_eligibility_section(kb_result)
        if problem:
            response["explanation"].append(problem)
        else:
            response["eligibility"] = eligibility
            if reason:
                response["explanation"].append(reason)

            # Rejected / Explain branch: stop here and show the reason
            if not kb_result["allowed"]:
                response["status"] = "Rejected"
                return response

    if csp_result is not None:
        response["assignment"], problem = format_assignment_section(csp_result)
        if problem:
            response["explanation"].append(problem)
            if response["status"] == "Completed":
                response["status"] = "Partially Completed"

    if route_result is not None:
        response["route"], problem = format_route_section(route_result)
        if problem:
            response["explanation"].append(problem)
            if request_type == "Navigation_Only":
                response["status"] = "Failed"
            elif response["status"] == "Completed":
                response["status"] = "Partially Completed"
        elif "policy_reason" in route_result:
            response["explanation"].append(route_result["policy_reason"])

    return response


def print_final_response(response):
    print("\n" + "=" * 55)
    print(f"  FINAL RESPONSE  |  {response['request_type']}  |  {response['status']}")
    print("=" * 55)

    if response["priority"]:
        print(f"  Priority    : {response['priority']}")
    if response["eligibility"]:
        print(f"  Eligibility : {response['eligibility']}")
    if response["assignment"]:
        print(f"  Assignment  : {response['assignment']}")
    if response["route"]:
        route = response["route"]
        print(f"  Route       : {route['path']}")
        print(f"  Cost        : {route['walking_cost']} ({route['roads']} roads, {route['algorithm']})")
        for line in route["directions"]:
            print(f"    {line}")
    if response["explanation"]:
        print("  Explanation :")
        for line in response["explanation"]:
            print(f"    - {line}")


# Mock module outputs until the other members' code is ready
def build_demo_response(choice):
    if choice == "1":
        return build_final_response("Navigation_Only", route_result=find_route("Library", "Main_Gate"))

    if choice == "2":
        return build_final_response(
            "Eligibility_Check", kb_result={"allowed": True, "reason": "Student is enrolled in the AI course."})

    if choice == "3":
        return build_final_response(
            "Booking_or_Scheduling",
            kb_result={"allowed": True, "reason": "Faculty member can book seminar rooms."},
            csp_result={"assigned": True, "room": "Seminar_Room", "slot": "11:00-12:00"})

    if choice == "4":
        return build_final_response(
            "Urgent_Service_Request",
            ann_result={"priority": "Critical", "confidence": 0.93},
            kb_result={"allowed": True, "reason": "Medical requests are always allowed."},
            csp_result={"assigned": True, "room": "Medical_Center", "resource": "Duty doctor"})

    if choice == "5":
        csp_result = {"assigned": True, "room": "AI_Lab", "slot": "10:00-11:00"}
        route_result, note = plan_route_to_assignment(csp_result, source="Hostel")
        response = build_final_response(
            "Full_Service_Request",
            ann_result={"priority": "High", "confidence": 0.81},
            kb_result={"allowed": True, "reason": "Student has lab access."},
            csp_result=csp_result,
            route_result=route_result)
        if note:
            response["explanation"].append(note)
        return response

    if choice == "6":
        return build_final_response(
            "Booking_or_Scheduling",
            kb_result={"allowed": False, "reason": "Students cannot book the Exam Hall."})

    return None


if __name__ == "__main__":
    scenarios = {
        "1": "Navigation only",
        "2": "Eligibility check",
        "3": "Booking / scheduling",
        "4": "Urgent service",
        "5": "Full service (with route)",
        "6": "Rejected request",
    }

    while True:
        print("\nScenarios: " + "  ".join(f"{key}) {name}" for key, name in scenarios.items()))
        choice = input("Choose scenario (or 'exit'): ").strip().lower()
        if choice in {"exit", "quit", "q"}:
            break

        response = build_demo_response(choice)
        if response is None:
            print(f"  Error: invalid scenario '{choice}', choose 1-6. (try again)")
        else:
            print_final_response(response)