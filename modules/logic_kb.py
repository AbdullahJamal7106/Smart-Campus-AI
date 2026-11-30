# Logic / Knowledge Base module - Member 2

ROLES = ["Student", "Instructor", "Staff"]
LABS = ["Lab1"]

# names must match the campus graph used by the search module
CAMPUS_NAMES = ["AI_Lab", "Admin_Block", "Bus_Stop", "Cafeteria", "Exam_Hall", "Hostel",
                "Library", "Main_Gate", "Medical_Center", "Parking", "Science_Block",
                "Seminar_Room", "Student_Services"]

# the project diagram calls the AI lab Lab1
KB_NAME = {"AI_Lab": "Lab1"}


def clean_location(raw_name):
    # turns things like "ai lab" into AI_Lab, gives None if it is not a campus location
    key = str(raw_name).strip().replace("-", "_").replace(" ", "_").lower()
    if key == "lab1":
        return "AI_Lab"
    for name in CAMPUS_NAMES:
        if name.lower() == key:
            return name
    return None


def is_var(term):
    # variables start with a question mark, like ?x
    return term.startswith("?")


def fact_to_text(fact):
    return fact[0] + "(" + ", ".join(fact[1:]) + ")"


def match(pattern, fact, binding):
    # tries to match one condition against one fact, gives back the updated binding or None
    if len(pattern) != len(fact):
        return None
    new_binding = dict(binding)
    for p, f in zip(pattern, fact):
        if is_var(p):
            if p in new_binding and new_binding[p] != f:
                return None
            new_binding[p] = f
        elif p != f:
            return None
    return new_binding


def find_bindings(conditions, facts, binding):
    # finds every binding that satisfies all the conditions of a rule
    if len(conditions) == 0:
        return [binding]
    found = []
    for fact in facts:
        b = match(conditions[0], fact, binding)
        if b is not None:
            found.extend(find_bindings(conditions[1:], facts, b))
    return found


def fill(pattern, binding):
    return tuple(binding.get(t, t) for t in pattern)


class KnowledgeBase:
    def __init__(self):
        self.facts = set()
        self.rules = []
        self.derived = {}
        self.known = set()
        self.load_default_data()
        self.run_inference()

    def load_default_data(self):
        # starting facts and rules, R1 to R4 are the ones from the project diagram
        self.facts = {
            ("Student", "Ali"),
            ("Student", "Sara"),
            ("Staff", "Raza"),
            ("Completed", "Ali", "ProgrammingFundamentals"),
            ("Enrolled", "Ali", "AI"),
            ("Teaches", "DrKhan", "AI"),
        }
        self.rules = [
            {"name": "R1", "enabled": True,
             "if": [("Student", "?x"), ("Completed", "?x", "ProgrammingFundamentals")],
             "then": ("Eligible", "?x", "AI")},
            {"name": "R2", "enabled": True,
             "if": [("Teaches", "?x", "AI")],
             "then": ("Instructor", "?x", "AI")},
            {"name": "R3", "enabled": True,
             "if": [("Enrolled", "?x", "AI")],
             "then": ("UsesLab", "?x", "Lab1")},
            {"name": "R4", "enabled": True,
             "if": [("Instructor", "?x", "AI")],
             "then": ("UsesLab", "?x", "Lab1")},
            {"name": "R5", "enabled": True,
             "if": [("Instructor", "?x", "AI")],
             "then": ("CanBook", "?x", "Seminar_Room")},
            {"name": "R6", "enabled": True,
             "if": [("Staff", "?x")],
             "then": ("CanBook", "?x", "Seminar_Room")},
            {"name": "R7", "enabled": True,
             "if": [("Staff", "?x")],
             "then": ("CanBook", "?x", "Science_Block")},
            {"name": "R8", "enabled": True,
             "if": [("Student", "?x")],
             "then": ("CanEnter", "?x", "Library")},
        ]

    def run_inference(self):
        # forward chaining, keeps applying the enabled rules until nothing new shows up
        self.derived = {}
        known = set(self.facts)
        changed = True
        while changed:
            changed = False
            for rule in self.rules:
                if not rule["enabled"]:
                    continue
                for b in find_bindings(rule["if"], list(known), {}):
                    new_fact = fill(rule["then"], b)
                    if new_fact not in known:
                        known.add(new_fact)
                        premises = [fill(c, b) for c in rule["if"]]
                        self.derived[new_fact] = (rule["name"], premises)
                        changed = True
        self.known = known

    def entails(self, fact):
        return fact in self.known

    def has_role(self, user, role):
        for f in self.known:
            if f[0] == role and len(f) > 1 and f[1] == user:
                return True
        return False

    def explain(self, fact, depth=0):
        # builds the proof of a fact, one line per step
        text = "  " * depth + fact_to_text(fact)
        if fact in self.facts:
            return [text + "  [given]"]
        if fact in self.derived:
            rule_name, premises = self.derived[fact]
            lines = [text + "  [by " + rule_name + "]"]
            for p in premises:
                lines.extend(self.explain(p, depth + 1))
            return lines
        return [text + "  [not known]"]

    def why_not(self, fact):
        # looks at the rules that could give this fact and says what is missing
        reasons = []
        for rule in self.rules:
            b = match(rule["then"], fact, {})
            if b is None:
                continue
            if not rule["enabled"]:
                reasons.append(rule["name"] + " could prove it but it is switched off")
                continue
            missing = []
            for cond in rule["if"]:
                needed = fill(cond, b)
                if any(is_var(t) for t in needed):
                    if len(find_bindings([needed], list(self.known), {})) == 0:
                        missing.append(needed)
                elif needed not in self.known:
                    missing.append(needed)
            if missing:
                reasons.append(rule["name"] + " needs " + ", ".join(fact_to_text(m) for m in missing))
        if len(reasons) == 0:
            reasons.append("no rule can prove " + fact_to_text(fact))
        return reasons

    def add_fact(self, fact):
        self.facts.add(tuple(fact))
        self.run_inference()

    def remove_fact(self, fact):
        self.facts.discard(tuple(fact))
        self.run_inference()

    def set_rule(self, rule_name, state):
        # used by the rule inspector tab to switch a rule on or off
        for rule in self.rules:
            if rule["name"] == rule_name:
                rule["enabled"] = state
                self.run_inference()
                return True
        return False


kb = KnowledgeBase()


def required_facts(user, role, request_type, course, resource):
    # works out which facts the KB must be able to prove for this request type
    needed = []
    kb_resource = KB_NAME.get(resource, resource)
    if request_type in ("Eligibility_Check", "Full_Service_Request") and role == "Student":
        needed.append(("Eligible", user, course))
    if request_type in ("Booking_or_Scheduling", "Full_Service_Request"):
        if kb_resource in LABS:
            needed.append(("UsesLab", user, kb_resource))
        else:
            needed.append(("CanBook", user, resource))
    return needed


def check_request(request):
    # gatekeeper, decides if a request is allowed before it goes to the scheduler
    result = {"allowed": False, "reason": "", "rule_trace": []}

    try:
        user = str(request["user"]).strip()
        role = str(request["role"]).strip().capitalize()
        request_type = str(request["request_type"]).strip()
    except (KeyError, TypeError):
        result["reason"] = "Request is missing user, role or request_type"
        return result

    course = str(request.get("course", "AI")).strip()
    resource = str(request.get("resource") or "").strip()

    if request_type == "Navigation_Only":
        result["allowed"] = True
        result["reason"] = "Navigation does not need a permission check"
        return result

    valid_types = ["Eligibility_Check", "Booking_or_Scheduling",
                   "Urgent_Service_Request", "Full_Service_Request"]
    if request_type not in valid_types:
        result["reason"] = "Unknown request type: " + request_type
        return result

    if role not in ROLES:
        result["reason"] = "Unknown role: " + role
        return result

    if not kb.has_role(user, role):
        result["reason"] = user + " is not registered as a " + role
        return result

    if resource != "":
        clean_name = clean_location(resource)
        if clean_name is None:
            result["reason"] = "Unknown campus location: " + resource
            return result
        resource = clean_name

    if request_type in ("Booking_or_Scheduling", "Full_Service_Request") and resource == "":
        result["reason"] = "No resource given for the booking"
        return result

    needed = required_facts(user, role, request_type, course, resource)
    for fact in needed:
        if kb.entails(fact):
            result["rule_trace"].extend(kb.explain(fact))
        else:
            result["reason"] = "Rejected, cannot prove " + fact_to_text(fact) + ". "
            result["reason"] += "; ".join(kb.why_not(fact))
            return result

    result["allowed"] = True
    result["reason"] = "All required rules are satisfied"
    if len(needed) == 0:
        result["rule_trace"].append(user + " is a registered " + role)
    return result
