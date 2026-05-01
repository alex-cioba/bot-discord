import logging
import io
import re
import requests
from datetime import datetime, timezone, timedelta
from imap_tools import MailBox, AND

logger = logging.getLogger(__name__)

async def fetch_qr_from_email(after_time: datetime, email_user: str, email_pass: str):
    try:
        search_after = after_time - timedelta(minutes=1)
        
        with MailBox('imap.gmail.com').login(email_user, email_pass) as mailbox:
            for msg in mailbox.fetch(AND(from_='noreply@penny.isic.ro', date_gte=search_after.date()), limit=5, reverse=True, mark_seen=False):
                if msg.date.astimezone(timezone.utc) < search_after:
                    continue

                logger.info(f"Email found: subject='{msg.subject}'")

                html_body = msg.html or ""
                if not html_body:
                    logger.warning("Email found but HTML body is empty!")
                    continue

                match = re.search(
                    r'src=["\']?(https://penny\.isic\.ro/wp-content/qr_public/[^"\'>\s]+\.(?:jpg|png|jpeg))["\']?',
                    html_body,
                    re.IGNORECASE
                )

                if match:
                    img_url = match.group(1)
                    logger.info(f"QR URL found: {img_url}")

                    r = requests.get(img_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                    r.raise_for_status()

                    mailbox.flag(msg.uid, '\\Seen', True)
                    return io.BytesIO(r.content), "qr_code.jpg"
                else:
                    logger.warning("Email found but no QR URL matched!")

        logger.debug("No valid email found in this cycle.")
    except Exception as e:
        logger.error(f"Email process error: {e}", exc_info=True)

    return None, None