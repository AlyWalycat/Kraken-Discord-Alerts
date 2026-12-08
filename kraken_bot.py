import os
import json
import requests
from datetime import datetime, timedelta, timezone

WEBHOOK_URL = os.environ["DISCORD_WEBHOOK_URL"]
STATE_FILE = "notified_games.json"
SCHEDULE_URL = "https://" + "api-web." + "nhle" + ".com/v1/club-schedule-season/SEA/now"
ROLE_ID = "1579725529731305492"

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"tomorrow": [], "live": [], "final": []}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def send_discord_message(title, description, color, ping=False):
    payload = {
        "username": "Buoy",
        "avatar_url": "https://" + "raw.githubusercontent." + "com/AlyWalycat/Kraken-Discord-Alerts/main/d605bc30-4e17-4bc3-b34b-48991d5542ff-jumbo1x1_buoyagain.png",
        "embeds": [{
            "title": title,
            "description": description,
            "color": color
        }]
    }
    if ping and ROLE_ID != "YOUR_ROLE_ID_HERE":
        payload["content"] = f"<@&{ROLE_ID}>"
        payload["allowed_mentions"] = {"roles": [ROLE_ID]}
    requests.post(WEBHOOK_URL, json=payload)

def main():
    state = load_state()
    response = requests.get(SCHEDULE_URL)
    games = response.json().get("games", [])

    now_utc = datetime.now(timezone.utc)
    tomorrow_date = (now_utc + timedelta(days=1)).strftime("%Y-%m-%d")

    for game in games:
        game_id = str(game["id"])
        game_state = game["gameState"]
        game_date = game["gameDate"]
        
        home = game["homeTeam"]["abbrev"]
        away = game["awayTeam"]["abbrev"]
        opponent = away if home == "SEA" else home
        location = "on home ice" if home == "SEA" else f"away at {home}"

        # 1. Game Tomorrow Alert (Pings Role)
        if game_date == tomorrow_date and game_state == "FUT" and game_id not in state["tomorrow"]:
            start_utc = datetime.strptime(game["startTimeUTC"], "%Y-%m-%dT%H:%M:%SZ")
            unix_ts = int(start_utc.replace(tzinfo=timezone.utc).timestamp())
            send_discord_message(
                "Kraken Game Tomorrow",
                f"Hey! We're playing tomorrow at <t:{unix_ts}:t> vs. **{opponent}** {location}!",
                0x001628,
                ping=True
            )
            state["tomorrow"].append(game_id)

        # 2. Puck Drop / Game On Alert (Pings Role)
        if game_state in ["LIVE", "CRIT"] and game_id not in state["live"]:
            send_discord_message(
                "Game On",
                f"Puck drop! The Seattle Kraken vs. **{opponent}** game ({location}) is live right now.",
                0x99D9D9,
                ping=True
            )
            state["live"].append(game_id)

        # 3. Final Score / Win or Loss Alert (No Ping)
        if game_state in ["FINAL", "OFF"] and game_id not in state["final"]:
            if game_date >= (now_utc - timedelta(days=1)).strftime("%Y-%m-%d"):
                sea_score = game["homeTeam"]["score"] if home == "SEA" else game["awayTeam"]["score"]
                opp_score = game["awayTeam"]["score"] if home == "SEA" else game["homeTeam"]["score"]
                
                if sea_score > opp_score:
                    title = "Kraken Win!"
                    desc = f"Seattle defeated **{opponent}** by a score of **{sea_score}–{opp_score}**."
                    color = 0x355464
                else:
                    title = "Kraken Loss"
                    desc = f"Seattle fell to **{opponent}** by a score of **{sea_score}–{opp_score}**."
                    color = 0xE9072B

                send_discord_message(title, desc, color, ping=False)
                state["final"].append(game_id)

    save_state(state)
send_discord_message("Kraken Game Tomorrow", "Hey! We're playing tomorrow at <t:1796871600:t> vs. **VAN** on home ice!", 0x001628, ping=True)


if __name__ == "__main__":
    main()
