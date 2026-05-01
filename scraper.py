import logging
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)

def get_csrf_nonce() -> str:
    """Extracts the dynamic forminator nonce from the target website using a headless browser."""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    driver = None
    try:
        logger.info("Initializing headless Chrome to fetch CSRF nonce...")
        driver = webdriver.Chrome(options=options)
        driver.get("https://penny.isic.ro/")
        
        nonce_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.NAME, "forminator_nonce"))
        )
        nonce = nonce_input.get_attribute("value")
        logger.info("Successfully extracted CSRF nonce.")
        return nonce
    except Exception as e:
        logger.error(f"Failed to fetch nonce via Selenium: {e}")
        return None
    finally:
        if driver:
            driver.quit()

def submit_voucher_request(nonce: str, name: str, isic_id: str, email: str) -> bool:
    """Sends the POST request with the dynamic nonce to trigger the voucher email."""
    payload = {
        "name-1": name,
        "name-2": isic_id,
        "email-1": email,
        "text-1": "UPT",
        "hidden-1": "{custom_value}",
        "hidden-2": "0cb51dea-95c4-4b59-ba43-d06b27f2fb8f",
        "forminator_nonce": nonce,
        "form_id": "10244",
        "action": "forminator_submit_form_custom-forms"
    }
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://penny.isic.ro/"}
    
    try:
        logger.info("Submitting POST request for voucher...")
        response = requests.post(url="https://penny.isic.ro/wp-admin/admin-ajax.php", data=payload, headers=headers, timeout=15)
        response.raise_for_status() # Aruncă eroare dacă statusul nu e 200 OK
        logger.info("Voucher request accepted by the server.")
        return True
    except requests.RequestException as e:
        logger.error(f"HTTP Request failed during voucher submission: {e}")
        return False