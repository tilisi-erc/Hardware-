import sys, subprocess, time

print("Installing paramiko patiently... Don't close!")
print("This may take 3-5 minutes on slow data...\n")

# Try 10 times with resume
for attempt in range(1, 11):
    print(f"--- Attempt {attempt}/10 ---")
    try:
        # Use --retries and resume
        cmd = [
            sys.executable, "-m", "pip", "install",
            "paramiko==3.4.0",
            "--retries", "10",
            "--timeout", "120",
            "--no-cache-dir",
            "--quiet"
        ]
        result = subprocess.run(cmd, timeout=300)
        if result.returncode == 0:
            print("\n✅ SUCCESS! Paramiko installed!")
            break
        else:
            print(f"Attempt {attempt} failed, retrying in 10s...")
            time.sleep(10)
    except Exception as e:
        print(f"Error {e}, retrying...")
        time.sleep(10)
else:
    print("\nTrying smaller version...")
    subprocess.call([sys.executable, "-m", "pip", "install", "paramiko", "--retries", "20"])

print("\nNow testing import...")
try:
    import paramiko
    print("✅ PARAMIKO READY! Now run get_link.py")
except Exception as e:
    print(f"Still installing: {e}")