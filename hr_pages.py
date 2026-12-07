import datetime as dt
import pandas as pd
import streamlit as st
import hr_db, attendance as att, storage

# ---------- cached loaders ----------
@st.cache_data(ttl=20, show_spinner=False)
def employees(active_only=True):
    where = [("status", "eq", "Active")] if active_only else []
    return hr_db.select("employees", where, order="emp_code.asc")

@st.cache_data(ttl=20, show_spinner=False)
def settings():
    return att.load_settings(hr_db.get_setting("attendance"))

def refresh():
    employees.clear(); settings.clear()

def _punches(start, end):
    return hr_db.select("punches", [("punch_time", "gte", f"{start} 00:00:00"),
                                    ("punch_time", "lt", f"{end + dt.timedelta(days=1)} 00:00:00")],
                        order="punch_time.asc")

def _note():
    if not storage.is_persistent():
        st.warning("Data is currently stored temporarily and will be lost when the app restarts. "
                   "Connect the database and run HR_SQL.txt to keep it permanently.")

def _title(t):
    st.markdown(f"<div class='section-title'>{t}</div>", unsafe_allow_html=True)

def _clean(v):
    v = (v or "").strip() if isinstance(v, str) else v
    return v if v not in ("", None) else None

# =============== DASHBOARD ===============
def dashboard():
    _title("HR Dashboard")
    _note()
    emps = employees(); s = settings(); today = dt.date.today(); now = dt.datetime.now()
    if not emps:
        st.info("No employees yet. Open **Employees** to add them, or import a list from Excel.")
        return
    df = att.build_report(emps, today, today, _punches(today, today), s, now)
    cnt = df["status"].value_counts() if not df.empty else pd.Series(dtype=int)
    present = int(df["status"].isin(att.PRESENT).sum()) if not df.empty else 0
    c = st.columns(5)
    c[0].metric("Active employees", len(emps)); c[1].metric("Present today", present)
    c[2].metric("Late", int(cnt.get("Late", 0))); c[3].metric("Absent", int(cnt.get("Absent", 0)))
    c[4].metric("Missing punch", int(cnt.get("Missing Punch", 0)))
    last = hr_db.select("punches", order="punch_time.desc", limit=1)
    if last:
        t = pd.to_datetime(last[0]["punch_time"]).to_pydatetime()
        mins = int((now - t).total_seconds() // 60)
        ago = f"{mins} min ago" if mins < 120 else f"{mins // 60} hours ago"
        st.caption(f"Last punch received from the machine: **{t.strftime('%d %b %Y, %I:%M %p')}** ({ago})")
    else:
        st.info("No punch data received yet. Connect the machine or import a file in **Attendance > Import punches**.")
    if not df.empty:
        ex = df[df["status"].isin(["Late", "Absent", "Missing Punch", "Half Day"])]
        st.markdown("**Needs attention today**")
        st.dataframe(ex[["emp_code", "name", "department", "in_time", "out_time", "status", "late_min"]]
                     .rename(columns=lambda x: x.replace("_", " ").title()), hide_index=True, width="stretch")
    dept = pd.Series([e.get("department") or "Unassigned" for e in emps]).value_counts()
    st.markdown("**Employees by department**"); st.bar_chart(dept)

# =============== EMPLOYEES ===============
FIELDS = ["emp_code", "name", "cnic", "phone", "department", "designation", "joining_date", "salary",
          "shift_start", "shift_end", "status"]
TEMPLATE_COLS = ["Machine ID", "Name", "CNIC", "Phone", "Department", "Designation", "Joining Date", "Salary"]

def employee_page():
    _title("Employees"); _note()
    allemps = employees(False)
    t1, t2, t3 = st.tabs(["Employee list", "Add / edit", "Import from Excel"])
    with t1:
        q = st.text_input("Search", placeholder="Name, machine ID, department or CNIC", label_visibility="collapsed")
        show = st.radio("Show", ["Active", "Left", "All"], horizontal=True)
        rows = [e for e in allemps if show == "All" or e.get("status") == show]
        if q.strip():
            rows = [e for e in rows if q.lower() in " ".join(str(e.get(k) or "") for k in FIELDS).lower()]
        d = pd.DataFrame(rows, columns=FIELDS).rename(columns=lambda x: x.replace("_", " ").title())
        st.caption(f"{len(rows)} employee(s)")
        st.dataframe(d, hide_index=True, width="stretch")
        if rows:
            st.download_button("Download list (Excel)", att.to_excel({"Employees": d}), "Employees.xlsx")
        try:
            seen = {att.norm_code(p["emp_code"]) for p in _punches(dt.date.today() - dt.timedelta(days=14), dt.date.today())}
            unk = sorted(seen - {att.norm_code(e["emp_code"]) for e in allemps})
            if unk:
                st.warning("Machine IDs with punches but no employee record: " + ", ".join(unk) + ". Add them in the next tab.")
        except Exception:
            pass
    with t2:
        labels = {f"{e['emp_code']} · {e.get('name') or ''}": e for e in allemps}
        pick = st.selectbox("Employee", ["+ New employee"] + list(labels))
        e = labels.get(pick, {})
        with st.form(f"emp_{pick}"):
            a, b = st.columns(2)
            code = a.text_input("Machine ID *", e.get("emp_code", ""), help="The ID number of this employee on the attendance machine.")
            name = b.text_input("Full name *", e.get("name") or "")
            cnic = a.text_input("CNIC", e.get("cnic") or "", placeholder="35202-1234567-1")
            phone = b.text_input("Phone", e.get("phone") or "")
            dept = a.text_input("Department", e.get("department") or "")
            desig = b.text_input("Designation", e.get("designation") or "")
            jd = pd.to_datetime(e["joining_date"]).date() if e.get("joining_date") else None
            join = a.date_input("Joining date", jd, format="DD/MM/YYYY")
            sal = b.number_input("Monthly salary (PKR)", min_value=0, value=int(e["salary"]) if e.get("salary") else 0, step=1000)
            ss = a.text_input("Own shift start (optional)", e.get("shift_start") or "", placeholder="e.g. 08:00")
            se = b.text_input("Own shift end (optional)", e.get("shift_end") or "", placeholder="e.g. 17:00")
            stt = a.selectbox("Status", ["Active", "Left"], index=0 if e.get("status", "Active") == "Active" else 1)
            if st.form_submit_button("Save employee", type="primary", width="stretch"):
                if not code.strip() or not name.strip():
                    st.error("Machine ID and name are required.")
                else:
                    data = dict(emp_code=att.norm_code(code), name=name.strip(), cnic=_clean(cnic), phone=_clean(phone),
                                department=_clean(dept), designation=_clean(desig),
                                joining_date=join.isoformat() if join else None, salary=sal or None,
                                shift_start=_clean(ss), shift_end=_clean(se), status=stt)
                    try:
                        if e: hr_db.update("employees", e["id"], data)
                        else: hr_db.insert_many("employees", [data])
                        refresh(); st.success("Employee saved."); st.rerun()
                    except Exception as ex:
                        st.error("This Machine ID already exists." if "duplicate" in str(ex).lower() or "409" in str(ex) else str(ex))
        if e:
            with st.popover("Delete this employee"):
                st.write("Delete permanently? Consider marking the employee as **Left** instead.")
                if st.button("Yes, delete", key=f"del{e['id']}"):
                    hr_db.delete("employees", [e["id"]]); refresh(); st.rerun()
    with t3:
        st.caption("Upload an Excel or CSV file with these columns: " + ", ".join(TEMPLATE_COLS))
        st.download_button("Download blank template", att.to_excel({"Employees": pd.DataFrame(columns=TEMPLATE_COLS)}), "Employee_template.xlsx")
        up = st.file_uploader("Employee file", type=["xlsx", "xls", "csv"], key="empup")
        if up:
            df = pd.read_excel(up) if up.name.lower().endswith(("xlsx", "xls")) else pd.read_csv(up)
            m = {c.strip().lower(): c for c in df.columns}
            g = lambda r, k: r[m[k]] if k in m and pd.notna(r[m[k]]) else None
            rows = []
            for _, r in df.iterrows():
                if g(r, "machine id") is None or g(r, "name") is None:
                    continue
                jd = g(r, "joining date")
                rows.append(dict(emp_code=att.norm_code(g(r, "machine id")), name=str(g(r, "name")).strip(),
                                 cnic=_clean(str(g(r, "cnic"))) if g(r, "cnic") else None,
                                 phone=_clean(str(g(r, "phone"))) if g(r, "phone") else None,
                                 department=g(r, "department"), designation=g(r, "designation"),
                                 joining_date=pd.to_datetime(jd).date().isoformat() if jd else None,
                                 salary=float(g(r, "salary")) if g(r, "salary") else None, status="Active"))
            st.write(f"{len(rows)} valid row(s) found.")
            st.dataframe(pd.DataFrame(rows).head(10), hide_index=True, width="stretch")
            if rows and st.button("Import employees", type="primary"):
                n = hr_db.insert_many("employees", rows, conflict="emp_code"); refresh()
                st.success(f"{n} new employee(s) added. Existing Machine IDs were skipped.")

# =============== ATTENDANCE ===============
def attendance_page():
    _title("Attendance"); _note()
    s = settings(); emps = employees(); today = dt.date.today()
    t1, t2, t3, t4 = st.tabs(["Daily", "Monthly report", "Import punches", "Corrections"])
    with t1:
        day = st.date_input("Date", today, max_value=today, format="DD/MM/YYYY", key="att_day")
        df = att.build_report(emps, day, day, _punches(day, day), s)
        if df.empty:
            st.info("No data for this date.")
        else:
            c = df["status"].value_counts()
            m = st.columns(5)
            m[0].metric("Present", int(df["status"].isin(att.PRESENT).sum())); m[1].metric("Late", int(c.get("Late", 0)))
            m[2].metric("Absent", int(c.get("Absent", 0))); m[3].metric("Half day", int(c.get("Half Day", 0)))
            m[4].metric("Missing punch", int(c.get("Missing Punch", 0)))
            sel = st.multiselect("Filter by status", sorted(df["status"].unique()))
            v = df[df["status"].isin(sel)] if sel else df
            st.dataframe(v.drop(columns=["date"]).rename(columns=lambda x: x.replace("_", " ").title()),
                         hide_index=True, width="stretch")
    with t2:
        c1, c2, c3 = st.columns(3)
        yr = c1.selectbox("Year", range(today.year, today.year - 4, -1))
        mo = c2.selectbox("Month", range(1, 13), index=today.month - 1, format_func=lambda i: dt.date(2000, i, 1).strftime("%B"))
        depts = sorted({e.get("department") for e in emps if e.get("department")})
        dsel = c3.selectbox("Department", ["All"] + depts)
        first = dt.date(yr, mo, 1); last = (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        use = [e for e in emps if dsel == "All" or e.get("department") == dsel]
        df = att.build_report(use, first, last, _punches(first, last), s)
        if df.empty:
            st.info("No data for this month.")
        else:
            summ = att.summarize(df)
            st.dataframe(summ, hide_index=True, width="stretch")
            who = st.selectbox("Day-by-day detail", ["All employees"] + [f"{r['emp code']} · {r['name']}" for _, r in summ.iterrows()])
            det = df if who == "All employees" else df[df["emp_code"] == who.split(" · ")[0]]
            with st.expander("Show detail"):
                st.dataframe(det.rename(columns=lambda x: x.replace("_", " ").title()), hide_index=True, width="stretch")
            st.download_button("Download monthly report (Excel)", att.to_excel({"Summary": summ, "Daily Detail": df}),
                               f"Attendance_{first:%B_%Y}.xlsx", type="primary")
    with t3:
        st.caption("Use this when you export attendance from the machine with a USB drive (.dat, .csv or .xlsx). "
                   "Once the automatic sync is running you will not need this.")
        dayfirst = st.checkbox("Dates in the file are day first (DD/MM/YYYY)", True)
        up = st.file_uploader("Machine export file", type=["dat", "txt", "csv", "xlsx", "xls"], key="punchup")
        if up:
            try:
                df = att.parse_punch_file(up.name, up.getvalue(), dayfirst)
            except Exception as ex:
                st.error(str(ex)); df = None
            if df is not None:
                if df.empty:
                    st.error("No punches found in this file.")
                else:
                    known = {att.norm_code(e["emp_code"]) for e in employees(False)}
                    unk = sorted(set(df["emp_code"]) - known)
                    st.success(f"{len(df)} punches found from {df['punch_time'].min()} to {df['punch_time'].max()}.")
                    if unk:
                        st.warning("IDs not in Employees (they will still be saved): " + ", ".join(unk[:30]))
                    if st.button("Import punches", type="primary"):
                        rows = [dict(emp_code=r.emp_code, punch_time=r.punch_time, device="usb-import") for r in df.itertuples()]
                        n = hr_db.insert_many("punches", rows, conflict="emp_code,punch_time")
                        st.success(f"{n} new punches saved. {len(rows) - n} duplicates were skipped.")
    with t4:
        st.caption("Add a missing punch or remove a wrong one.")
        labels = {f"{e['emp_code']} · {e.get('name') or ''}": e for e in emps}
        who = st.selectbox("Employee", list(labels), key="corr_emp") if labels else None
        d = st.date_input("Date", today, max_value=today, format="DD/MM/YYYY", key="corr_day")
        if who:
            code = att.norm_code(labels[who]["emp_code"])
            pun = [p for p in _punches(d, d) if att.norm_code(p["emp_code"]) == code]
            if pun:
                opts = {f"{pd.to_datetime(p['punch_time']):%H:%M:%S} ({p.get('device') or 'machine'})": p["id"] for p in pun}
                rm = st.multiselect("Punches on this day (select to delete)", list(opts))
                if rm and st.button("Delete selected punches"):
                    hr_db.delete("punches", [opts[k] for k in rm]); st.rerun()
            else:
                st.info("No punches on this day.")
            tm = st.time_input("Add punch at", dt.time(9, 0), key="corr_time")
            if st.button("Add manual punch", type="primary"):
                hr_db.insert_many("punches", [dict(emp_code=code, punch_time=f"{d} {tm:%H:%M}:00", device="manual")],
                                  conflict="emp_code,punch_time")
                st.success("Punch added."); st.rerun()

# =============== SETTINGS ===============
def settings_page():
    _title("Attendance settings"); _note()
    s = settings()
    with st.form("set"):
        a, b, c = st.columns(3)
        ss = a.time_input("Shift start", att._t(s["shift_start"])); se = b.time_input("Shift end", att._t(s["shift_end"]))
        grace = c.number_input("Grace period (minutes)", 0, 120, int(s["grace_min"]))
        hd = a.number_input("Half day if worked less than (hours)", 0.0, 12.0, float(s["half_day_hours"]), 0.5)
        ot = b.number_input("Overtime counts after (minutes past shift end)", 0, 240, int(s["ot_min_minutes"]))
        off = c.multiselect("Weekly off", att.WEEKDAYS, [att.WEEKDAYS[i] for i in s["weekly_off"]])
        st.markdown("**Public holidays**")
        hol = pd.DataFrame(s["holidays"] or [], columns=["date", "name"])
        hol["date"] = pd.to_datetime(hol["date"]).dt.date
        ed = st.data_editor(hol, num_rows="dynamic", width="stretch", hide_index=True,
                            column_config={"date": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
                                           "name": st.column_config.TextColumn("Holiday")})
        if st.form_submit_button("Save settings", type="primary", width="stretch"):
            holidays = [{"date": r["date"].isoformat(), "name": r["name"] or "Holiday"} for _, r in ed.dropna(subset=["date"]).iterrows()]
            hr_db.set_setting("attendance", dict(shift_start=f"{ss:%H:%M}", shift_end=f"{se:%H:%M}", grace_min=int(grace),
                              half_day_hours=float(hd), ot_min_minutes=int(ot),
                              weekly_off=[att.WEEKDAYS.index(x) for x in off], holidays=holidays))
            refresh(); st.success("Settings saved.")
    st.caption("These rules are used for every employee unless an employee has their own shift in the Employees page. "
               "The current rules support day shifts only (shift start and end on the same day).")
