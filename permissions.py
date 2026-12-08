import uuid
import threading
from config import save_db

PERMISSION_LOCK = threading.Lock()
PENDING_PERMISSIONS = {}
LIVE_ACTIVITY = {}


def set_live_status(ws_id, status_text):
    LIVE_ACTIVITY[ws_id] = status_text


def clear_live_status(ws_id):
    LIVE_ACTIVITY.pop(ws_id, None)


def get_live_status(ws_id):
    return LIVE_ACTIVITY.get(ws_id, "")


def get_pending_permission():
    with PERMISSION_LOCK:
        first_item = next(iter(PENDING_PERMISSIONS.values()), None)
        if first_item:
            return {
                "id": first_item["id"],
                "action": first_item["action"],
                "detail": first_item["detail"],
            }
    return None


def resolve_permission(req_id, decision):
    with PERMISSION_LOCK:
        item = PENDING_PERMISSIONS.get(req_id)
        if item:
            item["decision"] = decision
            item["event"].set()


def request_user_permission(db, action_type, detail_text):
    if db.get("full_permission", False):
        return True

    req_id = "perm_" + uuid.uuid4().hex[:8]
    evt = threading.Event()
    with PERMISSION_LOCK:
        PENDING_PERMISSIONS[req_id] = {
            "id": req_id,
            "action": action_type,
            "detail": detail_text,
            "event": evt,
            "decision": "deny",
        }

    answered = evt.wait(timeout=180)
    with PERMISSION_LOCK:
        item = PENDING_PERMISSIONS.pop(req_id, None)

    if not answered or not item:
        return False

    dec = item.get("decision", "deny")
    if dec == "always":
        db["full_permission"] = True
        save_db(db)
        return True
    if dec == "once":
        return True
    return False
