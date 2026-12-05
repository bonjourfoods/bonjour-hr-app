"""Document history. Uses Supabase (permanent) when configured in Secrets, otherwise a local SQLite file (temporary)."""
import sqlite3, datetime
import requests
import streamlit as st

def _cfg():
    try:
        url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
        for tail in ("/rest/v1", "/rest"):
            if url.endswith(tail):
                url = url[: -len(tail)]
        return url, st.secrets["SUPABASE_KEY"].strip()
    except Exception:
        return None

def is_persistent():
    return _cfg() is not None

# ---------- Supabase (REST) ----------
def _h(key, extra=None):
    h = {"apikey": key, "Content-Type": "application/json"}
    if not key.startswith("sb_"):          # legacy JWT keys also go in the Authorization header
        h["Authorization"] = f"Bearer {key}"
    h.update(extra or {}); return h

def _sb(method, params="", **kw):
    url, key = _cfg()
    r = requests.request(method, f"{url}/rest/v1/documents{params}",
                         headers=_h(key, {"Prefer": "return=representation"}), timeout=20, **kw)
    if not r.ok:
        try:
            j = r.json(); m = j.get("message") or j.get("hint") or j.get("error_description") or str(j)
        except Exception:
            m = r.text[:200]
        raise RuntimeError(f"Database error {r.status_code}: {m}")
    return r.json() if r.text else []

# ---------- SQLite fallback ----------
def _db():
    c = sqlite3.connect("history.db")
    c.execute("""CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT,
                 doc_type TEXT, title TEXT, employee TEXT, language TEXT, body TEXT)""")
    c.row_factory = sqlite3.Row
    return c

# ---------- Public API ----------
def add(doc_type, title, employee, language, body):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    row = dict(created_at=now, doc_type=doc_type, title=title, employee=employee, language=language, body=body)
    if is_persistent():
        return _sb("POST", json=row)[0]["id"]
    with _db() as c:
        cur = c.execute("INSERT INTO documents(created_at,doc_type,title,employee,language,body) VALUES(?,?,?,?,?,?)",
                        tuple(row.values()))
        return cur.lastrowid

def update(doc_id, title, body):
    if is_persistent():
        _sb("PATCH", f"?id=eq.{int(doc_id)}", json={"title": title, "body": body}); return
    with _db() as c:
        c.execute("UPDATE documents SET title=?, body=? WHERE id=?", (title, body, int(doc_id)))

def delete(doc_id):
    if is_persistent():
        _sb("DELETE", f"?id=eq.{int(doc_id)}"); return
    with _db() as c:
        c.execute("DELETE FROM documents WHERE id=?", (int(doc_id),))

def list_docs(search="", limit=200):
    if is_persistent():
        rows = _sb("GET", f"?select=*&order=created_at.desc&limit={limit}")
    else:
        with _db() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM documents ORDER BY id DESC LIMIT ?", (limit,))]
    s = search.strip().lower()
    if s:
        rows = [r for r in rows if s in " ".join(str(r.get(k) or "") for k in ("doc_type", "title", "employee", "body")).lower()]
    return rows

def fmt_time(iso):
    try:
        from zoneinfo import ZoneInfo
        t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return t.astimezone(ZoneInfo("Asia/Karachi")).strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return str(iso)[:16]
