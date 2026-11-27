import sys, subprocess, os, threading, time, socket, select
print("Installing pure-python tunnel (paramiko)...")
subprocess.check_call([sys.executable, "-m", "pip", "install", "paramiko==3.4.0", "--quiet"])
print("Installed! Starting shop + public link...")

import paramiko

# --- 1. Start your shop ---
def start_shop():
    import app as hardware_app
    hardware_app.app.run(host='0.0.0.0', port=5000, debug=False)

t = threading.Thread(target=start_shop, daemon=True)
t.start()
time.sleep(4)
print("Shop running on 5000")

# --- 2. Reverse tunnel code (pure python rforward) ---
def forward_tunnel(local_port, remote_host, remote_port, transport):
    def handler(chan, origin, server):
        try:
            sock = socket.socket()
            sock.connect(('127.0.0.1', local_port))
        except Exception as e:
            print(f"Forward failed: {e}")
            chan.close()
            return
        print(f"Tunnel open {origin} -> {remote_host}:{remote_port} -> local:{local_port}")
        while True:
            r, w, x = select.select([sock, chan], [], [])
            if sock in r:
                data = sock.recv(1024)
                if len(data) == 0:
                    break
                chan.send(data)
            if chan in r:
                data = chan.recv(1024)
                if len(data) == 0:
                    break
                sock.send(data)
        chan.close()
        sock.close()
        print("Tunnel closed")
    
    transport.request_port_forward('', remote_port, handler=handler)

def create_serveo_link():
    print("\n=== CONNECTING TO SERVEO.NET ===")
    print("Wait 15 sec for public link...\n")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect('serveo.net', port=22, username='serveo', look_for_keys=False, allow_agent=False, timeout=20)
    
    transport = client.get_transport()
    # Request remote 80 -> will give random https URL
    # serveo prints URL in server message, but we open a shell to see it
    chan = transport.open_session()
    chan.get_pty()
    chan.invoke_shell()
    chan.send('80:localhost:5000\n')
    
    # Also request port forward for data
    try:
        forward_tunnel(5000, '127.0.0.1', 0, transport)
    except:
        pass

    while True:
        if chan.recv_ready():
            data = chan.recv(1024).decode('utf-8', errors='ignore')
            print(data, end='')
            if 'https://' in data:
                # Extract
                import re
                m = re.search(r'https://[^\s]+', data)
                if m:
                    url = m.group(0)
                    print("\n" + "="*60)
                    print(f"✅ YOUR PUBLIC LINK!")
                    print(f"SHOP: {url}")
                    print(f"ADMIN: {url}/admin")
                    print(f"User: elshaddai Pass: Elshaddai@2026")
                    print("="*60)
        time.sleep(0.5)

create_serveo_link()