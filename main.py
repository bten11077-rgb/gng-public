from dotenv import load_dotenv
load_dotenv()

# Imports
import requests, json, time, os, websocket, threading, ssl, sys, datetime, random

# Load ALL config from Environment Variables
data = {}

# Required env vars
data['token'] = os.environ.get('DISCORD_TOKEN')
if not data['token']:
    print("❌ Error: DISCORD_TOKEN environment variable not set")
    sys.exit(1)

channels_env = os.environ.get('CHANNELS')
if not channels_env:
    print("❌ Error: CHANNELS environment variable not set (comma-separated channel IDs)")
    sys.exit(1)
data['channels'] = channels_env.split(',')

# Optional env vars with defaults
data['message'] = os.environ.get('MESSAGE', "Default message here")
data['delay'] = os.environ.get('DELAY', "5")
data['status'] = os.environ.get('STATUS', "online").strip().lower()
data['customStatus'] = os.environ.get('CUSTOM_STATUS', "")
data['repeatBypass'] = os.environ.get('REPEAT_BYPASS', "n").strip().lower()
data['webhook'] = os.environ.get('WEBHOOK', "")
data['webhookPing'] = os.environ.get('WEBHOOK_PING', "")

# Validate status
if data['status'] not in ("online", "idle", "dnd", "invisible"):
    data['status'] = "online"

# Validate repeatBypass
if data['repeatBypass'] not in ("y", "n"):
    data['repeatBypass'] = "n"

# Print loaded config
print("✅ Configuration loaded from environment variables:")
print(f"   Channels: {data['channels']}")
print(f"   Message: {data['message'][:50]}...")
print(f"   Delay: {data['delay']}s")
print(f"   Status: {data['status']}")
print(f"   Custom Status: {data['customStatus']}")
print(f"   Repeat Bypass: {data['repeatBypass']}")
print(f"   Webhook: {'Set' if data['webhook'] else 'Not set'}")
print()

# Verify token with Discord API
print("🔐 Verifying token...")
response = requests.get('https://discord.com/api/v10/users/@me', headers={'Authorization': data['token']})
if response.status_code != 200:
    print(f"❌ Invalid token! Status code: {response.status_code}")
    sys.exit(1)
user_data = response.json()
print(f"✅ Logged in as: {user_data['username']}#{user_data.get('discriminator', '0')}")
print()

# Onliner - Keep status online
def onlineLoop():
    while True:
        try:
            ws = websocket.WebSocket()
            ws.connect('wss://gateway.discord.gg/?v=9&encoding=json')
            cool = json.loads(ws.recv())
            heartbeat = cool['d']['heartbeat_interval']
            
            auth = {
                "op": 2,
                "d": {
                    "token": data['token'],
                    "properties": {
                        "$os": "Linux",
                        "$browser": "Railway",
                        "$device": "Railway"
                    },
                    "presence": {
                        "status": data['status'],
                        "afk": False
                    }
                }
            }
            ws.send(json.dumps(auth))
            
            presence = {
                "op": 3,
                "d": {
                    "since": 0,
                    "activities": [{
                        "type": 4,
                        "state": data['customStatus'],
                        "name": "Custom Status",
                        "id": "custom"
                    }] if data['customStatus'] else [],
                    "status": data['status'],
                    "afk": False
                }
            }
            
            def send_heartbeat():
                while True:
                    time.sleep(heartbeat / 1000)
                    try:
                        ws.send(json.dumps(presence))
                    except:
                        break
            
            threading.Thread(target=send_heartbeat, daemon=True).start()
            
            # Keep connection alive
            while True:
                time.sleep(30)
                try:
                    ws.send(json.dumps(presence))
                except:
                    break
        except Exception as e:
            print(f"WebSocket error: {e}, reconnecting...")
            time.sleep(5)

# Message Sender (Advertiser)
def sendMessages():
    print("🚀 Starting advertiser...")
    print(f"📝 Message: {data['message'][:100]}")
    print(f"📢 Channels: {data['channels']}")
    print(f"⏱️  Delay: {data['delay']} seconds")
    print(f"🔄 Repeat Bypass: {'ON' if data['repeatBypass'] == 'y' else 'OFF'}")
    print()
    
    message_count = 0
    while True:
        for channel in data['channels']:
            try:
                if data['repeatBypass'] == 'y':
                    bypass = str(random.randint(1000000000000000000, 9999999999999999999))
                    content = data['message'] + f"\n\n`{bypass}`"
                else:
                    content = data['message']
                
                resp = requests.post(
                    f'https://discord.com/api/v10/channels/{channel}/messages',
                    headers={'Authorization': data['token']},
                    json={'content': content}
                )
                
                if resp.status_code == 200:
                    message_count += 1
                    print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] ✅ Sent to <#{channel}> (Total: {message_count})")
                elif resp.status_code == 429:
                    retry_after = resp.json().get('retry_after', 5)
                    print(f"⏰ Rate limited! Waiting {retry_after}s...")
                    time.sleep(retry_after)
                else:
                    print(f"❌ Failed to send to <#{channel}>: {resp.status_code} - {resp.text[:100]}")
                    
                if data['webhook']:
                    requests.post(data['webhook'], json={'content': f"Sent message to <#{channel}>"})
                    
            except Exception as e:
                print(f"❌ Error sending to {channel}: {e}")
            
            time.sleep(int(data['delay']))
        print(f"--- Loop complete. Total messages sent: {message_count} ---")

# Start everything
if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Discord Bot Starting on Railway...")
    print("=" * 50)
    
    # Start onliner thread (keep status online)
    print("📡 Starting onliner...")
    onliner_thread = threading.Thread(target=onlineLoop, daemon=True)
    onliner_thread.start()
    
    # Start main advertiser
    print("📢 Starting advertiser...")
    sendMessages()
