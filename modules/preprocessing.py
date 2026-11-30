# preprocessing.py - Member 1: Input & Preprocessing Module

CAMPUS_LOCATIONS = [
    "AI_Lab", "Admin_Block", "Bus_Stop", "Cafeteria", "Exam_Hall",
    "Hostel", "Library", "Main_Gate", "Medical_Center", "Parking",
    "Science_Block", "Seminar_Room", "Student_Services"
]

VALID_REQUEST_TYPES = [
    "Navigation_Only",
    "Eligibility_Check",
    "Booking_or_Scheduling",
    "Urgent_Service_Request",
    "Full_Service_Request"
]

ROLE_MAP = {"Student": 0.3, "Instructor": 0.7, "Staff": 1.0}
REQUEST_TYPE_MAP = {
    "Navigation_Only": 0.2,
    "Eligibility_Check": 0.4,
    "Booking_or_Scheduling": 0.6,
    "Full_Service_Request": 0.8,
    "Urgent_Service_Request": 1.0
}


def normalize_location(raw_name):
    # Cleans location text like "ai lab" or "lab1" into standard graph node names
    if not raw_name:
        return ""
    cleaned = str(raw_name).strip().replace("-", "_").replace(" ", "_").lower()
    if cleaned == "lab1":
        return "AI_Lab"
    for loc in CAMPUS_LOCATIONS:
        if loc.lower() == cleaned:
            return loc
    return str(raw_name).strip()


def normalize_request_type(raw_type):
    # Matches user input to one of the 5 canonical request types
    if not raw_type:
        return ""
    cleaned = str(raw_type).strip().replace(" ", "_").lower()
    for req_type in VALID_REQUEST_TYPES:
        if req_type.lower() == cleaned:
            return req_type
    return str(raw_type).strip()


def clamp_score(value, default=0.5):
    # Ensures numerical sliders/inputs stay cleanly between 0.0 and 1.0
    try:
        num = float(value)
        if num > 1.0:
            num = num / 10.0  # converts 1-10 scale to 0.1-1.0 if needed
        return max(0.0, min(1.0, round(num, 3)))
    except (ValueError, TypeError):
        return default


def build_ann_features(clean_req):
    # Builds the exact 7-element feature vector [x1..x7] required by the Perceptron and MLP
    x1_role = ROLE_MAP.get(clean_req["role"], 0.3)
    x2_req_type = REQUEST_TYPE_MAP.get(clean_req["request_type"], 0.5)
    x3_severity = clean_req["severity"]
    x4_time_sensitivity = clean_req["time_sensitivity"]
    x5_crowd_level = clean_req["crowd_level"]
    x6_distance = clean_req["distance"]
    x7_eligibility = 1.0 if clean_req["is_eligible"] else 0.0

    return [
        x1_role,
        x2_req_type,
        x3_severity,
        x4_time_sensitivity,
        x5_crowd_level,
        x6_distance,
        x7_eligibility
    ]


def preprocess_request(raw_input):
    # Validates required fields, normalizes text/numbers, and returns (clean_request, error_message)
    if not isinstance(raw_input, dict):
        return None, "Input must be a dictionary."

    user = str(raw_input.get("user", "")).strip()
    role = str(raw_input.get("role", "")).strip().capitalize()
    request_type = normalize_request_type(raw_input.get("request_type", ""))

    if not user:
        return None, "User name is required."
    if role not in ROLE_MAP:
        return None, f"Invalid role '{role}'. Must be Student, Instructor, or Staff."
    if request_type not in VALID_REQUEST_TYPES:
        return None, f"Invalid request type '{request_type}'."

    source = normalize_location(raw_input.get("source", "Main_Gate"))
    destination = normalize_location(raw_input.get("destination", ""))
    resource = normalize_location(raw_input.get("resource", destination))
    course = str(raw_input.get("course", "AI")).strip() or "AI"

    if request_type == "Navigation_Only" and (not source or not destination):
        return None, "Navigation requests require both a source and destination location."

    clean_req = {
        "user": user,
        "role": role,
        "request_type": request_type,
        "course": course,
        "resource": resource,
        "source": source,
        "destination": destination,
        "route_preference": str(raw_input.get("route_preference", "shortest_walk")).strip(),
        "route_guidance_needed": bool(raw_input.get("route_guidance_needed", True)),
        "session": str(raw_input.get("session", "G1")).strip(),
        "severity": clamp_score(raw_input.get("severity", 0.5)),
        "time_sensitivity": clamp_score(raw_input.get("time_sensitivity", 0.5)),
        "crowd_level": clamp_score(raw_input.get("crowd_level", 0.3)),
        "distance": clamp_score(raw_input.get("distance", 0.4)),
        "is_eligible": bool(raw_input.get("is_eligible", True)),
    }

    clean_req["ann_features"] = build_ann_features(clean_req)
    return clean_req, None


# Quick standalone check when running this file directly
if __name__ == "__main__":
    sample = {
        "user": "  ali ",
        "role": "student",
        "request_type": "full service request",
        "resource": "ai lab",
        "source": "main gate",
        "severity": 0.9,
        "time_sensitivity": 0.85,
        "crowd_level": 0.4,
        "distance": 0.6,
        "is_eligible": True
    }
    cleaned, err = preprocess_request(sample)
    print("Error:", err)
    print("Cleaned Request:", cleaned)
    print("7 ANN Features:", cleaned["ann_features"])