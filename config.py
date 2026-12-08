import os
import json
import uuid
from datetime import datetime

PORT = 8765
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DATA_FILE = os.path.join(BASE_DIR, "seros_gravity_db.json")
AUTHOR_EN = "seros shekari"

WELCOME_TEXT = {
    "en": "How can I help you?",
    "fa": "چطور می‌توانم کمکتان کنم؟",
}


def get_system_paths():
    user_home = os.path.expanduser("~")
    desktop = os.path.join(user_home, "Desktop")
    onedrive_desktop = os.path.join(user_home, "OneDrive", "Desktop")
    if os.path.isdir(onedrive_desktop) and not os.path.isdir(desktop):
        desktop = onedrive_desktop
    return user_home, desktop


def make_welcome_message(lang="en"):
    text = WELCOME_TEXT.get(lang, WELCOME_TEXT["en"])
    return {
        "id": str(uuid.uuid4()),
        "time": datetime.now().strftime("%H:%M:%S"),
        "role": "Seros Gravity",
        "kind": "assistant",
        "title": "Seros Gravity",
        "content": text,
        "cmd": "",
    }


def create_fresh_chat_record(db, auto_activate=True):
    lang = db.get("lang", "en")
    ws_id = "chat_" + uuid.uuid4().hex[:8]
    title = "گفت‌وگوی جدید" if lang == "fa" else "New Chat"
    db["workspaces"][ws_id] = {
        "id": ws_id,
        "name": title,
        "is_default": False,
        "is_ephemeral": True,
        "path": "",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ui_messages": [make_welcome_message(lang)],
        "llm_history": [],
    }
    if auto_activate:
        db["active_workspace_id"] = ws_id
    return ws_id


def cleanup_empty_chats(db, keep_id=""):
    to_remove = []
    for w_id, w_obj in db.get("workspaces", {}).items():
        if w_id == keep_id:
            continue
        if not w_obj.get("path") and w_obj.get("is_ephemeral"):
            has_user_msg = any(m.get("kind") == "user" for m in w_obj.get("ui_messages", []))
            if not has_user_msg:
                to_remove.append(w_id)
    for w_id in to_remove:
        del db["workspaces"][w_id]


def load_db():
    default_db = {
        "initialized": False,
        "lang": "en",
        "gemini_key": "",
        "github_token": "",
        "model": "gemini-3.5-flash-lite",
        "full_permission": False,
        "nvda_concise_mode": False,
        "active_workspace_id": "",
        "workspaces": {},
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            default_db.update(loaded)
        except Exception:
            pass

    for old_key in ("general_chat", "default_session"):
        if old_key in default_db.get("workspaces", {}):
            ws_old = default_db["workspaces"].pop(old_key)
            has_user = any(m.get("kind") == "user" for m in ws_old.get("ui_messages", []))
            if has_user:
                ws_old["is_default"] = False
                ws_old["is_ephemeral"] = False
                default_db["workspaces"][ws_old["id"]] = ws_old

    for ws in default_db.get("workspaces", {}).values():
        ws["ui_messages"] = [m for m in ws.get("ui_messages", []) if m.get("kind") != "tool"]
        if not ws.get("ui_messages"):
            ws["ui_messages"] = [make_welcome_message(default_db.get("lang", "en"))]

    if not default_db.get("active_workspace_id") or default_db["active_workspace_id"] not in default_db["workspaces"]:
        create_fresh_chat_record(default_db, auto_activate=True)

    return default_db


def save_db(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def start_fresh_session_on_launch():
    db = load_db()
    cleanup_empty_chats(db)
    create_fresh_chat_record(db, auto_activate=True)
    save_db(db)


def register_or_switch_workspace(db, folder_path, custom_name="", create_if_missing=False):
    raw_clean = os.path.expanduser(folder_path.strip().strip('"'))
    if not raw_clean:
        raise RuntimeError("مسیر پوشه خالی است." if db.get("lang") == "fa" else "Folder path is empty.")

    clean_path = os.path.abspath(raw_clean)
    if not os.path.isdir(clean_path):
        if create_if_missing:
            os.makedirs(clean_path, exist_ok=True)
        else:
            raise RuntimeError("مسیر پوشه روی سیستم وجود ندارد." if db.get("lang") == "fa" else "Folder path does not exist.")

    for w_id, w_obj in db["workspaces"].items():
        if w_obj.get("path") and os.path.abspath(w_obj["path"]).lower() == clean_path.lower():
            if custom_name:
                w_obj["name"] = custom_name
            w_obj["is_ephemeral"] = False
            db["active_workspace_id"] = w_id
            save_db(db)
            return w_id

    ws_id = "ws_" + uuid.uuid4().hex[:8]
    ws_name = custom_name.strip() or os.path.basename(clean_path)
    lang = db.get("lang", "en")
    db["workspaces"][ws_id] = {
        "id": ws_id,
        "name": ws_name,
        "is_default": False,
        "is_ephemeral": False,
        "path": clean_path,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ui_messages": [make_welcome_message(lang)],
        "llm_history": [],
    }
    db["active_workspace_id"] = ws_id
    save_db(db)
    return ws_id
