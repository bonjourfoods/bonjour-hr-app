"""Attendance rules: turns raw machine punches into daily status, late, overtime and monthly summaries."""
import datetime as dt, io, re
from collections import defaultdict
import pandas as pd

DEFAULTS = {"shift_start": "09:00", "shift_end": "18:00", "grace_min": 15, "half_day_hours": 5.0,
            "ot_min_minutes": 30, "weekly_off": [6], "holidays": []}
PRESENT = {"Present", "Late", "Half Day", "Missing Punch", "Worked on Off Day", "Worked on Holiday"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def norm_code(x):
    s = str(x).strip()
    if s.endswith(".0"):
        s = s[:-2]
    return s.lstrip("0") or "0" if s.isdigit() else s

def load_settings(raw):
    s = dict(DEFAULTS); s.update(raw or {}); return s

def _t(hhmm):
    h, m = str(hhmm).split(":")[:2]; return dt.time(int(h), int(m))

def evaluate(emp, day, times, s, now=None):
    """Returns a dict for one employee-day, or None if the employee had not joined / the day is in the future."""
    jd = emp.get("joining_date")
    if jd and day < pd.to_datetime(jd).date():
        return None
    start = dt.datetime.combine(day, _t(emp.get("shift_start") or s["shift_start"]))
    end = dt.datetime.combine(day, _t(emp.get("shift_end") or s["shift_end"]))
    grace = dt.timedelta(minutes=int(s["grace_min"]))
    hol = next((h["name"] for h in s["holidays"] if h.get("date") == day.isoformat()), None)
    off = day.weekday() in s["weekly_off"]
    r = dict(in_time="", out_time="", hours=0.0, late_min=0, early_min=0, ot_hours=0.0, status="")
    if not times:
        if hol: r["status"] = "Holiday"
        elif off: r["status"] = "Weekly Off"
        elif now and day == now.date() and now < start + grace: r["status"] = "Not Yet In"
        else: r["status"] = "Absent"
        return r
    first, last = times[0], times[-1]
    hours = (last - first).total_seconds() / 3600
    r["in_time"] = first.strftime("%H:%M")
    missing = len(times) == 1 or hours * 60 < 5
    if missing:
        hours = 0.0
    else:
        r["out_time"] = last.strftime("%H:%M")
    r["hours"] = round(hours, 2)
    if hol or off:
        r["status"] = "Worked on Holiday" if hol else "Worked on Off Day"
        r["ot_hours"] = r["hours"]
        return r
    if first > start + grace:
        r["late_min"] = int((first - start).total_seconds() // 60)
    if not missing:
        if last > end and (last - end).total_seconds() / 60 >= int(s["ot_min_minutes"]):
            r["ot_hours"] = round((last - end).total_seconds() / 3600, 2)
        elif last < end:
            r["early_min"] = int((end - last).total_seconds() // 60)
    r["status"] = ("Missing Punch" if missing else "Half Day" if hours < float(s["half_day_hours"])
                   else "Late" if r["late_min"] else "Present")
    return r

def build_report(emps, start, end, punches, s, now=None):
    now = now or dt.datetime.now()
    by = defaultdict(list)
    for p in punches:
        t = pd.to_datetime(p["punch_time"]).to_pydatetime()
        by[(norm_code(p["emp_code"]), t.date())].append(t)
    rows = []
    for e in emps:
        code = norm_code(e["emp_code"])
        for i in range((end - start).days + 1):
            day = start + dt.timedelta(days=i)
            if day > now.date():
                break
            r = evaluate(e, day, sorted(by.get((code, day), [])), s, now)
            if r:
                rows.append({"emp_code": code, "name": e.get("name") or "", "department": e.get("department") or "",
                             "date": day, **r})
    cols = ["emp_code", "name", "department", "date", "in_time", "out_time", "hours", "status",
            "late_min", "early_min", "ot_hours"]
    return pd.DataFrame(rows, columns=cols)

def summarize(df):
    if df.empty:
        return pd.DataFrame()
    d = df.copy(); d["department"] = d["department"].fillna("")
    d["is_present"] = d["status"].isin(PRESENT)
    c = lambda name: (lambda s: int((s == name).sum()))
    out = d.groupby(["emp_code", "name", "department"]).agg(
        Present=("is_present", "sum"), Late=("status", c("Late")), Half_Day=("status", c("Half Day")),
        Absent=("status", c("Absent")), Missing_Punch=("status", c("Missing Punch")),
        Weekly_Off=("status", c("Weekly Off")), Holidays=("status", c("Holiday")),
        Late_Minutes=("late_min", "sum"), OT_Hours=("ot_hours", "sum"), Work_Hours=("hours", "sum")).reset_index()
    out["OT_Hours"] = out["OT_Hours"].round(1); out["Work_Hours"] = out["Work_Hours"].round(1)
    out.columns = [x.replace("_", " ") for x in out.columns]
    return out

# ---------- reading files exported from the machine ----------
def _dt(series, dayfirst):
    a = pd.to_datetime(series, format="ISO8601", errors="coerce")
    if a.isna().any():
        b = pd.to_datetime(series[a.isna()], dayfirst=dayfirst, errors="coerce")
        a = a.fillna(b)
    return a

def parse_punch_file(filename, data, dayfirst=True):
    """Returns DataFrame[emp_code, punch_time(str)] from .dat/.txt (ZKTeco attlog), .csv or .xlsx."""
    fn = filename.lower()
    if fn.endswith((".dat", ".txt")):
        rows = []
        for line in data.decode("utf-8", "ignore").splitlines():
            m = re.match(r"^\s*(\S+)\s+(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)", line)
            if m:
                t = m[3] if len(m[3]) == 8 else m[3] + ":00"
                rows.append((norm_code(m[1]), f"{m[2]} {t}"))
        return pd.DataFrame(rows, columns=["emp_code", "punch_time"])
    df = pd.read_excel(io.BytesIO(data)) if fn.endswith((".xlsx", ".xls")) else \
         pd.read_csv(io.BytesIO(data), sep=None, engine="python")
    nm = {c: re.sub(r"[^a-z]", "", str(c).lower()) for c in df.columns}
    pick = lambda opts: next((c for c, n in nm.items() if n in opts), None)
    idc = pick({"userid", "id", "empid", "employeeid", "enrollno", "enrollnumber", "personid", "badgenumber", "acno", "empcode", "code", "no"})
    dtc = pick({"datetime", "checktime", "punchtime", "timestamp", "attendancetime", "datetimeofpunch"})
    datec, timec = pick({"date"}), pick({"time"})
    if idc is None:
        raise ValueError("Could not find the employee ID column.")
    if dtc is not None:
        ts = _dt(df[dtc].astype(str), dayfirst)
    elif datec is not None and timec is not None:
        ts = _dt(df[datec].astype(str).str.slice(0, 10) + " " + df[timec].astype(str), dayfirst)
    elif timec is not None:
        ts = _dt(df[timec].astype(str), dayfirst)
    else:
        raise ValueError("Could not find the date/time column.")
    out = pd.DataFrame({"emp_code": df[idc].map(norm_code), "punch_time": ts}).dropna()
    out["punch_time"] = out["punch_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out.drop_duplicates()

def to_excel(sheets):
    bio = io.BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as w:
        for name, d in sheets.items():
            d.to_excel(w, sheet_name=name[:30], index=False)
            ws = w.sheets[name[:30]]
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(40, max(10, max(len(str(c.value or "")) for c in col) + 2))
    return bio.getvalue()
