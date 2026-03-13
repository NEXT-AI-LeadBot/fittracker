"""
Слой работы с данными FitTracker.
Поддерживает два режима:
- remote API проекта
- локальный SQLite fallback
"""
import json
import sqlite3
import uuid
from datetime import date

import httpx

from config import (
    APP_API_BASE_URL,
    APP_AUTH_COOKIE,
    APP_AUTH_HEADER_NAME,
    APP_AUTH_HEADER_VALUE,
    APP_DB,
)


def _api_headers() -> dict:
    headers = {}
    if APP_AUTH_COOKIE:
        headers["Cookie"] = APP_AUTH_COOKIE
    if APP_AUTH_HEADER_NAME and APP_AUTH_HEADER_VALUE:
        headers[APP_AUTH_HEADER_NAME] = APP_AUTH_HEADER_VALUE
    return headers


def _remote_enabled() -> bool:
    return bool(APP_API_BASE_URL)


def _normalize_remote_data(data: dict) -> dict:
    clients_raw = data.get("clients") or []
    clients = clients_raw if isinstance(clients_raw, list) else list((clients_raw or {}).values())
    return {
        "clients": clients,
        "logs": list(data.get("logs") or []),
        "workouts": list(data.get("workouts") or []),
        "measurements": list(data.get("measurements") or data.get("measures") or []),
        "nutrition": list(data.get("nutrition") or []),
        "notes": list(data.get("notes") or []),
    }


def _load_remote_data() -> dict:
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        response = client.get(f"{APP_API_BASE_URL.rstrip('/')}/data", headers=_api_headers())
    response.raise_for_status()
    return _normalize_remote_data(response.json())


def _save_remote_data(data: dict) -> None:
    payload = {
        "clients": data.get("clients") or [],
        "logs": data.get("logs") or [],
        "workouts": data.get("workouts") or [],
        "measurements": data.get("measurements") or [],
        "nutrition": data.get("nutrition") or [],
        "notes": data.get("notes") or [],
    }
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        response = client.post(
            f"{APP_API_BASE_URL.rstrip('/')}/data/sync",
            headers=_api_headers(),
            json=payload,
        )
    response.raise_for_status()


def get_trainer_id_from_db(login: str) -> int | None:
    if _remote_enabled():
        return 1
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT id FROM trainers WHERE login=?", (login,)).fetchone()
    conn.close()
    return row["id"] if row else None


def get_clients(trainer_db_id: int) -> list:
    if _remote_enabled():
        data = _load_remote_data()
        return [
            {"id": c.get("id"), "fname": c.get("fname", ""), "lname": c.get("lname", "")}
            for c in data["clients"]
        ]
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, fname, lname FROM clients WHERE trainer_id=?", (trainer_db_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_client_by_id(client_id: str) -> dict | None:
    if _remote_enabled():
        data = _load_remote_data()
        return next((c for c in data["clients"] if str(c.get("id")) == str(client_id)), None)
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_last_measures(client_id: str) -> dict:
    if _remote_enabled():
        data = _load_remote_data()
        items = [m for m in data["measurements"] if str(m.get("clientId")) == str(client_id)]
        items.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
        return items[0] if items else {}
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM measures WHERE client_id=? ORDER BY date DESC LIMIT 1",
        (client_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else {}


def get_recent_workouts(client_id: str, limit: int = 5) -> list:
    if _remote_enabled():
        data = _load_remote_data()
        items = []
        for w in data["workouts"]:
            if str(w.get("clientId")) == str(client_id):
                items.append(w)
        for w in data["logs"]:
            if str(w.get("clientId")) == str(client_id):
                items.append(w)
        items.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
        return items[:limit]
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM workouts WHERE client_id=? ORDER BY date DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        item = dict(row)
        raw_exercises = item.get("exercises")
        if raw_exercises:
            try:
                item["exercises"] = json.loads(raw_exercises)
            except json.JSONDecodeError:
                item["exercises"] = []
        else:
            item["exercises"] = []
        result.append(item)
    return result


def get_recent_nutrition(client_id: str, limit: int = 5) -> list:
    if _remote_enabled():
        data = _load_remote_data()
        items = [n for n in data["nutrition"] if str(n.get("clientId")) == str(client_id)]
        items.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
        return items[:limit]
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM nutrition WHERE client_id=? ORDER BY date DESC LIMIT ?",
        (client_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_measures(trainer_db_id: int, client_id: str, data: dict) -> str:
    if _remote_enabled():
        remote = _load_remote_data()
        mid = str(uuid.uuid4())
        today = date.today().isoformat()
        remote["measurements"].append({
            "id": mid,
            "clientId": client_id,
            "date": data.get("date", today),
            "weight": data.get("weight"),
            "fat": data.get("fat"),
            "chest": data.get("chest"),
            "waist": data.get("waist"),
            "hips": data.get("hips"),
            "armR": data.get("armR"),
            "armL": data.get("armL"),
            "thighR": data.get("thighR"),
            "thighL": data.get("thighL"),
            "calf": data.get("calf"),
            "notes": data.get("notes", ""),
        })
        _save_remote_data(remote)
        return mid
    conn = sqlite3.connect(APP_DB)
    mid = str(uuid.uuid4())
    today = date.today().isoformat()
    conn.execute(
        """INSERT OR REPLACE INTO measures
        (id,client_id,trainer_id,date,weight,fat,chest,waist,hips,arm_r,arm_l,thigh_r,thigh_l,calf,notes)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            mid, client_id, trainer_db_id,
            data.get("date", today),
            data.get("weight"), data.get("fat"),
            data.get("chest"),  data.get("waist"), data.get("hips"),
            data.get("armR"),   data.get("armL"),
            data.get("thighR"), data.get("thighL"),
            data.get("calf"),   data.get("notes", ""),
        ),
    )
    conn.commit()
    conn.close()
    return mid


def save_workout(trainer_db_id: int, client_id: str, data: dict) -> str:
    if _remote_enabled():
        remote = _load_remote_data()
        wid = str(uuid.uuid4())
        today = date.today().isoformat()
        remote["workouts"].append({
            "id": wid,
            "clientId": client_id,
            "date": data.get("date", today),
            "type": data.get("type", "Силовая"),
            "duration": data.get("duration"),
            "hr": data.get("hr"),
            "feel": data.get("feel"),
            "notes": data.get("notes", ""),
            "exercises": data.get("exercises", []),
        })
        _save_remote_data(remote)
        return wid
    conn = sqlite3.connect(APP_DB)
    wid = str(uuid.uuid4())
    today = date.today().isoformat()
    conn.execute(
        """INSERT OR REPLACE INTO workouts
        (id,client_id,trainer_id,date,type,duration,hr,feel,notes,exercises)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (
            wid, client_id, trainer_db_id,
            data.get("date", today),
            data.get("type", "Силовая"),
            data.get("duration"), data.get("hr"), data.get("feel"),
            data.get("notes", ""),
            json.dumps(data.get("exercises", []), ensure_ascii=False),
        ),
    )
    conn.commit()
    conn.close()
    return wid


def save_nutrition(trainer_db_id: int, client_id: str, data: dict) -> str:
    if _remote_enabled():
        remote = _load_remote_data()
        nid = str(uuid.uuid4())
        today = date.today().isoformat()
        remote["nutrition"].append({
            "id": nid,
            "clientId": client_id,
            "date": data.get("date", today),
            "calFact": data.get("calFact"),
            "calNorm": data.get("calNorm"),
            "prot": data.get("prot"),
            "fat": data.get("fat"),
            "carb": data.get("carb"),
            "water": data.get("water"),
            "correction": data.get("correction", ""),
            "reason": data.get("reason", ""),
        })
        _save_remote_data(remote)
        return nid
    conn = sqlite3.connect(APP_DB)
    nid = str(uuid.uuid4())
    today = date.today().isoformat()
    conn.execute(
        """INSERT OR REPLACE INTO nutrition
        (id,client_id,trainer_id,date,cal_fact,cal_norm,prot,fat,carb,water,correction,reason)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            nid, client_id, trainer_db_id,
            data.get("date", today),
            data.get("calFact"), data.get("calNorm"),
            data.get("prot"),    data.get("fat"),
            data.get("carb"),    data.get("water"),
            data.get("correction", ""), data.get("reason", ""),
        ),
    )
    conn.commit()
    conn.close()
    return nid


def init_db_schema() -> None:
    if _remote_enabled():
        return
    conn = sqlite3.connect(APP_DB)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS trainers (id INTEGER PRIMARY KEY, login TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS clients (id TEXT PRIMARY KEY, trainer_id INTEGER NOT NULL, fname TEXT, lname TEXT, telegram_id INTEGER UNIQUE);
        CREATE TABLE IF NOT EXISTS measures (id TEXT PRIMARY KEY, client_id TEXT, trainer_id INTEGER, date TEXT, weight REAL, fat REAL, chest REAL, waist REAL, hips REAL, arm_r REAL, arm_l REAL, thigh_r REAL, thigh_l REAL, calf REAL, notes TEXT);
        CREATE TABLE IF NOT EXISTS workouts (id TEXT PRIMARY KEY, client_id TEXT, trainer_id INTEGER, date TEXT, type TEXT, duration INTEGER, hr INTEGER, feel TEXT, notes TEXT, exercises TEXT);
        CREATE TABLE IF NOT EXISTS nutrition (id TEXT PRIMARY KEY, client_id TEXT, trainer_id INTEGER, date TEXT, cal_fact INTEGER, cal_norm INTEGER, prot REAL, fat REAL, carb REAL, water REAL, correction TEXT, reason TEXT);
        CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, client_id TEXT NOT NULL, trainer_id INTEGER NOT NULL, remind_at TEXT NOT NULL, text TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0);
    """)
    try:
        conn.execute("ALTER TABLE clients ADD COLUMN telegram_id INTEGER UNIQUE")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


def ensure_client_telegram(telegram_id: int, trainer_id: int = 1) -> str:
    if _remote_enabled():
        return str(telegram_id)
    init_db_schema()
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT id FROM clients WHERE telegram_id=?", (telegram_id,)).fetchone()
    if row:
        conn.close()
        return str(row["id"])
    cid = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO clients (id, trainer_id, fname, lname, telegram_id) VALUES (?,?,?,?,?)",
        (cid, trainer_id, "Telegram", str(telegram_id), telegram_id),
    )
    conn.commit()
    conn.close()
    return cid


def get_client_telegram_id(client_id: str) -> int | None:
    if _remote_enabled():
        return None
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT telegram_id FROM clients WHERE id=?", (client_id,)).fetchone()
    conn.close()
    return row["telegram_id"] if row and row["telegram_id"] else None


def save_reminder(client_id: str, trainer_id: int, remind_at: str, text: str) -> int:
    if _remote_enabled():
        return 0
    init_db_schema()
    conn = sqlite3.connect(APP_DB)
    cur = conn.execute(
        "INSERT INTO reminders (client_id, trainer_id, remind_at, text, sent) VALUES (?,?,?,?,0)",
        (client_id, trainer_id, remind_at, text),
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return rid or 0


def get_pending_reminders() -> list:
    if _remote_enabled():
        return []
    conn = sqlite3.connect(APP_DB)
    conn.row_factory = sqlite3.Row
    from datetime import datetime
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    rows = conn.execute(
        "SELECT id, client_id, trainer_id, remind_at, text FROM reminders WHERE sent=0 AND remind_at <= ?",
        (now,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_reminder_sent(reminder_id: int) -> None:
    if _remote_enabled():
        return
    conn = sqlite3.connect(APP_DB)
    conn.execute("UPDATE reminders SET sent=1 WHERE id=?", (reminder_id,))
    conn.commit()
    conn.close()
