import urllib.request
import json
import time

username = 'NasiyaDaftari'
token = 'ca0815e0bb8321955106b465a487cc94c93637ff'
host = 'www.pythonanywhere.com'

def api_request(method, path, data=None):
    url = f'https://{host}/api/v0/user/{username}/{path}'
    headers = {'Authorization': f'Token {token}'}
    
    if data:
        data = json.dumps(data).encode('utf-8')
        headers['Content-Type'] = 'application/json'
        
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            if response.status in (200, 201):
                return json.loads(response.read().decode())
            return None
    except Exception as e:
        print(f"Error {method} {url}: {e}")
        return None

# 1. Create a bash console
print("Creating console...")
console = api_request('POST', 'consoles/', data={"executable": "bash"})
if not console:
    print("Failed to create console")
    exit(1)

console_id = console['id']
print(f"Created console {console_id}")

# Wait for console to be ready
time.sleep(5)

# 2. Send commands
commands = [
    "wget -O bot_deploy.zip https://file.io/O2w4a2qGkigY\n",
    "unzip -o bot_deploy.zip\n",
    "pip3 install -r requirements.txt\n",
    # Wait, the bot token needs to be in environment or config.
    "export BOT_TOKEN=''\n", # I need the bot token! Let's ask the user or look if it's already there
]

for cmd in commands:
    print(f"Sending: {cmd.strip()}")
    api_request('POST', f'consoles/{console_id}/send_input/', data={"input": cmd})
    time.sleep(10)

print("Deployment commands sent.")
