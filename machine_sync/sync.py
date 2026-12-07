"""Bonjour attendance sync: reads punches from the fingerprint machine(s) and sends them to the online database.
Runs once and exits. Windows Task Scheduler starts it every 10 minutes (see README.txt)."""
import json, os, sys, time, logging, datetime as dt
from logging.handlers import RotatingFileHandler
import requests

BASE = os.path.dirname(os.path.abspath(__file__))
log = logging.getLogger("sync"); log.setLevel(logging.INFO)
_h = RotatingFileHandler(os.path.join(BASE, "sync.log"), maxBytes=500_000, backupCount=2, encoding="utf-8")
_h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s")); log.addHandler(_h)
log.addHandler(logging.StreamHandler(sys.stdout))

def norm_code(x):
    s = str(x).strip()
    return (s.lstrip("0") or "0") if s.isdigit() else s

class Online:
    def __init__(self, url, key):
        self.url = url.strip().rstrip("/")
        for tail in ("/rest/v1", "/rest"):
            if self.url.endswith(tail):
                self.url = self.url[: -len(tail)]
        self.h = {"apikey": key.strip(), "Content-Type": "application/json"}
        if not key.strip().startswith("sb_"):
            self.h["Authorization"] = f"Bearer {key.strip()}"

    def insert_new(self, table, rows, conflict):
        """Insert rows, silently skipping ones that already exist."""
        for i in range(0, len(rows), 500):
            r = requests.post(f"{self.url}/rest/v1/{table}", params={"on_conflict": conflict},
                              headers={**self.h, "Prefer": "resolution=ignore-duplicates,return=minimal"},
                              data=json.dumps(rows[i:i + 500]), timeout=60)
            if not r.ok:
                raise RuntimeError(f"{table}: HTTP {r.status_code} {r.text[:200]}")

def read_device(dev):
    from zk import ZK
    zk = ZK(dev["ip"], port=int(dev.get("port", 4370)), timeout=20, password=int(dev.get("password", 0)), ommit_ping=True)
    conn = zk.connect()
    try:
        conn.disable_device()
        users = conn.get_users()
        logs = conn.get_attendance()
    finally:
        try: conn.enable_device()
        except Exception: pass
        conn.disconnect()
    return users, logs

def run(cfg, reader=read_device):
    online = Online(cfg["supabase_url"], cfg["supabase_key"])
    state_file = os.path.join(BASE, "state.json")
    state = json.load(open(state_file)) if os.path.exists(state_file) else {}
    ok = True
    for dev in cfg["devices"]:
        name = dev.get("name") or dev["ip"]
        try:
            users, logs = None, None
            for attempt in range(3):
                try:
                    users, logs = reader(dev); break
                except Exception as e:
                    log.warning("%s: attempt %d failed: %s", name, attempt + 1, e); time.sleep(5)
            if logs is None:
                raise RuntimeError("cannot reach the machine")
            since = dt.datetime.fromisoformat(state[name]) - dt.timedelta(days=2) if name in state else dt.datetime.min
            rows = [{"emp_code": norm_code(a.user_id), "punch_time": a.timestamp.strftime("%Y-%m-%d %H:%M:%S"), "device": name}
                    for a in logs if a.timestamp >= since]
            if cfg.get("import_users", True) and users:
                online.insert_new("employees", [{"emp_code": norm_code(u.user_id), "name": (u.name or "").strip() or f"User {u.user_id}",
                                                 "status": "Active"} for u in users], "emp_code")
            online.insert_new("punches", rows, "emp_code,punch_time")
            if logs:
                state[name] = max(a.timestamp for a in logs).isoformat()
            log.info("%s: OK - %d punches checked, %d users on the machine", name, len(rows), len(users or []))
        except Exception as e:
            ok = False; log.error("%s: FAILED - %s", name, e)
    json.dump(state, open(state_file, "w"))
    return ok

if __name__ == "__main__":
    try:
        cfg = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
    except Exception as e:
        log.error("Cannot read config.json: %s", e); sys.exit(2)
    sys.exit(0 if run(cfg) else 1)
