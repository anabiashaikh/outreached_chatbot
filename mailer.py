import os
import asyncio
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
BOT_BASE_URL = os.getenv("BOT_BASE_URL", "http://localhost:8000")


def build_email_html(company_name: str, bot_url: str) -> str:
    """Build a professional HTML outreach email."""
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #fff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
    .header {{ background: linear-gradient(135deg, #1a73e8, #0d47a1); padding: 30px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 24px; }}
    .body {{ padding: 30px; }}
    .body p {{ color: #333; line-height: 1.7; font-size: 15px; }}
    .cta-btn {{ display: block; width: fit-content; margin: 25px auto; padding: 14px 32px; background: linear-gradient(135deg, #1a73e8, #0d47a1); color: white !important; text-decoration: none; border-radius: 8px; font-size: 16px; font-weight: bold; text-align: center; }}
    .footer {{ background: #f0f4ff; padding: 20px; text-align: center; font-size: 12px; color: #777; }}
    .preview-box {{ background: #f0f7ff; border-left: 4px solid #1a73e8; padding: 15px; border-radius: 5px; margin: 20px 0; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>🤖 Your Free AI Chatbot is Ready!</h1>
    </div>
    <div class="body">
      <p>Hi <strong>{company_name}</strong>,</p>
      <p>We've created a <strong>free AI-powered chatbot</strong> specifically for your business — trained on your own website content.</p>
      <div class="preview-box">
        <p style="margin:0;"><strong>✨ What it does:</strong></p>
        <ul style="margin:10px 0 0 0;">
          <li>Answers customer queries 24/7</li>
          <li>Trained on YOUR website's content</li>
          <li>Handles multiple customers at once</li>
          <li>Ready to embed on your website in minutes</li>
        </ul>
      </div>
      <p>Click below to see your personalized chatbot demo — no sign-up required:</p>
      <a href="{bot_url}" class="cta-btn">👉 View My Free Chatbot Demo</a>
      <p style="font-size:13px;color:#666;">If you'd like to embed this on your website or upgrade to a full version, simply reply to this email.</p>
    </div>
    <div class="footer">
      <p>You received this because we built a free demo chatbot for your business.<br>
      To stop receiving emails, reply with "unsubscribe".</p>
    </div>
  </div>
</body>
</html>
"""


def send_email_sync(to_email: str, company_name: str, lead_id: str) -> bool:
    """
    Send a personalized outreach email via SMTP (synchronous, runs in thread pool).
    Returns True on success, False on failure.
    """
    bot_url = f"{BOT_BASE_URL}/chat/{lead_id}"
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🤖 {company_name} — Your Free AI Chatbot Demo is Ready!"
    msg["From"] = SMTP_USER
    msg["To"] = to_email

    html_body = build_email_html(company_name, bot_url)
    plain_body = f"""Hi {company_name},

We've created a free AI-powered chatbot trained on your own website content.

View your personalized demo here: {bot_url}

Reply to this email if you'd like to embed it on your website!
"""
    msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, to_email, msg.as_string())
        return True
    except Exception as e:
        print(f"  [EMAIL ERROR] Failed to send to {to_email}: {e}")
        return False


async def send_email_async(to_email: str, company_name: str, lead_id: str) -> bool:
    """Run the synchronous SMTP call in a thread pool to avoid blocking the event loop."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, send_email_sync, to_email, company_name, lead_id)


def test_smtp_connection() -> bool:
    """Test SMTP credentials before running bulk campaign."""
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
        print(f"SMTP connection OK — logged in as {SMTP_USER}")
        return True
    except Exception as e:
        print(f"SMTP connection FAILED: {e}")
        return False
