import requests
import threading
import json
from config import N8N_WEBHOOK_URL

def send_to_n8n(data):
    """
    Sends data to n8n webhook in a separate thread.
    """
    if not N8N_WEBHOOK_URL:
        print("[Webhook] URL not set. Skipping.")
        return

    def _send():
        try:
            print(f"[Webhook] Sending: {data}")
            response = requests.post(N8N_WEBHOOK_URL, json=data, timeout=5)
            print(f"[Webhook] Response: {response.status_code}")
        except Exception as e:
            print(f"[Webhook] Error: {e}")

    threading.Thread(target=_send, daemon=True).start()
