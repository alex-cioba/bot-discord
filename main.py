import discord
import asyncio
import os
import logging
from datetime import datetime, timezone
from discord.ext import commands
from dotenv import load_dotenv

# Importăm modulele noastre personalizate
from scraper import get_csrf_nonce, submit_voucher_request
from email_handler import fetch_qr_from_email
from image_utils import merge_voucher_images

# --- CONFIGURARE LOGGING ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DiscordBot")

# --- ÎNCĂRCARE VARIABILE DE MEDIU ---
load_dotenv()
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
GMAIL_USER = os.getenv('GMAIL_USER')
GMAIL_PASS = os.getenv('GMAIL_PASS')
IMAGINE_STATICA = os.getenv('IMAGINE_STATICA')
ISIC_ID = os.getenv('ISIC_ID')
NAME = os.getenv('NAME')

# Verificăm dacă variabilele critice există
if not all([DISCORD_TOKEN, GMAIL_USER, GMAIL_PASS]):
    raise ValueError("Missing critical environment variables! Check your .env file.")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    logger.info(f"Bot connected successfully as {bot.user}")

@bot.command()
async def cod(ctx):
    logger.info(f"Voucher request initiated by {ctx.author}")
    await ctx.send("⏳ Generăm cererea pentru Penny...")

    # 1. Preluare Nonce
    nonce = get_csrf_nonce()
    if not nonce:
        await ctx.send("❌ Nu am putut prelua token-ul de securitate de pe site. Încearcă din nou.")
        return

    # 2. Trimitere Request
    success = submit_voucher_request(nonce, NAME, ISIC_ID, GMAIL_USER)
    if not success:
        await ctx.send("❌ Site-ul a respins cererea sau a apărut o eroare de rețea.")
        return

    timestamp_cerere = datetime.now(timezone.utc)
    mesaj_status = await ctx.send("📬 Cerere acceptată! Aștept emailul (verific din 15 în 15 secunde)...")

    # 3. Polling IMAP
    gasit = False
    for incercare in range(1, 13):
        await asyncio.sleep(15)
        await mesaj_status.edit(content=f"🔍 Verific cutia poștală (încercarea {incercare}/12)...")

        imagine_qr, _ = await fetch_qr_from_email(timestamp_cerere, GMAIL_USER, GMAIL_PASS)

        if imagine_qr:
            gasit = True
            logger.info("QR found, processing image...")
            imagine_combinata = merge_voucher_images(IMAGINE_STATICA, imagine_qr)
            
            file = discord.File(imagine_combinata, filename="cod_reducere.png")
            await ctx.send(content="✅ Iată codul tău de reducere:", file=file)
            break

    if not gasit:
        logger.warning("Polling timeout: QR code not found after 3 minutes.")
        await ctx.send("❌ Au trecut 3 minute și nu am găsit codul QR.")

bot.run(DISCORD_TOKEN)