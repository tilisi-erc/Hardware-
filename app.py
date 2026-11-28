import os, json, uuid
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from functools import wraps

app = Flask(__name__, template_folder='.', static_folder='.')
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

DATABASE_URL = os.environ.get("DATABASE_URL")
USE_POSTGRES = bool(DATABASE_URL)

def get_conn():
    import psycopg2
    # Neon adds channel_binding which psycopg2 doesn't support - remove it
    clean_url = DATABASE_URL
    if clean_url:
        clean_url = clean_url.replace("?channel_binding=require", "").replace("&channel_binding=require", "").replace("channel_binding=require", "")
    return psycopg2.connect(clean_url, sslmode='require')

def init_db():
    if not USE_POSTGRES:
        print("No DATABASE_URL - using local mode")
        return
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS products (id TEXT PRIMARY KEY, data JSONB);")
        conn.commit()
        cur.close()
        conn.close()
        print("✅ Postgres ready")
    except Exception as e:
        print(f"DB init error: {e}")

init_db()

ADMIN_USER = "elshaddai"
ADMIN_PASS = "Elshaddai@2026"
WHATSAPP = "254141844181"
TILL = "6899566"

def check_auth(u,p): 
    return u == ADMIN_USER and p == ADMIN_PASS

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return ('Login', 401, {'WWW-Authenticate': 'Basic realm="Elshaddai Admin"'})
        return f(*args, **kwargs)
    return decorated

def load_products():
    if not USE_POSTGRES:
        return []
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT data FROM products ORDER BY data->>'name';")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [r[0] for r in rows]
    except Exception as e:
        print(f"PG load error: {e}")
        return []

# --- ROUTES ---
@app.route('/')
def index():
    if os.path.exists('index.html'):
        return send_from_directory('.', 'index.html')
    return f"<h1>Elshaddai's Hardware</h1><p>WA {WHATSAPP} Till {TILL}</p><a href='/admin'>Admin</a>"

@app.route('/admin')
@requires_auth
def admin():
    if os.path.exists('admin.html'):
        return send_from_directory('.', 'admin.html')
    return "<h1>Admin</h1><p>admin.html not found in root</p>"

@app.route('/manifest.json')
def manifest():
    for name in ['manifest.json', 'Manifest.json']:
        if os.path.exists(name):
            return send_from_directory('.', name, mimetype='application/manifest+json')
    return jsonify({"error": "not found"}), 404

@app.route('/service-worker.js')
def sw():
    if os.path.exists('service-worker.js'):
        return send_from_directory('.', 'service-worker.js', mimetype='application/javascript')
    return "", 404

@app.route('/api/products')
def api_products():
    q = request.args.get('q','').lower()
    cat = request.args.get('category','All')
    products = load_products()
    if q:
        products = [p for p in products if q in p.get('name','').lower() or q in p.get('description','').lower()]
    if cat != 'All':
        products = [p for p in products if p.get('category') == cat]
    return jsonify(products)

@app.route('/api/admin/products', methods=['POST'])
@requires_auth
def api_add():
    try:
        from psycopg2.extras import Json
        
        def save_file(file):
            if not file or file.filename == '':
                return ""
            fname = str(uuid.uuid4())[:8] + "_" + secure_filename(file.filename)
            path = os.path.join(UPLOAD_FOLDER, fname)
            file.save(path)
            return "/" + path

        price = float(request.form.get('price') or 0)
        discount_raw = (request.form.get('discount_price') or '').strip()
        discount = None
        if discount_raw:
            try:
                discount = float(discount_raw)
            except:
                discount = None

        disc_per = 0
        if discount and discount < price and price > 0:
            disc_per = round((price - discount) / price * 100)

        new_p = {
            "id": str(uuid.uuid4())[:8],
            "name": (request.form.get('name') or '').strip(),
            "category": request.form.get('category') or 'All',
            "sku": request.form.get('sku') or '',
            "price": price,
            "discount_price": discount,
            "discount_percent": disc_per,
            "unit": request.form.get('unit') or 'pcs',
            "stock": int(request.form.get('stock') or 0),
            "description": request.form.get('description') or '',
            "images": {
                "front": save_file(request.files.get('front')),
                "back": save_file(request.files.get('back')),
                "side": save_file(request.files.get('side'))
            }
        }

        if not new_p['name']:
            return jsonify({"status": "error", "msg": "Product name required"}), 400

        if USE_POSTGRES:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("INSERT INTO products (id, data) VALUES (%s, %s)", (new_p['id'], Json(new_p)))
            conn.commit()
            cur.close()
            conn.close()

        return jsonify({"status": "saved", "product": new_p})
    
    except Exception as e:
        print(f"ADD ERROR: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "msg": str(e)}), 500

@app.route('/api/admin/products/<pid>', methods=['DELETE'])
@requires_auth
def api_delete(pid):
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM products WHERE id=%s", (pid,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"status": "deleted"})
    except Exception as e:
        return jsonify({"status": "error", "msg": str(e)}), 500

@app.route('/static/uploads/<path:filename>')
def uploads(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/health')
def health():
    try:
        count = len(load_products())
        return f"OK - DR: POSTGRES - {count} products"
    except Exception as e:
        return f"ERROR: {e}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)), debug=False)
