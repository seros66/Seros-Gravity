HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Seros Gravity</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #1e293b;
    --card: #263349;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-dark: #0284c7;
    --danger: #991b1b;
    --user-bg: #1e3a5f;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: Tahoma, Segoe UI, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    overflow: hidden;
  }
  .hidden { display: none !important; }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }
  #setup-screen {
    height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }
  .setup-card {
    width: 100%;
    max-width: 440px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  #app-shell {
    display: flex;
    height: 100vh;
    width: 100vw;
  }
  aside {
    width: 280px;
    background: var(--panel);
    border-inline-end: 1px solid var(--border);
    padding: 14px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  main {
    flex: 1;
    display: flex;
    flex-direction: column;
    height: 100vh;
  }
  h1 { font-size: 1.2rem; margin: 0; color: var(--accent); direction: ltr; }
  h2 { font-size: 0.95rem; margin: 0 0 8px 0; color: #e2e8f0; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
  label { display: block; font-size: 0.85rem; margin-bottom: 4px; color: var(--muted); }
  input, select, textarea {
    width: 100%;
    padding: 8px 10px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: #0f172a;
    color: var(--text);
    font-family: inherit;
    font-size: 0.9rem;
  }
  input:focus, select:focus, textarea:focus, button:focus, a:focus {
    outline: 3px solid var(--accent);
    outline-offset: 1px;
  }
  button {
    cursor: pointer;
    padding: 8px 12px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--text);
    font-family: inherit;
    font-size: 0.88rem;
  }
  button.primary {
    background: var(--accent-dark);
    border-color: var(--accent);
    font-weight: bold;
  }
  button.danger {
    background: var(--danger);
    border-color: #f87171;
  }
  button.small { padding: 4px 9px; font-size: 0.8rem; }
  .ws-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 8px; }
  .ws-item {
    padding: 8px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: #0f172a;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .ws-item.active { border-color: var(--accent); background: #162a45; }
  .ws-link {
    color: var(--text);
    text-decoration: none;
    font-weight: bold;
    font-size: 0.92rem;
    display: block;
    padding: 2px 0;
  }
  .ws-item.active .ws-link { color: var(--accent); }
  .ws-menu {
    padding: 4px 8px;
    font-size: 0.82rem;
    background: var(--card);
  }
  .ws-path { font-size: 0.78rem; color: var(--muted); direction: ltr; text-align: left; word-break: break-all; }
  header.topbar {
    padding: 12px 18px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
  }
  #stream {
    flex: 1;
    overflow-y: auto;
    padding: 18px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  article.msg {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 15px;
  }
  article.msg.user { background: var(--user-bg); border-color: #2b588f; }
  .msg-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    gap: 8px;
  }
  .msg-head h3 { margin: 0; font-size: 0.95rem; color: var(--accent); }
  .msg-actions { display: flex; gap: 6px; }
  .msg-content {
    display: flex;
    flex-direction: column;
    gap: 10px;
    font-size: 0.92rem;
    line-height: 1.6;
  }
  .msg-text {
    white-space: pre-wrap;
    word-wrap: break-word;
  }
  .code-block-wrap {
    border: 1px solid var(--border);
    border-radius: 6px;
    background: #0b1120;
    overflow: hidden;
    direction: ltr;
    text-align: left;
  }
  .code-block-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 10px;
    background: #131c31;
    border-bottom: 1px solid var(--border);
    font-size: 0.78rem;
    color: var(--muted);
  }
  pre.code-body {
    margin: 0;
    padding: 10px 12px;
    overflow-x: auto;
    font-family: Consolas, monospace;
    font-size: 0.88rem;
    line-height: 1.5;
    color: #e2e8f0;
  }
  footer.composer {
    padding: 12px 18px;
    background: var(--panel);
    border-top: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .composer-row { display: flex; gap: 10px; align-items: flex-end; }
  .composer-row textarea { flex: 1; min-height: 64px; resize: vertical; }
  .composer-bottom {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .bottom-model-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .bottom-model-wrap select {
    width: auto;
    min-width: 195px;
    padding: 5px 10px;
    font-size: 0.84rem;
  }
  #status-live { font-size: 0.85rem; color: var(--accent); min-height: 1.2em; }
  dialog {
    background: var(--panel);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px;
    width: 90%;
    max-width: 440px;
  }
  dialog::backdrop { background: rgba(0, 0, 0, 0.7); }
  .modal-body { display: flex; flex-direction: column; gap: 12px; }
  .modal-actions { display: flex; gap: 8px; justify-content: flex-end; margin-top: 8px; flex-wrap: wrap; }
  .path-picker-row { display: flex; gap: 6px; }
  .checkbox-row { display: flex; align-items: center; gap: 8px; }
  .checkbox-row input { width: auto; }
</style>
</head>
<body>

<div id="sr-reply-announcer" class="sr-only" aria-live="assertive" aria-atomic="true"></div>

<section id="setup-screen" class="hidden" aria-labelledby="setup-title">
  <div class="setup-card">
    <h1 id="setup-title">Seros Gravity</h1>
    <div>
      <label id="lbl-init-lang" for="init-lang">Language:</label>
      <select id="init-lang" onchange="onSetupLangChange()">
        <option value="en" selected>English</option>
        <option value="fa">فارسی</option>
      </select>
    </div>
    <div>
      <label id="lbl-init-gemini" for="init-gemini">Gemini API Key:</label>
      <input id="init-gemini" type="password" dir="ltr">
    </div>
    <button id="btn-init-submit" type="button" class="primary" onclick="completeInitialSetup()">Continue</button>
    <div id="setup-err" role="alert" style="color:#f87171; font-size:0.85rem;"></div>
  </div>
</section>

<div id="app-shell" class="hidden">
  <aside id="sidebar-el">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h1>Seros Gravity</h1>
      <button id="btn-settings" type="button" class="small" onclick="openSettingsModal()"></button>
    </div>

    <div style="display:flex; gap:6px;">
      <button id="btn-new-chat" type="button" style="flex:1;" onclick="createNewChatSession()"></button>
      <button id="btn-open-new-proj" type="button" class="primary" style="flex:1;" onclick="openNewProjectModal()"></button>
    </div>

    <section id="history-section" aria-labelledby="sec-history">
      <h2 id="sec-history"></h2>
      <ul id="ws-list" class="ws-list"></ul>
    </section>
  </aside>

  <main>
    <header class="topbar">
      <div>
        <strong id="active-ws-title"></strong>
        <div id="active-ws-path" class="ws-path"></div>
      </div>
    </header>

    <section id="stream"></section>

    <footer class="composer">
      <div class="composer-row">
        <label id="lbl-prompt" for="prompt-box" style="position:absolute; left:-9999px;"></label>
        <textarea id="prompt-box"></textarea>
        <button id="btn-send" type="button" class="primary" onclick="sendPrompt()"></button>
      </div>
      <div class="composer-bottom">
        <div class="bottom-model-wrap">
          <label id="lbl-bottom-model" for="bottom-model" style="margin:0;"></label>
          <select id="bottom-model" dir="ltr" onchange="onQuickModelChange()">
            <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite</option>
            <option value="gemini-flash-latest">gemini-flash-latest</option>
            <option value="gemini-pro-latest">gemini-pro-latest</option>
          </select>
        </div>
        <div id="status-live" role="status" aria-live="polite"></div>
      </div>
    </footer>
  </main>
</div>

<dialog id="new-project-modal" aria-labelledby="proj-modal-title">
  <div class="modal-body">
    <h2 id="proj-modal-title"></h2>
    <div>
      <label id="lbl-ws-name" for="new-ws-name"></label>
      <input id="new-ws-name" type="text">
    </div>
    <div>
      <label id="lbl-ws-path" for="new-ws-path"></label>
      <div class="path-picker-row">
        <input id="new-ws-path" type="text" dir="ltr">
        <button id="btn-browse-folder" type="button" onclick="browseProjectFolder()"></button>
      </div>
    </div>
    <div id="proj-modal-err" role="alert" style="color:#f87171; font-size:0.85rem;"></div>
    <div class="modal-actions">
      <button id="btn-proj-cancel" type="button" onclick="closeNewProjectModal()"></button>
      <button id="btn-add-ws" type="button" class="primary" onclick="createWorkspace()"></button>
    </div>
  </div>
</dialog>

<dialog id="rename-modal" aria-labelledby="rename-modal-title">
  <div class="modal-body">
    <h2 id="rename-modal-title"></h2>
    <div>
      <label id="lbl-rename-input" for="rename-input"></label>
      <input id="rename-input" type="text">
    </div>
    <div class="modal-actions">
      <button id="btn-rename-cancel" type="button" onclick="closeRenameModal()"></button>
      <button id="btn-rename-save" type="button" class="primary" onclick="submitRenameWorkspace()"></button>
    </div>
  </div>
</dialog>

<dialog id="permission-modal" aria-labelledby="perm-modal-title">
  <div class="modal-body">
    <h2 id="perm-modal-title"></h2>
    <div id="perm-action-type" style="font-weight:bold; color:var(--accent);"></div>
    <pre id="perm-action-detail" class="code-body" style="background:#0b1120; border-radius:6px; border:1px solid var(--border);"></pre>
    <div class="modal-actions">
      <button id="btn-perm-deny" type="button" onclick="answerPermission('deny')"></button>
      <button id="btn-perm-once" type="button" onclick="answerPermission('once')"></button>
      <button id="btn-perm-always" type="button" class="primary" onclick="answerPermission('always')"></button>
    </div>
  </div>
</dialog>

<dialog id="settings-modal" aria-labelledby="modal-title">
  <div class="modal-body">
    <h2 id="modal-title"></h2>
    <div>
      <label id="lbl-cfg-lang" for="cfg-lang"></label>
      <select id="cfg-lang">
        <option value="en">English</option>
        <option value="fa">فارسی</option>
      </select>
    </div>
    <div>
      <label id="lbl-cfg-gemini" for="cfg-gemini"></label>
      <input id="cfg-gemini" type="password" dir="ltr">
    </div>
    <div>
      <label id="lbl-cfg-gh" for="cfg-gh"></label>
      <input id="cfg-gh" type="password" dir="ltr">
    </div>
    <div>
      <label id="lbl-cfg-model" for="cfg-model"></label>
      <select id="cfg-model" dir="ltr">
        <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite</option>
        <option value="gemini-flash-latest">gemini-flash-latest</option>
        <option value="gemini-pro-latest">gemini-pro-latest</option>
      </select>
    </div>
    <div class="checkbox-row">
      <input id="cfg-full-perm" type="checkbox">
      <label id="lbl-cfg-perm" for="cfg-full-perm" style="margin:0;"></label>
    </div>
    <div class="checkbox-row">
      <input id="cfg-nvda-concise" type="checkbox">
      <label id="lbl-cfg-nvda" for="cfg-nvda-concise" style="margin:0;"></label>
    </div>
    <div style="border-top:1px solid var(--border); padding-top:10px;">
      <button id="btn-clear-all-data" type="button" class="danger" style="width:100%;" onclick="clearAllHistoryData()"></button>
    </div>
    <div class="modal-actions">
      <button id="btn-cfg-cancel" type="button" onclick="closeSettingsModal()"></button>
      <button id="btn-cfg-save" type="button" class="primary" onclick="saveSettings()"></button>
    </div>
  </div>
</dialog>

<script>
const I18N = {
  fa: {
    dir: 'rtl',
    initLang: 'زبان برنامه / Language:',
    initGemini: 'کلید API جمینای:',
    initSubmit: 'ثبت و ورود',
    initErr: 'وارد کردن کلید API جمینای الزامی است.',
    settings: 'تنظیمات',
    historyHeading: 'تاریخچه چت‌ها و پروژه‌های قبلی',
    defaultSession: 'گفت‌وگوی جدید',
    newChat: 'چت جدید',
    newProject: 'پروژه جدید',
    projName: 'نام پروژه:',
    projPath: 'مسیر پوشه:',
    browse: 'انتخاب...',
    addProj: 'ثبت پروژه',
    clearAllData: 'پاک کردن همه داده‌ها و تاریخچه‌ها',
    promptLabel: 'پیام',
    send: 'ارسال',
    userHeading: 'شما',
    assistantHeading: 'Seros Gravity',
    copy: 'کپی',
    copyCode: 'کپی کد',
    copied: 'کپی شد.',
    run: 'اجرا',
    running: 'در حال اجرا...',
    done: 'انجام شد.',
    processing: 'در حال پردازش...',
    connErr: 'خطا در ارتباط.',
    saved: 'ذخیره شد.',
    pathReq: 'مسیر پوشه را وارد کنید.',
    cfgTitle: 'تنظیمات',
    cfgLang: 'زبان برنامه:',
    cfgGemini: 'کلید API جمینای:',
    cfgGh: 'توکن گیت‌هاب:',
    cfgModel: 'مدل:',
    cfgPerm: 'مجوز کامل برای تمام عملیات فایل و سیستم (بدون پرسش مجدد)',
    cfgNvda: 'حالت فوق‌خلاصه ویژه صفحه‌خوان NVDA',
    bottomModel: 'مدل:',
    cancel: 'انصراف',
    save: 'ذخیره',
    streamLabel: 'گفتگو',
    sidebarLabel: 'نوار کناری',
    menuPlaceholder: 'عملیات...',
    menuRename: 'ویرایش عنوان',
    menuScan: 'بررسی فایل‌های پروژه',
    menuClear: 'پاک کردن پیام‌ها',
    menuDelete: 'حذف',
    renameTitle: 'ویرایش عنوان',
    renameLabel: 'عنوان جدید:',
    permTitle: 'درخواست مجوز اجرا',
    permDeny: 'رد کردن',
    permOnce: 'فقط همین یک بار',
    permAlways: 'مجوز برای همیشه'
  },
  en: {
    dir: 'ltr',
    initLang: 'Language:',
    initGemini: 'Gemini API Key:',
    initSubmit: 'Continue',
    initErr: 'Gemini API key is required.',
    settings: 'Settings',
    historyHeading: 'Previous Chats & Projects',
    defaultSession: 'New Chat',
    newChat: 'New Chat',
    newProject: 'New Project',
    projName: 'Project Name:',
    projPath: 'Folder Path:',
    browse: 'Browse...',
    addProj: 'Add Project',
    clearAllData: 'Clear All Data & History',
    promptLabel: 'Message',
    send: 'Send',
    userHeading: 'You',
    assistantHeading: 'Seros Gravity',
    copy: 'Copy',
    copyCode: 'Copy Code',
    copied: 'Copied.',
    run: 'Run',
    running: 'Running...',
    done: 'Done.',
    processing: 'Processing...',
    connErr: 'Connection error.',
    saved: 'Saved.',
    pathReq: 'Folder path is required.',
    cfgTitle: 'Settings',
    cfgLang: 'Language:',
    cfgGemini: 'Gemini API Key:',
    cfgGh: 'GitHub Token:',
    cfgModel: 'Model:',
    cfgPerm: 'Grant full permission for all file and system actions',
    cfgNvda: 'Concise mode optimized for NVDA screen reader',
    bottomModel: 'Model:',
    cancel: 'Cancel',
    save: 'Save',
    streamLabel: 'Conversation',
    sidebarLabel: 'Sidebar',
    menuPlaceholder: 'Actions...',
    menuRename: 'Rename',
    menuScan: 'Scan Project Files',
    menuClear: 'Clear Messages',
    menuDelete: 'Delete',
    renameTitle: 'Rename',
    renameLabel: 'New Title:',
    permTitle: 'Permission Required',
    permDeny: 'Deny',
    permOnce: 'Allow Once',
    permAlways: 'Allow Always'
  }
};

let state = null;
let renameTargetId = null;
let activePermissionId = null;
let pollTimer = null;

function t() {
  const lang = (state && state.lang) ? state.lang : document.getElementById('init-lang').value;
  return I18N[lang] || I18N.en;
}

function applyLocale(lang) {
  const dict = I18N[lang] || I18N.en;
  document.documentElement.lang = lang;
  document.documentElement.dir = dict.dir;

  document.getElementById('lbl-init-lang').textContent = dict.initLang;
  document.getElementById('lbl-init-gemini').textContent = dict.initGemini;
  document.getElementById('btn-init-submit').textContent = dict.initSubmit;

  document.getElementById('btn-settings').textContent = dict.settings;
  document.getElementById('btn-new-chat').textContent = dict.newChat;
  document.getElementById('btn-open-new-proj').textContent = dict.newProject;
  document.getElementById('sec-history').textContent = dict.historyHeading;

  document.getElementById('proj-modal-title').textContent = dict.newProject;
  document.getElementById('lbl-ws-name').textContent = dict.projName;
  document.getElementById('lbl-ws-path').textContent = dict.projPath;
  document.getElementById('btn-browse-folder').textContent = dict.browse;
  document.getElementById('btn-proj-cancel').textContent = dict.cancel;
  document.getElementById('btn-add-ws').textContent = dict.addProj;

  document.getElementById('lbl-bottom-model').textContent = dict.bottomModel;
  document.getElementById('lbl-prompt').textContent = dict.promptLabel;
  document.getElementById('btn-send').textContent = dict.send;
  document.getElementById('stream').setAttribute('aria-label', dict.streamLabel);
  document.getElementById('sidebar-el').setAttribute('aria-label', dict.sidebarLabel);

  document.getElementById('modal-title').textContent = dict.cfgTitle;
  document.getElementById('lbl-cfg-lang').textContent = dict.cfgLang;
  document.getElementById('lbl-cfg-gemini').textContent = dict.cfgGemini;
  document.getElementById('lbl-cfg-gh').textContent = dict.cfgGh;
  document.getElementById('lbl-cfg-model').textContent = dict.cfgModel;
  document.getElementById('lbl-cfg-perm').textContent = dict.cfgPerm;
  document.getElementById('lbl-cfg-nvda').textContent = dict.cfgNvda;
  document.getElementById('btn-clear-all-data').textContent = dict.clearAllData;
  document.getElementById('btn-cfg-cancel').textContent = dict.cancel;
  document.getElementById('btn-cfg-save').textContent = dict.save;

  document.getElementById('rename-modal-title').textContent = dict.renameTitle;
  document.getElementById('lbl-rename-input').textContent = dict.renameLabel;
  document.getElementById('btn-rename-cancel').textContent = dict.cancel;
  document.getElementById('btn-rename-save').textContent = dict.save;

  document.getElementById('perm-modal-title').textContent = dict.permTitle;
  document.getElementById('btn-perm-deny').textContent = dict.permDeny;
  document.getElementById('btn-perm-once').textContent = dict.permOnce;
  document.getElementById('btn-perm-always').textContent = dict.permAlways;
}

function onSetupLangChange() {
  const lang = document.getElementById('init-lang').value;
  applyLocale(lang);
}

async function api(path, payload = null) {
  const opts = payload ? {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  } : { method: 'GET' };
  const res = await fetch(path, opts);
  return await res.json();
}

function setStatus(text) {
  const el = document.getElementById('status-live');
  if (el.textContent !== text) {
    el.textContent = text;
  }
}

function announceReplyToScreenReader(replyText) {
  const announcer = document.getElementById('sr-reply-announcer');
  if (!announcer) return;
  const plain = replyText.replace(/```[\s\S]*?```/g, ' [Code Block] ').replace(/[#*`]/g, '').trim();
  announcer.textContent = '';
  setTimeout(() => {
    announcer.textContent = plain;
  }, 60);
}

function renderMessageContent(container, rawText, dict) {
  const regex = /```([a-zA-Z0-9_+-]*)\n?([\s\S]*?)```/g;
  let lastIndex = 0;
  let match;

  while ((match = regex.exec(rawText)) !== null) {
    const before = rawText.slice(lastIndex, match.index).trim();
    if (before) {
      const p = document.createElement('div');
      p.className = 'msg-text';
      p.textContent = before;
      container.appendChild(p);
    }

    const codeLang = match[1] || 'code';
    const codeBody = match[2];

    const wrap = document.createElement('div');
    wrap.className = 'code-block-wrap';

    const cHead = document.createElement('div');
    cHead.className = 'code-block-head';

    const spanLang = document.createElement('span');
    spanLang.textContent = codeLang;
    cHead.appendChild(spanLang);

    const btnCopyCode = document.createElement('button');
    btnCopyCode.type = 'button';
    btnCopyCode.className = 'small';
    btnCopyCode.textContent = dict.copyCode;
    btnCopyCode.onclick = async () => {
      await navigator.clipboard.writeText(codeBody);
      setStatus(dict.copied);
    };
    cHead.appendChild(btnCopyCode);

    const pre = document.createElement('pre');
    pre.className = 'code-body';
    const codeEl = document.createElement('code');
    codeEl.textContent = codeBody;
    pre.appendChild(codeEl);

    wrap.appendChild(cHead);
    wrap.appendChild(pre);
    container.appendChild(wrap);

    lastIndex = regex.lastIndex;
  }

  const remaining = rawText.slice(lastIndex).trim();
  if (remaining) {
    const p = document.createElement('div');
    p.className = 'msg-text';
    p.textContent = remaining;
    container.appendChild(p);
  }
}

function renderState(announceLatest = false) {
  if (!state) return;
  const lang = state.lang || 'en';
  applyLocale(lang);
  const dict = I18N[lang];

  const setupScreen = document.getElementById('setup-screen');
  const appShell = document.getElementById('app-shell');

  if (!state.initialized || !state.gemini_key) {
    setupScreen.classList.remove('hidden');
    appShell.classList.add('hidden');
    document.getElementById('init-lang').value = lang;
    document.getElementById('init-lang').focus();
    return;
  }

  setupScreen.classList.add('hidden');
  appShell.classList.remove('hidden');

  document.getElementById('bottom-model').value = state.model || 'gemini-3.5-flash-lite';

  const activeId = state.active_workspace_id;
  const activeWs = state.workspaces[activeId];
  const hasUserStartedChat = (activeWs.ui_messages || []).some(m => m.kind === 'user');
  const isLandingScreen = !activeWs.path && !hasUserStartedChat;

  const historySection = document.getElementById('history-section');
  const wsList = document.getElementById('ws-list');
  wsList.innerHTML = '';

  const savedItems = Object.values(state.workspaces).filter(ws => {
    if (ws.is_ephemeral) return false;
    const hasMsgs = (ws.ui_messages || []).some(m => m.kind === 'user');
    return Boolean(ws.path) || hasMsgs;
  });

  if (isLandingScreen && savedItems.length > 0) {
    historySection.classList.remove('hidden');
    savedItems.forEach(ws => {
      const li = document.createElement('li');
      li.className = 'ws-item' + (ws.id === activeId ? ' active' : '');

      const titleText = ws.name || dict.defaultSession;

      const link = document.createElement('a');
      link.href = '#';
      link.className = 'ws-link';
      link.textContent = titleText;
      link.onclick = (e) => {
        e.preventDefault();
        switchWorkspace(ws.id);
      };
      li.appendChild(link);

      const sel = document.createElement('select');
      sel.className = 'ws-menu';
      sel.setAttribute('aria-label', titleText + ' - ' + dict.menuPlaceholder);

      const optDefault = document.createElement('option');
      optDefault.value = '';
      optDefault.textContent = dict.menuPlaceholder;
      sel.appendChild(optDefault);

      const optRename = document.createElement('option');
      optRename.value = 'rename';
      optRename.textContent = dict.menuRename;
      sel.appendChild(optRename);

      if (ws.path) {
        const optScan = document.createElement('option');
        optScan.value = 'scan';
        optScan.textContent = dict.menuScan;
        sel.appendChild(optScan);
      }

      const optClear = document.createElement('option');
      optClear.value = 'clear';
      optClear.textContent = dict.menuClear;
      sel.appendChild(optClear);

      const optDel = document.createElement('option');
      optDel.value = 'delete';
      optDel.textContent = dict.menuDelete;
      sel.appendChild(optDel);

      sel.onchange = () => {
        const act = sel.value;
        sel.value = '';
        handleWorkspaceMenuAction(ws.id, titleText, act);
      };
      li.appendChild(sel);

      wsList.appendChild(li);
    });
  } else {
    historySection.classList.add('hidden');
  }

  const activeTitle = (!activeWs.path && !hasUserStartedChat) ? dict.defaultSession : activeWs.name;
  document.getElementById('active-ws-title').textContent = activeTitle;
  document.getElementById('active-ws-path').textContent = activeWs.path || '';

  const stream = document.getElementById('stream');
  stream.innerHTML = '';
  const visibleMsgs = (activeWs.ui_messages || []).filter(m => m.kind !== 'tool');

  visibleMsgs.forEach(m => {
    const art = document.createElement('article');
    art.className = 'msg ' + (m.kind || 'assistant');

    const head = document.createElement('div');
    head.className = 'msg-head';

    const h3 = document.createElement('h3');
    if (m.kind === 'user') {
      h3.textContent = `${dict.userHeading} (${m.time})`;
    } else {
      h3.textContent = `${dict.assistantHeading} (${m.time})`;
    }
    head.appendChild(h3);

    const actions = document.createElement('div');
    actions.className = 'msg-actions';

    const btnCopy = document.createElement('button');
    btnCopy.type = 'button';
    btnCopy.className = 'small';
    btnCopy.textContent = dict.copy;
    btnCopy.onclick = async () => {
      await navigator.clipboard.writeText(m.content);
      setStatus(dict.copied);
    };
    actions.appendChild(btnCopy);

    if (m.cmd) {
      const btnRun = document.createElement('button');
      btnRun.type = 'button';
      btnRun.className = 'small primary';
      btnRun.textContent = dict.run + ': ' + m.cmd;
      btnRun.onclick = () => runDirectCommand(m.cmd);
      actions.appendChild(btnRun);
    }

    head.appendChild(actions);
    art.appendChild(head);

    const bodyDiv = document.createElement('div');
    bodyDiv.className = 'msg-content';
    renderMessageContent(bodyDiv, m.content || '', dict);
    art.appendChild(bodyDiv);

    stream.appendChild(art);
  });

  stream.scrollTop = stream.scrollHeight;

  if (announceLatest && visibleMsgs.length > 0) {
    const lastMsg = visibleMsgs[visibleMsgs.length - 1];
    if (lastMsg.kind === 'assistant' && lastMsg.content) {
      announceReplyToScreenReader(lastMsg.content);
    }
  }
}

async function handleWorkspaceMenuAction(wsId, currentName, act) {
  if (!act) return;
  if (act === 'rename') {
    renameTargetId = wsId;
    document.getElementById('rename-input').value = currentName;
    document.getElementById('rename-modal').showModal();
    document.getElementById('rename-input').focus();
  } else if (act === 'delete') {
    state = await api('/api/workspace/delete', { id: wsId });
    renderState(false);
    setStatus(t().done);
  } else if (act === 'clear') {
    state = await api('/api/workspace/clear', { id: wsId });
    renderState(false);
    setStatus(t().done);
  } else if (act === 'scan') {
    await switchWorkspace(wsId);
    const box = document.getElementById('prompt-box');
    box.value = state.lang === 'fa' ? 'فایل‌های این پروژه را بررسی کن' : 'Scan project files';
    sendPrompt();
  }
}

function closeRenameModal() {
  document.getElementById('rename-modal').close();
  renameTargetId = null;
}

async function submitRenameWorkspace() {
  const newName = document.getElementById('rename-input').value.trim();
  if (!newName || !renameTargetId) return;
  state = await api('/api/workspace/rename', { id: renameTargetId, name: newName });
  closeRenameModal();
  renderState(false);
  setStatus(t().saved);
}

async function loadInitial() {
  state = await api('/api/state');
  renderState(false);
}

async function completeInitialSetup() {
  const lang = document.getElementById('init-lang').value;
  const gKey = document.getElementById('init-gemini').value.trim();
  if (!gKey) {
    document.getElementById('setup-err').textContent = I18N[lang].initErr;
    return;
  }
  state = await api('/api/settings', {
    initialized: true,
    lang: lang,
    gemini_key: gKey,
    github_token: '',
    model: 'gemini-3.5-flash-lite',
    full_permission: false
  });
  document.getElementById('init-gemini').value = '';
  renderState(false);
  document.getElementById('prompt-box').focus();
}

async function onQuickModelChange() {
  const selectedModel = document.getElementById('bottom-model').value;
  state = await api('/api/model', { model: selectedModel });
  setStatus(t().saved);
}

async function createNewChatSession() {
  state = await api('/api/chat_session/create', {});
  renderState(false);
  document.getElementById('prompt-box').focus();
}

function openNewProjectModal() {
  document.getElementById('new-ws-name').value = '';
  document.getElementById('new-ws-path').value = '';
  document.getElementById('proj-modal-err').textContent = '';
  document.getElementById('new-project-modal').showModal();
  document.getElementById('new-ws-name').focus();
}

function closeNewProjectModal() {
  document.getElementById('new-project-modal').close();
}

async function browseProjectFolder() {
  const res = await api('/api/browse_folder', {});
  if (res && res.path) {
    document.getElementById('new-ws-path').value = res.path;
    if (!document.getElementById('new-ws-name').value.trim()) {
      const parts = res.path.split(/[/\\]/);
      document.getElementById('new-ws-name').value = parts[parts.length - 1] || '';
    }
  }
}

function openSettingsModal() {
  document.getElementById('cfg-lang').value = state.lang || 'en';
  document.getElementById('cfg-gemini').value = state.gemini_key || '';
  document.getElementById('cfg-gh').value = state.github_token || '';
  document.getElementById('cfg-model').value = state.model || 'gemini-3.5-flash-lite';
  document.getElementById('cfg-full-perm').checked = !!state.full_permission;
  document.getElementById('cfg-nvda-concise').checked = !!state.nvda_concise_mode;
  document.getElementById('settings-modal').showModal();
}

function closeSettingsModal() {
  document.getElementById('settings-modal').close();
}

async function clearAllHistoryData() {
  state = await api('/api/history/clear_all', {});
  closeSettingsModal();
  renderState(false);
  setStatus(t().done);
}

async function saveSettings() {
  const payload = {
    initialized: true,
    lang: document.getElementById('cfg-lang').value,
    gemini_key: document.getElementById('cfg-gemini').value.trim(),
    github_token: document.getElementById('cfg-gh').value.trim(),
    model: document.getElementById('cfg-model').value,
    full_permission: document.getElementById('cfg-full-perm').checked,
    nvda_concise_mode: document.getElementById('cfg-nvda-concise').checked
  };
  state = await api('/api/settings', payload);
  closeSettingsModal();
  renderState(false);
  setStatus(t().saved);
}

async function createWorkspace() {
  const name = document.getElementById('new-ws-name').value.trim();
  const path = document.getElementById('new-ws-path').value.trim();
  if (!path) {
    document.getElementById('proj-modal-err').textContent = t().pathReq;
    return;
  }
  const res = await api('/api/workspace/create', { name, path });
  if (res.error) {
    document.getElementById('proj-modal-err').textContent = res.error;
    return;
  }
  state = res;
  closeNewProjectModal();
  renderState(false);
  setStatus(t().saved);
  document.getElementById('prompt-box').focus();
}

async function switchWorkspace(id) {
  state = await api('/api/workspace/switch', { id });
  renderState(false);
  document.getElementById('prompt-box').focus();
}

async function runDirectCommand(cmd) {
  setStatus(t().running);
  startLivePolling();
  try {
    const res = await api('/api/run_cmd', { cmd });
    if (res.error) {
      setStatus(res.error);
    } else {
      state = res;
      renderState(true);
      setStatus(t().done);
    }
  } finally {
    stopLivePolling();
  }
}

function startLivePolling() {
  stopLivePolling();
  pollTimer = setInterval(async () => {
    try {
      const info = await api('/api/live_status');
      if (info && info.status) {
        setStatus(info.status);
      }
      const p = info ? info.permission : null;
      if (p && p.id && p.id !== activePermissionId) {
        activePermissionId = p.id;
        document.getElementById('perm-action-type').textContent = p.action;
        document.getElementById('perm-action-detail').textContent = p.detail;
        const dlg = document.getElementById('permission-modal');
        if (!dlg.open) {
          dlg.showModal();
          document.getElementById('btn-perm-once').focus();
        }
      }
    } catch (e) {}
  }, 450);
}

function stopLivePolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
  activePermissionId = null;
  const dlg = document.getElementById('permission-modal');
  if (dlg && dlg.open) {
    dlg.close();
  }
  setStatus('');
}

async function answerPermission(decision) {
  if (!activePermissionId) return;
  const reqId = activePermissionId;
  document.getElementById('permission-modal').close();
  await api('/api/permission/respond', { id: reqId, decision: decision });
  if (decision === 'always' && state) {
    state.full_permission = true;
  }
}

async function sendPrompt() {
  const box = document.getElementById('prompt-box');
  const btn = document.getElementById('btn-send');
  const text = box.value.trim();
  if (!text || btn.disabled) return;

  const activeWs = state.workspaces[state.active_workspace_id];
  if (activeWs) {
    const nowStr = new Date().toTimeString().slice(0, 8);
    activeWs.is_ephemeral = false;
    activeWs.ui_messages.push({
      id: 'tmp_' + Date.now(),
      time: nowStr,
      role: 'User',
      kind: 'user',
      title: 'You',
      content: text,
      cmd: ''
    });
    renderState(false);
  }

  box.value = '';
  btn.disabled = true;
  setStatus(t().processing);
  startLivePolling();

  try {
    const res = await api('/api/chat', { prompt: text });
    if (res.error) {
      setStatus(res.error);
    } else {
      state = res;
      stopLivePolling();
      renderState(true);
    }
  } catch (e) {
    stopLivePolling();
    setStatus(t().connErr);
  } finally {
    btn.disabled = false;
    box.focus();
  }
}

document.getElementById('prompt-box').addEventListener('keydown', function(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendPrompt();
  }
});

loadInitial();
</script>
</body>
</html>
"""
