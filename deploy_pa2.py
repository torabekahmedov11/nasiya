import urllib.request, json, time, sys

username = 'NasiyaDaftari'
token = 'ca0815e0bb8321955106b465a487cc94c93637ff'
host = 'www.pythonanywhere.com'

def api(method, path, data=None, is_json=True, extra_headers=None):
    url = f'https://{host}/api/v0/user/{username}/{path}'
    headers = {'Authorization': f'Token {token}'}
    if extra_headers: headers.update(extra_headers)
    if is_json and data is not None:
        data = json.dumps(data).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            if response.status in (200, 201):
                try: return json.loads(response.read().decode())
                except: return True
            return None
    except Exception as e:
        print(f"Error {method} {url}: {e}")
        return None

print("Uploading zip directly via API...")
with open('e:/Nasiyabot/bot_deploy.zip', 'rb') as f:
    file_bytes = f.read()
boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = (
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="content"; filename="bot_deploy.zip"\r\n'
    f'Content-Type: application/zip\r\n\r\n'
).encode('utf-8') + file_bytes + f'\r\n--{boundary}--\r\n'.encode('utf-8')
res = api('POST', 'files/path/home/NasiyaDaftari/bot_deploy.zip', data=body, is_json=False, extra_headers={
    'Content-Type': f'multipart/form-data; boundary={boundary}',
    'Content-Length': str(len(body))
})
if res is None: print("Failed to upload"); sys.exit(1)

consoles = api('GET', 'consoles/')
if not consoles:
    api('POST', 'consoles/', data={"executable": "bash"})
    time.sleep(10)
    consoles = api('GET', 'consoles/')
cid = consoles[0]['id']

commands = [
    "unzip -o bot_deploy.zip\n",
    "pip3 install -r requirements.txt\n",
    "pkill -f bot.py\n",
    "nohup python3 bot.py > bot.log 2>&1 &\n"
]
for cmd in commands:
    for _ in range(10):
        r = api('POST', f'consoles/{cid}/send_input/', data={"input": cmd})
        if r is not None:
            print(f"Sent: {cmd.strip()}")
            break
        print("Wait for console...")
        time.sleep(5)
    time.sleep(15)
print("Deployed!")
