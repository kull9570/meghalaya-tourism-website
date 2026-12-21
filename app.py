import os, sqlite3, json, secrets, hmac, re
from datetime import date
from pathlib import Path
PHOTOS=json.loads(Path(__file__).with_name("photos.json").read_text())
def photo(i):
 a=PHOTOS.get(str(i),["", ""]); return dict(image=a[0],credit=a[1])
from urllib.parse import urlencode
from flask import Flask,render_template,request,session,redirect,abort,g
from werkzeug.security import check_password_hash
from seed import places,cars,tours
app=Flask(__name__); app.secret_key=os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=100_000,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.getenv('HTTPS')=='1')
kinds={'destinations':'Destinations','vehicles':'Vehicle hire','packages':'Tour packages','transfers':'Transfers','about':'About us','contact':'Contact'}
fields=[('name','Full name','text'),('mobile','Mobile with country code','tel'),('whatsapp','WhatsApp number','tel'),('email','Email address','email'),('pickup','Pickup location','text'),('destination','Destination','text'),('date','Pickup date','date'),('time','Pickup time','time'),('passengers','Passengers','number'),('days','Travelling days','number'),('vehicle','Vehicle category','select'),('package','Tour package','select'),('notes','Special requirements','textarea')]
def db():
 if 'db' not in g:
  g.db=sqlite3.connect(os.getenv('DATABASE','travel.sqlite3'),timeout=15); g.db.row_factory=sqlite3.Row
  g.db.executescript('CREATE TABLE IF NOT EXISTS content(id INTEGER PRIMARY KEY,kind TEXT,data TEXT); CREATE TABLE IF NOT EXISTS enquiries(id INTEGER PRIMARY KEY,kind TEXT,data TEXT,status TEXT DEFAULT "New",created TEXT DEFAULT CURRENT_TIMESTAMP); CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,data TEXT); CREATE TABLE IF NOT EXISTS initialized(id INTEGER PRIMARY KEY);')
  with g.db:
   if g.db.execute('INSERT OR IGNORE INTO initialized VALUES(1)').rowcount:
    rows=[]
    for i,(n,d,a,t) in enumerate(places): rows.append(('destinations',dict(name=n,description=d,nearby=a,duration=t,season='October–April for a generally drier outing; waterfall flow varies by season.',**(dict(image="/static/hero.jpg",credit="https://commons.wikimedia.org/wiki/File:Noakalikai_falls_1480244029215.jpg") if i==15 else photo(i)))))
    for i,(n,s,p) in enumerate(cars): rows.append(('vehicles',dict(name=n,seats=s,price=p,ac='AC requested',luggage='Confirm with operator',km=150,extra=18,**photo(i+16))))
    for i,(n,route) in enumerate(tours): rows.append(('packages',dict(name=n,duration=f'{i+1} day(s)' if i<6 else 'Flexible',itinerary=route,price=3500*(i+1) if i<6 else '',vehicle='Sedan, SUV or Tempo Traveller',hotel='Ask for hotel options' if i else 'Not needed',image='')))
    g.db.executemany('INSERT INTO content(kind,data) VALUES(?,?)',[(k,json.dumps(d)) for k,d in rows])
 return g.db
@app.teardown_appcontext
def close(e):
 if 'db' in g:g.db.close()
def entries(k):return [dict(id=r['id'],**json.loads(r['data'])) for r in db().execute('SELECT * FROM content WHERE kind=? ORDER BY id',(k,))]
def settings():
 r=db().execute('SELECT data FROM settings WHERE id=1').fetchone(); return json.loads(r[0]) if r else {}
def csrf():
 if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(32)
 return session['csrf']
@app.before_request
def protect():
 if request.method=='POST' and not hmac.compare_digest(csrf(),request.form.get('_csrf','')):abort(400)
@app.after_request
def headers(r):
 r.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'strict-origin-when-cross-origin','Content-Security-Policy':"default-src 'self'; img-src 'self' https: data:; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; frame-src https://www.google.com; form-action 'self'; base-uri 'self'"});
 if request.path.startswith(('/admin','/book','/contact','/received')):r.headers['Cache-Control']='no-store'
 return r
def view(page,**kw):return render_template('site.html',page=page,nav=kinds,settings=settings(),csrf=csrf,**kw)
@app.get('/')
def home():return view('home',cards=entries('destinations')[:3])
@app.route('/<page>',methods=['GET','POST'])
def public(page):
 if page not in {*kinds,'book','received'}:abort(404)
 choices={k:entries(k) for k in ('vehicles','packages')}; error=''; data={}; wa=''
 if page in ('book','contact') and request.method=='POST':
  allowed=fields if page=='book' else [fields[i] for i in (0,1,3,12)]
  data={k:request.form.get(k,'').strip()[:2000] for k,_,_ in allowed}
  try:
   assert data['name'] and re.fullmatch(r'\+[1-9]\d{7,14}',data['mobile']) and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',data['email'])
   if page=='book':
    assert all(data[k] for k in ('pickup','destination','time')) and date.fromisoformat(data['date'])>=date.today() and all(1<=int(data[k])<=365 for k in ('days','passengers'))
   else:assert data['notes']
  except (AssertionError,ValueError):error='Check the required fields, country code and travel date.'
  if not error:
   with db():db().execute('INSERT INTO enquiries(kind,data) VALUES(?,?)',(page,json.dumps(data)))
   number=re.sub(r'\D','',settings().get('whatsapp',''))
   if page=='book' and number:
    session['wa']='https://wa.me/'+number+'?'+urlencode({'text':f"Hello! I’d like to enquire about {data['vehicle'] or 'a vehicle'} / {data['package'] or 'a custom trip'} on {data['date']} at {data['time']}, pickup from {data['pickup']}, going to {data['destination']}."})
   return redirect('/received',303)
 elif request.method=='POST':abort(405)
 if page=='received':wa=session.pop('wa','')
 if not data:data={k:request.args.get(k,'') for k in ('vehicle','package','destination')}
 return view(page,cards=entries(page),choices=choices,fields=fields,error=error,data=data,wa=wa,reviews=entries('reviews'),today=date.today().isoformat())
@app.route('/admin',methods=['GET','POST'])
def admin():
 error=''; key=os.getenv('ADMIN_PASSWORD_HASH','')
 if request.method=='POST':
  action=request.form.get('action')
  if action=='login':
   if key and check_password_hash(key,request.form.get('password','')):session.clear();session['admin']=True;return redirect('/admin',303)
   error='Login unavailable or credentials incorrect.'
  elif not session.get('admin'):abort(403)
  elif action=='logout':session.clear();return redirect('/admin',303)
  else:
   try:
    ident=int(request.form.get('id','0')); kind=request.form.get('kind'); d=db()
    with d:
     if action=='status' and request.form.get('status') in ('New','In progress','Replied','Closed'):d.execute('UPDATE enquiries SET status=? WHERE id=?',(request.form['status'],ident))
     elif action=='delete':d.execute('DELETE FROM content WHERE id=?',(ident,))
     elif action in ('save','settings'):
      obj=json.loads(request.form['json']); assert isinstance(obj,dict) and 'id' not in obj
      if action=='settings':d.execute('INSERT OR REPLACE INTO settings VALUES(1,?)',(json.dumps(obj),))
      elif kind in ('destinations','vehicles','packages','reviews') and obj.get('name'):
       if ident:d.execute('UPDATE content SET data=? WHERE id=? AND kind=?',(json.dumps(obj),ident,kind))
       else:d.execute('INSERT INTO content(kind,data) VALUES(?,?)',(kind,json.dumps(obj)))
      else:raise ValueError()
    return redirect('/admin',303)
   except (ValueError,AssertionError):error='Enter a valid JSON object with the required fields.'
 groups={k:entries(k) for k in ('destinations','vehicles','packages','reviews')} if session.get('admin') else {}
 return view('admin',groups=groups,error=error,enquiries=db().execute('SELECT * FROM enquiries ORDER BY id DESC').fetchall() if groups else [])
