import requests
import time
import datetime
import schedule
import logging

# 🔑 Chiavi integrate
ODDS_API_KEY = "08e40f99f9f31e54e2b454a3e8a6c6006ec6f56677baa0c42c71d361873c7c1a"
TELEGRAM_TOKEN = "8247911252:AAFXdgeC7gepXmTzjRN9yvwwYtW_x-IbZHo"
TELEGRAM_CHAT_ID = "565755582"

# Logging
logging.basicConfig(level=logging.INFO)

# Endpoint Odds API
ODDS_API_URL = "https://api.the-odds-api.com/v4/sports/tennis/odds/"

# Orari di invio (08:00 - 23:00 ogni 30 minuti)
START_HOUR = 8
END_HOUR = 23
INTERVAL_MINUTES = 30

def get_tennis_matches():
    """Recupera partite di tennis future dalle API"""
    try:
        params = {
            "apiKey": ODDS_API_KEY,
            "regions": "eu",
            "markets": "h2h",
            "oddsFormat": "decimal",
            "dateFormat": "iso"
        }
        response = requests.get(ODDS_API_URL, params=params, timeout=10)
        response.raise_for_status()
        matches = response.json()
        return matches
    except Exception as e:
        logging.error(f"Errore nel recupero partite: {e}")
        return []

def filter_upcoming_matches(matches):
    """Filtra solo partite non iniziate e con orario almeno +1h"""
    upcoming = []
    now = datetime.datetime.utcnow()
    for match in matches:
        if "commence_time" in match:
            start_time = datetime.datetime.fromisoformat(match["commence_time"].replace("Z", "+00:00"))
            if start_time > now + datetime.timedelta(hours=1):
                upcoming.append(match)
    return upcoming

def analyze_match(match):
    """Analisi semplice con pronostico basato sulle quote"""
    if "bookmakers" not in match or not match["bookmakers"]:
        return None

    bookmaker = match["bookmakers"][0]
    markets = bookmaker.get("markets", [])
    if not markets:
        return None

    outcomes = markets[0]["outcomes"]
    if len(outcomes) != 2:
        return None

    player1 = outcomes[0]["name"]
    odds1 = float(outcomes[0]["price"])
    player2 = outcomes[1]["name"]
    odds2 = float(outcomes[1]["price"])

    winner = player1 if odds1 < odds2 else player2
    probability = round(1 / min(odds1, odds2), 2)

    return {
        "teams": f"{player1} vs {player2}",
        "winner": winner,
        "odds": min(odds1, odds2),
        "probability": probability,
        "start_time": match["commence_time"]
    }

def send_to_telegram(message):
    """Invia messaggio su Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        logging.error(f"Errore Telegram: {e}")

def job():
    """Job pianificato: recupero + analisi + invio"""
    logging.info("🔍 Controllo nuove partite...")
    matches = get_tennis_matches()
    upcoming = filter_upcoming_matches(matches)

    for match in upcoming:
        analysis = analyze_match(match)
        if analysis and analysis["probability"] >= 0.80:  # Filtro >=80%
            message = (
                f"🎾 <b>Pronostico Tennis</b>\n\n"
                f"📌 Match: {analysis['teams']}\n"
                f"🕒 Inizio: {analysis['start_time']}\n"
                f"✅ Vincente probabile: <b>{analysis['winner']}</b>\n"
                f"📊 Quota: {analysis['odds']}\n"
                f"📈 Probabilità stimata: {analysis['probability']*100:.1f}%"
            )
            send_to_telegram(message)

# Pianificazione (ogni 30 min dalle 08:00 alle 23:00)
def schedule_jobs():
    for hour in range(START_HOUR, END_HOUR + 1):
        for minute in range(0, 60, INTERVAL_MINUTES):
            schedule.every().day.at(f"{hour:02d}:{minute:02d}").do(job)

if __name__ == "__main__":
    schedule_jobs()
    logging.info("🤖 Bot avviato. In attesa di invio pronostici...")
    while True:
        schedule.run_pending()
        time.sleep(30)
