import os
import json
import uuid
from datetime import datetime
import requests
from config import (
    AUTHOR_EN,
    get_system_paths,
    save_db,
    cleanup_empty_chats,
    create_fresh_chat_record,
    register_or_switch_workspace,
)
from permissions import (
    set_live_status,
    clear_live_status,
    request_user_permission,
)
from tools import (
    ProjectExecutor,
    fast_system_storage_audit,
    fast_search_files_and_text,
    schedule_delayed_action,
    control_radio_system,
    control_audio_and_display,
    get_hardware_and_devices_report,
    manage_apps_and_processes,
    run_system_utility,
)


def get_other_chats_summary(db, exclude_ws_id, target_query=""):
    results = []
    q = (target_query or "").strip().lower()
    for w_id, w_obj in db.get("workspaces", {}).items():
        if w_id == exclude_ws_id or w_obj.get("is_ephemeral"):
            continue
        w_name = w_obj.get("name", "")
        w_path = w_obj.get("path", "")
        msgs = w_obj.get("ui_messages", [])
        text_dump = "\n".join([f"{m.get('role')}: {m.get('content')}" for m in msgs[-10:]])
        if q and (q not in w_name.lower() and q not in w_path.lower() and q not in text_dump.lower()):
            continue
        results.append(f"=== Chat/Project: {w_name} (Path: {w_path or 'None'}) ===\n{text_dump[:3000]}")
    return "\n\n".join(results) if results else "No matching history found in other chats."


def build_smart_llm_context(ws):
    history = ws.get("llm_history", [])
    if len(history) <= 6:
        return history

    older = history[:-6]
    recent = history[-6:]
    user_topics = []
    for item in older:
        if item.get("role") == "user":
            txt = item.get("parts", [{}])[0].get("text", "")
            if not txt.startswith("Tool Result"):
                clean_line = txt.split("\n")[-1].strip()[:120]
                if clean_line:
                    user_topics.append(clean_line)

    summary_text = "Previous user requests in this session: " + " | ".join(user_topics[-6:]) if user_topics else ""
    if summary_text:
        return [{"role": "user", "parts": [{"text": f"[Session Context Summary: {summary_text}]"}]}] + recent
    return recent


def format_api_error_message(status_code, raw_text, model_name, lang="fa"):
    err_detail = raw_text
    retry_info = ""
    try:
        parsed = json.loads(raw_text)
        err_obj = parsed.get("error", {})
        err_detail = err_obj.get("message", raw_text)
        for d in err_obj.get("details", []):
            if "retryDelay" in d:
                retry_info = d["retryDelay"]
    except Exception:
        pass

    if lang == "fa":
        if status_code == 429:
            wait_str = f" (مدت زمان انتظار: {retry_info})" if retry_info else ""
            return f"محدودیت سهمیه برای مدل «{model_name}» فعال شده است{wait_str}. لطفاً مدل دیگری را از فهرست پایین انتخاب کنید یا پس از پایان محدودیت دوباره تلاش نمایید.\n\nجزئیات: {err_detail}"
        if status_code in (403, 404):
            return f"شما به مدل «{model_name}» دسترسی ندارید یا این مدل برای کلید API فعلی فعال نیست. لطفاً مدل دیگری را از فهرست پایین انتخاب کنید.\n\nجزئیات: {err_detail}"
        if status_code == 503:
            return f"سرور مدل «{model_name}» در حال حاضر شلوغ و موقتاً در دسترس نیست. چند لحظه بعد تلاش کنید یا مدل را تغییر دهید.\n\nجزئیات: {err_detail}"
        return f"خطا در ارتباط با مدل «{model_name}» (کد {status_code}):\n{err_detail}"
    else:
        if status_code == 429:
            wait_str = f" (Retry after: {retry_info})" if retry_info else ""
            return f"Rate limit or quota reached for model '{model_name}'{wait_str}. Switch to another model below or try again later.\n\nDetails: {err_detail}"
        if status_code in (403, 404):
            return f"You do not have access to model '{model_name}' or it is unavailable for your API key. Please select another model.\n\nDetails: {err_detail}"
        if status_code == 503:
            return f"Model '{model_name}' is temporarily overloaded and unavailable. Try again shortly or switch models.\n\nDetails: {err_detail}"
        return f"Error from model '{model_name}' (HTTP {status_code}):\n{err_detail}"


def derive_chat_title(prompt_text):
    clean = " ".join(prompt_text.strip().split())
    if len(clean) <= 34:
        return clean
    return clean[:34] + "..."


def run_gemini_agent(db, ws_id, user_prompt):
    ws = db["workspaces"][ws_id]
    api_key = db.get("gemini_key", "").strip()
    gh_token = db.get("github_token", "").strip()
    model = db.get("model", "gemini-3.5-flash-lite").strip()
    ui_lang = db.get("lang", "en")
    nvda_concise = bool(db.get("nvda_concise_mode", False))

    is_first_user_msg = not any(m.get("kind") == "user" for m in ws.get("ui_messages", []))
    if is_first_user_msg and not ws.get("path"):
        ws["name"] = derive_chat_title(user_prompt)
    ws["is_ephemeral"] = False

    ts_now = datetime.now().strftime("%H:%M:%S")
    ws["ui_messages"].append({
        "id": str(uuid.uuid4()),
        "time": ts_now,
        "role": "User",
        "kind": "user",
        "title": "You",
        "content": user_prompt,
        "cmd": "",
    })
    save_db(db)

    if not api_key:
        err_msg = "کلید API جمینای در تنظیمات ثبت نشده است." if ui_lang == "fa" else "Gemini API key is not configured in Settings."
        ws["ui_messages"].append({
            "id": str(uuid.uuid4()),
            "time": datetime.now().strftime("%H:%M:%S"),
            "role": "Seros Gravity",
            "kind": "assistant",
            "title": "Seros Gravity",
            "content": err_msg,
            "cmd": "",
        })
        save_db(db)
        return

    user_home, desktop_dir = get_system_paths()
    set_live_status(ws_id, "در حال تحلیل درخواست..." if ui_lang == "fa" else "Analyzing request...")

    ws["llm_history"].append({
        "role": "user",
        "parts": [{"text": f"[Active Workspace Path: {ws.get('path') or 'NONE'}]\n{user_prompt}"}],
    })

    if len(ws["llm_history"]) > 40:
        ws["llm_history"] = ws["llm_history"][-40:]

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    try:
        for _ in range(6):
            current_ws = db["workspaces"][db["active_workspace_id"]]
            cur_id = current_ws["id"]
            project_path = current_ws.get("path", "").strip()
            has_workspace = bool(project_path and os.path.isdir(project_path))
            executor = ProjectExecutor(project_path, gh_token)

            concise_instruction = ("NVDA CONCISE MODE IS ON: Keep replies very short, plain, without nested bullets or decorative symbols so screen readers read quickly. " if nvda_concise else "")
            sys_prompt = (
                f"{concise_instruction}"
                f"You are Seros Gravity, an autonomous coding and system assistant created by '{AUTHOR_EN}'. "
                f"System Environment: UserHome='{user_home}', Desktop='{desktop_dir}'. "
                f"Current Active Workspace Directory: '{project_path if has_workspace else 'NONE'}'. "
                "BRAND NAME RULE: Always write the product name strictly in English letters as 'Seros Gravity'—NEVER transliterate or translate it into Persian script. "
                "LANGUAGE RULE: Always reply in the exact same language as the user's latest message (if Persian, reply in Persian while keeping 'Seros Gravity' in English; if English, reply in English). "
                "BLUETOOTH RULE: Whenever the user asks to turn Bluetooth on or off, ALWAYS use the built-in 'toggle_bluetooth' action (which works without Administrator privileges) instead of Disable-PnpDevice or shell commands. "
                "HARDWARE & SOFTWARE SUITE RULE: Use dedicated built-in tools instead of raw shell commands whenever possible: 'control_radio' for Wi-Fi/Bluetooth on/off/scan/password (works without Admin), 'control_audio_display' for volume/mute/screen brightness, 'hardware_health' for battery/CPU/RAM/GPU/USB/audio devices, 'manage_apps' for launching apps, viewing top processes, killing frozen apps, or winget search/install/uninstall, 'system_utilities' for clipboard read/write, temp cleanup, lock, sleep, restart, or shutdown. "
                "FAST STORAGE AUDIT RULE: Whenever the user asks about drive space, videos, movies, music, audio, or software across drives, ALWAYS use the built-in 'fast_storage_audit' action instead of slow PowerShell recursive commands. "
                "RESPONSE SUMMARY RULE: Background steps are hidden from the chat log. In your final 'reply', briefly summarize what you checked/did and present complete results or code inside fenced markdown code blocks. "
                "HISTORY RULE: Do NOT read other chats unless the user explicitly asks to check previous chats; when needed, call 'read_other_chats' or 'read_current_full_history'. "
                "DELETE RULE: When the user asks to delete a folder or project directory (such as a folder on Desktop), ALWAYS call delete_file (with path '.' for the active workspace folder) and NEVER claim a folder is locked without running delete_file first. "
                "WORKSPACE RULE: If the user specifies a folder path or mentions a folder on Desktop (e.g. 'پوشه ppt در دسکتاپ' -> Desktop + '\\ppt'), call set_workspace with create_if_missing=true first. "
                "Respond ONLY with a valid JSON object matching one of these exact schemas:\n"
                '{"action": "control_radio", "kind": "wifi|bluetooth", "mode": "on|off|status|scan|password"}\n'
                '{"action": "control_audio_display", "target": "volume|mute|unmute|brightness", "value": 50}\n'
                '{"action": "hardware_health", "section": "all|devices"}\n'
                '{"action": "manage_apps", "mode": "top|launch|kill|winget_search|winget_install|winget_uninstall", "target": "app_or_process_name"}\n'
                '{"action": "system_utilities", "action_name": "clipboard_read|clipboard_write|clean_temp|lock|sleep|restart|shutdown", "text": "", "delay_sec": 0}\n'
                '{"action": "fast_search", "query": "keyword", "search_text": false, "max_results": 25}\n'
                '{"action": "schedule_action", "delay_seconds": 60, "action_kind": "command|sleep|lock|restart|shutdown", "payload": ""}\n'
                '{"action": "fast_storage_audit", "category": "all|video|audio|software", "max_list": 30}\n'
                '{"action": "set_workspace", "path": "full_local_folder_path", "name": "optional_project_name", "create_if_missing": true}\n'
                '{"action": "read_current_full_history", "query": "optional keyword"}\n'
                '{"action": "read_other_chats", "query": "optional keyword or empty string"}\n'
                '{"action": "scan_files"}\n'
                '{"action": "read_file", "path": "relative/path"}\n'
                '{"action": "write_file", "path": "relative/path", "content": "full file content"}\n'
                '{"action": "delete_file", "path": "relative/path"}\n'
                '{"action": "run_command", "command": "quick shell command"}\n'
                '{"action": "publish_github", "repo_name": "repo-name", "description": "SEO description", "topics": ["tag1"], "release_tag": "", "release_file": ""}\n'
                '{"action": "reply", "message": "complete user-facing answer", "suggested_command": ""}'
            )

            smart_contents = build_smart_llm_context(current_ws)
            payload = {
                "systemInstruction": {"parts": [{"text": sys_prompt}]},
                "contents": smart_contents,
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json",
                },
            }
            resp = requests.post(url, json=payload, timeout=60)
            if resp.status_code != 200:
                if current_ws["llm_history"] and current_ws["llm_history"][-1]["role"] == "user":
                    current_ws["llm_history"].pop()
                friendly_err = format_api_error_message(resp.status_code, resp.text, model, ui_lang)
                current_ws["ui_messages"].append({
                    "id": str(uuid.uuid4()),
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "role": "Seros Gravity",
                    "kind": "assistant",
                    "title": "Seros Gravity",
                    "content": friendly_err,
                    "cmd": "",
                })
                save_db(db)
                return

            raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            decision = json.loads(raw_text)
            action = decision.get("action", "reply")

            current_ws["llm_history"].append({
                "role": "model",
                "parts": [{"text": json.dumps(decision, ensure_ascii=False)}],
            })

            if action == "reply":
                msg = decision.get("message", "")
                sug_cmd = decision.get("suggested_command", "")
                current_ws["ui_messages"].append({
                    "id": str(uuid.uuid4()),
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "role": "Seros Gravity",
                    "kind": "assistant",
                    "title": "Seros Gravity",
                    "content": msg,
                    "cmd": sug_cmd,
                })
                save_db(db)
                return

            if action == "control_radio":
                r_kind = decision.get("kind", "bluetooth")
                r_mode = decision.get("mode", "status")
                set_live_status(cur_id, f"در حال کنترل {r_kind} ({r_mode})..." if ui_lang == "fa" else f"Controlling {r_kind} ({r_mode})...")
                if not request_user_permission(db, "Radio Control", f"{r_kind.upper()} -> {r_mode}"):
                    obs = "Permission denied by user."
                else:
                    obs = control_radio_system(kind=r_kind, mode=r_mode)

            elif action == "control_audio_display":
                a_target = decision.get("target", "volume")
                a_val = decision.get("value", 50)
                set_live_status(cur_id, f"در حال تنظیم {a_target}..." if ui_lang == "fa" else f"Adjusting {a_target}...")
                if not request_user_permission(db, "Audio/Display Control", f"{a_target} -> {a_val}"):
                    obs = "Permission denied by user."
                else:
                    obs = control_audio_and_display(target=a_target, value=a_val)

            elif action == "hardware_health":
                sec = decision.get("section", "all")
                set_live_status(cur_id, "در حال بررسی وضعیت سخت‌افزار و دستگاه‌ها..." if ui_lang == "fa" else "Inspecting hardware and devices...")
                obs = get_hardware_and_devices_report(section=sec)

            elif action == "manage_apps":
                m_mode = decision.get("mode", "top")
                m_target = decision.get("target", "")
                set_live_status(cur_id, f"در حال مدیریت برنامه‌ها ({m_mode})..." if ui_lang == "fa" else f"Managing apps ({m_mode})...")
                if m_mode == "top":
                    obs = manage_apps_and_processes(mode=m_mode, target=m_target)
                elif not request_user_permission(db, f"App Manager ({m_mode})", m_target):
                    obs = "Permission denied by user."
                else:
                    obs = manage_apps_and_processes(mode=m_mode, target=m_target)

            elif action == "system_utilities":
                u_act = decision.get("action_name", "clipboard_read")
                u_txt = decision.get("text", "")
                u_delay = decision.get("delay_sec", 0)
                set_live_status(cur_id, f"در حال اجرای ابزار سیستم ({u_act})..." if ui_lang == "fa" else f"Running utility ({u_act})...")
                if u_act in ("clipboard_read",):
                    obs = run_system_utility(action=u_act, text=u_txt, delay_sec=u_delay)
                elif not request_user_permission(db, f"System Utility ({u_act})", u_txt or u_act):
                    obs = "Permission denied by user."
                else:
                    obs = run_system_utility(action=u_act, text=u_txt, delay_sec=u_delay)

            elif action == "fast_storage_audit":
                cat = decision.get("category", "all")
                mlist = int(decision.get("max_list", 30))
                set_live_status(cur_id, "در حال بررسی سریع درایوها و فایل‌ها..." if ui_lang == "fa" else "Scanning drives and media files...")
                obs = fast_system_storage_audit(cat, max_list=mlist)

            elif action == "read_current_full_history":
                set_live_status(cur_id, "در حال بازیابی تاریخچه کامل این گفتگو..." if ui_lang == "fa" else "Reading full session history...")
                q = (decision.get("query", "") or "").lower()
                all_msgs = [
                    f"{m.get('role')}: {m.get('content')}"
                    for m in current_ws.get("ui_messages", [])
                    if not q or q in m.get("content", "").lower()
                ]
                obs = "\n".join(all_msgs[-25:])[:5000] if all_msgs else "No matching messages."

            elif action == "read_other_chats":
                set_live_status(cur_id, "در حال بررسی تاریخچه چت‌های قبلی..." if ui_lang == "fa" else "Checking previous chats...")
                obs = get_other_chats_summary(db, current_ws["id"], decision.get("query", ""))

            elif action == "set_workspace":
                target_dir = decision.get("path", "")
                target_name = decision.get("name", "")
                allow_create = bool(decision.get("create_if_missing", True))
                set_live_status(cur_id, f"در حال تنظیم پوشه پروژه: {target_dir}" if ui_lang == "fa" else f"Setting workspace: {target_dir}")
                if not request_user_permission(db, "Workspace Access", target_dir):
                    obs = "Permission denied by user."
                else:
                    try:
                        old_id = current_ws["id"]
                        new_ws_id = register_or_switch_workspace(db, target_dir, target_name, create_if_missing=allow_create)
                        new_ws = db["workspaces"][new_ws_id]
                        obs = f"Workspace activated: {new_ws['name']} ({new_ws['path']})"
                        if new_ws_id != old_id:
                            cleanup_empty_chats(db, keep_id=new_ws_id)
                            new_ws["ui_messages"].append({
                                "id": str(uuid.uuid4()),
                                "time": datetime.now().strftime("%H:%M:%S"),
                                "role": "User",
                                "kind": "user",
                                "title": "You",
                                "content": user_prompt,
                                "cmd": "",
                            })
                            new_ws["llm_history"].append({
                                "role": "user",
                                "parts": [{"text": f"[Active Workspace Path: {new_ws['path']}]\nThe workspace directory is now active. Immediately execute the user's request now:\n{user_prompt}"}],
                            })
                            save_db(db)
                            continue
                    except Exception as ex:
                        obs = f"Failed to set workspace: {ex}"

            elif action == "scan_files":
                set_live_status(cur_id, "در حال بررسی فایل‌های پروژه..." if ui_lang == "fa" else "Scanning project files...")
                obs = executor.scan_files()

            elif action == "read_file":
                p = decision.get("path", "")
                set_live_status(cur_id, f"در حال خواندن فایل {p}..." if ui_lang == "fa" else f"Reading {p}...")
                obs = executor.read_file(p)

            elif action == "write_file":
                p = decision.get("path", "")
                c = decision.get("content", "")
                set_live_status(cur_id, f"در حال نوشتن فایل {p}..." if ui_lang == "fa" else f"Writing {p}...")
                if not request_user_permission(db, "Write File", os.path.join(project_path, p)):
                    obs = "Permission denied by user."
                else:
                    obs = executor.write_file(p, c)

            elif action == "delete_file":
                p = decision.get("path", "")
                target_full = project_path if (p or "").strip() in ("", ".", "./", ".\\") and project_path else (p or "target")
                set_live_status(cur_id, f"در حال حذف {target_full}..." if ui_lang == "fa" else f"Deleting {target_full}...")
                if not request_user_permission(db, "Delete File/Folder", target_full):
                    obs = "Permission denied by user."
                else:
                    try:
                        obs = executor.delete_file(p)
                    except Exception as del_ex:
                        obs = f"Delete error: {del_ex}"
                    if project_path and not os.path.exists(project_path):
                        old_ws_id = current_ws["id"]
                        create_fresh_chat_record(db, auto_activate=True)
                        if old_ws_id in db["workspaces"]:
                            del db["workspaces"][old_ws_id]
                        save_db(db)
                        current_ws = db["workspaces"][db["active_workspace_id"]]
                        cur_id = current_ws["id"]

            elif action == "run_command":
                cmd = decision.get("command", "")
                set_live_status(cur_id, "در حال اجرای دستور سیستمی..." if ui_lang == "fa" else "Running system command...")
                if not request_user_permission(db, "Run Command", cmd):
                    obs = "Permission denied by user."
                else:
                    obs = executor.run_command(cmd)

            elif action == "publish_github":
                repo_n = decision.get("repo_name", "my-project")
                set_live_status(cur_id, f"در حال انتشار در GitHub: {repo_n}..." if ui_lang == "fa" else f"Publishing to GitHub: {repo_n}...")
                if not request_user_permission(db, "Publish GitHub", repo_n):
                    obs = "Permission denied by user."
                else:
                    obs = executor.publish_github(
                        repo_n,
                        decision.get("description", ""),
                        decision.get("topics", []),
                        decision.get("release_tag", ""),
                        decision.get("release_file", ""),
                    )
            else:
                obs = f"Unknown action: {action}"

            set_live_status(cur_id, "در حال جمع‌بندی نتیجه..." if ui_lang == "fa" else "Summarizing results...")
            current_ws["llm_history"].append({
                "role": "user",
                "parts": [{"text": f"Tool Result ({action}):\n{obs}"}],
            })
            save_db(db)

        current_ws = db["workspaces"][db["active_workspace_id"]]
        timeout_msg = "عملیات در مراحل مجاز به پایان نرسید." if ui_lang == "fa" else "Operation stopped after maximum steps."
        current_ws["ui_messages"].append({
            "id": str(uuid.uuid4()),
            "time": datetime.now().strftime("%H:%M:%S"),
            "role": "Seros Gravity",
            "kind": "assistant",
            "title": "Seros Gravity",
            "content": timeout_msg,
            "cmd": "",
        })
        save_db(db)

    except Exception as ex:
        current_ws = db["workspaces"][db["active_workspace_id"]]
        if current_ws["llm_history"] and current_ws["llm_history"][-1]["role"] == "user":
            current_ws["llm_history"].pop()
        err_prefix = "خطا در اجرای عملیات:" if ui_lang == "fa" else "Operation error:"
        current_ws["ui_messages"].append({
            "id": str(uuid.uuid4()),
            "time": datetime.now().strftime("%H:%M:%S"),
            "role": "Seros Gravity",
            "kind": "assistant",
            "title": "Seros Gravity",
            "content": f"{err_prefix} {ex}",
            "cmd": "",
        })
        save_db(db)
    finally:
        clear_live_status(ws_id)
        clear_live_status(db.get("active_workspace_id", ""))
