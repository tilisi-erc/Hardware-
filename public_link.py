import sys, os, subprocess, threading, time

# 1. Install needed
try:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "--quiet"])
except:
    pass

# 2. Start your app.py in background
def start_flask():
    print("Starting Elshaddai Hardware shop...")
    # Run app.py from current folder
    os.system(f"{sys.executable} app.py")

t = threading.Thread(target=start_flask, daemon=True)
t.start()
time.sleep(5)
print("\nFlask started on 5000!")

# 3. Create public link via SSH (works on Android!)
print("\n🌍 Creating PUBLIC LINK...")
print("Wait 10 seconds...\n")

# This will print your public link like https://xxxx.lhr.life
cmd = ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:localhost:5000", "nokey@localhost.run"]

try:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        print(line, end="")
        # Link will look like: https://xxxx-xxxx.lhr.life
        if "https://" in line and ".lhr.life" in line:
            print("\n" + "="*60)
            print("✅ YOUR PUBLIC LINK - COPY THIS FOR GOOGLE MAPS:")
            url = line.strip().split()[-1] if "https" in line else line.strip()
            # Extract url
            import re
            m = re.search(r'https://[^\s]+', line)
            if m:
                url = m.group(0)
                print(f"SHOP: {url}")
                print(f"ADMIN: {url}/admin")
                print("Login: elshaddai / Elshaddai@2026")
                print("WA: 254141844181 Till: 6899566")
            print("="*60)
except Exception as e:
    print(f"Error: {e}")
    print("\nTry MANUAL command:")
    print("Open new Terminal in Pydroid and run:")
    print("ssh -R 80:localhost:5000 nokey@localhost.run")