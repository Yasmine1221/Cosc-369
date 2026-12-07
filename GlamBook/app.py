import os, sqlite3, secrets, hmac
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, g
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['DATABASE'] = os.environ.get('DATABASE', os.path.join(app.root_path,'glambook.db'))
SLOTS = ['09:00','10:00','11:00','12:00','13:00','14:00','15:00','16:00']
def db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db
@app.teardown_appcontext
def close_db(error):
    if 'db' in g: g.db.close()
def init_db():
    d=db(); d.executescript('''CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT NOT NULL UNIQUE);
    CREATE TABLE IF NOT EXISTS services(id INTEGER PRIMARY KEY,name TEXT NOT NULL,description TEXT NOT NULL,price INTEGER NOT NULL CHECK(price>=0));
    CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY,customer_id INTEGER REFERENCES customers(id),service_id INTEGER REFERENCES services(id),day TEXT NOT NULL,time TEXT NOT NULL,status TEXT DEFAULT 'Booked',token TEXT UNIQUE NOT NULL);
    CREATE UNIQUE INDEX IF NOT EXISTS active_slot ON appointments(day,time) WHERE status='Booked';''')
    if not d.execute('SELECT 1 FROM services').fetchone():
        d.executemany('INSERT INTO services(name,description,price) VALUES(?,?,?)',[('Hair styling','Wash and style',80),('Manicure','Nail shaping and polish',45),('Makeup','Soft glam makeup',65)])
    d.commit()
@app.before_request
def csrf():
    if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
    if request.method=='POST' and not hmac.compare_digest(request.form.get('csrf',''),session['csrf']): abort(400)
@app.route('/')
def home(): return render_template('home.html',services=db().execute('SELECT * FROM services').fetchall())
@app.route('/book/<int:sid>',methods=['GET','POST'])
def book(sid):
    d=db(); service=d.execute('SELECT * FROM services WHERE id=?',(sid,)).fetchone()
    if not service: abort(404)
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); day=request.form.get('day',''); time=request.form.get('time','')
        try: valid_day=date.fromisoformat(day)>=date.today()
        except ValueError: valid_day=False
        if not name or '@' not in email or not valid_day or time not in SLOTS: flash('Please enter valid booking details.'); return render_template('book.html',service=service,slots=SLOTS,today=date.today()),400
        token=secrets.token_urlsafe(18)
        try:
            with d:
                d.execute('INSERT OR IGNORE INTO customers(name,email) VALUES(?,?)',(name,email))
                cid=d.execute('SELECT id FROM customers WHERE email=?',(email,)).fetchone()[0]
                d.execute('INSERT INTO appointments(customer_id,service_id,day,time,token) VALUES(?,?,?,?,?)',(cid,sid,day,time,token))
        except sqlite3.IntegrityError: flash('That time is already booked. Choose another time.'); return render_template('book.html',service=service,slots=SLOTS,today=date.today()),409
        session['booking_token']=token
        return redirect(url_for('appointments'))
    return render_template('book.html',service=service,slots=SLOTS,today=date.today())
@app.route('/appointments',methods=['GET','POST'])
def appointments():
    token=session.get('booking_token','')
    if request.method=='POST': token=request.form.get('token','').strip(); session['booking_token']=token
    row=db().execute('SELECT a.*,s.name AS service FROM appointments a JOIN services s ON s.id=a.service_id WHERE token=?',(token,)).fetchone()
    return render_template('appointments.html',booking=row)
@app.post('/cancel')
def cancel():
    with db(): db().execute("UPDATE appointments SET status='Canceled' WHERE token=?",(session.get('booking_token',''),))
    return redirect(url_for('appointments'))
@app.route('/admin/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        password=os.environ.get('ADMIN_PASSWORD','')
        if password and hmac.compare_digest(request.form.get('password',''),password): session['admin']=True; return redirect(url_for('admin'))
        flash('Incorrect password or admin password not configured.')
    return render_template('login.html')
@app.route('/admin',methods=['GET','POST'])
def admin():
    if not session.get('admin'): return redirect(url_for('login'))
    d=db()
    if request.method=='POST':
        try:
            name=request.form['name'].strip(); desc=request.form['description'].strip(); price=int(request.form['price']); sid=request.form.get('id','')
            if not name or not desc or price<0: raise ValueError()
            with d:
                if sid: d.execute('UPDATE services SET name=?,description=?,price=? WHERE id=?',(name,desc,price,int(sid)))
                else: d.execute('INSERT INTO services(name,description,price) VALUES(?,?,?)',(name,desc,price))
            flash('Service saved.')
        except (ValueError,KeyError): flash('Enter valid service details.')
        return redirect(url_for('admin'))
    return render_template('admin.html',services=d.execute('SELECT * FROM services').fetchall(),bookings=d.execute('SELECT a.*,c.name AS customer,s.name AS service FROM appointments a JOIN customers c ON c.id=a.customer_id JOIN services s ON s.id=a.service_id ORDER BY day,time').fetchall())
@app.post('/admin/status/<int:aid>')
def status(aid):
    if not session.get('admin'): abort(403)
    value=request.form.get('status')
    if value not in ('Completed','Canceled'): abort(400)
    with db(): db().execute("UPDATE appointments SET status=? WHERE id=? AND status='Booked'",(value,aid))
    return redirect(url_for('admin'))
@app.post('/logout')
def logout(): session.pop('admin',None); return redirect(url_for('home'))
with app.app_context(): init_db()
if __name__=='__main__': app.run()
