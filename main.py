import uuid
import asyncio
from fastapi import FastAPI, Request, Response, HTTPException, Cookie
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import aiosqlite

from database import DB_NAME, init_db, get_lead_text, init_session, get_session_count, atomic_increment_count, seed_dummy_data
from locks import get_lead_lock
from faiss_cache import get_index_from_cache, set_index_in_cache
from rate_limiter import gemini_rpm_limiter, gemini_concurrency_semaphore
from rag_engine import build_faiss_index, retrieve_context, generate_answer
from models import MessageRequest, MessageResponse

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    await init_db()
    await seed_dummy_data()

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>AI Assistant</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
    body{cursor:none;font-family:'Inter',sans-serif;background:#0a0a0f;color:#e2e8f0;height:100vh;overflow:hidden}
    #cursor-dot{width:8px;height:8px;background:#7c3aed;border-radius:50%;position:fixed;pointer-events:none;z-index:9999;transform:translate(-50%,-50%);transition:width .15s,height .15s,background .15s}
    #cursor-ring{width:36px;height:36px;border:2px solid rgba(124,58,237,.5);border-radius:50%;position:fixed;pointer-events:none;z-index:9998;transform:translate(-50%,-50%);transition:width .2s,height .2s,border-color .2s}
    #bg-canvas{position:fixed;inset:0;z-index:0}
    html,body{height:100%}
    .page-wrapper{position:relative;z-index:1;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;padding:16px}
    .chat-card{width:100%;max-width:720px;height:88vh;max-height:800px;display:flex;flex-direction:column;background:rgba(255,255,255,.04);backdrop-filter:blur(24px) saturate(180%);border:1px solid rgba(255,255,255,.08);border-radius:24px;box-shadow:0 32px 80px rgba(0,0,0,.6),0 0 0 1px rgba(124,58,237,.12);overflow:hidden}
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
    .bubble{max-width:72%;padding:12px 16px;border-radius:18px;font-size:14px;line-height:1.65}
    .bubble.bot{background:rgba(124,58,237,.15);border:1px solid rgba(124,58,237,.25);border-bottom-left-radius:4px;color:#e2e8f0}
    .bubble.user{background:linear-gradient(135deg,#7c3aed,#6d28d9);border-bottom-right-radius:4px;color:#fff;box-shadow:0 4px 20px rgba(124,58,237,.3)}
    .typing-row{display:flex;gap:10px;align-items:flex-end}
    .typing-bubble{background:rgba(124,58,237,.15);border:1px solid rgba(124,58,237,.2);border-radius:18px;border-bottom-left-radius:4px;padding:12px 18px;display:flex;gap:5px;align-items:center}
    .dot{width:7px;height:7px;border-radius:50%;background:#a78bfa}
    .dot:nth-child(1){animation:bounce .9s 0s infinite}
    .dot:nth-child(2){animation:bounce .9s .15s infinite}
    .dot:nth-child(3){animation:bounce .9s .30s infinite}
    @keyframes bounce{0%,80%,100%{transform:translateY(0);opacity:.4}40%{transform:translateY(-6px);opacity:1}}
    .suggestions{display:flex;flex-wrap:wrap;gap:8px;padding:0 20px 12px}
    .suggestion-chip{padding:6px 14px;border-radius:20px;font-size:12px;background:rgba(124,58,237,.12);border:1px solid rgba(124,58,237,.25);color:#a78bfa;cursor:none;transition:all .2s;font-family:'Inter',sans-serif}
    .suggestion-chip:hover{background:rgba(124,58,237,.28);border-color:rgba(124,58,237,.5);transform:translateY(-1px)}
    .input-bar{display:flex;gap:10px;align-items:center;padding:14px 20px;border-top:1px solid rgba(255,255,255,.07);background:rgba(0,0,0,.2);flex-shrink:0}
    #msg{flex:1;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:14px;padding:12px 18px;color:#f1f5f9;font-size:14px;font-family:'Inter',sans-serif;outline:none;transition:border-color .2s,box-shadow .2s;cursor:none}
    #msg::placeholder{color:#475569}
    #msg:focus{border-color:rgba(124,58,237,.6);box-shadow:0 0 0 3px rgba(124,58,237,.15)}
    #send-btn{width:46px;height:46px;border-radius:14px;border:none;background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff;font-size:18px;display:flex;align-items:center;justify-content:center;cursor:none;transition:transform .15s,box-shadow .15s;box-shadow:0 4px 15px rgba(124,58,237,.4);flex-shrink:0}
    #send-btn:hover{transform:scale(1.08);box-shadow:0 6px 22px rgba(124,58,237,.6)}
    #send-btn:active{transform:scale(.95)}
    #send-btn:disabled{opacity:.4;transform:none}
  </style>
</head>
<body>
<div id="cursor-dot"></div>
<div id="cursor-ring"></div>
<canvas id="bg-canvas"></canvas>

<div class="page-wrapper">
  <div class="chat-card">
    <div class="chat-header">
      <div class="avatar">&#129302;</div>
      <div class="header-info">
        <h1>AI Business Assistant</h1>
        <p>Trained on real website data</p>
      </div>
      <div class="status-dot"></div>
    </div>

    <div class="messages" id="messages">
      <div class="msg-row">
        <div class="msg-avatar bot-av">&#129302;</div>
        <div class="bubble bot">Hello! I am an AI assistant trained on this business website. Ask me anything about their products, services, pricing, or how to contact them!</div>
      </div>
    </div>

    <div class="suggestions" id="suggestions">
      <button class="suggestion-chip" onclick="quickSend(this)">What do you sell?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">How to contact you?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">What are your prices?</button>
      <button class="suggestion-chip" onclick="quickSend(this)">Do you deliver?</button>
    </div>

    <div class="input-bar">
      <input id="msg" type="text" placeholder="Ask anything about this business..." autocomplete="off"/>
      <button id="send-btn" onclick="sendMessage()">&#10148;</button>
    </div>
  </div>
</div>

<script>
// Custom cursor
const dot=document.getElementById('cursor-dot'),ring=document.getElementById('cursor-ring');
let mx=0,my=0,rx=0,ry=0;
document.addEventListener('mousemove',e=>{mx=e.clientX;my=e.clientY});
(function anim(){dot.style.left=mx+'px';dot.style.top=my+'px';rx+=(mx-rx)*.12;ry+=(my-ry)*.12;ring.style.left=rx+'px';ring.style.top=ry+'px';requestAnimationFrame(anim)})();
document.querySelectorAll('button,input').forEach(el=>{
  el.addEventListener('mouseenter',()=>{dot.style.width='14px';dot.style.height='14px';ring.style.width='50px';ring.style.height='50px';ring.style.borderColor='rgba(124,58,237,.8)'});
  el.addEventListener('mouseleave',()=>{dot.style.width='8px';dot.style.height='8px';ring.style.width='36px';ring.style.height='36px';ring.style.borderColor='rgba(124,58,237,.5)'});
});

// Particle canvas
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
    P.slice(i+1).forEach(q=>{
      const d=Math.hypot(p.x-q.x,p.y-q.y);
      if(d<110){ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.strokeStyle='rgba(124,58,237,'+((1-d/110)*.18)+')';ctx.lineWidth=.6;ctx.stroke()}
    });
  });
  requestAnimationFrame(draw);
})();

// Chat
const leadId="{lead_id}";
let sessionId="";
const sc=document.cookie.split('; ').find(r=>r.startsWith('session_id='));
if(sc)sessionId=sc.split('=')[1];
const input=document.getElementById('msg'),msgs=document.getElementById('messages'),sendBtn=document.getElementById('send-btn'),sugg=document.getElementById('suggestions');

function addMsg(text,who){
  const isUser=who==='user',row=document.createElement('div');
  row.className='msg-row'+(isUser?' user':'');
  row.innerHTML='<div class="msg-avatar '+(isUser?'user-av':'bot-av')+'">'+(isUser?'&#129489;':'&#129302;')+'</div><div class="bubble '+who+'">'+text+'</div>';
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
    const data=await res.json();hideTyping();addMsg(data.reply||'Sorry, something went wrong.','bot');
  }catch(err){hideTyping();addMsg('Connection error. Please try again.','bot');}
  finally{sendBtn.disabled=false;input.focus()}
}
</script>
</body>
</html>"""


@app.get("/chat/{lead_id}", response_class=HTMLResponse)
async def chat_endpoint(lead_id: str, response: Response):
    # 1. Fetch scraped text
    scraped_text = await get_lead_text(lead_id)
    if not scraped_text:
        raise HTTPException(status_code=404, detail="Lead not found")

    # 2. Acquire per-lead lock to prevent thundering herd
    lock = get_lead_lock(lead_id)
    async with lock:
        cached_data = get_index_from_cache(lead_id)
        if cached_data is None:
            index, chunks = await build_faiss_index(scraped_text)
            set_index_in_cache(lead_id, index, chunks)

    # 3. Create session
    session_id = str(uuid.uuid4())
    response.set_cookie(key="session_id", value=session_id, httponly=False)
    await init_session(session_id, lead_id)

    return HTML_TEMPLATE.replace("{lead_id}", lead_id)


@app.post("/message", response_model=MessageResponse)
async def message_endpoint(req: MessageRequest):
    current_count = await get_session_count(req.session_id)

    if current_count >= 20:
        return MessageResponse(reply="You have reached the message limit for this demo. Please contact the business directly for more information.")

    await gemini_rpm_limiter.acquire()
    await gemini_concurrency_semaphore.acquire()

    try:
        lead_id = None
        async with aiosqlite.connect(DB_NAME) as db:
            async with db.execute("SELECT lead_id FROM sessions WHERE session_id = ?", (req.session_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    lead_id = row[0]

        if not lead_id:
            return MessageResponse(reply="Session expired. Please refresh the page.")

        cached_data = get_index_from_cache(lead_id)
        if not cached_data:
            scraped_text = await get_lead_text(lead_id)
            if scraped_text:
                lock = get_lead_lock(lead_id)
                async with lock:
                    cached_data = get_index_from_cache(lead_id)
                    if not cached_data:
                        index, chunks = await build_faiss_index(scraped_text)
                        set_index_in_cache(lead_id, index, chunks)
                        cached_data = (index, chunks)
            else:
                return MessageResponse(reply="Lead data not found.")

        index, chunks = cached_data
        context = await retrieve_context(index, chunks, req.message)
        reply_text = await generate_answer(context, req.message)

    except Exception as e:
        print(f"Error: {e}")
        reply_text = "I'm having trouble connecting right now. Please try again."
    finally:
        gemini_concurrency_semaphore.release()

    await atomic_increment_count(req.session_id)
    return MessageResponse(reply=reply_text)
