import streamlit as st
import sqlite3, hashlib, secrets, hmac, os
import pandas as pd
from html import escape
from datetime import timedelta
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
st.markdown("""<style>
.stApp{background:#f8f5ef;color:#17263d} .block-container{padding-top:2.5rem;max-width:1250px}
[data-testid="stSidebar"]{background:#14243b} [data-testid="stSidebar"] *{color:#f8f5ef!important}
[data-testid="stMetric"]{background:white;border:1px solid #e7dfd0;border-top:3px solid #b38b46;padding:18px;border-radius:12px;box-shadow:0 4px 15px #14243b0a}
.stButton button[kind="primary"],.stFormSubmitButton button{background:#17304e;color:white;border:1px solid #b38b46;border-radius:8px}
.hero{background:linear-gradient(115deg,#12243c,#294665);color:#fff;padding:38px;border-radius:20px;margin-bottom:24px;border-bottom:4px solid #c9a66b}
.hero h1{font-family:Georgia,serif;color:#fff;font-size:42px;margin:8px 0}.hero p{color:#e7dfd0;margin:0}.eyebrow{color:#e0bd80;letter-spacing:3px;font-size:12px;font-weight:700}
.service{background:white;border:1px solid #e7dfd0;border-radius:14px;padding:22px;min-height:150px;margin-bottom:12px}.service strong{font-family:Georgia,serif;font-size:21px;color:#17263d}.price{color:#856326;font-size:23px;font-weight:700}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">EVENTSPHERE • PREMIUM EVENT MANAGEMENT</div><h1>Make every occasion exceptional.</h1><p>Curated venues, exceptional services and effortless planning — all in one place.</p></div>',unsafe_allow_html=True)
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
page=st.sidebar.radio('Navigation',['Dashboard','Manage bookings','Event calendar','Analytics'] if role=='Admin' else ['Dashboard','Book an event','My bookings','Service catalogue','Event calendar','Budget planner'])
venues={'Royal Banquet Hall':35000,'Garden Resort':50000,'Conference Centre':20000,'Heritage Palace':85000,'Rooftop Lounge':28000}
catering={'Standard vegetarian':500,'Premium buffet':900,'Deluxe buffet':1400}
decors={'Classic':8000,'Floral':18000,'Luxury':30000,'Royal Heritage':45000}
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
        event=st.selectbox('Event type',['Wedding','Birthday','Corporate event','Conference','Anniversary','Engagement','Graduation','Other']); day=st.date_input('Event date',min_value=date.today()); guests=st.number_input('Number of guests',1,2000,100); venue=st.selectbox('Venue',venues)
    with b:
        food=st.selectbox('Catering',catering); decor=st.selectbox('Decoration',decors); photo=st.selectbox('Studio and photography',photos)
    total=venues[venue]+guests*catering[food]+decors[decor]+photos[photo]
    st.subheader('Your investment')
    for col,(label,value) in zip(st.columns(4), [('Venue',venues[venue]),('Catering',guests*catering[food]),('Decor',decors[decor]),('Studio',photos[photo])]): col.metric(label,f'₹{value:,}')
    budget=st.number_input('Your budget (₹)',min_value=0,value=100000,step=5000)
    st.metric('Estimated total',f'₹{total:,}',f'₹{budget-total:,} '+('under budget' if budget>=total else 'over budget'),delta_color='normal')
    st.progress(min(total/max(budget,1),1.0)); st.caption('Illustrative package prices; no online payment is collected.')
    if st.button('Submit booking',type='primary'):
        with db() as c: c.execute('INSERT INTO bookings(email,event,day,guests,venue,catering,decor,photo,total) VALUES (?,?,?,?,?,?,?,?,?)',(email,event,str(day),guests,venue,food,decor,photo,total))
        st.success('Booking submitted. View its status in My bookings.')
elif page=='Service catalogue':
    st.header('Explore services')
    for title,items in [('Venues',venues),('Catering (per guest)',catering),('Decoration',decors),('Studio and photography',photos)]:
        st.subheader(title)
        for col,(label,price) in zip(st.columns(len(items)),items.items()):
            with col: st.markdown(f'<div class="service"><div class="eyebrow" style="color:#856326">CURATED COLLECTION</div><strong>{escape(label)}</strong><p class="price">₹{price:,}</p></div>',unsafe_allow_html=True)
elif page=='Event calendar':
    st.header('Event calendar'); d=records()
    start=st.date_input('Week starting',date.today())
    days=[start+timedelta(days=i) for i in range(7)]
    for col,day in zip(st.columns(7),days):
        with col:
            st.caption(day.strftime('%a')); st.subheader(day.strftime('%d'))
            for _,r in d[(d.day==str(day)) & (d.status!='Cancelled')].iterrows():
                st.info(f"{r.event} · #{r.id} · {r.status}")
    st.subheader('Upcoming events'); st.dataframe(d[(d.day>=str(date.today())) & (d.status!='Cancelled')][['id','event','day','venue','status']].sort_values('day'),hide_index=True)
elif page=='Budget planner':
    st.header('What-if budget planner'); st.caption('Compare scenarios without creating a booking.')
    budget=st.number_input('Target budget (₹)',min_value=1,value=150000,step=5000)
    results=[]
    for col,label in zip(st.columns(2),['Scenario A','Scenario B']):
        with col:
            st.subheader(label); n=st.number_input('Guests',1,2000,100,key=label+'n'); v=st.selectbox('Venue',venues,key=label+'v'); f=st.selectbox('Catering',catering,key=label+'f'); de=st.selectbox('Decor',decors,key=label+'d'); ph=st.selectbox('Studio',photos,key=label+'p'); cost=venues[v]+n*catering[f]+decors[de]+photos[ph]; st.metric('Estimated cost',f'₹{cost:,}'); st.write(f'Budget remaining: ₹{budget-cost:,}'); results.append(cost)
    st.bar_chart(pd.DataFrame({'Estimated cost':results},index=['Scenario A','Scenario B']))
    st.success(f'Potential savings between scenarios: ₹{abs(results[0]-results[1]):,}')
elif page=='Analytics':
    st.header('Business intelligence'); d=records(); confirmed=d[d.status=='Confirmed']
    a,b,c=st.columns(3); a.metric('Confirmed revenue',f'₹{confirmed.total.sum():,.0f}'); b.metric('Conversion rate',f'{len(confirmed)/max(len(d),1):.1%}'); c.metric('Average booking',f'₹{d.total.mean() if len(d) else 0:,.0f}')
    if len(d):
        st.subheader('Monthly confirmed booking value by event date'); st.line_chart(confirmed.assign(month=confirmed.day.str[:7]).groupby('month').total.sum()) if len(confirmed) else st.info('No confirmed bookings yet.')
        st.subheader('Popular venues'); st.bar_chart(d.venue.value_counts()); st.subheader('Event demand'); st.bar_chart(d.event.value_counts())
    else: st.info('Analytics will appear after bookings are created.')
else:
    st.header(page); d=records();
    filter_status=st.selectbox('Filter status',['All','Pending','Confirmed','Cancelled']); query=st.text_input('Search event or venue')
    if filter_status!='All': d=d[d.status==filter_status]
    if query: d=d[d.event.str.contains(query,case=False,regex=False)|d.venue.str.contains(query,case=False,regex=False)]
    if len(d):
        receipt_id=st.selectbox('Booking summary',d.id.tolist()); r=d[d.id==receipt_id].iloc[0]; receipt='EVENTSPHERE | BOOKING SUMMARY\n'+ '\n'.join(f'{k}: {v}' for k,v in r.items()); st.download_button('Download booking summary',receipt,f'booking-{receipt_id}.txt')
    st.dataframe(d,use_container_width=True,hide_index=True)
    st.download_button('Export bookings CSV',d.to_csv(index=False),'bookings.csv','text/csv')
    eligible=d[d.status=='Pending'] if role=='Customer' else d[d.status.isin(['Pending','Confirmed'])]
    if len(eligible):
        bid=st.selectbox('Booking ID',eligible.id.tolist()); status=st.selectbox('New status',['Confirmed','Cancelled'] if role=='Admin' else ['Cancelled'])
        if st.button('Update booking'):
            with db() as c:
                if role=='Admin': c.execute("UPDATE bookings SET status=? WHERE id=? AND status IN ('Pending','Confirmed')",(status,bid))
                else: c.execute("UPDATE bookings SET status=? WHERE id=? AND email=? AND status='Pending'",(status,bid,email))
            st.rerun()
