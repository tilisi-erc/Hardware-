import os, json
base = "/storage/emulated/0/Hardware"
os.makedirs(f"{base}/templates", exist_ok=True)
os.makedirs(f"{base}/static/uploads", exist_ok=True)

# fix products.json lowercase
with open(f"{base}/products.json","w") as f:
    json.dump([], f)

# .gitkeep
with open(f"{base}/static/uploads/.gitkeep","w") as f:
    f.write("")

# .gitignore
with open(f"{base}/.gitignore","w") as f:
    f.write("__pycache__/\n*.pyc\nstatic/uploads/*\n!static/uploads/.gitkeep\n")

# requirements.txt
with open(f"{base}/requirements.txt","w") as f:
    f.write("Flask==2.3.3\ngunicorn==21.2.0\nWerkzeug==2.3.7\n")

print("Checking templates...")
# Check if admin.html exists and size
for name in ["admin.html","index.html"]:
    path = f"{base}/templates/{name}"
    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        print(f"MISSING or empty: {name} - you need to paste my code!")
    else:
        print(f"OK: {name} {os.path.getsize(path)} bytes")

print("\n✅ Folder ready for Git if templates are OK!")
print("Next: cd not needed, just use git in Pydroid terminal")