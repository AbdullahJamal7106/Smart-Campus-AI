import datetime
import re
import altair as alt
import pandas as pd
import streamlit as st

from modules.logic_kb import kb, check_request, clean_location, CAMPUS_NAMES
from modules.csp_scheduler import run_csp, SESSIONS, ROOMS, URGENT_ROOM
from modules.search_nav import find_route, get_all_locations, compare_all_algorithms
from modules.ui_member2 import (
    NEEDS_SCHEDULE,
    show_eligibility_box,
    show_permission_alert,
    show_schedule,
    rule_inspector_tab,
)
from modules.ui_components import (
    ROUTE_TYPES,
    render_final_response_card,
    render_route_viewer,
    render_comparison_viewer,
)
from modules.ui_theme import (
    apply_custom_theme,
    render_hero_header,
    pipeline_html,
    kpi_html,
    style_chart,
    CHART_CATEGORICAL,
    CHART_OUTCOME,
)


PRESET_PROMPTS = {
    "Custom Input": "",
    "Ali · Full Service (AI_Lab + Route)": "I am Ali, a student in AI. Book AI_Lab for session G1 from Main_Gate.",
    "DrKhan · Instructor Seminar Booking": "DrKhan here, instructor for AI. Schedule Seminar_Room for G3 starting from Admin_Block.",
    "Raza · Staff Science Block Booking": "Staff member Raza requesting Science_Block for session G2 from Library.",
    "Urgent Medical Emergency": "Urgent medical help needed for student Ali from Hostel for session G4!",
    "Sara · Eligibility Check (Blocked Demo)": "Check if student Sara is eligible for AI course.",
    "Unauthorized Lab Booking (Blocked Demo)": "Student Sara wants to book AI_Lab for session G5 from Main_Gate.",
}

KNOWN_USERS = {
    "ali": ("Ali", "Student"),
    "sara": ("Sara", "Student"),
    "drkhan": ("DrKhan", "Instructor"),
    "dr. khan": ("DrKhan", "Instructor"),
    "raza": ("Raza", "Staff"),
}


def parse_natural_language_request(prompt_text):
    text = prompt_text.strip()
    low = text.lower()

    user = "Ali"
    role = "Student"
    for key, (u_name, u_role) in KNOWN_USERS.items():
        if re.search(r"\b" + re.escape(key) + r"\b", low):
            user, role = u_name, u_role
            break
    else:
        name_match = re.search(r"(?:i am|name is|user|for)\s+([A-Z][a-zA-Z]+)", text)
        if name_match:
            user = name_match.group(1)

    if "instructor" in low or "teacher" in low or "professor" in low:
        role = "Instructor"
    elif "staff" in low:
        role = "Staff"
    elif "student" in low:
        role = "Student"

    mentioned_locations = []
    for loc in CAMPUS_NAMES:
        pattern = loc.lower().replace("_", r"[\s_-]*")
        for m in re.finditer(pattern, low):
            mentioned_locations.append((m.start(), loc))
    if "lab1" in low or "lab 1" in low:
        mentioned_locations.append((low.find("lab"), "AI_Lab"))
    mentioned_locations.sort(key=lambda item: item[0])

    ordered_locs = []
    for _, loc in mentioned_locations:
        if loc not in ordered_locs:
            ordered_locs.append(loc)

    origin = "Main_Gate"
    from_match = re.search(r"from\s+([a-zA-Z_\s-]+?)(?:\s+to|\s+for|\s+in|[.,!]|$)", low)
    if from_match:
        cleaned_origin = clean_location(from_match.group(1).strip())
        if cleaned_origin:
            origin = cleaned_origin

    resource = ""
    for loc in ordered_locs:
        if loc != origin:
            resource = loc
            break
    if not resource and ordered_locs:
        resource = ordered_locs[0]

    session_match = re.search(r"\b(g[1-6])\b", low)
    session = session_match.group(1).upper() if session_match else "G1"

    is_urgent = any(w in low for w in ("urgent", "emergency", "medical", "ambulance", "injured", "sick"))
    is_elig = any(w in low for w in ("eligible", "eligibility", "qualify", "enrolled"))
    is_book = any(w in low for w in ("book", "schedule", "reserve", "slot", "session", "lab", "room"))
    is_nav = any(w in low for w in ("route", "walk", "navigate", "direction", "way to", "go to", "path"))

    if is_urgent:
        request_type = "Urgent_Service_Request"
        priority = "Critical (P1)"
        if not resource:
            resource = URGENT_ROOM
    elif is_elig and not is_book and not is_nav:
        request_type = "Eligibility_Check"
        priority = "Standard (P3)"
    elif is_nav and not is_book and not is_elig:
        request_type = "Navigation_Only"
        priority = "Low (P4)"
    elif is_book and (is_nav or origin != "Main_Gate" or role == "Student"):
        request_type = "Full_Service_Request"
        priority = "High (P2)"
    elif is_book:
        request_type = "Booking_or_Scheduling"
        priority = "High (P2)"
    else:
        request_type = "Full_Service_Request"
        priority = "High (P2)"

    return {
        "user": user,
        "role": role,
        "request_type": request_type,
        "course": "AI",
        "resource": resource,
        "session": session,
        "origin": origin,
        "priority": priority,
        "policy": "shortest_walk",
    }


def _init_request_history():
    if "request_history" not in st.session_state:
        st.session_state["request_history"] = [
            {
                "Timestamp": "09:12:04",
                "User": "Ali",
                "Role": "Student",
                "Request Type": "Full_Service_Request",
                "Priority": "High (P2)",
                "Venue": "AI_Lab",
                "Session": "G1",
                "Slot": "09:00-10:00",
                "Gatekeeper": "Approved",
                "Walk Cost": 7,
                "Algorithm": "A* Search",
            },
            {
                "Timestamp": "09:24:19",
                "User": "Sara",
                "Role": "Student",
                "Request Type": "Booking_or_Scheduling",
                "Priority": "High (P2)",
                "Venue": "AI_Lab",
                "Session": "G2",
                "Slot": "-",
                "Gatekeeper": "Blocked",
                "Walk Cost": 0,
                "Algorithm": "-",
            },
            {
                "Timestamp": "09:41:50",
                "User": "DrKhan",
                "Role": "Instructor",
                "Request Type": "Booking_or_Scheduling",
                "Priority": "High (P2)",
                "Venue": "Seminar_Room",
                "Session": "G3",
                "Slot": "10:00-11:00",
                "Gatekeeper": "Approved",
                "Walk Cost": 5,
                "Algorithm": "A* Search",
            },
            {
                "Timestamp": "10:05:11",
                "User": "Ali",
                "Role": "Student",
                "Request Type": "Urgent_Service_Request",
                "Priority": "Critical (P1)",
                "Venue": "Medical_Center",
                "Session": "G4",
                "Slot": "09:00-10:00",
                "Gatekeeper": "Approved",
                "Walk Cost": 6,
                "Algorithm": "A* Search",
            },
            {
                "Timestamp": "10:18:33",
                "User": "Raza",
                "Role": "Staff",
                "Request Type": "Full_Service_Request",
                "Priority": "High (P2)",
                "Venue": "Science_Block",
                "Session": "G5",
                "Slot": "11:00-12:00",
                "Gatekeeper": "Approved",
                "Walk Cost": 8,
                "Algorithm": "BFS",
            },
        ]


def execute_unified_pipeline(req):
    logic_res = check_request(req)
    csp_res = None
    route_res = None
    explanation = []

    if logic_res["allowed"]:
        explanation.append(f"Logic Gatekeeper approved {req['user']} ({req['role']}): {logic_res['reason']}.")
    else:
        explanation.append(f"Logic Gatekeeper blocked request: {logic_res['reason']}.")

    target_venue = req.get("resource", "")
    if logic_res["allowed"] and req["request_type"] in NEEDS_SCHEDULE:
        csp_req = dict(req)
        if req["request_type"] == "Urgent_Service_Request" and req.get("resource") == URGENT_ROOM:
            csp_req["resource"] = ""
        csp_res = run_csp(csp_req, logic_res)
        if csp_res["assigned"]:
            target_venue = csp_res["room"]
            explanation.append(
                f"CSP Scheduler allocated {csp_res['room']} during {csp_res['slot']} for session {req['session']}."
            )
        else:
            explanation.append(f"CSP Scheduler could not assign a slot: {csp_res['reason']}.")

    origin = req.get("origin", "Main_Gate")
    policy = req.get("policy", "shortest_walk")
    if logic_res["allowed"] and target_venue and origin != target_venue:
        route_res = find_route(origin, target_venue, policy)
        if route_res and route_res.get("path_found"):
            explanation.append(
                f"3D Pathfinder computed optimal path ({route_res['algorithm']}) with walk cost {route_res['total_cost']}."
            )

    if not logic_res["allowed"]:
        status = "REJECTED"
    elif csp_res and not csp_res["assigned"]:
        status = "CONFLICT"
    else:
        status = "APPROVED"

    unified_card = {
        "request_type": req["request_type"],
        "status": status,
        "priority": req.get("priority", "High (P2)"),
        "eligibility": "Passed" if logic_res["allowed"] else "Denied",
        "assignment": f"{csp_res['room']} @ {csp_res['slot']}" if (csp_res and csp_res["assigned"]) else None,
        "route": None,
        "explanation": explanation,
    }

    if route_res and route_res.get("path_found"):
        unified_card["route"] = {
            "path": " -> ".join(route_res["path"]),
            "walking_cost": route_res["total_cost"],
            "roads": route_res["hops"],
            "algorithm": route_res["algorithm"],
            "directions": route_res.get("directions", []),
        }

    st.session_state["request_history"].insert(
        0,
        {
            "Timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
            "User": req["user"],
            "Role": req["role"],
            "Request Type": req["request_type"],
            "Priority": req.get("priority", "High (P2)"),
            "Venue": target_venue or "-",
            "Session": req.get("session", "-"),
            "Slot": csp_res["slot"] if (csp_res and csp_res["assigned"]) else "-",
            "Gatekeeper": "Approved" if logic_res["allowed"] else "Blocked",
            "Walk Cost": route_res["total_cost"] if (route_res and route_res.get("path_found")) else 0,
            "Algorithm": route_res["algorithm"] if (route_res and route_res.get("path_found")) else "-",
        },
    )

    return {
        "request": req,
        "logic": logic_res,
        "csp": csp_res,
        "route": route_res,
        "card": unified_card,
    }


def render_command_center_tab():
    with st.container(border=True):
        mode = st.radio(
            "Input Mode",
            ["Natural Language Assistant (End-to-End)", "Structured Control Panel"],
            horizontal=True,
            key="cc_input_mode",
        )

        locations = get_all_locations()

        if mode == "Natural Language Assistant (End-to-End)":
            preset = st.selectbox("Quick Test Scenarios", list(PRESET_PROMPTS.keys()), key="cc_preset")
            default_text = PRESET_PROMPTS[preset] or "I am Ali, a student in AI. Book AI_Lab for session G1 from Main_Gate."
            user_prompt = st.text_area(
                "Enter Campus Service Request",
                value=default_text,
                height=80,
                placeholder="e.g., I am Ali, a student in AI. Book AI_Lab for session G1 from Main_Gate.",
            )
            c_pol, c_btn = st.columns([2, 1])
            policy_label = c_pol.selectbox("Path Optimization Policy", list(ROUTE_TYPES.keys()), key="cc_nl_policy")
            c_btn.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            run_clicked = c_btn.button("Execute AI Command Pipeline", type="primary", use_container_width=True)

            if run_clicked and user_prompt.strip():
                parsed = parse_natural_language_request(user_prompt)
                parsed["policy"] = ROUTE_TYPES[policy_label]
                st.session_state["cc_last_run"] = execute_unified_pipeline(parsed)

        else:
            r1c1, r1c2, r1c3, r1c4 = st.columns(4)
            user = r1c1.text_input("User Name", "Ali", key="cc_form_user")
            role = r1c2.selectbox("Role", ["Student", "Instructor", "Staff"], key="cc_form_role")
            session = r1c3.selectbox("CSP Session", SESSIONS, key="cc_form_session")
            priority = r1c4.selectbox("Priority Level", ["Critical (P1)", "High (P2)", "Standard (P3)", "Low (P4)"], index=1, key="cc_form_pri")

            r2c1, r2c2, r2c3, r2c4 = st.columns(4)
            req_type = r2c1.selectbox(
                "Request Type",
                [
                    "Full_Service_Request",
                    "Booking_or_Scheduling",
                    "Eligibility_Check",
                    "Urgent_Service_Request",
                    "Navigation_Only",
                ],
                key="cc_form_type",
            )
            origin = r2c2.selectbox("Origin Location", locations, index=locations.index("Main_Gate"), key="cc_form_origin")
            venue_options = list(ROOMS) + [URGENT_ROOM, "Library"]
            resource = r2c3.selectbox("Target Venue", venue_options, key="cc_form_venue")
            policy_label = r2c4.selectbox("Path Policy", list(ROUTE_TYPES.keys()), key="cc_form_policy")

            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            if st.button("Execute Structured Request", type="primary", use_container_width=True):
                req_dict = {
                    "user": user.strip() or "Ali",
                    "role": role,
                    "request_type": req_type,
                    "course": "AI",
                    "resource": resource,
                    "session": session,
                    "origin": origin,
                    "priority": priority,
                    "policy": ROUTE_TYPES[policy_label],
                }
                st.session_state["cc_last_run"] = execute_unified_pipeline(req_dict)

    outcome = st.session_state.get("cc_last_run")
    if not outcome:
        st.info("Select a test scenario or submit a campus request above to run Member 1 (NLP Triage) → Member 2 (Logic Gatekeeper & CSP) → Member 3 (3D Campus Navigation).")
        return

    req = outcome["request"]
    logic_res = outcome["logic"]
    csp_res = outcome["csp"]

    st.markdown("#### Pipeline Execution Telemetry")
    rt = outcome["route"]
    allowed = logic_res["allowed"]

    if csp_res and csp_res["assigned"]:
        csp_txt, csp_state = f"{csp_res['room'].replace('_', ' ')} · {csp_res['slot']}", "ok"
    elif req["request_type"] in NEEDS_SCHEDULE:
        csp_txt, csp_state = ("No free slot", "bad") if allowed else ("Skipped", "idle")
    else:
        csp_txt, csp_state = "Not required", "idle"

    if rt and rt.get("path_found"):
        nav_txt, nav_state = f"Cost {rt['total_cost']} · {rt['algorithm']}", "ok"
    else:
        nav_txt, nav_state = ("Skipped", "idle") if not allowed else ("No route needed", "idle")

    st.markdown(
        pipeline_html(
            [
                ("Request triage", f"{req['user']} ({req['role']}) · {req['priority']}", "ok"),
                ("Logic gatekeeper", ("Passed" if allowed else "Blocked") + f" · {req['request_type'].replace('_', ' ')}", "ok" if allowed else "bad"),
                ("Timetable (CSP)", csp_txt, csp_state),
                ("3D pathfinder", nav_txt, nav_state),
            ]
        ),
        unsafe_allow_html=True,
    )

    if req["request_type"] in ("Eligibility_Check", "Full_Service_Request"):
        show_eligibility_box(logic_res)
    else:
        show_permission_alert(logic_res)

    if csp_res is not None:
        st.markdown("#### Visual Room-Slot Matrix (CSP Allocation)")
        show_schedule(csp_res, session=req.get("session", "G1"))

    render_final_response_card(outcome["card"], key_prefix="cc_unified")


def render_analytics_dashboard_tab():
    history = st.session_state.get("request_history", [])
    df = pd.DataFrame(history)

    total_reqs = len(df)
    approved_count = int((df["Gatekeeper"] == "Approved").sum()) if total_reqs else 0
    blocked_count = total_reqs - approved_count
    approval_rate = round((approved_count / total_reqs) * 100, 1) if total_reqs else 0.0
    routed_df = df[df["Walk Cost"] > 0]
    avg_cost = round(float(routed_df["Walk Cost"].mean()), 1) if len(routed_df) else 0.0
    scheduled_count = int((df["Slot"] != "-").sum()) if total_reqs else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(kpi_html("Requests processed", total_reqs, "This session", "info"), unsafe_allow_html=True)
    k2.markdown(
        kpi_html("Gatekeeper approval rate", f"{approval_rate}%", f"{approved_count} approved · {blocked_count} blocked", "ok"),
        unsafe_allow_html=True,
    )
    k3.markdown(kpi_html("Slots allocated", scheduled_count, "Conflict-free bookings", "warn"), unsafe_allow_html=True)
    k4.markdown(
        kpi_html("Average walk cost", avg_cost, f"Across {len(routed_df)} routed trips", "bad"),
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("#### Requests by Type & Gatekeeper Outcome")
        if total_reqs > 0:
            type_chart = (
                alt.Chart(df)
                .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, size=46, stroke="#fffefb", strokeWidth=1)
                .encode(
                    x=alt.X("Request Type:N", sort="-y", axis=alt.Axis(labelAngle=-15, title=None)),
                    y=alt.Y("count():Q", title="Requests", axis=alt.Axis(tickMinStep=1, format="d")),
                    color=alt.Color(
                        "Gatekeeper:N",
                        scale=alt.Scale(domain=list(CHART_OUTCOME.keys()), range=list(CHART_OUTCOME.values())),
                    ),
                    tooltip=["Request Type", "Gatekeeper", "count()"],
                )
                .properties(height=270)
            )
            st.altair_chart(style_chart(type_chart), use_container_width=True, theme=None)

    with c_right:
        st.markdown("#### Campus Venue Demand Distribution")
        venue_df = df[df["Venue"] != "-"]
        if len(venue_df) > 0:
            venue_chart = (
                alt.Chart(venue_df)
                .mark_arc(innerRadius=55, outerRadius=105, stroke="#fffefb", strokeWidth=2)
                .encode(
                    theta=alt.Theta("count():Q"),
                    color=alt.Color(
                        "Venue:N",
                        scale=alt.Scale(range=CHART_CATEGORICAL),
                    ),
                    tooltip=["Venue", "count()"],
                )
                .properties(height=270)
            )
            st.altair_chart(style_chart(venue_chart), use_container_width=True, theme=None)
        else:
            st.info("No venue bookings recorded yet.")

    st.markdown("#### Search Algorithm Nodes Explored Benchmark (Main_Gate → AI_Lab)")
    bench_rows, bench_err = compare_all_algorithms("Main_Gate", "AI_Lab", depth_limit=4)
    if not bench_err and bench_rows:
        bench_df = pd.DataFrame(bench_rows)
        bench_chart = (
            alt.Chart(bench_df)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, size=46, stroke="#fffefb", strokeWidth=1)
            .encode(
                x=alt.X("algorithm:N", sort="y", axis=alt.Axis(labelAngle=-15, title=None)),
                y=alt.Y("nodes_explored:Q", title="Nodes Explored"),
                color=alt.Color(
                    "category:N",
                    scale=alt.Scale(range=CHART_CATEGORICAL[:3]),
                    legend=alt.Legend(title="Strategy"),
                ),
                tooltip=["algorithm", "category", "total_cost", "hops", "nodes_explored"],
            )
            .properties(height=250)
        )
        st.altair_chart(style_chart(bench_chart), use_container_width=True, theme=None)

    st.divider()
    h_left, h_right = st.columns([3, 1])
    h_left.markdown("#### Live Request Audit Log")
    filter_status = h_right.selectbox("Filter Outcome", ["All", "Approved", "Blocked"], key="hist_filter")

    filtered_df = df if filter_status == "All" else df[df["Gatekeeper"] == filter_status]
    st.dataframe(filtered_df, hide_index=True, use_container_width=True)

    b1, b2, _ = st.columns([1.2, 1.2, 3])
    b1.download_button(
        "Export Audit Log (CSV)",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="smart_campus_audit_log.csv",
        mime="text/csv",
    )
    if b2.button("Reset History Log", key="reset_hist_btn"):
        del st.session_state["request_history"]
        st.rerun()


def main():
    st.set_page_config(
        page_title="Smart Campus Command Center",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    apply_custom_theme()
    _init_request_history()

    active_rules = sum(1 for r in kb.rules if r["enabled"])
    render_hero_header(
        "Smart Campus Command Center",
        "One service desk for request triage, rule-based eligibility, timetable allocation and 3D route guidance.",
        eyebrow="Smart Campus AI",
        meta=[f"Knowledge base: {active_rules} of {len(kb.rules)} rules active", "History is kept for this session only"],
    )

    tab_cc, tab_3d, tab_kb, tab_analytics = st.tabs(
        [
            "Unified Command Center",
            "3D Campus & Search Benchmark",
            "Logic Gatekeeper & KB Rules",
            "Analytics & Request History",
        ]
    )

    with tab_cc:
        render_command_center_tab()

    with tab_3d:
        show_standalone_3d = st.toggle(
            "Activate Interactive 3D Campus Map",
            value=False,
            key="toggle_tab2_3d",
        )
        if show_standalone_3d:
            render_route_viewer(key_prefix="main_3d")
        else:
            st.info("Toggle on above to launch the standalone 3D Campus Simulator (paused while inactive to keep the UI smooth).")
        st.divider()
        render_comparison_viewer(key_prefix="main_cmp")

    with tab_kb:
        rule_inspector_tab()

    with tab_analytics:
        render_analytics_dashboard_tab()


if __name__ == "__main__":
    main()