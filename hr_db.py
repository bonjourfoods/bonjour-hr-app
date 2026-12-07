"""Generic data layer for the HR module (Supabase when configured, otherwise a temporary local SQLite file)."""
import sqlite3, json, requests
import storage

SCHEMA = {
    "employees": """CREATE TABLE IF NOT EXISTS employees(id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT,
        emp_code TEXT UNIQUE NOT NULL, name TEXT, cnic TEXT, phone TEXT, department TEXT, designation TEXT,
        joining_date TEXT, salary REAL, shift_start TEXT, shift_end TEXT, status TEXT DEFAULT 'Active')""",
    "punches": """CREATE TABLE IF NOT EXISTS punches(id INTEGER PRIMARY KEY AUTOINCREMENT, emp_code TEXT NOT NULL,
        punch_time TEXT NOT NULL, device TEXT, UNIQUE(emp_code, punch_time))""",
    "hr_settings": "CREATE TABLE IF NOT EXISTS hr_settings(key TEXT PRIMARY KEY, value TEXT)",
}
OPS = {"eq": "=", "gte": ">=", "gt": ">", "lt": "<", "lte": "<="}

def _lite():
    c = sqlite3.connect("history.db"); c.row_factory = sqlite3.Row
    for ddl in SCHEMA.values():
        c.execute(ddl)
    return c

def _req(method, table, params=None, headers=None, **kw):
    url, key = storage._cfg()
    r = requests.request(method, f"{url}/rest/v1/{table}", params=params,
                         headers=storage._h(key, headers), timeout=40, **kw)
    if not r.ok:
        try:
            j = r.json(); m = j.get("message") or j.get("hint") or str(j)
        except Exception:
            m = r.text[:200]
        raise RuntimeError(f"Database error {r.status_code}: {m}")
    return r.json() if r.text else []

def select(table, where=(), order="id.asc", limit=None):
    """where = [(column, 'eq|gte|gt|lt|lte', value)], order = 'column.asc|desc'"""
    if storage.is_persistent():
        out, offset = [], 0
        while True:
            n = 1000 if limit is None else min(1000, limit - len(out))
            params = [("select", "*")] + [(c, f"{op}.{v}") for c, op, v in where]
            params += [("order", order), ("limit", n), ("offset", offset)]
            rows = _req("GET", table, params)
            out += rows; offset += len(rows)
            if len(rows) < n or (limit is not None and len(out) >= limit):
                return out
    col, _, d = order.partition(".")
    sql = f"SELECT * FROM {table}"; args = [v for _, _, v in where]
    if where:
        sql += " WHERE " + " AND ".join(f"{c} {OPS[op]} ?" for c, op, _ in where)
    sql += f" ORDER BY {col} {(d or 'asc').upper()}"
    if limit:
        sql += f" LIMIT {int(limit)}"
    with _lite() as c:
        return [dict(r) for r in c.execute(sql, args)]

def insert_many(table, rows, conflict=None):
    """Insert rows. With `conflict` (e.g. 'emp_code,punch_time') duplicates are skipped. Returns number inserted."""
    if not rows:
        return 0
    if storage.is_persistent():
        n = 0
        for i in range(0, len(rows), 500):
            params = {"on_conflict": conflict} if conflict else None
            pref = ("resolution=ignore-duplicates," if conflict else "") + "return=representation"
            n += len(_req("POST", table, params, {"Prefer": pref}, json=rows[i:i + 500]))
        return n
    cols = list(rows[0].keys()); n = 0
    sql = f"INSERT {'OR IGNORE ' if conflict else ''}INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})"
    with _lite() as c:
        for r in rows:
            try:
                n += c.execute(sql, [r.get(k) for k in cols]).rowcount
            except sqlite3.IntegrityError:
                raise RuntimeError("Database error 409: duplicate key value")
    return n

def update(table, row_id, data):
    if storage.is_persistent():
        _req("PATCH", table, {"id": f"eq.{int(row_id)}"}, {"Prefer": "return=minimal"}, json=data); return
    with _lite() as c:
        c.execute(f"UPDATE {table} SET {','.join(k + '=?' for k in data)} WHERE id=?", [*data.values(), int(row_id)])

def delete(table, ids):
    ids = [int(i) for i in ids]
    if not ids:
        return
    if storage.is_persistent():
        _req("DELETE", table, {"id": f"in.({','.join(map(str, ids))})"}, {"Prefer": "return=minimal"}); return
    with _lite() as c:
        c.execute(f"DELETE FROM {table} WHERE id IN ({','.join('?' * len(ids))})", ids)

def get_setting(key, default=None):
    rows = select("hr_settings", [("key", "eq", key)], order="key.asc")
    if not rows:
        return default
    try:
        return json.loads(rows[0]["value"])
    except Exception:
        return default

def set_setting(key, value):
    row = {"key": key, "value": json.dumps(value)}
    if storage.is_persistent():
        _req("POST", "hr_settings", {"on_conflict": "key"}, {"Prefer": "resolution=merge-duplicates,return=minimal"}, json=[row]); return
    with _lite() as c:
        c.execute("INSERT OR REPLACE INTO hr_settings(key,value) VALUES(?,?)", (row["key"], row["value"]))
