from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
import json, os, uuid
from functools import wraps

app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
PRODUCTS_FILE = 'products.json'

if not os.path.exists(PRODUCTS_FILE):
    with open(PRODUCTS_FILE, 'w') as f:
        json.dump([], f)

ADMIN_USER = "elshaddai"
ADMIN_PASS = "Elshaddai@2026"
WHATSAPP = "254141844181"
TILL = "6899566"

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
    try:
        with open(PRODUCTS_FILE,'r') as f: return json.load(f)
    except: return []

def save_products(data):
    with open(PRODUCTS_FILE,'w') as f: json.dump(data,f,indent=2)

@app.route('/')
def index(): return render_template('index.html', whatsapp=WHATSAPP, till=TILL)

@app.route('/admin')
@requires_auth
def admin(): return render_template('admin.html', whatsapp=WHATSAPP, till=TILL)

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
    products=load_products()
    def save_file(file):
        if not file or file.filename=='': return ""
        fname=str(uuid.uuid4())[:8]+"_"+secure_filename(file.filename)
        path=os.path.join(UPLOAD_FOLDER,fname)
        file.save(path)
        return "/"+path
    price=float(request.form.get('price',0))
    discount=request.form.get('discount_price')
    discount=float(discount) if discount else None
    disc_per=0
    if discount and discount<price: disc_per=round((price-discount)/price*100)
    new_p={"id":str(uuid.uuid4())[:8],"name":request.form.get('name'),"category":request.form.get('category'),"sku":request.form.get('sku'),"price":price,"discount_price":discount,"discount_percent":disc_per,"unit":request.form.get('unit'),"stock":int(request.form.get('stock',0)),"description":request.form.get('description'),"images":{"front":save_file(request.files.get('front')),"back":save_file(request.files.get('back')),"side":save_file(request.files.get('side'))}}
    products.append(new_p); save_products(products)
    return jsonify({"status":"saved","product":new_p})

@app.route('/api/admin/products/<pid>', methods=['DELETE'])
@requires_auth
def api_delete(pid):
    products=load_products()
    products=[p for p in products if p['id']!=pid]
    save_products(products)
    return jsonify({"status":"deleted"})

@app.route('/static/uploads/<path:filename>')
def uploads(filename): return send_from_directory(UPLOAD_FOLDER, filename)

if __name__=='__main__': app.run(host='0.0.0.0', port=5000, debug=True)