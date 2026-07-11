import asyncio
import aiosqlite
import httpx
from bs4 import BeautifulSoup

DB_NAME = "chatbot.db"

async def main():
    lead_id = 'pakstyle_pk'
    url = 'https://www.pakstyle.pk/'
    print(f"Scraping {url}...")
    
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        response = await client.get(url, timeout=15.0)
        soup = BeautifulSoup(response.text, "html.parser")
        for script in soup(["script", "style", "nav", "footer"]):
            script.extract()
        text = soup.get_text(separator=' ', strip=True)[:20000]
        
        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute("INSERT INTO leads (lead_id, website_url, scraped_text, is_scraped) VALUES (?, ?, ?, 1) ON CONFLICT(lead_id) DO UPDATE SET scraped_text=excluded.scraped_text, is_scraped=1", (lead_id, url, text))
            await db.commit()
    print("Done!")

if __name__ == "__main__":
    asyncio.run(main())
