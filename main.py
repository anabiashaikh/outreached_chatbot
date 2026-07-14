import os
import uuid
import json
import asyncio
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException, Cookie, Form, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

from database import (
    init_pool, close_pool, init_db, get_lead_text, init_session, get_session_count, 
    atomic_increment_count, seed_dummy_data, add_message_to_history,
    get_chat_history, get_all_sessions_for_lead, verify_lead_login, 
    get_all_leads, get_pipeline_stats
)
from locks import get_lead_lock
from faiss_cache import get_index_from_cache, set_index_in_cache
from rate_limiter import gemini_rpm_limiter, gemini_concurrency_semaphore
from rag_engine import build_faiss_index, retrieve_context, generate_answer
from models import MessageRequest, MessageResponse

from templates import (
    get_business_login_html, get_admin_login_html, 
    get_admin_dashboard_html, get_admin_logs_html, get_chat_ui_html
)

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
    await init_pool()
    await init_db()
    await seed_dummy_data()

@app.on_event("shutdown")
async def shutdown_event():
    await close_pool()

# ---------------------------------------------------------
# DEPENDENCIES
# ---------------------------------------------------------
def get_current_user(auth_token: Optional[str] = Cookie(None)):
    if not auth_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return auth_token

def get_current_admin(admin_token: Optional[str] = Cookie(None)):
    if not admin_token or admin_token != "admin_authenticated":
        raise HTTPException(status_code=401, detail="Not authorized")
    return admin_token

# ---------------------------------------------------------
# BUSINESS ROUTES
# ---------------------------------------------------------
@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return get_business_login_html()

@app.post("/login")
async def login_post(response: Response, email: str = Form(...)):
    lead_id = await verify_lead_login(email)
    if lead_id:
        response = RedirectResponse(url="/chat", status_code=303)
        response.set_cookie(key="auth_token", value=lead_id, httponly=True)
        return response
    return HTMLResponse(content="<script>alert('Email not found in our leads database'); window.location.href='/login';</script>")

@app.get("/logout")
async def logout(response: Response):
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("auth_token")
    response.delete_cookie("session_id")
    return response

@app.get("/chat", response_class=HTMLResponse)
async def chat_endpoint(request: Request, session_id: Optional[str] = None, lead_id: str = Depends(get_current_user)):
    # Load all sessions for this lead
    sessions = await get_all_sessions_for_lead(lead_id)
    
    # Check if a specific session is requested, or try to load from cookie
    active_session_id = session_id or request.cookies.get("session_id")
    
    # If there's an active session, fetch its history
    chat_history = []
    if active_session_id:
        # Validate it belongs to this lead
        valid = any(s["session_id"] == active_session_id for s in sessions)
        if valid:
            chat_history = await get_chat_history(active_session_id)
        else:
            active_session_id = None

    html = get_chat_ui_html(
        lead_id=lead_id, 
        chat_history_json=json.dumps(chat_history), 
        sessions_json=json.dumps(sessions)
    )
    
    response = HTMLResponse(content=html)
    if active_session_id:
        response.set_cookie(key="session_id", value=active_session_id, httponly=False)
    
    return response

@app.post("/message", response_model=MessageResponse)
async def message_endpoint(req: MessageRequest, request: Request, response: Response, lead_id: str = Depends(get_current_user)):
    # Initialize a new session if one doesn't exist
    session_id = req.session_id
    is_new = False
    if not session_id:
        session_id = str(uuid.uuid4())
        is_new = True
        response.set_cookie(key="session_id", value=session_id, httponly=False)
        
    # Always ensure session exists in DB (fixes errors with old cookies after migration)
    await init_session(session_id, lead_id)

    current_count = await get_session_count(session_id)
    if current_count >= 20:
        return MessageResponse(reply="You have reached the message limit for this demo. Please contact us directly for more information.")

    await gemini_rpm_limiter.acquire()
    await gemini_concurrency_semaphore.acquire()

    try:
        # Save user message to history
        await add_message_to_history(session_id, "user", req.message)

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
                reply_text = "Lead data not found."
                await add_message_to_history(session_id, "bot", reply_text)
                return MessageResponse(reply=reply_text, session_id=session_id if is_new else None)

        index, chunks = cached_data
        context = await retrieve_context(index, chunks, req.message)
        
        reply_text = await generate_answer(context, req.message)
        
        # Save bot message to history
        await add_message_to_history(session_id, "bot", reply_text)

    except Exception as e:
        print(f"Error: {e}")
        reply_text = "I'm having trouble connecting right now. Please try again."
        await add_message_to_history(session_id, "bot", reply_text)
    finally:
        gemini_concurrency_semaphore.release()

    await atomic_increment_count(session_id)
    return MessageResponse(reply=reply_text, session_id=session_id if is_new else None)

# ---------------------------------------------------------
# ADMIN ROUTES
# ---------------------------------------------------------
@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page():
    return get_admin_login_html()

@app.post("/admin/login")
async def admin_login_post(response: Response, password: str = Form(...)):
    expected_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    if password == expected_password:
        response = RedirectResponse(url="/admin/dashboard", status_code=303)
        response.set_cookie(key="admin_token", value="admin_authenticated", httponly=True)
        return response
    return HTMLResponse(content="<script>alert('Invalid Password'); window.location.href='/admin/login';</script>")

@app.get("/admin/logout")
async def admin_logout(response: Response):
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie("admin_token")
    return response

@app.get("/admin/dashboard", response_class=HTMLResponse)
async def admin_dashboard(admin_token: str = Depends(get_current_admin)):
    stats = await get_pipeline_stats()
    leads = await get_all_leads()
    return get_admin_dashboard_html(stats, leads)

@app.get("/admin/logs/{lead_id}", response_class=HTMLResponse)
async def admin_logs(lead_id: str, admin_token: str = Depends(get_current_admin)):
    sessions = await get_all_sessions_for_lead(lead_id)
    for s in sessions:
        s["history"] = await get_chat_history(s["session_id"])
    return get_admin_logs_html(lead_id, sessions)

# Keep the old chat_endpoint for backward compatibility or direct links
@app.get("/chat/{lead_id}", response_class=RedirectResponse)
async def legacy_chat_redirect(lead_id: str, response: Response):
    response = RedirectResponse(url="/chat", status_code=303)
    response.set_cookie(key="auth_token", value=lead_id, httponly=True)
    return response
