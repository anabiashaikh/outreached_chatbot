def get_business_login_html():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Business Login</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    body { font-family: 'Inter', sans-serif; background: #0a0a0f; color: #e2e8f0; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }
    .card { background: rgba(255,255,255,0.05); padding: 40px; border-radius: 20px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }
    h2 { margin-bottom: 24px; color: #f1f5f9; }
    input { width: 100%; padding: 14px; margin-bottom: 16px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.2); background: rgba(0,0,0,0.3); color: white; box-sizing: border-box; }
    button { width: 100%; padding: 14px; border-radius: 10px; border: none; background: #7c3aed; color: white; font-weight: 600; cursor: pointer; transition: 0.2s; }
    button:hover { background: #6d28d9; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Client Login</h2>
    <form method="POST" action="/login">
      <input type="email" name="email" placeholder="Enter your business email" required />
      <button type="submit">Access Chatbot</button>
    </form>
  </div>
</body>
</html>"""

def get_admin_login_html():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Admin Login</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    body { font-family: 'Inter', sans-serif; background: #0a0a0f; color: #e2e8f0; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }
    .card { background: rgba(255,255,255,0.05); padding: 40px; border-radius: 20px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }
    h2 { margin-bottom: 24px; color: #f1f5f9; }
    input { width: 100%; padding: 14px; margin-bottom: 16px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.2); background: rgba(0,0,0,0.3); color: white; box-sizing: border-box; }
    button { width: 100%; padding: 14px; border-radius: 10px; border: none; background: #2563eb; color: white; font-weight: 600; cursor: pointer; transition: 0.2s; }
    button:hover { background: #1d4ed8; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Admin Dashboard</h2>
    <form method="POST" action="/admin/login">
      <input type="password" name="password" placeholder="Enter Admin Password" required />
      <button type="submit">Login</button>
    </form>
  </div>
</body>
</html>"""

def get_admin_dashboard_html(stats, leads):
    leads_html = ""
    for lead in leads:
        scraped_badge = "<span style='color:#22c55e'>Yes</span>" if lead["is_scraped"] else "<span style='color:#ef4444'>No</span>"
        email_badge = "<span style='color:#22c55e'>Sent</span>" if lead["email_sent"] else "<span style='color:#94a3b8'>Pending</span>"
        leads_html += f"""
        <tr>
            <td>{lead["company_name"] or 'Unknown'}</td>
            <td>{lead["email"]}</td>
            <td>{scraped_badge}</td>
            <td>{email_badge}</td>
            <td><a href="/admin/logs/{lead["lead_id"]}" style="color: #7c3aed; text-decoration: none;">View Logs</a></td>
        </tr>
        """
        
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Admin Dashboard</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{ max-width: 100vw; overflow-x: hidden; }}
    body {{ font-family: 'Inter', sans-serif; background: #0a0a0f; color: #e2e8f0; margin: 0; padding: 20px; }}
    .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; }}
    .stats-container {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 40px; }}
    .stat-card {{ background: rgba(255,255,255,0.05); padding: 24px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.1); }}
    .stat-card h3 {{ margin: 0 0 10px 0; color: #94a3b8; font-size: 14px; font-weight: 500; }}
    .stat-card .value {{ font-size: 32px; font-weight: 700; color: #f8fafc; }}
    .leads-section {{ background: rgba(255,255,255,0.02); padding: 20px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.05); width: 100%; max-width: 100%; box-sizing: border-box; }}
    .leads-section h2 {{ margin-top: 0; margin-bottom: 20px; }}
    .table-container {{ width: 100%; max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; display: block; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 700px; }}
    th, td {{ padding: 16px; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.05); }}
    th {{ font-weight: 600; color: #94a3b8; cursor: pointer; user-select: none; white-space: nowrap; }}
    th:hover {{ color: #f8fafc; }}
    tr:hover {{ background: rgba(255,255,255,0.04); }}
  </style>
</head>
<body>
  <div class="header">
    <h1>Pipeline Dashboard</h1>
    <a href="/admin/logout" style="color: #ef4444; text-decoration: none;">Logout</a>
  </div>
  
  <div class="stats-container">
    <div class="stat-card">
      <h3>Total Leads</h3>
      <div class="value">{stats['total']}</div>
    </div>
    <div class="stat-card">
      <h3>Scraped & Ready</h3>
      <div class="value">{stats['scraped']}</div>
    </div>
    <div class="stat-card">
      <h3>Emails Sent</h3>
      <div class="value">{stats['emailed']}</div>
    </div>
  </div>

  <div class="leads-section">
    <div class="leads-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
      <h2 style="margin: 0;">All Leads</h2>
      <div class="sort-options">
        <label for="sortDropdown" style="color: #94a3b8; font-size: 14px; margin-right: 10px;">Sort By:</label>
        <select id="sortDropdown" onchange="handleSort(this.value)" style="background: rgba(255,255,255,0.05); color: #e2e8f0; border: 1px solid rgba(255,255,255,0.1); padding: 8px 12px; border-radius: 8px; font-family: 'Inter', sans-serif; outline: none; cursor: pointer;">
          <option value="none" style="background: #0a0a0f;">Default</option>
          <option value="scraped_first" style="background: #0a0a0f;">Scraped First</option>
          <option value="not_scraped" style="background: #0a0a0f;">Not Scraped First</option>
          <option value="email_sent" style="background: #0a0a0f;">Email Sent First</option>
          <option value="email_pending" style="background: #0a0a0f;">Email Pending First</option>
        </select>
      </div>
    </div>
    <div class="table-container">
    <table id="leadsTable">
      <thead>
        <tr>
          <th onclick="sortTable(0)">Company &#x21C5;</th>
          <th onclick="sortTable(1)">Email &#x21C5;</th>
          <th onclick="sortTable(2)">Scraped &#x21C5;</th>
          <th onclick="sortTable(3)">Email Status &#x21C5;</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        {leads_html}
      </tbody>
    </table>
  </div>

  <script>
    function handleSort(val) {{
      if (val === 'scraped_first') sortTable(2, 'desc');
      else if (val === 'not_scraped') sortTable(2, 'asc');
      else if (val === 'email_sent') sortTable(3, 'desc');
      else if (val === 'email_pending') sortTable(3, 'asc');
      else window.location.reload();
    }}

    function sortTable(n, forceDir) {{
      var table, rows, switching, i, x, y, shouldSwitch, dir, switchcount = 0;
      table = document.getElementById("leadsTable");
      switching = true;
      dir = forceDir ? forceDir : "asc"; 
      while (switching) {{
        switching = false;
        rows = table.rows;
        for (i = 1; i < (rows.length - 1); i++) {{
          shouldSwitch = false;
          x = rows[i].getElementsByTagName("TD")[n];
          y = rows[i + 1].getElementsByTagName("TD")[n];
          if (dir == "asc") {{
            if (x.innerHTML.toLowerCase() > y.innerHTML.toLowerCase()) {{
              shouldSwitch = true;
              break;
            }}
          }} else if (dir == "desc") {{
            if (x.innerHTML.toLowerCase() < y.innerHTML.toLowerCase()) {{
              shouldSwitch = true;
              break;
            }}
          }}
        }}
        if (shouldSwitch) {{
          rows[i].parentNode.insertBefore(rows[i + 1], rows[i]);
          switching = true;
          switchcount ++;      
        }} else {{
          if (switchcount == 0 && !forceDir && dir == "asc") {{
            dir = "desc";
            switching = true;
          }}
        }}
      }}
    }}
  </script>
  </div>
</body>
</html>"""

def get_admin_logs_html(lead_id, sessions):
    sessions_html = ""
    for s in sessions:
        sessions_html += f"<div class='session-box'><h3>Session: {s['session_id']} ({s['message_count']} msgs)</h3><div class='msg-list'>"
        for msg in s['history']:
            role_color = "#3b82f6" if msg['role'] == "user" else "#7c3aed"
            sessions_html += f"<div style='margin-bottom:8px;'><strong style='color:{role_color}'>{msg['role'].upper()}:</strong> {msg['content']} <span style='color:#64748b;font-size:12px;'>({msg['timestamp']})</span></div>"
        sessions_html += "</div></div>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Logs - {lead_id}</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    body {{ font-family: 'Inter', sans-serif; background: #0a0a0f; color: #e2e8f0; margin: 0; padding: 40px; }}
    .header {{ margin-bottom: 30px; display: flex; align-items: center; gap: 20px; }}
    .session-box {{ background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
    .session-box h3 {{ margin-top: 0; color: #f1f5f9; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 10px; }}
    .msg-list {{ display: flex; flex-direction: column; gap: 10px; }}
  </style>
</head>
<body>
  <div class="header">
    <a href="/admin/dashboard" style="color: #94a3b8; text-decoration: none;">&larr; Back</a>
    <h2>Chat Logs for {lead_id}</h2>
  </div>
  {sessions_html if sessions else "<p>No chat sessions found for this lead.</p>"}
</body>
</html>"""

def get_chat_ui_html(lead_id, chat_history_json, sessions_json):
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>AI Assistant</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <style>
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    body{font-family:'Inter',sans-serif;background:#0a0a0f;color:#e2e8f0;height:100vh;overflow:hidden; display:flex;}
    #bg-canvas{position:fixed;inset:0;z-index:0;pointer-events:none;}
    
    /* Sidebar */
    .sidebar { width: 280px; background: rgba(0,0,0,0.6); border-right: 1px solid rgba(255,255,255,0.08); display: flex; flex-direction: column; z-index: 10; backdrop-filter: blur(20px); }
    .sidebar-header { padding: 20px; border-bottom: 1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; }
    .sidebar-title { font-weight: 600; font-size: 16px; }
    .logout-btn { color: #ef4444; text-decoration: none; font-size: 13px; }
    .session-list { flex: 1; overflow-y: auto; padding: 10px; }
    .session-item { padding: 12px 16px; border-radius: 8px; margin-bottom: 6px; cursor: pointer; transition: 0.2s; font-size: 14px; color: #94a3b8; display:flex; align-items:center; gap: 10px;}
    .session-item:hover { background: rgba(255,255,255,0.05); color: #f1f5f9; }
    .session-item.active { background: rgba(124,58,237,0.15); color: #a78bfa; border: 1px solid rgba(124,58,237,0.3); }
    .new-chat-btn { margin: 16px; padding: 12px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: white; cursor: pointer; transition:0.2s; font-weight:500;}
    .new-chat-btn:hover { background: rgba(255,255,255,0.1); }

    /* Main Chat */
    .main-content { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; position:relative; z-index:1; padding: 16px;}
    .chat-card{width:100%;max-width:760px;height:90vh;display:flex;flex-direction:column;background:rgba(255,255,255,.04);backdrop-filter:blur(24px) saturate(180%);border:1px solid rgba(255,255,255,.08);border-radius:24px;box-shadow:0 32px 80px rgba(0,0,0,.6),0 0 0 1px rgba(124,58,237,.12);overflow:hidden}
    .chat-header{display:flex;align-items:center;gap:14px;padding:18px 24px;background:linear-gradient(135deg,rgba(124,58,237,.18),rgba(59,130,246,.1));border-bottom:1px solid rgba(255,255,255,.07);flex-shrink:0}
    .avatar{width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,#7c3aed,#3b82f6);display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0;box-shadow:0 0 20px rgba(124,58,237,.5);animation:pulse-glow 2.5s ease-in-out infinite}
    @keyframes pulse-glow{0%,100%{box-shadow:0 0 20px rgba(124,58,237,.5)}50%{box-shadow:0 0 35px rgba(124,58,237,.85)}}
    .header-info h1{font-size:15px;font-weight:600;color:#f1f5f9}
    .header-info p{font-size:12px;color:#94a3b8;margin-top:2px}
    .status-dot{width:8px;height:8px;border-radius:50%;background:#22c55e;margin-left:auto;flex-shrink:0;box-shadow:0 0 8px #22c55e;animation:blink 2s ease-in-out infinite}
    @keyframes blink{0%,100%{opacity:1}50%{opacity:.4}}
    .messages{flex:1;overflow-y:auto;padding:24px 20px;display:flex;flex-direction:column;gap:16px;scroll-behavior:smooth}
    .messages::-webkit-scrollbar{width:4px}
    .messages::-webkit-scrollbar-track{background:transparent}
    .messages::-webkit-scrollbar-thumb{background:rgba(255,255,255,.1);border-radius:4px}
    .msg-row{display:flex;gap:10px;align-items:flex-end;animation:slide-up .35s ease}
    .msg-row.user{flex-direction:row-reverse}
    @keyframes slide-up{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
    .msg-avatar{width:32px;height:32px;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;font-size:14px}
    .msg-avatar.bot-av{background:linear-gradient(135deg,#7c3aed,#3b82f6)}
    .msg-avatar.user-av{background:linear-gradient(135deg,#0f172a,#1e293b);border:1px solid rgba(255,255,255,.12)}
    .bubble{max-width:72%;padding:12px 16px;border-radius:18px;font-size:14px;line-height:1.65; white-space: pre-wrap;}
    .bubble.bot{background:rgba(124,58,237,.15);border:1px solid rgba(124,58,237,.25);border-bottom-left-radius:4px;color:#e2e8f0}
    .bubble.user{background:linear-gradient(135deg,#7c3aed,#6d28d9);border-bottom-right-radius:4px;color:#fff;box-shadow:0 4px 20px rgba(124,58,237,.3)}
    .bubble p{margin-top:0;margin-bottom:8px}
    .bubble p:last-child{margin-bottom:0}
    .bubble ul,.bubble ol{margin-top:0;margin-bottom:8px;padding-left:20px}
    .bubble li{margin-bottom:4px}
    .bubble strong{color:#fff}
    .bubble code{background:rgba(0,0,0,.3);padding:2px 4px;border-radius:4px;font-family:monospace}
    .typing-row{display:flex;gap:10px;align-items:flex-end}
    .typing-bubble{background:rgba(124,58,237,.15);border:1px solid rgba(124,58,237,.2);border-radius:18px;border-bottom-left-radius:4px;padding:12px 18px;display:flex;gap:5px;align-items:center}
    .dot{width:7px;height:7px;border-radius:50%;background:#a78bfa}
    .dot:nth-child(1){animation:bounce .9s 0s infinite}
    .dot:nth-child(2){animation:bounce .9s .15s infinite}
    .dot:nth-child(3){animation:bounce .9s .30s infinite}
    @keyframes bounce{0%,80%,100%{transform:translateY(0);opacity:.4}40%{transform:translateY(-6px);opacity:1}}
    .suggestions{display:flex;flex-wrap:wrap;gap:8px;padding:0 20px 12px}
    .suggestion-chip{padding:6px 14px;border-radius:20px;font-size:12px;background:rgba(124,58,237,.12);border:1px solid rgba(124,58,237,.25);color:#a78bfa;cursor:pointer;transition:all .2s;font-family:'Inter',sans-serif}
    .suggestion-chip:hover{background:rgba(124,58,237,.28);border-color:rgba(124,58,237,.5);transform:translateY(-1px)}
    .input-bar{display:flex;gap:10px;align-items:center;padding:14px 20px;border-top:1px solid rgba(255,255,255,.07);background:rgba(0,0,0,.2);flex-shrink:0}
    #msg{flex:1;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:14px;padding:12px 18px;color:#f1f5f9;font-size:14px;font-family:'Inter',sans-serif;outline:none;transition:border-color .2s,box-shadow .2s;}
    #msg::placeholder{color:#475569}
    #msg:focus{border-color:rgba(124,58,237,.6);box-shadow:0 0 0 3px rgba(124,58,237,.15)}
    #send-btn{width:46px;height:46px;border-radius:14px;border:none;background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff;font-size:18px;display:flex;align-items:center;justify-content:center;cursor:pointer;transition:transform .15s,box-shadow .15s;box-shadow:0 4px 15px rgba(124,58,237,.4);flex-shrink:0}
    #send-btn:hover{transform:scale(1.08);box-shadow:0 6px 22px rgba(124,58,237,.6)}
    #send-btn:active{transform:scale(.95)}
    #send-btn:disabled{opacity:.4;transform:none}
  </style>
</head>
<body>
<canvas id="bg-canvas"></canvas>

<div class="sidebar">
    <div class="sidebar-header">
        <div class="sidebar-title">Recent Chats</div>
        <a href="/logout" class="logout-btn">Logout</a>
    </div>
    <button class="new-chat-btn" onclick="startNewChat()">+ New Chat</button>
    <div class="session-list" id="session-list">
        <!-- Sessions will be injected here -->
    </div>
</div>

<div class="main-content">
  <div class="chat-card">
    <div class="chat-header">
      <div class="avatar">&#129302;</div>
      <div class="header-info">
        <h1>AI Business Assistant</h1>
        <p>Trained on your website data</p>
      </div>
      <div class="status-dot"></div>
    </div>

    <div class="messages" id="messages">
      <!-- Chat history injected here -->
    </div>

    <div class="suggestions" id="suggestions">
      <button class="suggestion-chip" onclick="quickSend(this)">What do you sell?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">How to contact you?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">What are your prices?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">Do you deliver?</button>
    </div>

    <div class="input-bar">
      <input id="msg" type="text" placeholder="Ask anything about your business..." autocomplete="off"/>
      <button id="send-btn" onclick="sendMessage()">&#10148;</button>
    </div>
  </div>
</div>

<script>
// Particle canvas (kept for aesthetics)
const canvas=document.getElementById('bg-canvas'),ctx=canvas.getContext('2d');
function resize(){canvas.width=innerWidth;canvas.height=innerHeight}resize();window.addEventListener('resize',resize);
const P=Array.from({length:55},()=>({x:Math.random()*innerWidth,y:Math.random()*innerHeight,r:Math.random()*1.8+.4,vx:(Math.random()-.5)*.35,vy:(Math.random()-.5)*.35,a:Math.random()*.5+.1}));
(function draw(){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  [{x:canvas.width*.15,y:canvas.height*.3,r:260,c:'rgba(124,58,237,'},{x:canvas.width*.85,y:canvas.height*.7,r:200,c:'rgba(59,130,246,'},{x:canvas.width*.5,y:canvas.height*.85,r:180,c:'rgba(139,92,246,'}].forEach(b=>{
    const g=ctx.createRadialGradient(b.x,b.y,0,b.x,b.y,b.r);g.addColorStop(0,b.c+'.07)');g.addColorStop(1,b.c+'0)');
    ctx.fillStyle=g;ctx.beginPath();ctx.arc(b.x,b.y,b.r,0,Math.PI*2);ctx.fill();
  });
  P.forEach((p,i)=>{
    p.x+=p.vx;p.y+=p.vy;
    if(p.x<0)p.x=canvas.width;if(p.x>canvas.width)p.x=0;
    if(p.y<0)p.y=canvas.height;if(p.y>canvas.height)p.y=0;
    ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);ctx.fillStyle='rgba(167,139,250,'+p.a+')';ctx.fill();
  });
  requestAnimationFrame(draw);
})();

// Data injected from server
const leadId = "__LEAD_ID__";
const chatHistory = __CHAT_HISTORY__;
const sessionsList = __SESSIONS_LIST__;


let sessionId = "";
const sc = document.cookie.split('; ').find(r=>r.startsWith('session_id='));
if(sc) sessionId = sc.split('=')[1];

const input=document.getElementById('msg'), msgs=document.getElementById('messages'), sendBtn=document.getElementById('send-btn'), sugg=document.getElementById('suggestions');
const sessList = document.getElementById('session-list');

function renderSessions() {
    sessList.innerHTML = "";
    sessionsList.forEach((s, idx) => {
        const div = document.createElement('div');
        div.className = "session-item" + (s.session_id === sessionId ? " active" : "");
        div.innerHTML = `&#128172; Chat ${sessionsList.length - idx} <span style="margin-left:auto;font-size:11px;opacity:0.6">${s.message_count} msgs</span>`;
        div.onclick = () => window.location.href = `/chat?session_id=${s.session_id}`;
        sessList.appendChild(div);
    });
}

function renderHistory() {
    msgs.innerHTML = "";
    if (chatHistory.length === 0) {
        addMsg('Hello! I am an AI assistant trained on your website. Try asking me something!', 'bot');
    } else {
        sugg.style.display = 'none'; // hide suggestions if we have history
        chatHistory.forEach(msg => {
            addMsg(msg.content, msg.role);
        });
    }
}

function startNewChat() {
    document.cookie = "session_id=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/;";
    window.location.href = "/chat";
}

function escapeHTML(str) {
  return str.replace(/[&<>'"]/g, 
    tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
  );
}
function addMsg(text,who){
  const isUser=who==='user',row=document.createElement('div');
  row.className='msg-row'+(isUser?' user':'');
  let content = text;
  if (!isUser && typeof marked !== 'undefined') {
    content = marked.parse(text);
  } else {
    content = escapeHTML(text);
  }
  row.innerHTML='<div class="msg-avatar '+(isUser?'user-av':'bot-av')+'">'+(isUser?'&#129489;':'&#129302;')+'</div><div class="bubble '+who+'">'+content+'</div>';
  msgs.appendChild(row);msgs.scrollTop=msgs.scrollHeight;
}
function showTyping(){const row=document.createElement('div');row.className='typing-row';row.id='typing-indicator';row.innerHTML='<div class="msg-avatar bot-av">&#129302;</div><div class="typing-bubble"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';msgs.appendChild(row);msgs.scrollTop=msgs.scrollHeight}
function hideTyping(){const t=document.getElementById('typing-indicator');if(t)t.remove()}
function quickSend(btn){input.value=btn.textContent;sugg.style.display='none';sendMessage()}
input.addEventListener('keydown',e=>{if(e.key==='Enter')sendMessage()});

async function sendMessage(){
  const text=input.value.trim();if(!text)return;
  input.value='';sendBtn.disabled=true;sugg.style.display='none';
  addMsg(text,'user');showTyping();
  try{
    const res=await fetch('/message',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:sessionId,message:text})});
    const data=await res.json();hideTyping();
    if (data.session_id && !sessionId) {
        sessionId = data.session_id;
        document.cookie = "session_id=" + sessionId + "; path=/";
        const div = document.createElement('div');
        div.className = "session-item active";
        div.innerHTML = `&#128172; Chat ${sessionsList.length + 1} <span style="margin-left:auto;font-size:11px;opacity:0.6">1 msgs</span>`;
        div.onclick = () => window.location.href = `/chat?session_id=${sessionId}`;
        sessList.prepend(div);
    }
    addMsg(data.reply||'Sorry, something went wrong.','bot');
  }catch(err){hideTyping();addMsg('Connection error. Please try again.','bot');}
  finally{sendBtn.disabled=false;input.focus()}
}

// Init
renderSessions();
renderHistory();
</script>
</body>
</html>"""
    
    return html_content.replace("__LEAD_ID__", lead_id)\
                       .replace("__CHAT_HISTORY__", chat_history_json)\
                       .replace("__SESSIONS_LIST__", sessions_json)
