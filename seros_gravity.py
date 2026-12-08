import sys
import os
import json
import uuid
import tempfile
import webbrowser
import subprocess
import threading
import time
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from config import (
    PORT,
    load_db,
    save_db,
    make_welcome_message,
    create_fresh_chat_record,
    cleanup_empty_chats,
    start_fresh_session_on_launch,
    register_or_switch_workspace,
)
from permissions import (
    get_live_status,
    get_pending_permission,
    resolve_permission,
    request_user_permission,
)
from tools import ProjectExecutor, pick_windows_folder
from agent import run_gemini_agent
from ui import HTML_PAGE

APP_PROFILE_DIR = os.path.join(tempfile.gettempdir(), "seros_gravity_browser_profile")


def find_standalone_browser():
    candidates = [
        os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(os.environ.get("LocalAppData", ""), "BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def launch_standalone_window(url, stop_event):
    browser_exe = find_standalone_browser()
    if browser_exe:
        os.makedirs(APP_PROFILE_DIR, exist_ok=True)
        proc = subprocess.Popen([
            browser_exe,
            f"--app={url}",
            f"--user-data-dir={APP_PROFILE_DIR}",
            "--no-proxy-server",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--window-size=1100,760",
        ])

        def watch_window():
            proc.wait()
            stop_event.set()

        threading.Thread(target=watch_window, daemon=True).start()
    else:
        webbrowser.open_new(url)


class StudioRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, data, status=200):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        body = self.rfile.read(length).decode("utf-8")
        return json.loads(body)

    def do_GET(self):
        if self.path == "/":
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/state":
            db = load_db()
            self._send_json(db)
        elif self.path == "/api/live_status":
            db = load_db()
            active_id = db.get("active_workspace_id", "")
            self._send_json({
                "status": get_live_status(active_id),
                "permission": get_pending_permission(),
            })
        else:
            self.send_error(404)

    def do_POST(self):
        db = load_db()
        try:
            payload = self._read_json()

            if self.path == "/api/settings":
                db["initialized"] = True
                new_lang = payload.get("lang", db.get("lang", "en"))
                db["lang"] = new_lang
                db["gemini_key"] = payload.get("gemini_key", "").strip()
                if "github_token" in payload:
                    db["github_token"] = payload.get("github_token", "").strip()
                db["model"] = payload.get("model", "gemini-3.5-flash-lite").strip()
                if "full_permission" in payload:
                    db["full_permission"] = bool(payload.get("full_permission"))
                if "nvda_concise_mode" in payload:
                    db["nvda_concise_mode"] = bool(payload.get("nvda_concise_mode"))
                for ws in db.get("workspaces", {}).values():
                    if len(ws.get("ui_messages", [])) == 1 and ws["ui_messages"][0].get("role") == "Seros Gravity":
                        ws["ui_messages"][0] = make_welcome_message(new_lang)
                save_db(db)
                self._send_json(db)

            elif self.path == "/api/model":
                db["model"] = payload.get("model", "gemini-3.5-flash-lite").strip()
                save_db(db)
                self._send_json(db)

            elif self.path == "/api/browse_folder":
                selected = pick_windows_folder()
                self._send_json({"path": selected})

            elif self.path == "/api/chat_session/create":
                cleanup_empty_chats(db)
                create_fresh_chat_record(db, auto_activate=True)
                save_db(db)
                self._send_json(db)

            elif self.path == "/api/workspace/create":
                folder_path = payload.get("path", "").strip().strip('"')
                ws_name = payload.get("name", "").strip()
                try:
                    cleanup_empty_chats(db)
                    register_or_switch_workspace(db, folder_path, ws_name, create_if_missing=True)
                except Exception as ex:
                    self._send_json({"error": str(ex)}, 400)
                    return
                self._send_json(db)

            elif self.path == "/api/workspace/rename":
                ws_id = payload.get("id", "")
                new_name = payload.get("name", "").strip()
                if ws_id in db["workspaces"] and new_name:
                    db["workspaces"][ws_id]["name"] = new_name
                    save_db(db)
                self._send_json(db)

            elif self.path == "/api/workspace/delete":
                ws_id = payload.get("id", "")
                if ws_id in db["workspaces"]:
                    del db["workspaces"][ws_id]
                    if db["active_workspace_id"] == ws_id:
                        create_fresh_chat_record(db, auto_activate=True)
                    save_db(db)
                self._send_json(db)

            elif self.path == "/api/workspace/switch":
                ws_id = payload.get("id", "")
                if ws_id in db["workspaces"]:
                    cleanup_empty_chats(db, keep_id=ws_id)
                    db["active_workspace_id"] = ws_id
                    save_db(db)
                self._send_json(db)

            elif self.path == "/api/workspace/clear":
                ws_id = payload.get("id") or db["active_workspace_id"]
                if ws_id in db["workspaces"]:
                    lang = db.get("lang", "en")
                    db["workspaces"][ws_id]["ui_messages"] = [make_welcome_message(lang)]
                    db["workspaces"][ws_id]["llm_history"] = []
                    save_db(db)
                self._send_json(db)

            elif self.path == "/api/history/clear_all":
                db["workspaces"] = {}
                create_fresh_chat_record(db, auto_activate=True)
                save_db(db)
                self._send_json(db)

            elif self.path == "/api/permission/respond":
                req_id = payload.get("id", "")
                decision = payload.get("decision", "deny")
                resolve_permission(req_id, decision)
                self._send_json({"ok": True})

            elif self.path == "/api/run_cmd":
                ws_id = db["active_workspace_id"]
                ws = db["workspaces"][ws_id]
                cmd = payload.get("cmd", "").strip()
                if not request_user_permission(db, "Run Command", cmd):
                    self._send_json({"error": "Permission denied."}, 403)
                    return
                exe = ProjectExecutor(ws.get("path", ""), db.get("github_token", ""))
                out = exe.run_command(cmd)
                ws["ui_messages"].append({
                    "id": str(uuid.uuid4()),
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "role": "Seros Gravity",
                    "kind": "assistant",
                    "title": "Seros Gravity",
                    "content": f"```\n{out}\n```",
                    "cmd": "",
                })
                save_db(db)
                self._send_json(db)

            elif self.path == "/api/chat":
                ws_id = db["active_workspace_id"]
                prompt = payload.get("prompt", "").strip()
                run_gemini_agent(db, ws_id, prompt)
                self._send_json(db)

            else:
                self.send_error(404)

        except Exception as e:
            self._send_json({"error": str(e)}, 500)


if __name__ == "__main__":
    start_fresh_session_on_launch()

    server = ThreadingHTTPServer(("127.0.0.1", PORT), StudioRequestHandler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Seros Gravity: {url}")
    stop_event = threading.Event()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    time.sleep(0.25)
    launch_standalone_window(url, stop_event)
    try:
        while not stop_event.is_set():
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
