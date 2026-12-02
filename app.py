import streamlit as st
import sqlite3, hashlib, secrets, hmac, os
import pandas as pd
from datetime import date
from contextlib import contextmanager
st.set_page_config(page_title='EventSphere | Event Management',page_icon='🎉',layout='wide')
@contextmanager
def db():
    c=sqlite3.connect('events.db',timeout=15)
    try:
        yield c
        c.commit()
    finally: c.close()
def digest(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),200000).hex()
def add_user(name,email,password,role='Customer'):
    salt=secrets.token_hex(16)
    with db() as c: c.execute('INSERT INTO users VALUES (?,?,?,?,?)',(email,name,salt,digest(password,salt),role))
with db() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY,name TEXT,salt TEXT,hash TEXT,role TEXT); CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT,event TEXT,day TEXT,guests INTEGER,venue TEXT,catering TEXT,decor TEXT,photo TEXT,total INTEGER,status TEXT DEFAULT 'Pending');''')
admin_password=os.getenv('EMS_ADMIN_PASSWORD')
try: admin_password=st.secrets.get('EMS_ADMIN_PASSWORD',admin_password)
except Exception: pass
if admin_password:
    try: add_user('Administrator','admin@events.local',admin_password,'Admin')
    except sqlite3.IntegrityError: pass
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1200px} [data-testid="stMetric"]{background:rgba(100,116,139,.12);padding:18px;border-radius:14px} </style>''',unsafe_allow_html=True)
st.title('🎉 EventSphere')
st.caption('EVENT MANAGEMENT SYSTEM • Plan, book and manage your events')
if 'user' not in st.session_state: st.session_state.user=None
if not st.session_state.user:
    a,b=st.tabs(['Sign in','Create account'])
    with a:
        with st.form('login'):
            email=st.text_input('Email').strip().lower(); password=st.text_input('Password',type='password'); go=st.form_submit_button('Sign in')
        if go:
            with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if u and hmac.compare_digest(u[3],digest(password,u[2])): st.session_state.user=(u[0],u[1],u[4]); st.rerun()
            else: st.error('Invalid email or password.')
    with b:
        with st.form('register'):
            name=st.text_input('Full name'); e=st.text_input('Email address').strip().lower(); p=st.text_input('Create password (8+ characters)',type='password'); reg=st.form_submit_button('Register')
        if reg:
            if not name.strip() or '@' not in e or len(p)<8 or e=='admin@events.local': st.error('Enter a valid name, email and password of at least 8 characters.')
            else:
                try: add_user(name.strip(),e,p); st.success('Account created. Sign in to continue.')
                except sqlite3.IntegrityError: st.error('Email already registered.')
    st.stop()
email,name,role=st.session_state.user
st.sidebar.title('EventSphere'); st.sidebar.write(f'{name} • {role}')
if st.sidebar.button('Sign out'): st.session_state.user=None; st.rerun()
page=st.sidebar.radio('Navigation',['Dashboard','Manage bookings'] if role=='Admin' else ['Dashboard','Book an event','My bookings','Service catalogue'])
venues={'Royal Banquet Hall':35000,'Garden Resort':50000,'Conference Centre':20000}
catering={'Standard vegetarian':500,'Premium buffet':900,'Deluxe buffet':1400}
decors={'Classic':8000,'Floral':18000,'Luxury':30000}
photos={'None':0,'Studio photography':10000,'Studio photo + video':22000,'Premium studio package':35000}
def records():
    with db() as c:
        return pd.read_sql_query('SELECT * FROM bookings ORDER BY id DESC' if role=='Admin' else 'SELECT * FROM bookings WHERE email=? ORDER BY id DESC',c,params=() if role=='Admin' else (email,))
if page=='Dashboard':
    st.header(f'Welcome, {name}')
    d=records(); a,b,c,dcol=st.columns(4)
    a.metric('Bookings',len(d)); b.metric('Pending',int((d.status=='Pending').sum())); c.metric('Confirmed',int((d.status=='Confirmed').sum())); dcol.metric('Confirmed value',f'₹{d.loc[d.status=="Confirmed","total"].sum():,.0f}')
    if len(d):
        a,b=st.columns(2)
        with a: st.subheader('Booking status'); st.bar_chart(d.status.value_counts())
        with b: st.subheader('Event categories'); st.bar_chart(d.event.value_counts())
    else: st.info('No bookings yet. Create an event from the navigation menu.')
elif page=='Book an event':
    st.header('Plan your event'); a,b=st.columns(2)
    with a:
        event=st.selectbox('Event type',['Wedding','Birthday','Corporate event','Conference','Anniversary','Other']); day=st.date_input('Event date',min_value=date.today()); guests=st.number_input('Number of guests',1,2000,100); venue=st.selectbox('Venue',venues)
    with b:
        food=st.selectbox('Catering',catering); decor=st.selectbox('Decoration',decors); photo=st.selectbox('Studio and photography',photos)
    total=venues[venue]+guests*catering[food]+decors[decor]+photos[photo]
    st.metric('Estimated total',f'₹{total:,}'); st.caption('Illustrative package prices; no online payment is collected.')
    if st.button('Submit booking',type='primary'):
        with db() as c: c.execute('INSERT INTO bookings(email,event,day,guests,venue,catering,decor,photo,total) VALUES (?,?,?,?,?,?,?,?,?)',(email,event,str(day),guests,venue,food,decor,photo,total))
        st.success('Booking submitted. View its status in My bookings.')
elif page=='Service catalogue':
    st.header('Explore services')
    for title,items in [('Venues',venues),('Catering (per guest)',catering),('Decoration',decors),('Studio and photography',photos)]:
        st.subheader(title)
        for col,(label,price) in zip(st.columns(len(items)),items.items()):
            with col: st.metric(label,f'₹{price:,}')
else:
    st.header(page); d=records(); st.dataframe(d,use_container_width=True,hide_index=True)
    st.download_button('Export bookings CSV',d.to_csv(index=False),'bookings.csv','text/csv')
    eligible=d[d.status=='Pending'] if role=='Customer' else d[d.status.isin(['Pending','Confirmed'])]
    if len(eligible):
        bid=st.selectbox('Booking ID',eligible.id.tolist()); status=st.selectbox('New status',['Confirmed','Cancelled'] if role=='Admin' else ['Cancelled'])
        if st.button('Update booking'):
            with db() as c:
                if role=='Admin': c.execute("UPDATE bookings SET status=? WHERE id=? AND status IN ('Pending','Confirmed')",(status,bid))
                else: c.execute("UPDATE bookings SET status=? WHERE id=? AND email=? AND status='Pending'",(status,bid,email))
            st.rerun()
