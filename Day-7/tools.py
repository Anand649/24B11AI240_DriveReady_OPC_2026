import os, sqlite3, json, csv, uuid
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
ROOT=Path(__file__).resolve().parent
MENU={'plum cake':500,'chocolate cake':650,'vanilla cake':450,'black forest cake':700,'red velvet cake':850,'butterscotch cake':600,'cupcake':80,'chocolate brownie':120,'cookies':150,'donuts':90,'pastry':100,'bread':60}
CAKES={x for x in MENU if 'cake' in x and x!='cupcake'}
def db():
    c=sqlite3.connect(ROOT/'data'/'bakery.db'); c.row_factory=sqlite3.Row
    c.executescript('CREATE TABLE IF NOT EXISTS products(item TEXT PRIMARY KEY, price INTEGER, stock REAL); CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, payload TEXT, status TEXT, total REAL); CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);')
    c.executemany('INSERT OR IGNORE INTO products VALUES(?,?,?)',[(k,v,50) for k,v in MENU.items()])
    if not c.execute("SELECT 1 FROM meta WHERE key='imported'").fetchone():
        with open(ROOT/'data'/'orders.csv',newline='') as f:
            for i,r in enumerate(csv.DictReader(f)):
                c.execute('INSERT OR IGNORE INTO orders VALUES(?,?,?,?)',(f'LEGACY-{i+1}',json.dumps(r),'Confirmed',float(r['total'])))
        c.execute("INSERT INTO meta VALUES('imported')")
    c.commit(); return c

def catalogue():
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM products ORDER BY item')]
def orders():
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM orders ORDER BY rowid DESC')]
def money(n): return float(Decimal(str(n)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
def quote(o):
    p=next((p for p in catalogue() if p['item']==o['item']),None)
    if not p: raise ValueError('Unknown product')
    units=o['qty']*(o['weight_kg'] if o['item'] in CAKES else 1)
    if units>p['stock']: raise ValueError('Insufficient stock')
    subtotal=money(units*p['price']); extra=money(50*units if o['eggless'] else 0); delivery=50 if o['delivery']=='delivery' else 0
    total=money(subtotal+extra+delivery)
    return dict(o,id='BK-'+uuid.uuid4().hex[:10].upper(),units=units,subtotal=subtotal,eggless_charge=extra,delivery_charge=delivery,total=total,paid=0,balance=total)
def save_order(o):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM orders WHERE id=?',(o['id'],)).fetchone(): return
        r=c.execute('UPDATE products SET stock=stock-? WHERE item=? AND stock>=?',(o['units'],o['item'],o['units']))
        if r.rowcount!=1: raise ValueError('Stock changed; order not saved')
        c.execute('INSERT INTO orders VALUES(?,?,?,?)',(o['id'],json.dumps(o),'Confirmed',o['total']))
def update_order(id,status,paid,method):
    if status not in ['Confirmed','Preparing','Ready','Delivered']: raise ValueError('Invalid status')
    with db() as c:
        r=c.execute('SELECT * FROM orders WHERE id=?',(id,)).fetchone(); o=json.loads(r['payload'])
        if not 0<=paid<=r['total']: raise ValueError('Invalid payment')
        o.update(paid=money(paid),balance=money(r['total']-paid),payment_method=method)
        c.execute('UPDATE orders SET status=?,payload=? WHERE id=?',(status,json.dumps(o),id))
def invoice(o):
    return '\n'.join(['BAKERY ORDER RECEIPT']+[f'{k}: {v}' for k,v in o.items()])
