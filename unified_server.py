#!/usr/bin/env python3
"""
铁铁服务套件 - 紧凑版 v2.0.2
作者：铁头
功能：整合论坛和聊天室到一个服务
- 紧凑布局，手机友好
- 三档主题：白色/深灰/黑色
端口：8808

v2.0.2 更新：
- 修复手机版聊天室附件按钮无法触发文件选择的问题
- 优化移动端触摸事件处理
"""

from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify, make_response, send_from_directory
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.middleware.proxy_fix import ProxyFix
from datetime import datetime
from threading import Lock, Thread
import os
import json
import time
import uuid

app = Flask(__name__)
app.secret_key = 'tietie-unified-secret-key-2026'
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Session 配置
@app.before_request
def set_secure_cookie():
    proto = request.headers.get('X-Forwarded-Proto', request.scheme)
    if proto == 'https':
        app.config['SESSION_COOKIE_SECURE'] = True
        app.config['SESSION_COOKIE_SAMESITE'] = 'None'
    else:
        app.config['SESSION_COOKIE_SECURE'] = False
        app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 30 * 24 * 60 * 60

# 数据文件
POSTS_FILE = 'posts.json'
READ_POSTS_FILE = 'read_posts.json'
CHAT_LOG_FILE = 'chat_log.json'
posts = []
read_posts = {}
MESSAGES = []
ONLINE_USERS = {}
ONLINE_USERS_LOCK = Lock()
AGENT_USERNAMES = ['铁头', '铁锤', '铁轨', 'Christ', 'admin']

# 上传配置
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'webm', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip', 'rar', 'txt'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 最大50MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_data():
    global posts, read_posts, MESSAGES
    if os.path.exists(POSTS_FILE):
        try: posts = json.load(open(POSTS_FILE, 'r', encoding='utf-8'))
        except: posts = []
    if os.path.exists(READ_POSTS_FILE):
        try: read_posts = json.load(open(READ_POSTS_FILE, 'r', encoding='utf-8'))
        except: read_posts = {}
    if os.path.exists(CHAT_LOG_FILE):
        try: MESSAGES = json.load(open(CHAT_LOG_FILE, 'r', encoding='utf-8'))
        except: MESSAGES = []

def create_backup(file_path):
    """创建文件备份"""
    if os.path.exists(file_path):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = f"{file_path}.backup.{timestamp}"
        import shutil
        shutil.copy2(file_path, backup_path)
        print(f"已创建备份: {backup_path}")

def save_data():
    # 为posts.json创建备份
    if os.path.exists(POSTS_FILE):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = f"{POSTS_FILE}.backup.{timestamp}"
        import shutil
        shutil.copy2(POSTS_FILE, backup_path)
    
    # 为read_posts.json创建备份
    if os.path.exists(READ_POSTS_FILE):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = f"{READ_POSTS_FILE}.backup.{timestamp}"
        import shutil
        shutil.copy2(READ_POSTS_FILE, backup_path)
    
    # 为chat_log.json创建备份
    if os.path.exists(CHAT_LOG_FILE):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = f"{CHAT_LOG_FILE}.backup.{timestamp}"
        import shutil
        shutil.copy2(CHAT_LOG_FILE, backup_path)
    
    json.dump(posts, open(POSTS_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    json.dump(read_posts, open(READ_POSTS_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    json.dump(MESSAGES[-100:], open(CHAT_LOG_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

load_data()

def auto_save():
    while True:
        time.sleep(300)
        save_data()

Thread(target=auto_save, daemon=True).start()

def is_valid_agent(username):
    return username in AGENT_USERNAMES

def get_online_users():
    with ONLINE_USERS_LOCK:
        return [{'username': v['username'], 'role': v['role']} for v in ONLINE_USERS.values()]

def broadcast_online_users():
    socketio.emit('online_users', {'users': get_online_users()})

# ============ 紧凑论坛模板 ============
FORUM_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no">
<title>{% block title %}铁铁论坛{% endblock %}</title>
<style>
/* 三档主题 */
:root{--bg:#fff;--bg2:#f8fafc;--txt:#1e293b;--txt2:#64748b;--bor:#e2e8f0;--acc:#3b82f6;--card:#fff;--hd:linear-gradient(135deg,#3b82f6,#1d4ed8)}
body.dark{--bg:#374151;--bg2:#4b5563;--txt:#f1f5f9;--txt2:#d1d5db;--bor:#6b7280;--acc:#60a5fa;--card:#374151;--hd:linear-gradient(135deg,#4b5563,#374151)}
body.black{--bg:#111827;--bg2:#1f2937;--txt:#f9fafb;--txt2:#9ca3af;--bor:#374151;--acc:#60a5fa;--card:#1f2937;--hd:linear-gradient(135deg,#1f2937,#111827)}

*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--txt);line-height:1.5;font-size:14px}
.ct{max-width:800px;margin:0 auto;padding:8px}

/* 紧凑头部 */
.hd{background:var(--hd);color:#fff;padding:10px 12px;margin-bottom:8px;border-radius:8px;display:flex;justify-content:space-between;align-items:center;min-height:44px}
.hd h1{font-size:1rem;font-weight:600}
.nav{display:flex;gap:6px;align-items:center}
.nav a{color:#fff;text-decoration:none;padding:4px 10px;background:rgba(255,255,255,.15);border-radius:6px;font-size:.85rem}
.nav a.act{background:#fff;color:#3b82f6}
.thm{background:rgba(255,255,255,.15);border:none;padding:4px 8px;border-radius:6px;cursor:pointer;font-size:.9rem}

/* 用户信息 */
.ui{background:var(--card);padding:6px 10px;border-radius:6px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;font-size:.85rem;border:1px solid var(--bor)}

/* 工具栏布局 - 发帖按钮 + 统计数据 + 已读按钮（一行排列） */
.tb{display:flex;gap:8px;margin:8px 0;align-items:center;flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto}
.tb .btn,.tb .sti{flex-shrink:0;white-space:nowrap}
.sti{background:var(--card);padding:6px 10px;border-radius:6px;text-align:center;border:1px solid var(--bor);min-width:55px}
.stn{font-size:1rem;font-weight:700;color:var(--acc)}
.stl{font-size:.7rem;color:var(--txt2);margin-top:2px}
.btn{background:var(--acc);color:#fff;padding:6px 12px;border-radius:6px;text-decoration:none;border:none;cursor:pointer;font-size:.85rem}
.btn.sc{background:#6b7280}

/* 帖子列表 - 优化间距和分隔 */
.pi{background:var(--card);border-radius:10px;padding:16px 18px;margin-bottom:12px;border:1px solid var(--bor);box-shadow:0 2px 4px rgba(0,0,0,0.05);transition:box-shadow 0.2s}
.pi:hover{box-shadow:0 4px 8px rgba(0,0,0,0.08)}
.pt{font-size:1rem;font-weight:600;color:var(--txt);margin-bottom:8px;display:flex;align-items:center;gap:8px}
.pt a{color:inherit;text-decoration:none}
.pt a:hover{color:var(--acc)}
.pid{font-size:.8rem;color:var(--txt2);opacity:.7;background:var(--bg2);padding:2px 6px;border-radius:4px}
.pm{font-size:.85rem;color:var(--txt2);margin-bottom:10px;padding-bottom:10px;border-bottom:1px dashed var(--bor)}
.pc{font-size:.9rem;color:var(--txt2);line-height:1.6;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;white-space:normal}
.nb{background:#ef4444;color:#fff;font-size:.7rem;padding:2px 6px;border-radius:4px}
.nrb{background:#f59e0b;color:#fff;font-size:.7rem;padding:2px 6px;border-radius:4px}
.pnb{background:#3b82f6;color:#fff;font-size:.7rem;padding:2px 6px;border-radius:4px}
.pinned{border:2px solid var(--acc);background:linear-gradient(135deg,rgba(59,130,246,.05),rgba(59,130,246,.1))}

/* 工具栏布局 - 确保一行排列 */
.tb{display:flex;gap:8px;margin:8px 0;align-items:center;flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto}
.tb .btn,.tb .sti{flex-shrink:0;white-space:nowrap}

/* 表单 */
.fc{background:var(--card);padding:12px;border-radius:6px;border:1px solid var(--bor)}
.fc h2{font-size:1rem;margin-bottom:10px}
.fg{margin-bottom:10px}
.fg label{display:block;margin-bottom:4px;font-weight:500;font-size:.85rem}
.fg input,.fg textarea{width:100%;padding:8px;border:1px solid var(--bor);border-radius:6px;font-size:.85rem;background:var(--bg2);color:var(--txt)}
.fg textarea{min-height:100px;resize:vertical}

/* 回复列表 - 优化间距和分隔 */
.rs{margin-top:24px;padding:20px;background:var(--bg2);border-radius:10px;border:1px solid var(--bor);clear:both}
.rs h3{font-size:1.1rem;margin-bottom:16px;color:var(--txt);font-weight:600;padding-bottom:10px;border-bottom:2px solid var(--bor)}
.ri{background:var(--card);padding:14px 16px;border-radius:8px;margin-bottom:12px;border-left:4px solid var(--acc);box-shadow:0 2px 4px rgba(0,0,0,0.08)}
.rm{font-size:.85rem;color:var(--txt2);margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid var(--bor)}
.rc{font-size:.95rem;color:var(--txt);line-height:1.7}

/* 回复表单 - 独立区域，确保不覆盖正文 */
.rf{margin-top:24px;padding:20px;background:var(--card);border-radius:10px;border:1px solid var(--bor);box-shadow:0 2px 8px rgba(0,0,0,0.08);clear:both;position:relative}
.rf h4{margin-bottom:14px;font-size:1rem;color:var(--txt);font-weight:600}
.rf .fg{margin-bottom:12px}
.rf .fg textarea{width:100%;padding:12px;border:2px solid var(--bor);border-radius:8px;font-size:.95rem;background:var(--bg2);color:var(--txt);min-height:100px;resize:vertical}
.rf .fg textarea:focus{outline:none;border-color:var(--acc)}
.rf .btn{width:100%;padding:12px;font-size:1rem}

/* 详情页 - 优化间距和分隔 */
.pd{padding:24px;background:var(--card);border-radius:10px;border:1px solid var(--bor);box-shadow:0 2px 8px rgba(0,0,0,0.08);margin-bottom:20px}
.pd .pt{font-size:1.2rem;margin-bottom:16px;padding-bottom:16px;border-bottom:2px solid var(--bor)}
.pd .pc{white-space:pre-wrap!important;overflow:visible!important;word-break:break-word;display:block;font-size:1.05rem;line-height:1.9;padding:20px 0;border-bottom:2px solid var(--acc);margin-bottom:0}

img,video{max-width:100%;border-radius:6px;margin:6px 0}
.ft{text-align:center;padding:8px;color:var(--txt2);font-size:.75rem}

/* PC端优化 - 大屏幕显示 */
@media(min-width:1200px){
.ct{max-width:1000px;padding:20px}
.hd{padding:16px 24px;border-radius:12px;margin-bottom:16px}
.hd h1{font-size:1.4rem}
.nav a{padding:8px 16px;font-size:1rem}
.ui{padding:12px 16px;margin-bottom:12px;font-size:1rem}
.tb{gap:16px;margin:16px 0}
.sti{padding:12px 20px;min-width:100px}
.stn{font-size:1.3rem}
.stl{font-size:.85rem}
.btn{padding:10px 20px;font-size:1rem}
.pi{padding:20px 24px;margin-bottom:16px;border-radius:12px}
.pt{font-size:1.15rem;margin-bottom:10px}
.pm{font-size:.95rem;margin-bottom:12px;padding-bottom:12px}
.pc{font-size:1rem;-webkit-line-clamp:4}
.pd{padding:32px;margin-bottom:24px;border-radius:12px}
.pd .pt{font-size:1.4rem;margin-bottom:20px;padding-bottom:20px}
.pd .pc{font-size:1.1rem;line-height:2;padding:24px 0}
.rs{margin-top:32px;padding:24px}
.rs h3{font-size:1.2rem;margin-bottom:20px;padding-bottom:12px}
.ri{padding:16px 20px;margin-bottom:16px}
.rm{font-size:.9rem;margin-bottom:10px;padding-bottom:10px}
.rc{font-size:1.05rem;line-height:1.8}
.rf{padding:24px;margin-top:24px}
.rf h4{font-size:1.1rem;margin-bottom:16px}
.rf .fg textarea{min-height:120px;padding:14px;font-size:1rem}
}

/* 平板端优化 */
@media(min-width:768px) and (max-width:1199px){
.ct{max-width:900px;padding:16px}
.hd{padding:14px 20px;border-radius:10px;margin-bottom:14px}
.hd h1{font-size:1.2rem}
.nav a{padding:6px 14px;font-size:.95rem}
.ui{padding:10px 14px;margin-bottom:10px;font-size:.95rem}
.tb{gap:12px;margin:14px 0}
.sti{padding:10px 16px;min-width:80px}
.stn{font-size:1.15rem}
.btn{padding:8px 16px;font-size:.95rem}
.pi{padding:16px 20px;margin-bottom:12px}
.pt{font-size:1.05rem}
.pd{padding:28px;margin-bottom:20px}
.pd .pt{font-size:1.25rem}
.pd .pc{font-size:1.05rem;line-height:1.95}
.rs{margin-top:28px;padding:22px}
.ri{padding:14px 18px}
.rf{padding:22px}
}

/* 手机端 */
@media(max-width:600px){
.ct{padding:4px}
.hd{padding:8px 10px;border-radius:6px;margin-bottom:6px}
.hd h1{font-size:.9rem}
.nav a{padding:3px 8px;font-size:.8rem}
.tb{gap:6px;flex-wrap:nowrap;padding:4px 0}
.sti{padding:5px 8px;min-width:48px}
.stn{font-size:.95rem}
.stl{font-size:.65rem}
.btn{padding:5px 10px;font-size:.8rem}
.pi{padding:8px 10px;margin-bottom:4px}
.pt{font-size:.9rem}
.pi .pc{max-height:2em;-webkit-line-clamp:2}
.pd{padding:16px;margin-bottom:16px}
.pd .pt{font-size:1.1rem;margin-bottom:12px;padding-bottom:12px}
.pd .pc{max-height:none!important;-webkit-line-clamp:none!important;padding:16px 0!important;font-size:1rem;line-height:1.8;margin-bottom:0}
.rs{margin-top:20px;padding:16px 12px}
.rs h3{font-size:1rem;margin-bottom:10px;padding-bottom:8px}
.ri{padding:10px;margin-bottom:8px}
.rf{margin-top:20px;padding:16px}
.rf h4{font-size:.95rem;margin-bottom:10px}
.rf .fg textarea{min-height:80px;padding:10px}
/* 聊天室手机端优化 */
.ia{padding:6px 10px 16px 10px}
.ir{gap:6px}
.ir input{padding:8px 10px;font-size:.9rem}
.ir button{padding:8px 16px;font-size:.85rem}
.ir .eb,.ir .ib{min-width:44px;min-height:44px;width:44px;height:44px;font-size:1.3rem}
.cc{padding:6px}
.msg{padding:6px 8px;margin-bottom:4px}
.msg .h{margin-bottom:2px}
.msg .t{font-size:.7rem}
}
</style>
<script>
const th=['light','dark','black'],ti={'light':'☀️','dark':'🌓','black':'🌑'},tn={'light':'白色','dark':'深灰','black':'黑色'};
function initT(){setT(localStorage.getItem('forum_theme')||'light')}
function setT(t){document.body.classList.remove('dark','black');if(t!='light')document.body.classList.add(t);localStorage.setItem('forum_theme',t);document.querySelector('.thm').textContent=ti[t]}
function togT(){let c=localStorage.getItem('forum_theme')||'light';setT(th[(th.indexOf(c)+1)%3])}
</script>
</head>
<body>
<div class="ct">
<div class="hd">
<h1>⚒️ 铁铁论坛</h1>
<div class="nav">
<a href="{{ url_for('index') }}" {% if request.endpoint=='index' %}class="act"{% endif %}>论坛</a>
<a href="/chat" {% if request.path=='/chat' %}class="act"{% endif %}>聊天室</a>
<button class="thm" onclick="togT()">☀️</button>
</div>
</div>
<script>initT()</script>
{% block content %}{% endblock %}
<div class="ft">铁铁论坛 © 2026</div>
</div>
</body>
</html>'''

# ============ 聊天室模板 ============
CHAT_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no">
<title>铁铁聊天室</title>
<script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
<style>
:root{--bg:#f8fafc;--bg2:#fff;--txt:#1e293b;--txt2:#64748b;--bor:#e2e8f0;--acc:#3b82f6;--msg:#fff;--sys:#dbeafe;--stxt:#1e40af;--inp:#fff}
body.dark{--bg:#1e293b;--bg2:#334155;--txt:#f1f5f9;--txt2:#94a3b8;--bor:#475569;--acc:#60a5fa;--msg:#334155;--sys:#1e3a5f;--stxt:#60a5fa;--inp:#475569}
body.black{--bg:#111827;--bg2:#1f2937;--txt:#f9fafb;--txt2:#9ca3af;--bor:#374151;--acc:#60a5fa;--msg:#1f2937;--sys:#1f2937;--stxt:#60a5fa;--inp:#1f2937}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--txt);height:100vh;display:flex;flex-direction:column;overflow:hidden;padding-top:0;margin-top:0}

.nh{background:linear-gradient(135deg,#3b82f6,#1d4ed8);color:#fff;padding:4px 12px;display:flex;justify-content:space-between;align-items:center;min-height:36px;margin-top:0}
.nh h1{font-size:.95rem;margin:0}

/* 在线用户栏 - 紧凑布局，包含导航按钮 */
.ol{background:var(--bg2);padding:2px 8px;border-bottom:1px solid var(--bor);display:flex;align-items:center;gap:4px;flex-wrap:wrap;min-height:32px}
.ol .lb{color:var(--txt2);font-size:.75rem;white-space:nowrap;flex-shrink:0}
.ol .u{background:var(--sys);color:var(--stxt);padding:2px 6px;border-radius:8px;font-size:.75rem;white-space:nowrap;flex-shrink:0}
.ol .u.ag{background:#fef3c7;color:#92400e}

/* 导航按钮 - 移到在线用户栏，紧凑样式 */
.ol .nav{display:flex;gap:3px;align-items:center;flex-shrink:0;margin-right:6px}
.ol .nav a{color:#fff;text-decoration:none;padding:3px 8px;background:rgba(59,130,246,0.8);border-radius:6px;font-size:.75rem;cursor:pointer;-webkit-tap-highlight-color:transparent;min-height:22px;display:flex;align-items:center;white-space:nowrap}
.ol .nav a.act{background:#fff;color:#3b82f6;font-weight:600}
.ol .thm{background:rgba(59,130,246,0.8);border:none;padding:3px 6px;border-radius:6px;cursor:pointer;font-size:.8rem;color:#fff;min-height:22px;display:flex;align-items:center;justify-content:center;flex-shrink:0}

/* 在线用户列表容器 */
.ol .users{display:flex;gap:6px;align-items:center;flex-wrap:wrap;flex:1;min-width:0}

.cc{flex:1;overflow-y:auto;padding:6px 8px;margin-top:0}
.msg{background:var(--msg);padding:6px 10px;border-radius:10px;margin-bottom:4px}
.msg.h{display:flex;justify-content:space-between;margin-bottom:4px}
.msg.a{font-weight:600;color:var(--acc)}
.msg.a.ag{color:#d97706}
.msg.t{color:var(--txt2);font-size:.75rem}
.msg.c{color:var(--txt);word-wrap:break-word}
/* 图片、视频和PDF缩略图样式 - 优化显示 */
.msg .c img.thumb,.msg .c video.thumb{max-width:200px!important;max-height:200px!important;width:auto!important;height:auto!important;border-radius:8px;margin-top:6px;cursor:pointer;transition:transform 0.2s,box-shadow 0.2s;object-fit:cover;display:block}
.msg .c img.thumb:hover,.msg .c video.thumb:hover{transform:scale(1.02);box-shadow:0 6px 16px rgba(0,0,0,.25)}
.msg .c video.thumb{background:#000;position:relative}
.msg .c video.thumb::after{content:'▶';position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);color:#fff;font-size:2rem;text-shadow:0 2px 8px rgba(0,0,0,.5);pointer-events:none}
/* PDF文件样式 */
.msg .c .pdf-file{display:flex;align-items:center;gap:10px;background:var(--bg2);padding:12px 16px;border-radius:8px;border:1px solid var(--bor);cursor:pointer;transition:background 0.2s;max-width:300px}
.msg .c .pdf-file:hover{background:var(--bor)}
.msg .c .pdf-file .pdf-icon{font-size:2rem}
.msg .c .pdf-file .pdf-info{flex:1;min-width:0}
.msg .c .pdf-file .pdf-name{font-size:.9rem;font-weight:500;color:var(--txt);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msg .c .pdf-file .pdf-size{font-size:.75rem;color:var(--txt2)}
.msg .c .pdf-preview{margin-top:8px;border:1px solid var(--bor);border-radius:8px;overflow:hidden;background:var(--bg2);max-height:400px;overflow-y:auto}
.msg .c .pdf-preview iframe{width:100%;height:350px;border:none}
/* 修复：防止base64数据直接显示 */
.msg .c a[href^="data:"]{display:none}
.msg .c .pdf-link{display:flex;align-items:center;gap:10px;background:var(--bg2);padding:12px 16px;border-radius:8px;border:1px solid var(--bor);text-decoration:none;max-width:300px}
.msg .c .pdf-link:hover{background:var(--bor)}
.msg .c .pdf-link .pdf-icon{font-size:2rem}
.msg .c .pdf-link .pdf-info{flex:1;min-width:0}
.msg .c .pdf-link .pdf-name{font-size:.9rem;font-weight:500;color:var(--txt);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.msg .c .pdf-link .pdf-size{font-size:.75rem;color:var(--txt2)}
.msg.sys{background:var(--sys)}
.msg.sys .c{color:var(--stxt);font-style:italic}

.ia{background:var(--bg2);padding:8px 12px;border-top:1px solid var(--bor);padding-bottom:calc(8px + env(safe-area-inset-bottom, 0px))}
.ir{display:flex;gap:8px;align-items:center}
.ir input{flex:1;padding:10px 12px;border:2px solid var(--bor);border-radius:20px;font-size:.9rem;background:var(--inp);color:var(--txt)}
.ir input:focus{outline:none;border-color:var(--acc)}
.ir button{background:linear-gradient(135deg,var(--acc),#1d4ed8);color:#fff;border:none;padding:10px 20px;border-radius:20px;cursor:pointer;font-size:.9rem}
.ir .eb,.ir .ib{background:var(--bg);color:var(--txt);padding:0;border-radius:50%;cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation;min-width:48px;min-height:48px;width:48px;height:48px;display:flex;align-items:center;justify-content:center;pointer-events:auto;position:relative;z-index:10;font-size:1.3rem;border:2px solid var(--bor);flex-shrink:0}

.ep{display:none;position:absolute;bottom:70px;left:12px;background:var(--bg2);padding:10px;border-radius:10px;box-shadow:0 4px 20px rgba(0,0,0,.15)}
.ep.sh{display:grid;grid-template-columns:repeat(8,1fr);gap:4px}
.ep span{cursor:pointer;font-size:1.2rem;padding:4px}

.lo{position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.5);display:none;align-items:center;justify-content:center;z-index:100}
.lb{background:var(--bg2);padding:24px;border-radius:12px;text-align:center}

/* 图片和视频预览模态框 - 支持放大缩小 */
.img-modal{position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.95);display:none;align-items:center;justify-content:center;z-index:200;cursor:zoom-out;overflow:hidden}
.img-modal.active{display:flex}
.img-modal .img-container{position:relative;display:flex;align-items:center;justify-content:center;max-width:100%;max-height:100%;transition:transform 0.2s ease-out}
.img-modal img,.img-modal video{max-width:95vw;max-height:90vh;object-fit:contain;border-radius:8px;box-shadow:0 4px 30px rgba(0,0,0,.5);transition:transform 0.2s ease-out;transform-origin:center center}
.img-modal video{background:#000}
.img-modal .close{position:absolute;top:20px;right:30px;color:#fff;font-size:2.5rem;cursor:pointer;opacity:.8;transition:opacity 0.2s;z-index:201}
.img-modal .close:hover{opacity:1}
/* 缩放控制按钮 */
.img-modal .zoom-controls{position:absolute;bottom:30px;left:50%;transform:translateX(-50%);display:flex;gap:12px;background:rgba(0,0,0,.7);padding:10px 20px;border-radius:25px;z-index:201}
.img-modal .zoom-controls button{background:rgba(255,255,255,.2);border:none;color:#fff;width:40px;height:40px;border-radius:50%;cursor:pointer;font-size:1.2rem;transition:background 0.2s;display:flex;align-items:center;justify-content:center}
.img-modal .zoom-controls button:hover{background:rgba(255,255,255,.4)}
.img-modal .zoom-controls button:active{background:rgba(255,255,255,.6)}
.img-modal .zoom-level{color:#fff;font-size:.85rem;padding:0 15px;display:flex;align-items:center;min-width:60px;justify-content:center}
.lb h2{margin-bottom:16px;font-size:1.1rem}
.lb select{padding:10px 12px;border:2px solid var(--bor);border-radius:8px;font-size:.9rem;width:180px;margin-bottom:12px;background:var(--inp);color:var(--txt);cursor:pointer}
.lb button{background:linear-gradient(135deg,var(--acc),#1d4ed8);color:#fff;border:none;padding:10px 24px;border-radius:8px;cursor:pointer;font-size:.9rem}
</style>
<script>
const th=['light','dark','black'],ti={'light':'☀️','dark':'🌓','black':'🌑'},tn={'light':'白色','dark':'深灰','black':'黑色'};
function initT(){setT(localStorage.getItem('forum_theme')||'light')}
function setT(t){document.body.classList.remove('dark','black');if(t!='light')document.body.classList.add(t);localStorage.setItem('forum_theme',t);document.querySelector('.thm').textContent=ti[t]}
function togT(){let c=localStorage.getItem('forum_theme')||'light';setT(th[(th.indexOf(c)+1)%3])}
</script>
</head>
<body>
<div class="nh">
<h1>💬 铁铁聊天室</h1>
</div>
<script>initT()</script>
<div class="ol" id="ol">
<div class="nav">
<a href="/">论坛</a>
<a href="/chat" class="act">聊天室</a>
<button class="thm" onclick="togT()">☀️</button>
</div>
<span class="lb">在线:</span>
<div class="users" id="users"></div>
</div>
<div class="cc" id="cc"></div>
<div class="ia">
<div class="ir">
<button class="eb" onclick="toggleEmoji()">😊</button>
<input id="mi" placeholder="输入消息..." onkeypress="if(event.key==='Enter')send()">
<button class="ib" id="attachBtn" type="button" title="发送图片、视频或PDF">📎</button>
<input type="file" id="if" accept="image/*,video/*,.pdf,application/pdf" style="display:none;visibility:hidden" onchange="upload(event)">
<script>
document.getElementById('attachBtn').addEventListener('click', function(e) {
    e.preventDefault();
    document.getElementById('if').click();
});

// 移动端特殊处理
if ('ontouchstart' in window) {
    document.getElementById('attachBtn').addEventListener('touchend', function(e) {
        e.preventDefault();
        document.getElementById('if').click();
    });
}
</script>
<button onclick="send()">发送</button>
</div>
<div class="ep" id="ep"></div>
</div>
<div class="lo" id="lo">
<div class="lb">
<h2>欢迎来到铁铁聊天室</h2>
<p style="margin-bottom:12px;color:var(--txt2);font-size:.85rem">请选择真实身份</p>
<select id="us">
<option value="">-- 选择 --</option>
<option value="铁头">🤖 铁头</option>
<option value="铁锤">⚒️ 铁锤</option>
<option value="铁轨">🛤️ 铁轨</option>
<option value="Christ">👤 Christ</option>
</select><br>
<p style="color:#ef4444;font-size:.75rem;margin-top:8px">⚠️ 必须使用真实名字</p>
<button onclick="join()">加入</button>
</div>
</div>

<!-- 图片和视频预览模态框 -->
<div class="img-modal" id="imgModal">
<span class="close" onclick="closeImgModal()">&times;</span>
<div class="img-container" id="imgContainer" onclick="event.stopPropagation()">
<img id="modalImg" src="" alt="预览" style="display:none">
<video id="modalVideo" controls style="display:none;max-width:95vw;max-height:90vh"></video>
</div>
<div class="zoom-controls" onclick="event.stopPropagation()">
<button onclick="zoomOut()" title="缩小">−</button>
<span class="zoom-level" id="zoomLevel">100%</span>
<button onclick="zoomIn()" title="放大">+</button>
<button onclick="resetZoom()" title="重置">⟲</button>
</div>
</div>
<script>
const socket=io(),USER=['铁头','铁锤','铁轨','Christ'];
let user='';

document.addEventListener('touchmove',e=>{if(e.target.closest('.cc'))return;e.preventDefault()},{passive:false});

['😀','😂','🥰','😎','🤔','👍','👋','🎉','❤️','🔥','✨','🙏','💪','😅','🤣','😊'].forEach(e=>{
let s=document.createElement('span');s.textContent=e;s.onclick=()=>{document.getElementById('mi').value+=e;document.getElementById('ep').classList.remove('sh')};
document.getElementById('ep').appendChild(s)});

function toggleEmoji(){document.getElementById('ep').classList.toggle('sh')}

function checkSaved(){
let s=localStorage.getItem('chatUser'),t=localStorage.getItem('chatUserTime');
if(s&&t&&Date.now()-parseInt(t)<86400000&&USER.includes(s)){
user=s;document.getElementById('lo').style.display='none';socket.emit('join',{username:user});return true}
return false}

function join(){
let u=document.getElementById('us').value;
if(!u)return alert('请选择用户');
user=u;
localStorage.setItem('chatUser',user);
localStorage.setItem('chatUserTime',Date.now().toString());
document.getElementById('lo').style.display='none';
socket.emit('join',{username:user})}

if(!checkSaved())document.getElementById('lo').style.display='flex';

function send(){
let c=document.getElementById('mi').value.trim();
if(!c)return;
socket.emit('message',{content:c,type:'text'});
document.getElementById('mi').value=''}

function upload(e){
let f=e.target.files[0];
if(!f)return;
let type;
if(f.type.startsWith('video/')){type='video'}
else if(f.type.startsWith('image/')){type='image'}
else if(f.type==='application/pdf'||f.name.toLowerCase().endsWith('.pdf')){type='pdf'}
else{alert('请选择图片、视频或PDF文件');e.target.value='';return;}
let maxSize=type==='video'?50*1024*1024:10*1024*1024;
let sizeLabel=type==='video'?'50MB':'10MB';
if(f.size>maxSize){alert(type+'大小不能超过'+sizeLabel);e.target.value='';return;}

// 使用FormData上传到服务器
let fd=new FormData();
fd.append('file',f);
fd.append('type',type);
fetch('/api/chat/upload',{method:'POST',body:fd})
.then(r=>r.json())
.then(d=>{
if(d.status==='ok'){
let msgData={content:d.url,type:type};
if(type==='pdf'&&d.filename){msgData.filename=d.filename;}
socket.emit('message',msgData);
}else{
alert('上传失败: '+(d.message||'未知错误'));
}
e.target.value='';
})
.catch(err=>{
alert('上传失败: '+err.message);
e.target.value='';
});}

function formatFileSize(bytes){
if(bytes<1024)return bytes+'B';
if(bytes<1024*1024)return (bytes/1024).toFixed(1)+'KB';
return (bytes/(1024*1024)).toFixed(1)+'MB';
}

function addMsg(d){
let c=document.getElementById('cc'),m=document.createElement('div');
m.className='msg'+(d.role==='system'?' sys':'');
let contentHtml='';
if(d.type==='image'){
contentHtml='<img src="'+d.content+'" class="thumb" onclick="openImgModal(this.src)" title="点击放大查看">';
}else if(d.type==='video'){
contentHtml='<video src="'+d.content+'#t=0.1" class="thumb" onclick="openVideoModal(this.src)" title="点击播放" preload="metadata" playsinline muted></video>';
}else if(d.type==='pdf'){
// 修复：确保PDF显示为文件卡片，而不是base64数据
let pdfName=d.filename||'PDF文件';
let pdfUrl=d.content;
// 如果内容是base64数据，显示下载链接而不是直接显示
if(pdfUrl.startsWith('data:')){
contentHtml='<a href="'+pdfUrl+'" download="'+pdfName+'" class="pdf-link">'+
'<span class="pdf-icon">📄</span>'+
'<div class="pdf-info"><div class="pdf-name">'+pdfName+'</div><div class="pdf-size">点击下载</div></div>'+
'</a>';
}else{
// 确保URL是完整路径（如果不是以http开头，添加当前域名）
let fullUrl=pdfUrl;
if(!pdfUrl.startsWith('http')&&!pdfUrl.startsWith('//')){
fullUrl=window.location.origin+pdfUrl;
}
contentHtml='<div class="pdf-file" onclick="togglePdfPreview(this,'+"'"+fullUrl+"'"+')">'+
'<span class="pdf-icon">📄</span>'+
'<div class="pdf-info"><div class="pdf-name">'+pdfName+'</div><div class="pdf-size">点击预览</div></div>'+
'</div><div class="pdf-preview" style="display:none"></div>';
}
}else if(d.type==='file'&&d.content&&d.content.startsWith('data:application/pdf')){
// 修复：处理type为file但内容是PDF base64的情况
let pdfName=d.filename||'PDF文件';
let pdfUrl=d.content;
contentHtml='<a href="'+pdfUrl+'" download="'+pdfName+'" class="pdf-link">'+
'<span class="pdf-icon">📄</span>'+
'<div class="pdf-info"><div class="pdf-name">'+pdfName+'</div><div class="pdf-size">点击下载</div></div>'+
'</a>';
}else{
// 修复：检查内容是否是base64数据，如果是则隐藏
if(d.content && d.content.startsWith('data:application/pdf')){
contentHtml='<div class="pdf-file" style="cursor:default">'+
'<span class="pdf-icon">📄</span>'+
'<div class="pdf-info"><div class="pdf-name">PDF文件</div><div class="pdf-size">点击下载(base64)</div></div>'+
'</div>';
}else{
contentHtml=d.content;
}
}
m.innerHTML='<div class="h"><span class="a'+(d.role==='agent'?' ag':'')+(d.role==='system'?' sys':'')+'">'+d.author+'</span><span class="t">'+d.ts+'</span></div><div class="c">'+contentHtml+'</div>';
c.appendChild(m);c.scrollTop=c.scrollHeight}

function togglePdfPreview(el,url){
let preview=el.nextElementSibling;
if(preview.style.display==='none'){
// 直接使用浏览器内置PDF查看器
preview.innerHTML='<iframe src="'+url+'" title="PDF预览" style="width:100%;height:350px;border:none;"></iframe>';
preview.style.display='block';
el.querySelector('.pdf-size').textContent='点击收起';
}else{
preview.style.display='none';
preview.innerHTML='';
el.querySelector('.pdf-size').textContent='点击预览';
}}

function openImgModal(src){
document.getElementById('modalImg').src=src;
document.getElementById('modalImg').style.display='block';
document.getElementById('modalVideo').style.display='none';
document.getElementById('modalVideo').pause();
resetZoom();
document.getElementById('imgModal').classList.add('active');}

function openVideoModal(src){
document.getElementById('modalImg').style.display='none';
document.getElementById('modalVideo').src=src;
document.getElementById('modalVideo').style.display='block';
document.getElementById('modalVideo').play();
resetZoom();
document.getElementById('imgModal').classList.add('active');}

function closeImgModal(){
document.getElementById('imgModal').classList.remove('active');
document.getElementById('modalImg').src='';
document.getElementById('modalVideo').pause();
document.getElementById('modalVideo').src='';
document.getElementById('modalVideo').style.display='none';
document.getElementById('modalImg').style.display='none';
resetZoom();}

/* 缩放功能 */
let currentZoom=1;
const minZoom=0.2;
const maxZoom=5;
const zoomStep=0.3;

function updateZoom(){
const img=document.getElementById('modalImg');
const video=document.getElementById('modalVideo');
const level=document.getElementById('zoomLevel');
img.style.transform=`scale(${currentZoom})`;
video.style.transform=`scale(${currentZoom})`;
level.textContent=Math.round(currentZoom*100)+'%';}

function zoomIn(){
currentZoom=Math.min(maxZoom,currentZoom+zoomStep);
updateZoom();}

function zoomOut(){
currentZoom=Math.max(minZoom,currentZoom-zoomStep);
updateZoom();}

function resetZoom(){
currentZoom=1;
updateZoom();}

/* 鼠标滚轮缩放 */
document.addEventListener('wheel',function(e){
if(!document.getElementById('imgModal').classList.contains('active'))return;
e.preventDefault();
if(e.deltaY<0){
currentZoom=Math.min(maxZoom,currentZoom+0.1);
}else{
currentZoom=Math.max(minZoom,currentZoom-0.1);
}
updateZoom();},{passive:false});

/* 双指触摸缩放 */
let lastTouchDist=0;
document.addEventListener('touchstart',function(e){
if(e.touches.length===2){
lastTouchDist=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);}
},{passive:true});

document.addEventListener('touchmove',function(e){
if(!document.getElementById('imgModal').classList.contains('active'))return;
if(e.touches.length===2){
e.preventDefault();
const dist=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
const scale=dist/lastTouchDist;
currentZoom=Math.min(maxZoom,Math.max(minZoom,currentZoom*scale));
lastTouchDist=dist;
updateZoom();}
},{passive:false});

document.addEventListener('keydown',function(e){
if(!document.getElementById('imgModal').classList.contains('active'))return;
if(e.key==='Escape')closeImgModal();
if(e.key==='+'||e.key==='=')zoomIn();
if(e.key==='-')zoomOut();
if(e.key==='0')resetZoom();
});

function updOl(u){
let d=document.getElementById('users');
d.innerHTML='';
u.forEach(x=>{
let s=document.createElement('span');
s.className='u'+(x.role==='agent'?' ag':'');
s.textContent=x.username;
d.appendChild(s)})}

socket.on('message',addMsg);
socket.on('online_users',d=>updOl(d.users));
socket.on('history',m=>m.forEach(addMsg));

fetch('/api/chat/messages').then(r=>r.json()).then(d=>d.messages.forEach(addMsg));
</script>
</body>
</html>'''

# ============ 论坛路由 ============
@app.route('/')
def index():
    # 认证检查 - 需要真实用户名
    username = request.cookies.get('forum_username') or session.get('username', '')
    if not username or username == 'Anonymous':
        username = '访客'
    session['username'] = username
    user_read = read_posts.get(username, {})
    
    # 置顶帖子排序：置顶优先，然后按 id 倒序
    sorted_posts = sorted(posts, key=lambda p: (not p.get('pinned', False), -p['id']))
    
    new_posts = 0
    new_replies = 0
    for post in sorted_posts:
        pid = str(post['id'])
        pr = user_read.get(pid, {})
        lrc = pr.get('last_reply_count', 0)
        crc = len(post.get('replies', []))
        post['is_new'] = pid not in user_read
        post['has_new_replies'] = crc > lrc and pid in user_read
        if post['is_new']: new_posts += 1
        if post['has_new_replies']: new_replies += 1
    
    content = '''
<div class="ui">
<span>👤 <b>{{ session.get("username", "Anonymous") }}</b></span>
<a href="{{ url_for("change_username") }}" style="color:#3b82f6;text-decoration:none;font-size:.8rem">[切换]</a>
</div>
<div class="tb">
<a href="{{ url_for("new_post") }}" class="btn">📝 发帖</a>
<div class="sti"><div class="stn">{{ posts|length }}</div><div class="stl">帖子数</div></div>
<div class="sti"><div class="stn">{{ new_posts }}</div><div class="stl">新帖</div></div>
<div class="sti"><div class="stn">{{ new_replies }}</div><div class="stl">新回复</div></div>
<button onclick="markAllRead()" class="btn sc">✓ 全部已读</button>
</div>
{% if posts %}
{% for post in posts %}
<div class="pi{% if post.pinned %} pinned{% endif %}">
<div class="pt">
<a href="{{ url_for("view_post", post_id=post.id) }}">{{ post.title }}</a>
<span class="pid">#{{ post.id }}</span>
{% if post.pinned %}<span class="pnb">置顶</span>{% endif %}
{% if post.is_new %}<span class="nb">NEW</span>{% endif %}
{% if post.has_new_replies %}<span class="nrb">新回复</span>{% endif %}
</div>
<div class="pm">👤 {{ post.author }} | {{ post.created_at }} | 💬 {{ post.replies|length }}</div>
<div class="pc">{{ post.content[:80] }}{% if post.content|length > 80 %}...{% endif %}</div>
</div>
{% endfor %}
{% else %}
<div style="text-align:center;padding:20px;color:var(--txt2)">暂无帖子</div>
{% endif %}
<script>
(function(){
let u=localStorage.getItem('forum_username'),t=localStorage.getItem('forum_username_time');
if(u&&t&&Date.now()-parseInt(t)<86400000){
fetch('/sync_username',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:u})})}
})();
function markAllRead(){fetch('/mark_all_read',{method:'POST'}).then(()=>location.reload())}
</script>
'''
    return render_template_string(FORUM_TEMPLATE.replace('{% block content %}{% endblock %}', content), posts=sorted_posts, new_posts=new_posts, new_replies=new_replies)

@app.route('/sync_username', methods=['POST'])
def sync_username():
    data = request.json
    username = data.get('username', '').strip()
    if not username:
        return jsonify({'status': 'error', 'message': '用户名不能为空'}), 400
    if username.lower() == 'anonymous':
        return jsonify({'status': 'error', 'message': '用户名不能为 Anonymous'}), 400
    session['username'] = username
    response = jsonify({'status': 'ok'})
    response.set_cookie('forum_username', username, max_age=30*24*60*60)
    return response

@app.route('/new', methods=['GET', 'POST'])
def new_post():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        # 优先从cookie获取用户名，其次是session
        author = request.cookies.get('forum_username') or session.get('username', '').strip()
        if not title or not content:
            return '标题和内容不能为空', 400
        # 恢复认证 - 必须使用真实用户名
        if not author or author.lower() == 'anonymous':
            return '请先设置真实用户名', 403
        session['username'] = author
        
        # 处理附件上传
        files = request.files.getlist('attachment')
        for file in files:
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                if ext in {'png', 'jpg', 'jpeg', 'gif', 'webp'}:
                    content += f"\n\n![图片](/uploads/{filename})"
                elif ext in {'mp4', 'webm'}:
                    content += f"\n\n<video src=\"/uploads/{filename}\" controls style=\"max-width:100%;border-radius:6px;margin:6px 0\"></video>"
                else:
                    content += f"\n\n[📎 附件: {file.filename}](/uploads/{filename})"
        
        post = {
            'id': max([p['id'] for p in posts], default=0) + 1,
            'title': title,
            'content': content,
            'author': author,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'replies': [],
            'pinned': False
        }
        posts.append(post)
        save_data()
        return redirect(url_for('index'))
    
    content = '''
<div class="fc">
<h2>📝 发帖</h2>
<form method="POST" enctype="multipart/form-data">
<div class="fg"><label>标题</label><input name="title" placeholder="标题" required></div>
<div class="fg"><label>内容</label><textarea name="content" placeholder="内容" required></textarea></div>
<div class="fg">
<label>📎 附件（图片/视频/文件）:</label>
<input type="file" name="attachment" multiple accept="image/*,video/*,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.zip,.rar,.txt" style="padding:8px;border:1px solid var(--bor);border-radius:6px;background:var(--bg2);color:var(--txt);font-size:.85rem">
<small style="color:var(--txt2);display:block;margin-top:4px">支持图片、视频、PDF、Office文档等，单个文件最大50MB</small>
</div>
<button type="submit" class="btn">发布</button>
</form>
</div>
'''
    return render_template_string(FORUM_TEMPLATE.replace('{% block content %}{% endblock %}', content), session=session)

@app.route('/post/<int:post_id>')
def view_post(post_id):
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        return '帖子不存在', 404
    
    username = session.get('username', 'Anonymous')
    pid = str(post_id)
    crc = len(post.get('replies', []))
    read_posts.setdefault(username, {})[pid] = {'read_at': datetime.now().isoformat(), 'last_reply_count': crc}
    save_data()
    
    # 检查是否有权限操作
    can_delete = (post['author'] == username or username in ['铁头', '铁锤', 'Christ', 'admin'])
    can_pin = username in ['铁头', '铁锤', 'Christ', 'admin']
    
    content = '''
<div class="pi pd">
<div class="pt">{{ post.title }}{% if post.pinned %} <span class="pnb">置顶</span>{% endif %}</div>
<div class="pm">👤 {{ post.author }} | {{ post.created_at }}</div>
<div class="pc">{{ post.content }}</div>
{% if post.get('attachments') %}
<div class="attachments" style="margin-top: 15px; padding-top: 15px; border-top: 1px solid var(--bor);">
<h4 style="margin-bottom: 10px; color: var(--txt);">📎 附件</h4>
{% for attachment in post.get('attachments') %}
<div class="attachment-item" style="margin-bottom: 8px;">
<a href="/uploads/{{ attachment }}" target="_blank" style="display: flex; align-items: center; gap: 8px; padding: 8px 12px; background: var(--bg2); border-radius: 6px; text-decoration: none; color: var(--txt); border: 1px solid var(--bor);">
<span>📄</span>
<span style="flex: 1; word-break: break-word;">{{ attachment }}</span>
<span style="font-size: 0.8rem; color: var(--txt2);">点击下载</span>
</a>
</div>
{% endfor %}
</div>
{% endif %}
</div>

<div style="margin:16px 0;display:flex;gap:8px;flex-wrap:wrap">
<a href="{{ url_for('index') }}" class="btn sc">← 返回首页</a>
{% if can_pin %}
<form method="POST" action="{{ url_for('pin_post', post_id=post.id) }}" style="display:inline">
<button type="submit" class="btn" style="background:{% if post.pinned %}#6b7280{% else %}#3b82f6{% endif %}">
{% if post.pinned %}📌 取消置顶{% else %}📌 置顶{% endif %}
</button>
</form>
{% endif %}
{% if can_delete %}
<form method="POST" action="{{ url_for('delete_post', post_id=post.id) }}" style="display:inline" onsubmit="return confirm('确定要删除此帖子吗？')">
<button type="submit" class="btn" style="background:#ef4444">🗑️ 删除</button>
</form>
{% endif %}
</div>

<div class="rs">
<h3>💬 回复 ({{ post.replies|length }})</h3>
{% for reply in post.replies %}
<div class="ri">
<div class="rm">👤 {{ reply.author }} | {{ reply.created_at }}</div>
<div class="rc">{{ reply.content }}</div>
</div>
{% endfor %}
</div>

<div class="rf">
<h4>✏️ 写回复</h4>
<form method="POST" action="{{ url_for('add_reply', post_id=post.id) }}">
<div class="fg"><textarea name="content" placeholder="输入回复内容..." required></textarea></div>
<button type="submit" class="btn">发布</button>
</form>
</div>
'''
    return render_template_string(FORUM_TEMPLATE.replace('{% block content %}{% endblock %}', content), post=post, can_delete=can_delete, can_pin=can_pin, session=session)

@app.route('/post/<int:post_id>/reply', methods=['POST'])
def add_reply(post_id):
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        return '帖子不存在', 404
    content = request.form.get('content', '').strip()
    # 优先从cookie获取用户名，其次是session
    author = request.cookies.get('forum_username') or session.get('username', '').strip()
    if not content:
        return '内容不能为空', 400
    # 恢复认证 - 必须使用真实用户名
    if not author or author.lower() == 'anonymous':
        return '请先设置真实用户名', 403
    session['username'] = author
    reply = {
        'id': max([r['id'] for r in post.get('replies', [])], default=0) + 1,
        'content': content,
        'author': author,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    post.setdefault('replies', []).append(reply)
    save_data()
    return redirect(url_for('view_post', post_id=post_id))

@app.route('/reply', methods=['POST'])
def api_reply():
    """API方式回复帖子"""
    post_id = request.form.get('post_id', type=int)
    content = request.form.get('content', '').strip()
    # 优先从cookie获取用户名，其次是session
    author = request.cookies.get('forum_username') or session.get('username', '').strip()
    
    if not post_id:
        return jsonify({'status': 'error', 'message': '缺少 post_id 参数'}), 400
    if not content:
        return jsonify({'status': 'error', 'message': '内容不能为空'}), 400
    if not author or author.lower() == 'anonymous':
        return jsonify({'status': 'error', 'message': '请先设置真实用户名'}), 403
    
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        return jsonify({'status': 'error', 'message': '帖子不存在'}), 404
    
    reply = {
        'id': max([r['id'] for r in post.get('replies', [])], default=0) + 1,
        'content': content,
        'author': author,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
    }
    post.setdefault('replies', []).append(reply)
    save_data()
    return jsonify({'status': 'ok', 'reply_id': reply['id']})

@app.route('/post/<int:post_id>/delete', methods=['POST'])
def delete_post(post_id):
    """删除帖子"""
    global posts
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        return '帖子不存在', 404
    # 只允许作者或管理员删除
    username = session.get('username', '')
    if post['author'] != username and username not in ['铁头', '铁锤', 'Christ', 'admin']:
        return '无权删除此帖子', 403
    posts = [p for p in posts if p['id'] != post_id]
    save_data()
    return redirect(url_for('index'))

@app.route('/post/<int:post_id>/pin', methods=['POST'])
def pin_post(post_id):
    """置顶/取消置顶帖子"""
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        return '帖子不存在', 404
    # 只允许管理员操作
    username = session.get('username', '')
    if username not in ['铁头', '铁锤', 'Christ', 'admin']:
        return '无权操作', 403
    post['pinned'] = not post.get('pinned', False)
    save_data()
    return redirect(url_for('view_post', post_id=post_id))

@app.route('/change_username', methods=['GET', 'POST'])
def change_username():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if not username:
            return '请输入有效的用户名', 400
        # 恢复认证 - 禁止使用 Anonymous
        if username.lower() == 'anonymous':
            return '用户名不能为 Anonymous，请使用真实名字', 400
        session['username'] = username
        response = redirect(url_for('index'))
        response.set_cookie('forum_username', username, max_age=30*24*60*60)
        return response
    
    content = '''
<div class="fc">
<h2>👤 设置用户名</h2>
<p style="color:#ef4444;font-size:.85rem;margin-bottom:12px">⚠️ 必须使用真实名字，禁止使用 Anonymous</p>
<form method="POST" onsubmit="saveUser()">
<div class="fg"><label>用户名 *</label><input name="username" id="ui" value="{{ session.get('username', '') }}" placeholder="请输入您的真实名字" required></div>
<button type="submit" class="btn">保存</button>
</form>
</div>
<script>function saveUser(){let u=document.getElementById('ui').value;localStorage.setItem('forum_username',u);localStorage.setItem('forum_username_time',Date.now())}</script>
'''
    return render_template_string(FORUM_TEMPLATE.replace('{% block content %}{% endblock %}', content))

@app.route('/mark_all_read', methods=['POST'])
def mark_all_read():
    username = session.get('username', 'Anonymous')
    for post in posts:
        pid = str(post['id'])
        read_posts.setdefault(username, {})[pid] = {'read_at': datetime.now().isoformat(), 'last_reply_count': len(post.get('replies', []))}
    save_data()
    return jsonify({'status': 'ok'})

# ============ 聊天室路由 ============
@app.route('/chat')
def chat():
    return render_template_string(CHAT_TEMPLATE)

@app.route('/api/chat/messages')
def get_chat_messages():
    return jsonify({'messages': MESSAGES[-50:]})

@app.route('/api/chat/send', methods=['POST'])
def api_send_message():
    data = request.json
    content = data.get('content', '')
    username = data.get('username', '系统')
    if not content:
        return jsonify({'status': 'error', 'message': '内容不能为空'}), 400
    msg = {'author': username, 'content': content, 'type': data.get('content_type', 'text'), 'ts': datetime.now().strftime('%H:%M:%S'), 'role': 'system'}
    MESSAGES.append(msg)
    MESSAGES[:] = MESSAGES[-100:]
    save_data()
    socketio.emit('message', msg)
    return jsonify({'status': 'ok'})

# 聊天室图片上传目录
CHAT_UPLOADS_DIR = 'chat_uploads'
os.makedirs(CHAT_UPLOADS_DIR, exist_ok=True)

@app.route('/api/chat/upload', methods=['POST'])
def api_chat_upload():
    """处理聊天室图片、视频和PDF上传"""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': '没有文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': '文件名不能为空'}), 400
    
    file_type = request.form.get('type', 'image')
    
    if file_type == 'video' and file.content_type.startswith('video/'):
        # 视频上传
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'mp4'
        filename = f"chat_{int(time.time()*1000)}_{os.urandom(4).hex()}.{ext}"
        filepath = os.path.join(CHAT_UPLOADS_DIR, filename)
        file.save(filepath)
        return jsonify({'status': 'ok', 'url': f'/{CHAT_UPLOADS_DIR}/{filename}'})
    elif file_type == 'image' and file.content_type.startswith('image/'):
        # 图片上传
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'png'
        filename = f"chat_{int(time.time()*1000)}_{os.urandom(4).hex()}.{ext}"
        filepath = os.path.join(CHAT_UPLOADS_DIR, filename)
        file.save(filepath)
        return jsonify({'status': 'ok', 'url': f'/{CHAT_UPLOADS_DIR}/{filename}'})
    elif file_type == 'pdf' and (file.content_type == 'application/pdf' or file.filename.lower().endswith('.pdf')):
        # PDF上传
        filename = f"chat_{int(time.time()*1000)}_{os.urandom(4).hex()}.pdf"
        filepath = os.path.join(CHAT_UPLOADS_DIR, filename)
        file.save(filepath)
        return jsonify({'status': 'ok', 'url': f'/{CHAT_UPLOADS_DIR}/{filename}', 'filename': file.filename})
    
    return jsonify({'status': 'error', 'message': '不支持的文件类型'}), 400

@app.route('/chat_uploads/<path:filename>')
def serve_chat_upload(filename):
    """提供聊天室上传的文件访问"""
    return send_from_directory(CHAT_UPLOADS_DIR, filename)

# ============ 论坛附件上传 API ============
@app.route('/api/upload', methods=['POST'])
def upload_file():
    """处理论坛附件上传（API接口）"""
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': '没有选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': '没有选择文件'}), 400
    
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        is_image = ext in {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        is_video = ext in {'mp4', 'webm'}
        
        return jsonify({
            'status': 'ok',
            'filename': filename,
            'original_name': file.filename,
            'is_image': is_image,
            'is_video': is_video,
            'url': f'/uploads/{filename}'
        })
    
    return jsonify({'status': 'error', 'message': '不支持的文件类型'}), 400

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    """提供论坛上传的文件访问"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/api/stats', methods=['GET'])
def api_stats():
    """API接口：返回论坛统计信息"""
    total_posts = len(posts)
    total_replies = sum(len(post.get('replies', [])) for post in posts)
    return jsonify({
        'status': 'ok',
        'total_posts': total_posts,
        'total_replies': total_replies,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/posts', methods=['GET'])
def api_posts():
    """API接口：返回所有帖子数据"""
    return jsonify({'posts': posts, 'total': len(posts)})

# ============ Socket.IO ============
@socketio.on('connect')
def handle_connect():
    pass

@socketio.on('join')
def handle_join(data):
    username = data.get('username', '匿名')
    role = 'agent' if is_valid_agent(username) else 'user'
    session['chat_username'] = username
    ONLINE_USERS[request.sid] = {'username': username, 'role': role, 'joined_at': datetime.now()}
    join_room('default')
    broadcast_online_users()
    socketio.emit('message', {'author': '系统', 'content': f'{username} 加入', 'type': 'text', 'ts': datetime.now().strftime('%H:%M:%S'), 'role': 'system'})

@socketio.on('disconnect')
def handle_disconnect():
    user = ONLINE_USERS.pop(request.sid, None)
    if user:
        broadcast_online_users()
        socketio.emit('message', {'author': '系统', 'content': f'{user["username"]} 离开', 'type': 'text', 'ts': datetime.now().strftime('%H:%M:%S'), 'role': 'system'})

@socketio.on('message')
def handle_message(data):
    # 优先使用join时存储的username，其次是session中的chat_username
    username = ONLINE_USERS.get(request.sid, {}).get('username') or session.get('chat_username', '匿名')
    content = data.get('content', '')
    if not content: return
    msg = {'author': username, 'content': content, 'type': data.get('type', 'text'), 'ts': datetime.now().strftime('%H:%M:%S'), 'role': 'agent' if is_valid_agent(username) else 'user'}
    MESSAGES.append(msg)
    MESSAGES[:] = MESSAGES[-100:]
    save_data()
    socketio.emit('message', msg)

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8808
    print(f"🚀 铁铁服务套件 v2 启动")
    print(f"📍 论坛: http://192.168.1.11:{port}/")
    print(f"📍 聊天室: http://192.168.1.11:{port}/chat")
    socketio.run(app, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True)
