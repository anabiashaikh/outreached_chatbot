import aiosqlite

DB_NAME = "chatbot.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                company_name TEXT,
                website_url TEXT,
                email TEXT,
                scraped_text TEXT,
                is_scraped BOOLEAN DEFAULT 0,
                email_sent BOOLEAN DEFAULT 0
            )
        """)
        # For existing dev databases, try to add columns if they don't exist
        for col_def in [
            "ALTER TABLE leads ADD COLUMN website_url TEXT",
            "ALTER TABLE leads ADD COLUMN is_scraped BOOLEAN DEFAULT 0",
            "ALTER TABLE leads ADD COLUMN company_name TEXT",
            "ALTER TABLE leads ADD COLUMN email TEXT",
            "ALTER TABLE leads ADD COLUMN email_sent BOOLEAN DEFAULT 0",
        ]:
            try:
                await db.execute(col_def)
            except:
                pass
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                lead_id TEXT,
                message_count INTEGER DEFAULT 0,
                FOREIGN KEY(lead_id) REFERENCES leads(lead_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                role TEXT,
                content TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(session_id) REFERENCES sessions(session_id)
            )
        """)
        await db.commit()

async def get_lead_text(lead_id: str) -> str:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT scraped_text FROM leads WHERE lead_id = ?", (lead_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return row[0]
    return None

async def get_session_count(session_id: str) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT message_count FROM sessions WHERE session_id = ?", (session_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return row[0]
    return 0

async def init_session(session_id: str, lead_id: str):
    async with aiosqlite.connect(DB_NAME) as db:
        # Atomic upsert: ON CONFLICT DO NOTHING
        await db.execute("""
            INSERT INTO sessions (session_id, lead_id, message_count)
            VALUES (?, ?, 0)
            ON CONFLICT(session_id) DO NOTHING
        """, (session_id, lead_id))
        await db.commit()

async def atomic_increment_count(session_id: str) -> int:
    """
    Race-condition-proof atomic increment.
    Returns the new message_count.
    If it's already >= 20, it won't increment and will return the existing count.
    """
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("""
            UPDATE sessions 
            SET message_count = message_count + 1 
            WHERE session_id = ? AND message_count < 20 
            RETURNING message_count
        """, (session_id,))
        
        row = await cursor.fetchone()
        await db.commit()
        
        if row:
            return row[0]
        else:
            # If nothing was returned, it means the WHERE clause failed (count >= 20)
            # Fetch the current count
            cursor = await db.execute("SELECT message_count FROM sessions WHERE session_id = ?", (session_id,))
            row = await cursor.fetchone()
            return row[0] if row else 0

async def seed_dummy_data():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO leads (lead_id, scraped_text)
            VALUES (?, ?)
            ON CONFLICT(lead_id) DO NOTHING
        """, ("lead_123", "Acme Corp is a leading provider of widgets. Contact us at contact@acmecorp.com or 555-0199. We offer enterprise and small business plans."))
        await db.commit()

async def get_leads_pending_email():
    """Returns all leads that have been scraped but haven't been emailed yet."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT lead_id, company_name, email
            FROM leads
            WHERE is_scraped = 1 AND email_sent = 0 AND email IS NOT NULL AND email != ''
        """) as cursor:
            return await cursor.fetchall()

async def mark_email_sent(lead_id: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE leads SET email_sent = 1 WHERE lead_id = ?", (lead_id,))
        await db.commit()

async def get_pipeline_stats():
    """Returns a summary of pipeline progress."""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM leads") as c:
            total = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM leads WHERE is_scraped = 1") as c:
            scraped = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM leads WHERE email_sent = 1") as c:
            emailed = (await c.fetchone())[0]
    return {"total": total, "scraped": scraped, "emailed": emailed}

async def add_message_to_history(session_id: str, role: str, content: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO chat_history (session_id, role, content)
            VALUES (?, ?, ?)
        """, (session_id, role, content))
        await db.commit()

async def get_chat_history(session_id: str):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT role, content, timestamp 
            FROM chat_history 
            WHERE session_id = ? 
            ORDER BY timestamp ASC
        """, (session_id,)) as cursor:
            rows = await cursor.fetchall()
            return [{"role": r[0], "content": r[1], "timestamp": r[2]} for r in rows]

async def get_all_sessions_for_lead(lead_id: str):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT session_id, message_count 
            FROM sessions 
            WHERE lead_id = ? 
            ORDER BY rowid DESC
        """, (lead_id,)) as cursor:
            rows = await cursor.fetchall()
            return [{"session_id": r[0], "message_count": r[1]} for r in rows]

async def verify_lead_login(email: str) -> str:
    """Returns lead_id if email matches, else None"""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT lead_id FROM leads WHERE email = ?", (email.strip(),)) as cursor:
            row = await cursor.fetchone()
            if row:
                return row[0]
    return None

async def get_all_leads():
    """Returns a list of all leads for the admin dashboard"""
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT lead_id, company_name, email, is_scraped, email_sent FROM leads ORDER BY rowid DESC") as cursor:
            rows = await cursor.fetchall()
            return [{"lead_id": r[0], "company_name": r[1], "email": r[2], "is_scraped": bool(r[3]), "email_sent": bool(r[4])} for r in rows]
