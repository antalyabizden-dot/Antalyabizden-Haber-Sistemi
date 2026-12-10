
import os
import json
import urllib.request
import urllib.error

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHANNEL = "@antalyabizden"

def send_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHANNEL,
        "text": message
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError(result)

def main():
    send_message(
        "📰 ANTALYABİZDEN\n\n"
        "Haber botumuz başarıyla bağlantı kurdu! 🚀\n\n"
        "#Antalya #Antalyabizden"
    )
    print("Telegram test mesajı gönderildi.")

if __name__ == "__main__":
    main()
  
