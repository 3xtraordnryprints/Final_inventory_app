import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g, jsonify

app = Flask(__name__)
DATABASE = 'inventory.db'

# A list of predefined categories for the dropdown menu
CATEGORIES = ["Filament", "Hardware", "NFC Stickers", "Shipping Supplies", "Tools", "General"]

# --- Database Setup and Teardown ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()

# --- Main Application Routes ---
@app.route('/')
def index():
    db = get_db()
    items = db.execute('SELECT * FROM items ORDER BY category, name').fetchall()
    return render_template('index.html', items=items, categories=CATEGORIES)

@app.route('/add', methods=['POST'])
def add_item():
    name = request.form.get('name')
    sku = request.form.get('sku')
    quantity = request.form.get('quantity')
    category = request.form.get('category')
    details = request.form.get('details')
    if name and quantity and category:
        db = get_db()
        db.execute('INSERT INTO items (name, sku, quantity, category, details) VALUES (?, ?, ?, ?, ?)',
                   (name, sku, quantity, category, details))
        db.commit()
    return redirect(url_for('index'))

@app.route('/search')
def search():
    query = request.args.get('query', '')
    db = get_db()
    search_term = f"%{query}%"
    items = db.execute(
        'SELECT * FROM items WHERE name LIKE ? OR category LIKE ? OR details LIKE ? OR notes LIKE ? ORDER BY name',
        (search_term, search_term, search_term, search_term)
    ).fetchall()
    return render_template('index.html', items=items, categories=CATEGORIES, search_query=query)

# --- API Routes for JavaScript ---
@app.route('/get_item/<int:item_id>')
def get_item(item_id):
    db = get_db()
    item = db.execute('SELECT * FROM items WHERE id = ?', (item_id,)).fetchone()
    if item:
        return jsonify(dict(item))
    return jsonify({'error': 'Item not found'}), 404

@app.route('/update_quantity/<int:item_id>', methods=['POST'])
def update_quantity(item_id):
    action = request.form.get('action')
    db = get_db()
    item = db.execute('SELECT * FROM items WHERE id = ?', (item_id,)).fetchone()
    if item:
        if action == 'increase':
            new_quantity = item['quantity'] + 1
        else:
            new_quantity = max(0, item['quantity'] - 1)
        db.execute('UPDATE items SET quantity = ? WHERE id = ?', (new_quantity, item_id))
        db.commit()
        return jsonify({'success': True, 'new_quantity': new_quantity})
    return jsonify({'success': False}), 404

@app.route('/edit_item/<int:item_id>', methods=['POST'])
def edit_item(item_id):
    name = request.form.get('edit_name')
    category = request.form.get('edit_category')
    sku = request.form.get('edit_sku')
    details = request.form.get('edit_details')
    notes = request.form.get('edit_notes')
    db = get_db()
    db.execute('UPDATE items SET name = ?, category = ?, sku = ?, details = ?, notes = ? WHERE id = ?',
               (name, category, sku, details, notes, item_id))
    db.commit()
    return jsonify({'success': True})

@app.route('/delete_item/<int:item_id>', methods=['POST'])
def delete_item(item_id):
    db = get_db()
    db.execute('DELETE FROM items WHERE id = ?', (item_id,))
    db.commit()
    return jsonify({'success': True})

# --- Command to initialize the database ---
@app.cli.command('init-db')
def init_db_command():
    init_db()
    print('Initialized the database.')