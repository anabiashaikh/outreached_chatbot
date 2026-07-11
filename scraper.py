import asyncio
import aiosqlite
import httpx
from bs4 import BeautifulSoup
import csv
import sys
import openpyxl
import re
from database import DB_NAME, init_db

async def import_leads_from_excel(xlsx_path: str):
    await init_db()
    
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    sheet = wb.active
    
    headers = [cell.value for cell in sheet[1]]
    
    url_col_idx = -1
    lead_id_col_idx = -1
    
    for i, h in enumerate(headers):
        if not h: continue
        h_lower = str(h).lower()
        if "url" in h_lower or "website" in h_lower or "link" in h_lower:
            url_col_idx = i
        if "id" in h_lower or "company" in h_lower or "name" in h_lower:
            lead_id_col_idx = i
            
    if url_col_idx == -1:
        print("Could not find a URL/Website column in the Excel file.")
        return
        
    count = 0
    async with aiosqlite.connect(DB_NAME) as db:
        for row in sheet.iter_rows(min_row=2, values_only=True):
            url = str(row[url_col_idx]).strip() if row[url_col_idx] else None
            
            lead_id = f"lead_{count}"
            if lead_id_col_idx != -1 and row[lead_id_col_idx]:
                lead_id = re.sub(r'[^a-zA-Z0-9_]', '_', str(row[lead_id_col_idx]).strip().lower())
            
            if url and url.lower() != 'none':
                if not url.startswith('http'):
                    url = 'https://' + url
                    
                await db.execute("""
                    INSERT INTO leads (lead_id, website_url, is_scraped)
                    VALUES (?, ?, 0)
                    ON CONFLICT(lead_id) DO UPDATE SET website_url=excluded.website_url
                """, (lead_id, url))
                count += 1
        await db.commit()
    print(f"Imported {count} leads from Excel into the database.")

async def import_leads_from_csv(csv_path: str):
    await init_db()
    async with aiosqlite.connect(DB_NAME) as db:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            # Assuming CSV has 'lead_id' and 'website_url' columns
            count = 0
            for row in reader:
                lead_id = row.get('lead_id', f"lead_{count}")
                url = row.get('website_url') or row.get('url') or row.get('website')
                
                if url:
                    # ensure url has http scheme
                    if not url.startswith('http'):
                        url = 'https://' + url
                        
                    await db.execute("""
                        INSERT INTO leads (lead_id, website_url, is_scraped)
                        VALUES (?, ?, 0)
                        ON CONFLICT(lead_id) DO UPDATE SET website_url=excluded.website_url
                    """, (lead_id, url))
                    count += 1
            await db.commit()
    print(f"Imported {count} leads into the database.")

async def scrape_pending_leads():
    await init_db()
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT lead_id, website_url FROM leads WHERE is_scraped = 0 AND website_url IS NOT NULL") as cursor:
            pending_leads = await cursor.fetchall()
            
    if not pending_leads:
        print("No pending leads to scrape.")
        return

    print(f"Found {len(pending_leads)} pending leads to scrape.")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        for lead_id, url in pending_leads:
            print(f"Scraping {url} for lead {lead_id}...")
            try:
                response = await client.get(url, timeout=15.0)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, "html.parser")
                
                # Remove script and style elements
                for script in soup(["script", "style", "nav", "footer"]):
                    script.extract()
                    
                text = soup.get_text(separator=' ', strip=True)
                
                # Only keep reasonable amount of text to avoid massive token usage
                if len(text) > 20000:
                    text = text[:20000]
                    
                async with aiosqlite.connect(DB_NAME) as db:
                    await db.execute("UPDATE leads SET scraped_text = ?, is_scraped = 1 WHERE lead_id = ?", (text, lead_id))
                    await db.commit()
                print(f"  -> Successfully scraped and stored data for {lead_id}")
                
            except Exception as e:
                print(f"  -> Failed to scrape {url}: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1].endswith('.csv'):
            asyncio.run(import_leads_from_csv(sys.argv[1]))
        elif sys.argv[1].endswith('.xlsx'):
            asyncio.run(import_leads_from_excel(sys.argv[1]))
    
    # Always try to scrape pending ones
    asyncio.run(scrape_pending_leads())
