"""
pipeline.py -- One-Click Bulk Outreach Pipeline
================================================
Usage:
    python pipeline.py "Karachi Ecommerce Businesses .xlsx"

    # Test mode (sends all emails to YOUR inbox only):
    python pipeline.py "Karachi Ecommerce Businesses .xlsx" --test=you@gmail.com

Phases:
    1. Import all leads from Excel into the database
    2. Scrape each lead's website concurrently (20 at a time)
    3. Send personalized chatbot demo email to each scraped lead

Resume-safe: skips already-scraped leads and already-emailed leads.
"""

import asyncio
import sys
import re
import os
import httpx
from bs4 import BeautifulSoup
import openpyxl
from dotenv import load_dotenv

load_dotenv()

from database import init_pool, close_pool, init_db, get_leads_pending_email, mark_email_sent, get_pipeline_stats
import database
from mailer import send_email_async, test_smtp_connection

# -- Config -----------------------------------------------------------
SCRAPE_CONCURRENCY = 20    # max simultaneous HTTP scrape requests
SCRAPE_TIMEOUT     = 15    # seconds per site
EMAIL_DELAY        = 2.0   # seconds between emails (avoid spam triggers)
MAX_TEXT_LENGTH    = 20000 # characters to store per site

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


# -- Phase 1: Import leads from Excel ---------------------------------

async def import_leads(xlsx_path: str) -> int:
    """Read all rows from the Excel file and insert leads into the database."""
    print("\n[PHASE 1] Importing leads from Excel...")

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheet = wb.active
    headers = [str(cell.value).strip().lower() if cell.value else "" for cell in sheet[1]]

    def find_col(keywords):
        for kw in keywords:
            for i, h in enumerate(headers):
                if kw in h:
                    return i
        return -1

    name_col  = find_col(["business name", "company", "name"])
    url_col   = find_col(["website", "url", "link"])
    email_col = find_col(["email"])

    if url_col == -1:
        print("ERROR: Could not find a Website/URL column in the Excel file.")
        return 0

    count = 0
    if not database.pool:
        print("ERROR: Database pool is not initialized.")
        return 0
    
    async with database.pool.acquire() as db:
        for row in sheet.iter_rows(min_row=2, values_only=True):
            url = str(row[url_col]).strip() if row[url_col] else None
            if not url or url.lower() in ("none", "n/a", ""):
                continue

            company_name = str(row[name_col]).strip() if name_col != -1 and row[name_col] else f"Lead {count}"
            email = str(row[email_col]).strip() if email_col != -1 and row[email_col] else None
            if email and email.lower() in ("none", "n/a", ""):
                email = None

            lead_id = re.sub(r'[^a-zA-Z0-9]', '_', company_name.lower())[:60].strip('_')
            if not lead_id:
                lead_id = f"lead_{count}"

            if not url.startswith("http"):
                url = "https://" + url

            await db.execute("""
                INSERT INTO leads (lead_id, company_name, website_url, email, is_scraped, email_sent)
                VALUES ($1, $2, $3, $4, FALSE, FALSE)
                ON CONFLICT(lead_id) DO UPDATE SET
                    website_url  = COALESCE(excluded.website_url, leads.website_url),
                    email        = COALESCE(excluded.email, leads.email),
                    company_name = COALESCE(excluded.company_name, leads.company_name)
            """, lead_id, company_name, url, email)
            count += 1

    print(f"   OK: Imported {count} leads.")
    return count


# -- Phase 2: Concurrent web scraping ---------------------------------

async def scrape_one(client: httpx.AsyncClient, sem: asyncio.Semaphore,
                     lead_id: str, url: str):
    """Scrape a single website. Returns (lead_id, text_or_None)."""
    async with sem:
        for attempt in range(2):
            try:
                response = await client.get(url, timeout=SCRAPE_TIMEOUT)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.extract()
                text = soup.get_text(separator=" ", strip=True)
                if len(text) > MAX_TEXT_LENGTH:
                    text = text[:MAX_TEXT_LENGTH]
                text = text.replace('\x00', '')
                return lead_id, text
            except Exception as e:
                if attempt == 0:
                    await asyncio.sleep(2)
                else:
                    print(f"   SKIP {url}: {type(e).__name__}")
                    return lead_id, None


async def scrape_all_leads() -> int:
    """Fetch all unscraped leads and scrape them concurrently."""
    print("\n[PHASE 2] Scraping websites...")

    if not database.pool: return 0

    async with database.pool.acquire() as db:
        pending = await db.fetch(
            "SELECT lead_id, website_url FROM leads WHERE is_scraped = FALSE AND website_url IS NOT NULL"
        )

    if not pending:
        print("   OK: All leads already scraped -- skipping.")
        return 0

    print(f"   Found {len(pending)} leads to scrape (up to {SCRAPE_CONCURRENCY} at a time)...")
    sem = asyncio.Semaphore(SCRAPE_CONCURRENCY)
    success_count = 0

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True) as client:
        tasks = [scrape_one(client, sem, lead_id, url) for lead_id, url in pending]

        for coro in asyncio.as_completed(tasks):
            lead_id, text = await coro
            if text:
                async with database.pool.acquire() as db:
                    await db.execute(
                        "UPDATE leads SET scraped_text = $1, is_scraped = TRUE WHERE lead_id = $2",
                        text, lead_id
                    )
                print(f"   SCRAPED: {lead_id}")
                success_count += 1
            else:
                print(f"   FAILED:  {lead_id}")

    print(f"\n   Total scraped: {success_count}/{len(pending)}")
    return success_count


# -- Phase 3: Send outreach emails ------------------------------------

async def send_all_emails(test_mode: bool = False, test_email: str = None) -> int:
    """Send personalized chatbot demo emails to all scraped leads."""
    print("\n[PHASE 3] Sending outreach emails...")

    if not test_smtp_connection():
        print("   ERROR: SMTP connection failed. Check .env credentials.")
        return 0

    pending = await get_leads_pending_email()

    if not pending:
        print("   OK: All leads already emailed -- skipping.")
        return 0

    print(f"   Found {len(pending)} leads to email...")
    if test_mode:
        print(f"   TEST MODE: All emails will go to {test_email}")

    sent_count = 0
    for lead_id, company_name, email in pending:
        to = test_email if test_mode else email
        company_name = company_name or lead_id

        print(f"   -> Emailing {company_name} <{to}>...")
        ok = await send_email_async(to, company_name, lead_id)
        if ok:
            if not test_mode:
                await mark_email_sent(lead_id)
            sent_count += 1
            print(f"      SENT OK")
        else:
            print(f"      FAILED")

        await asyncio.sleep(EMAIL_DELAY)

    print(f"\n   Total emails sent: {sent_count}/{len(pending)}")
    return sent_count


# -- Main entry point -------------------------------------------------

async def main():
    xlsx_path  = None
    test_mode  = False
    test_email = None

    for arg in sys.argv[1:]:
        if arg.endswith(".xlsx"):
            xlsx_path = arg
        elif arg.startswith("--test="):
            test_mode  = True
            test_email = arg.split("=", 1)[1]

    print("=" * 60)
    print("  OUTREACH CHATBOT PIPELINE")
    print("=" * 60)

    await init_pool()
    await init_db()

    if xlsx_path:
        await import_leads(xlsx_path)
    else:
        print("\n[PHASE 1] Skipped (no Excel file -- using existing DB leads)")

    stats = await get_pipeline_stats()
    print(f"\nDatabase: {stats['total']} total | {stats['scraped']} scraped | {stats['emailed']} emailed")

    await scrape_all_leads()
    # await send_all_emails(test_mode=test_mode, test_email=test_email)

    stats = await get_pipeline_stats()
    print("\n" + "=" * 60)
    print("  PIPELINE COMPLETE")
    print(f"     Total leads : {stats['total']}")
    print(f"     Scraped     : {stats['scraped']}")
    print(f"     Emails sent : {stats['emailed']}")
    print("=" * 60)
    
    await close_pool()


if __name__ == "__main__":
    asyncio.run(main())
