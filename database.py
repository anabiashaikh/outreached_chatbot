import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()

pool = None

async def init_pool():
    global pool
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("WARNING: DATABASE_URL not set in .env. App may crash if it requires DB access.")
        return
    
    pool = await asyncpg.create_pool(db_url)

async def close_pool():
    global pool
    if pool:
        await pool.close()

async def init_db():
    if not pool:
        return
    
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                company_name TEXT,
                website_url TEXT,
                email TEXT,
                scraped_text TEXT,
                is_scraped BOOLEAN DEFAULT FALSE,
                email_sent BOOLEAN DEFAULT FALSE
            )
        """)
        
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                lead_id TEXT,
                message_count INTEGER DEFAULT 0,
                FOREIGN KEY(lead_id) REFERENCES leads(lead_id)
            )
        """)
        
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id SERIAL PRIMARY KEY,
                session_id TEXT,
                role TEXT,
                content TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(session_id) REFERENCES sessions(session_id)
            )
        """)

async def get_lead_text(lead_id: str) -> str:
    if not pool: return None
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT scraped_text FROM leads WHERE lead_id = $1", lead_id)
        if row:
            return row['scraped_text']
    return None

async def get_session_count(session_id: str) -> int:
    if not pool: return 0
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT message_count FROM sessions WHERE session_id = $1", session_id)
        if row:
            return row['message_count']
    return 0

async def init_session(session_id: str, lead_id: str):
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO sessions (session_id, lead_id, message_count)
            VALUES ($1, $2, 0)
            ON CONFLICT (session_id) DO NOTHING
        """, session_id, lead_id)

async def atomic_increment_count(session_id: str) -> int:
    if not pool: return 0
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            UPDATE sessions 
            SET message_count = message_count + 1 
            WHERE session_id = $1 AND message_count < 20 
            RETURNING message_count
        """, session_id)
        
        if row:
            return row['message_count']
        else:
            row = await conn.fetchrow("SELECT message_count FROM sessions WHERE session_id = $1", session_id)
            return row['message_count'] if row else 0

async def seed_dummy_data():
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO leads (lead_id, scraped_text)
            VALUES ($1, $2)
            ON CONFLICT (lead_id) DO NOTHING
        """, "lead_123", "Acme Corp is a leading provider of widgets. Contact us at contact@acmecorp.com or 555-0199. We offer enterprise and small business plans.")

async def get_leads_pending_email():
    if not pool: return []
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT lead_id, company_name, email
            FROM leads
            WHERE is_scraped = TRUE AND email_sent = FALSE AND email IS NOT NULL AND email != ''
        """)
        return [dict(r) for r in rows]

async def mark_email_sent(lead_id: str):
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute("UPDATE leads SET email_sent = TRUE WHERE lead_id = $1", lead_id)

async def get_pipeline_stats():
    if not pool: return {"total": 0, "scraped": 0, "emailed": 0}
    async with pool.acquire() as conn:
        total = await conn.fetchval("SELECT COUNT(*) FROM leads")
        scraped = await conn.fetchval("SELECT COUNT(*) FROM leads WHERE is_scraped = TRUE")
        emailed = await conn.fetchval("SELECT COUNT(*) FROM leads WHERE email_sent = TRUE")
    return {"total": total, "scraped": scraped, "emailed": emailed}

async def add_message_to_history(session_id: str, role: str, content: str):
    if not pool: return
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO chat_history (session_id, role, content)
            VALUES ($1, $2, $3)
        """, session_id, role, content)

async def get_chat_history(session_id: str):
    if not pool: return []
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT role, content, timestamp 
            FROM chat_history 
            WHERE session_id = $1 
            ORDER BY timestamp ASC
        """, session_id)
        return [{"role": r['role'], "content": r['content'], "timestamp": str(r['timestamp'])} for r in rows]

async def get_all_sessions_for_lead(lead_id: str):
    if not pool: return []
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT session_id, message_count 
            FROM sessions 
            WHERE lead_id = $1
        """, lead_id)
        return [{"session_id": r['session_id'], "message_count": r['message_count']} for r in rows]

async def verify_lead_login(email: str) -> str:
    if not pool: return None
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT lead_id FROM leads WHERE email = $1", email.strip())
        if row:
            return row['lead_id']
    return None

async def get_all_leads():
    if not pool: return []
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT lead_id, company_name, email, is_scraped, email_sent FROM leads")
        return [{"lead_id": r['lead_id'], "company_name": r['company_name'], "email": r['email'], "is_scraped": r['is_scraped'], "email_sent": r['email_sent']} for r in rows]
