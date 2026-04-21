import logging
import re
import io
import requests
from datetime import datetime, timezone
from imap_tools import MailBox, AND

logger = logging.getLogger(__name__)

async def fetch_qr_from_email(after_time: datetime, email_user: str, email_pass: str):
    """Polls the IMAP server for a new email containing the QR code image."""
    try:
        with MailBox('imap.gmail.com').login(email_user, email_pass) as mailbox:
            for msg in mailbox.fetch(AND(from_='noreply@penny.isic.ro', date_gte=after_time.date()), limit=1, reverse=True):
                if msg.date.astimezone(timezone.utc) < after_time:
                    continue

                html_body = msg.html or ""
                match = re.search(r'src="(https?://[^"]+\.(png|jpg|jpeg|gif|webp))"', html_body, re.IGNORECASE)
                
                if match:
                    img_url = match.group(1)
                    logger.info(f"QR code URL found in email: {img_url}")
                    
                    r = requests.get(img_url, timeout=10)
                    r.raise_for_status()
                    
                    ext = img_url.split('.')[-1].split('?')[0]
                    logger.info("Successfully downloaded QR code image.")
                    return io.BytesIO(r.content), f"qr_code.{ext}"
                    
            logger.debug("No matching email found in this polling cycle.")
    except Exception as e:
        logger.error(f"IMAP or email processing error: {e}")
        
    return None, None