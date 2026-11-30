import html
import os
import sys
import pandas as pd
import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from modules.logic_kb import kb, check_request, fact_to_text
    from modules.csp_scheduler import run_csp, SLOTS, ROOMS, URGENT_ROOM
except ImportError:
    from logic_kb import kb, check_request, fact_to_text
    from csp_scheduler import run_csp, SLOTS, ROOMS, URGENT_ROOM

try:
    from modules.ui_theme import apply_custom_theme, render_hero_header
except ImportError:
    try:
        from ui_theme import apply_custom_theme, render_hero_header
    except ImportError:
        apply_custom_theme = None
        render_hero_header = None

NEEDS_SCHEDULE = ("Booking_or_Scheduling", "Urgent_Service_Request", "Full_Service_Request")

RULE_DESCRIPTIONS = {
    "R1": "Students who passed Programming Fundamentals qualify for AI.",
    "R2": "Faculty teaching AI are recognized as AI Instructors.",
    "R3": "Students enrolled in AI gain Lab1 (AI_Lab) access.",
    "R4": "AI Instructors gain Lab1 (AI_Lab) access.",
    "R5": "AI Instructors are authorized to book Seminar_Room.",
    "R6": "University Staff are authorized to book Seminar_Room.",
    "R7": "University Staff are authorized to book Science_Block.",
    "R8": "Registered Students are authorized to enter Library.",
}


def _inject_member2_styles():
    """Card / matrix / rule styles now live in ui_theme (loaded once per run via apply_custom_theme)."""
    return


def _format_trace_html(trace_lines):
    formatted = []
    for raw in trace_lines:
        indent = len(raw) - len(raw.lstrip(" "))
        pad_px = indent * 10
        text = html.escape(raw.strip())
        text = text.replace("[given]", '<span class="m2-tag-given">GIVEN</span>')
        text = text.replace("[not known]", '<span class="m2-tag-missing">MISSING</span>')
        if "[by " in text:
            start = text.index("[by ")
            end = text.index("]", start)
            rule_tag = text[start + 1 : end]
            text = text[:start] + f'<span class="m2-tag-rule">{rule_tag}</span>' + text[end + 1 :]
        prefix = "↳ " if indent > 0 else "• "
        formatted.append(f'<div style="padding-left:{pad_px}px;">{prefix}{text}</div>')
    return '<div class="m2-trace-box">' + "".join(formatted) + "</div>"


def show_eligibility_box(result):
    _inject_member2_styles()
    allowed = result.get("allowed", False)
    reason = html.escape(result.get("reason", ""))
    card_cls = "m2-card m2-card-pass" if allowed else "m2-card m2-card-fail"
    badge_cls = "m2-badge m2-badge-pass" if allowed else "m2-badge m2-badge-fail"
    badge_txt = "Eligible" if allowed else "Not Eligible"
    title = "Academic & Resource Eligibility Check"

    st.markdown(
        f"""
        <div class="{card_cls}">
            <div class="m2-card-head">
                <span class="m2-title">{title}</span>
                <span class="{badge_cls}">{badge_txt}</span>
            </div>
            <div class="m2-reason">{reason}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    trace = result.get("rule_trace", [])
    if len(trace) > 0:
        with st.expander("Derivation Proof Tree (Forward Chaining Trace)", expanded=True):
            st.markdown(_format_trace_html(trace), unsafe_allow_html=True)


def show_permission_alert(result):
    _inject_member2_styles()
    allowed = result.get("allowed", False)
    reason = html.escape(result.get("reason", ""))
    card_cls = "m2-card m2-card-pass" if allowed else "m2-card m2-card-warn"
    badge_cls = "m2-badge m2-badge-pass" if allowed else "m2-badge m2-badge-warn"
    badge_txt = "Permission Granted" if allowed else "Permission Denied"

    st.markdown(
        f"""
        <div class="{card_cls}">
            <div class="m2-card-head">
                <span class="m2-title">Logic Gatekeeper Decision</span>
                <span class="{badge_cls}">{badge_txt}</span>
            </div>
            <div class="m2-reason">{reason}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    trace = result.get("rule_trace", [])
    if len(trace) > 0:
        with st.expander("Gatekeeper Rule Trace", expanded=False):
            st.markdown(_format_trace_html(trace), unsafe_allow_html=True)


def show_schedule(schedule, session="G1"):
    _inject_member2_styles()
    if not schedule.get("assigned", False):
        reason = html.escape(schedule.get("reason", "Unable to build schedule."))
        st.markdown(
            f"""
            <div class="m2-card m2-card-fail">
                <div class="m2-card-head">
                    <span class="m2-title">CSP Timetable Allocation</span>
                    <span class="m2-badge m2-badge-fail">Conflict</span>
                </div>
                <div class="m2-reason">{reason}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    full_schedule = schedule.get("full_schedule", {})
    assigned_room = schedule.get("room", "")
    assigned_slot = schedule.get("slot", "")

    c1, c2, c3 = st.columns(3)
    c1.metric("Target Session", session)
    c2.metric("Assigned Room", assigned_room.replace("_", " "))
    c3.metric("Assigned Time Slot", assigned_slot)

    rooms_to_show = list(ROOMS)
    if assigned_room == URGENT_ROOM and URGENT_ROOM not in rooms_to_show:
        rooms_to_show.append(URGENT_ROOM)

    grid = {(r, s): [] for r in rooms_to_show for s in SLOTS}
    for sess_name, (slot_val, room_val) in full_schedule.items():
        if (room_val, slot_val) in grid:
            grid[(room_val, slot_val)].append(sess_name)

    header_cells = "".join(f"<th>{html.escape(s)}</th>" for s in SLOTS)
    body_rows = []
    for room in rooms_to_show:
        row_cells = [f'<td class="m2-room-cell">{html.escape(room.replace("_", " "))}</td>']
        for slot in SLOTS:
            occupants = grid[(room, slot)]
            if not occupants:
                row_cells.append('<td><span class="m2-slot-free">Available</span></td>')
            else:
                badges = []
                for occ in occupants:
                    if occ == session:
                        badges.append(
                            f'<div class="m2-slot-target">{html.escape(occ)}'
                            f'<span class="m2-slot-sub">Your Booking</span></div>'
                        )
                    else:
                        badges.append(f'<div class="m2-slot-busy">{html.escape(occ)}</div>')
                row_cells.append("<td>" + "".join(badges) + "</td>")
        body_rows.append("<tr>" + "".join(row_cells) + "</tr>")

    st.markdown(
        f"""
        <div class="m2-matrix-wrap">
            <table class="m2-matrix">
                <thead><tr><th>Campus Venue</th>{header_cells}</tr></thead>
                <tbody>{"".join(body_rows)}</tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("View Raw Assignment Table", expanded=False):
        rows = []
        for name, (slot, room) in full_schedule.items():
            rows.append({
                "Session": name,
                "Time Slot": slot,
                "Room": room,
                "Status": "Requested Session" if name == session else "Scheduled",
            })
        table = pd.DataFrame(rows).sort_values(by=["Time Slot", "Room"]).reset_index(drop=True)
        st.dataframe(table, hide_index=True, use_container_width=True)


def rule_inspector_tab():
    _inject_member2_styles()

    m1, m2, m3 = st.columns(3)
    active_count = sum(1 for r in kb.rules if r["enabled"])
    m1.metric("Active KB Rules", f"{active_count} / {len(kb.rules)}")
    m2.metric("Base Facts", len(kb.facts))
    m3.metric("Inferred Facts", len(kb.derived))

    st.markdown("#### Interactive Inference Rules (Forward Chaining)")
    derived_by_rule = {}
    for fact, info in kb.derived.items():
        derived_by_rule.setdefault(info[0], []).append(fact_to_text(fact))

    cols = st.columns(2)
    for idx, rule in enumerate(kb.rules):
        with cols[idx % 2]:
            r_name = rule["name"]
            fired = derived_by_rule.get(r_name, [])
            top_l, top_r = st.columns([3, 1])
            desc = RULE_DESCRIPTIONS.get(r_name, "Custom inference rule")
            top_l.markdown(f"**{r_name}** · {desc}")
            new_state = top_r.toggle("Active", value=rule["enabled"], key="rule_" + r_name)
            if new_state != rule["enabled"]:
                kb.set_rule(r_name, new_state)
                st.rerun()

            cond_txt = " <span class='m2-kw'>AND</span> ".join(html.escape(fact_to_text(c)) for c in rule["if"])
            head_txt = html.escape(fact_to_text(rule["then"]))
            card_cls = "m2-rule-card" if rule["enabled"] else "m2-rule-card m2-rule-off"
            status_note = f"Derived {len(fired)} fact(s)" if rule["enabled"] else "Rule disabled"
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <div class="m2-rule-note">{status_note}</div>
                    <div class="m2-logic-line">
                        <span class="m2-kw">IF</span> {cond_txt}
                        <span class="m2-arrow">⇒</span>
                        {head_txt}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    left_col, right_col = st.columns(2)

    with left_col:
        st.markdown("#### Base Facts (Given)")
        given_pills = "".join(
            f'<span class="m2-fact-pill">{html.escape(fact_to_text(f))}</span>'
            for f in sorted(kb.facts)
        )
        st.markdown(f'<div class="m2-pill-wrap">{given_pills}</div>', unsafe_allow_html=True)

        with st.expander("Add Fact to Knowledge Base", expanded=False):
            f_col1, f_col2, f_col3 = st.columns(3)
            pred = f_col1.selectbox("Predicate", ["Student", "Instructor", "Staff", "Completed", "Enrolled", "Teaches"], key="kb_add_pred")
            arg1 = f_col2.text_input("Entity", "Sara", key="kb_add_arg1")
            arg2 = f_col3.text_input("Course (if needed)", "ProgrammingFundamentals", key="kb_add_arg2")
            if st.button("Assert Fact & Re-Run Inference", key="kb_add_btn"):
                clean_a1 = arg1.strip()
                clean_a2 = arg2.strip()
                if clean_a1:
                    if pred in ("Student", "Instructor", "Staff"):
                        kb.add_fact((pred, clean_a1))
                    elif clean_a2:
                        kb.add_fact((pred, clean_a1, clean_a2))
                    st.rerun()

    with right_col:
        st.markdown("#### Derived Facts (Inferred)")
        if len(kb.derived) == 0:
            st.info("No facts derived with the currently enabled rules.")
        else:
            derived_pills = "".join(
                f'<span class="m2-derived-pill">{html.escape(fact_to_text(fact))} '
                f'<strong>[{html.escape(info[0])}]</strong></span>'
                for fact, info in sorted(kb.derived.items(), key=lambda x: x[1][0])
            )
            st.markdown(f'<div class="m2-pill-wrap">{derived_pills}</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    st.set_page_config(page_title="Smart Campus AI - Logic & CSP", layout="wide")
    if apply_custom_theme:
        apply_custom_theme()
    if render_hero_header:
        render_hero_header(
            "Logic Gatekeeper & Visual CSP Timetable",
            "Forward-chaining knowledge base validation and conflict-free room-slot scheduling.",
        )
    else:
        st.title("Logic Gatekeeper & Visual CSP Timetable")

    tab_request, tab_rules = st.tabs(["Gatekeeper & Timetable", "Interactive Rule Cards"])

    with tab_request:
        c1, c2, c3 = st.columns(3)
        user = c1.text_input("User", "Ali")
        role = c2.selectbox("Role", ["Student", "Instructor", "Staff"])
        session = c3.selectbox("Session ID", ["G1", "G2", "G3", "G4", "G5", "G6"])

        c4, c5, c6 = st.columns(3)
        request_type = c4.selectbox(
            "Request Type",
            [
                "Navigation_Only",
                "Eligibility_Check",
                "Booking_or_Scheduling",
                "Urgent_Service_Request",
                "Full_Service_Request",
            ],
        )
        course = c5.text_input("Course", "AI")
        resource = c6.selectbox("Venue / Resource", ["AI_Lab", "Science_Block", "Seminar_Room", "Medical_Center"])

        if st.button("Validate & Schedule Request", type="primary"):
            target_resource = "" if request_type == "Urgent_Service_Request" else resource
            request = {
                "user": user,
                "role": role,
                "session": session,
                "request_type": request_type,
                "course": course,
                "resource": target_resource,
            }
            result = check_request(request)

            if request_type in ("Eligibility_Check", "Full_Service_Request"):
                show_eligibility_box(result)
            else:
                show_permission_alert(result)

            if result["allowed"] and request_type in NEEDS_SCHEDULE:
                schedule = run_csp(request, result)
                show_schedule(schedule, session=session)

    with tab_rules:
        rule_inspector_tab()