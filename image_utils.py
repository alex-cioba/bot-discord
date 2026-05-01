import logging
import io
from PIL import Image

logger = logging.getLogger(__name__)

def merge_voucher_images(static_img_path: str, qr_bytes: io.BytesIO) -> io.BytesIO:
    """Appends the fetched QR code below the static template image."""
    try:
        logger.info("Merging static template with downloaded QR code...")
        img1 = Image.open(static_img_path)
        img2 = Image.open(qr_bytes)

        new_height = int(img2.height * img1.width / img2.width)
        img2 = img2.resize((img1.width, new_height), Image.LANCZOS)

        result = Image.new('RGB', (img1.width, img1.height + img2.height))
        result.paste(img1, (0, 0))
        result.paste(img2, (0, img1.height))

        output = io.BytesIO()
        result.save(output, format='PNG')
        output.seek(0)
        
        logger.info("Image merge completed successfully.")
        return output
    except Exception as e:
        logger.error(f"Failed to merge images: {e}")
        raise