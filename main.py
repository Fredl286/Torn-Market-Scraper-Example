import requests
import time
import json

# === User Configuration ===
API_KEY = ''  # Replace with your real Torn API key
DISCORD_WEBHOOK_URL = '' # Setup a discord webhook to the channel you want these messages

CONFIG_FILE = 'items_config.json'

# Track listings already alerted
alerted_uids = set()
counter = 0
start_time = time.time()

def send_discord_alert(message):
    payload = {
        "content": f"<@123456789> {message}"  # Add your discord ID if you want to be tagged
    }
    try:
        requests.post(DISCORD_WEBHOOK_URL, json=payload)
    except Exception as e:
        print(f"❌ Failed to send Discord webhook: {e}")

def check_item(item_config):
    item_id = item_config['item_id']
    bonus = item_config['bonus']
    base_price = item_config['base_price']
    min_quality = item_config.get('min_quality')
    high_quality_price = item_config.get('high_quality_price')

    url = f'https://api.torn.com/v2/market?selections=itemmarket&id={item_id}&bonus={bonus}'
    headers = {
        'accept': 'application/json',
        'Authorization': f'ApiKey {API_KEY}'
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        item_name = data.get('itemmarket', {}).get('item', {}).get('name', f'Item {item_id}')
        listings = data.get('itemmarket', {}).get('listings', [])

        for listing in listings:
            price = listing.get("price", float('inf'))
            item_details = listing.get("itemDetails", {})
            stats = item_details.get("stats", {})
            uid = item_details.get("uid")
            quality = stats.get("quality", 0)

            torn_link = f"https://www.torn.com/imarket.php#/p=shop&type=item&id={item_id}"

            if uid in alerted_uids:
                continue

            # Base price alert
            if price < base_price:
                msg = (
                    f"💰 **Deal Below Base Price!**\n"
                    f"**{item_name}** | Bonus: {bonus}\n"
                    f"Price: ${price:,} | Quality: {quality:.2f}\n"
                    f"[View in Torn Market]({torn_link})"
                )
                print(f"\n{msg}")
                send_discord_alert(msg)
                alerted_uids.add(uid)
                continue

            # High quality alert (only if thresholds provided)
            if min_quality is not None and high_quality_price is not None:
                if quality >= min_quality and price < high_quality_price:
                    msg = (
                        f"🏆 **High-Quality Deal!**\n"
                        f"**{item_name}** | Bonus: {bonus}\n"
                        f"Price: ${price:,} | Quality: {quality:.2f}\n"
                        f"[View in Torn Market]({torn_link})"
                    )
                    print(f"\n{msg}")
                    send_discord_alert(msg)
                    alerted_uids.add(uid)

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed for item {item_id}: {e}")

def load_config():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

if __name__ == '__main__':
    print("📡 Torn Market Watcher Started...")
    item_configs = load_config()
    while True:
        for item_config in item_configs:
            check_item(item_config)
            counter += 1
            if counter % 100 == 0:
                elapsed = int(time.time() - start_time)
                hrs, rem = divmod(elapsed, 3600)
                mins, secs = divmod(rem, 60)
                now = time.strftime('%Y-%m-%d %H:%M:%S')
                print(f"🕐 [{now}] Checked {counter} times — Uptime: {hrs:02}:{mins:02}:{secs:02}")
            time.sleep(1)