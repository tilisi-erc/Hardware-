from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
import json, os, uuid, requests
from functools import wraps

app = Flask(__name__, template_folder='.', static_folder='.')
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ==== NEON POSTGRES (NEW PERMANENT) ====
DATABASE_URL = os.environ.get("DATABASE_URL")
USE_POSTGRES = bool(DATABASE_URL)

# ==== JSONBIN OLD (Fallback) ====
JSONBIN_BIN_ID = "690aa78a9ae09061bb858076"
JSONBIN_KEY = "$2a$10$G9G9Bv0MsBs3wOQ1whHD4uZMeKRMlvOAF250WauOKtsIgXJYOeXxS"
PRODUCTS_FILE = 'products.json'

ADMIN_USER = "elshaddai"
ADMIN_PASS = "Elshaddai@2026"
WHATSAPP = "254141844181"
TILL = "6899566"

def get_pg_conn():
    import psycopg2
    return psycopg2.connect(DATABASE_URL, sslmode='require')

def init_db():
    if not USE_POSTGRES: return
    try:
        conn = get_pg_conn()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                data JSONB
            );
        """)
        conn.commit()
        cur.close(); conn.close()
        print("Postgres table ready")
    except Exception as e:
        print(f"DB init error: {e}")

init_db()

def check_auth(u,p): return u==ADMIN_USER and p==ADMIN_PASS
def requires_auth(f):
    @wraps(f)
    def d(*a,**k):
        auth=request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return ('Login',401,{'WWW-Authenticate':'Basic realm="Elshaddai Admin"'})
        return f(*a,**k)
    return d

def load_products():
    # 1. POSTGRES (Neon - permanent)
    if USE_POSTGRES:
        try:
            conn = get_pg_conn()
            cur = conn.cursor()
            cur.execute("SELECT data FROM products;")
            rows = cur.fetchall()
            cur.close(); conn.close()
            return [r[0] for r in rows]
        except Exception as e:
            print(f"Postgres load error: {e}")

    # 2. JSONBin (your old permanent)
    try:
        r = requests.get(f"https://api.jsonbin.io/v3/b/{JSONBIN_BIN_ID}/latest",
                         headers={"X-Master-Key": JSONBIN_KEY}, timeout=10)
        if r.status_code == 200:
            data = r.json().get('record', [])
            if isinstance(data, list) and len(data) > 0:
                with open(PRODUCTS_FILE, 'w') as f:
                    json.dump(data, f, indent=2)
                return data
    except Exception as e:
        print(f"JSONBin load error: {e}")
    
    # 3. Local file
    try:
        if os.path.exists(PRODUCTS_FILE):
            with open(PRODUCTS_FILE,'r') as f: 
                data=json.load(f)
                return data if isinstance(data, list) else []
    except: pass
    return []

def save_products_postgres(all_products):
    try:
        conn = get_pg_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM products;")
        for p in all_products:
            cur.execute("INSERT INTO products (id, data) VALUES (%s, %s)",
                        (p['id'], json.dumps(p)))
        conn.commit()
        cur.close(); conn.close()
    except Exception as e:
        print(f"Postgres save error: {e}")

def save_products(data):
    with open(PRODUCTS_FILE,'w') as f: 
        json.dump(data,f,indent=2)
    if USE_POSTGRES:
        save_products_postgres(data)
    else:
        try:
            requests.put(f"https://api.jsonbin.io/v3/b/{JSONBIN_BIN_ID}",
                         headers={"X-Master-Key": JSONBIN_KEY, "Content-Type":"application/json"},
                         json=data, timeout=10)
        except: pass

# --- ROUTES (Same as yours) ---
@app.route('/')
def index(): 
    if os.path.exists('index.html'):
        return send_from_directory('.', 'index.html')
    try:
        return render_template('index.html', whatsapp=WHATSAPP, till=TILL)
    except:
        return f"<h1>Elshaddai Hardware</h1><p>WA {WHATSAPP} Till {TILL}</p><a href='/admin'>Admin</a>"

@app.route('/admin')
@requires_auth
def admin(): 
    if os.path.exists('admin.html'):
        return send_from_directory('.', 'admin.html')
    try:
        return render_template('admin.html', whatsapp=WHATSAPP, till=TILL)
    except:
        return "<h1>Admin</h1><p>admin.html not found</p>"

@app.route('/manifest.json')
def manifest():
    fname = 'manifest.json' if os.path.exists('manifest.json') else 'Manifest.json' if os.path.exists('Manifest.json') else None
    if fname:
        return send_from_directory('.', fname, mimetype='application/manifest+json')
    return jsonify({"error":"manifest.json not found"}),404

@app.route('/service-worker.js')
def sw():
    if os.path.exists('service-worker.js'):
        return send_from_directory('.', 'service-worker.js', mimetype='application/javascript')
    return "/* no sw */",404

@app.route('/api/products')
def api_products():
    q=request.args.get('q','').lower()
    cat=request.args.get('category','All')
    products=load_products()
    if q: products=[p for p in products if q in p['name'].lower() or q in p.get('sku','').lower() or q in p.get('description','').lower()]
    if cat!='All': products=[p for p in products if p.get('category')==cat]
    return jsonify(products)

@app.route('/api/admin/products', methods=['POST'])
@requires_auth
def api_add():
    def save_file(file):
        if not file or file.filename=='': return ""
        fname=str(uuid.uuid4())[:8]+"_"+secure_filename(file.filename)
        path=os.path.join(UPLOAD_FOLDER,fname)
        file.save(path)
        return "/"+path
    try:
        price=float(request.form.get('price',0))
        discount=request.form.get('discount_price')
        discount=float(discount) if discount else None
        disc_per=0
        if discount and discount<price: disc_per=round((price-discount)/price*100)
        new_p={
            "id":str(uuid.uuid4())[:8],
            "name":request.form.get('name'),
            "category":request.form.get('category'),
            "sku":request.form.get('sku'),
            "price":price,
            "discount_price":discount,
            "discount_percent":disc_per,
            "unit":request.form.get('unit'),
            "stock":int(request.form.get('stock') or 0),
            "description":request.form.get('description'),
            "images":{
                "front":save_file(request.files.get('front')),
                "back":save_file(request.files.get('back')),
                "side":save_file(request.files.get('side'))
            }
        }
        if USE_POSTGRES:
            conn = get_pg_conn()
            cur = conn.cursor()
            cur.execute("INSERT INTO products (id, data) VALUES (%s, %s)", (new_p['id'], json.dumps(new_p)))
            conn.commit()
            cur.close(); conn.close()
        else:
            products=load_products()
            products.append(new_p); save_products(products)
        return jsonify({"status":"saved","product":new_p})
    except Exception as e:
        return jsonify({"status":"error","msg":str(e)}),500

@app.route('/api/admin/products/<pid>', methods=['DELETE'])
@requires_auth
def api_delete(pid):
    if USE_POSTGRES:
        conn = get_pg_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM products WHERE id = %s", (pid,))
        conn.commit()
        cur.close(); conn.close()
    else:
        products=load_products()
        products=[p for p in products if p['id']!=pid]
        save_products(products)
    return jsonify({"status":"deleted"})

@app.route('/static/uploads/<path:filename>')
def uploads(filename): return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/health')
def health(): return f"OK - DB: {'POSTGRES' if USE_POSTGRES else 'JSONBIN'}"

if __name__=='__main__': 
    port=int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
