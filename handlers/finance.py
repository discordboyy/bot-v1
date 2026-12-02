# handlers/finance.py
import asyncio
import httpx
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from utils.price_store import update_and_compare

PHOTO_URL = "https://raw.githubusercontent.com/discordboyy/bot-v1/main/assets/makki.png"


BINANCE_URL = "https://api.binance.com/api/v3/ticker/24hr"
COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"
HYPERLIQUID_URL = "https://api.hyperliquid.xyz/info"

async def fetch_hyperliquid(client: httpx.AsyncClient, symbols=("SOL", "HYPE")) -> dict:
    r = await client.post(HYPERLIQUID_URL, json={"type": "metaAndAssetCtxs"})
    r.raise_for_status()
    meta, ctxs = r.json()

    out = {}
    for asset, ctx in zip(meta["universe"], ctxs):
        name = asset["name"]
        if name in symbols:
            price = float(ctx.get("midPx") or ctx["markPx"])
            prev = float(ctx["prevDayPx"])
            out[name] = {
                "price": price,
                "change": (price - prev) / prev * 100 if prev else 0.0,
            }
    return out


def fmt_change(value: float) -> str:
    return f"+{value:.2f}%" if value >= 0 else f"{value:.2f}%"


def fmt_delta(value) -> str:
    if value is None:
        return ""
    arrow = "📈" if value >= 0 else "📉"
    return f" {arrow} {fmt_change(value)}"


async def finance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:

            # -------------------------
            # 1) FOREX (Frankfurter)
            # -------------------------
            forex_task = client.get(
                "https://api.frankfurter.dev/v1/latest",
                params={"base": "USD", "symbols": "EUR,GBP,NOK"}
            )

            # -------------------------
            # 2) CRYPTO BINANCE BATCH
            # -------------------------
            binance_task = client.get(
                BINANCE_URL,
                params={"symbols": '["BTCUSDT","ETHUSDT","BNBUSDT"]'}
            )

            hl_task = fetch_hyperliquid(client)

            forex_resp, binance_resp, hl_result = await asyncio.gather(
                forex_task,
                binance_task,
                hl_task,
                return_exceptions=True
            )

            # -------------------------
            # FOREX обработка
            # -------------------------
            forex_data = {}
            try:
                if isinstance(forex_resp, httpx.Response):
                    forex_resp.raise_for_status()
                    forex_data = forex_resp.json()
            except Exception:
                forex_data = {}

            rates = forex_data.get("rates", {})

            usd_eur = rates.get("EUR", 0)
            usd_gbp = rates.get("GBP", 0)
            usd_nok = rates.get("NOK", 0)

            eur_usd = 1 / usd_eur if usd_eur else 0
            gbp_usd = 1 / usd_gbp if usd_gbp else 0

            forex_date = forex_data.get("date", "")
            eur_delta = gbp_delta = nok_delta = None
            if forex_date:
                if eur_usd:
                    eur_delta = update_and_compare("EURUSD", eur_usd, forex_date)
                if gbp_usd:
                    gbp_delta = update_and_compare("GBPUSD", gbp_usd, forex_date)
                if usd_nok:
                    nok_delta = update_and_compare("USDNOK", usd_nok, forex_date)

            # -------------------------
            # CRYPTO BINANCE PARSE
            # -------------------------
            crypto_data = None

            try:
                if isinstance(binance_resp, httpx.Response):
                    binance_resp.raise_for_status()
                    crypto_data = binance_resp.json()
            except Exception:
                crypto_data = None

            # -------------------------
            # FALLBACK COINGECKO
            # -------------------------
            if not crypto_data:
                try:
                    cg_resp = await client.get(
                        COINGECKO_URL,
                        params={
                            "ids": "bitcoin,ethereum,binancecoin",
                            "vs_currencies": "usd",
                            "include_24hr_change": "true"
                        }
                    )

                    cg_resp.raise_for_status()
                    cg = cg_resp.json()

                    crypto = {
                        "BTCUSDT": {
                            "price": cg["bitcoin"]["usd"],
                            "change": cg["bitcoin"]["usd_24h_change"]
                        },
                        "ETHUSDT": {
                            "price": cg["ethereum"]["usd"],
                            "change": cg["ethereum"]["usd_24h_change"]
                        },
                        "BNBUSDT": {
                            "price": cg["binancecoin"]["usd"],
                            "change": cg["binancecoin"]["usd_24h_change"]
                        }
                    }

                except Exception:
                    raise Exception("Both Binance and CoinGecko failed")

            else:
                # Binance success parsing
                crypto = {
                    item["symbol"]: {
                        "price": float(item["lastPrice"]),
                        "change": float(item["priceChangePercent"])
                    }
                    for item in crypto_data
                }

            # -------------------------
            # VALUES
            # -------------------------
            hl = hl_result if isinstance(hl_result, dict) else {}

            def crypto_line(label, d, decimals=2):
                return f"{label}: ${d['price']:,.{decimals}f} - {fmt_change(d['change'])}"

            lines = [
                crypto_line("BTC", crypto["BTCUSDT"]),
                crypto_line("ETH", crypto["ETHUSDT"]),
                crypto_line("BNB", crypto["BNBUSDT"]),
            ]
            if "SOL" in hl:
                lines.append(crypto_line("SOL", hl["SOL"]))
            if "HYPE" in hl:
                lines.append(crypto_line("HYPE", hl["HYPE"], decimals=3))

            crypto_block = "\n\n".join(lines)

            text = f"""
<b>Makki Finance</b>

<b>💵 Forex</b>
EUR/USD: <b>{eur_usd:.4f}</b>{fmt_delta(eur_delta)}
GBP/USD: <b>{gbp_usd:.4f}</b>{fmt_delta(gbp_delta)}
USD/NOK: <b>{usd_nok:.4f}</b>{fmt_delta(nok_delta)}

━━━━━━━━━━━━━━

<b>₿ Crypto (24h)</b>

{crypto_block}

━━━━━━━━━━━━━━
<a href="https://makki.no">Makki System</a>
"""

            await context.bot.send_photo(
                chat_id=update.effective_chat.id,
                photo=PHOTO_URL,
                caption=text,
                parse_mode="HTML"
            )

    except Exception as e:
        await update.message.reply_text(
            f"❌ Finance API error:\n{e}"
        )


finance_handler = CommandHandler("finance", finance_command)
