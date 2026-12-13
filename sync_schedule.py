import sys,re,json,hashlib
t=open(sys.argv[1],encoding='utf-8').read().replace('\r\n','\n').replace('\n ','')
e=[]
for b in re.findall(r'BEGIN:VEVENT\n(.*?)END:VEVENT',t,re.S):
    d={}
    for line in b.split('\n'):
        if ':' in line:
            k,v=line.split(':',1);d[k.split(';')[0]]=v
    e.append(d)
assert len(e)>20, 'feed looks empty'

T=[' ד"ר ',' מר ',' גב\' ',' רו"ח ',' עו"ד ',' פרופ\' ']
def split(s):
    i=min([s.find(t) for t in T if s.find(t)>0]+[len(s)])
    return s[:i].strip(), s[i:].strip()
dt=lambda s:f"{s[:4]}-{s[4:6]}-{s[6:8]}"
tm=lambda s:f"{s[9:11]}:{s[11:13]}"
def room(l):
    m=re.search(r'-(\d+) \(B\)',l or '');return f'חדר {m.group(1)}, בניין B' if m else (l or '')
courses=[];ses=[]
for x in e:
    d=x.get('DESCRIPTION','')
    if d.startswith('סוג מפגש'):
        c,lec=split(x['SUMMARY'])
        if c not in courses: courses.append(c)
        ses.append([dt(x['DTSTART']),tm(x['DTSTART']),tm(x['DTEND']),c,lec,'תרגיל' if 'תרגיל' in d.split('חדר')[0] else 'הרצאה',room(x.get('LOCATION'))])
ses.sort()
courses.sort(key=len,reverse=True)
exams=[];dl=[];hol=[];sem=[]
for x in e:
    d=x.get('DESCRIPTION','');s=x.get('SUMMARY','')
    if d.startswith('מבחן'):
        moed=1 if 'מועד 1' in d else 2
        c=next(c for c in courses if s.endswith(c))
        lec=s[:-len(c)].split('ציון בחינה')[-1].replace('- מבחן מקוון ב TOMAX','').replace('- בחינה פרונטלית בקמפוס','').strip()
        mode='מקוון ב-TOMAX' if 'TOMAX' in d else 'פרונטלי בקמפוס' if 'פרונטלית' in d else ''
        exams.append({'id':'ono-'+hashlib.md5(f'{c}|{moed}'.encode()).hexdigest()[:8],'course':c,'lecturer':lec,'moed':moed,'date':dt(x['DTSTART']),'time':tm(x['DTSTART']),'end':tm(x['DTEND']),'mode':mode,'room':(x.get('LOCATION') or '').strip()})
    elif d.startswith('תאריך אחרון'):
        c,lec=split(s);m=re.search(r'מטלה \S+',d)
        dl.append({'date':dt(x['DTSTART']),'time':tm(x['DTSTART']),'course':c,'title':'הגשת '+(m.group(0) if m else 'עבודה')})
    elif d.startswith('מועדים מיוחדים'):
        hol.append({'date':dt(x['DTSTART']),'title':s,'off':'אין לימודים' in s})
    elif d.startswith('מועדי פתיחה'):
        sem.append({'date':dt(x['DTSTART']),'title':s})
exams.sort(key=lambda x:(x['date'],x['time']));dl.sort(key=lambda x:x['date']);hol.sort(key=lambda x:x['date'])
# collapse "start of semester B" week into first day
seen=set();sem2=[]
for s_ in sorted(sem,key=lambda x:x['date']):
    if s_['title'] in seen: continue
    seen.add(s_['title']);sem2.append(s_)
out={'updated':sys.argv[2],'source':'יומן אישי מתחנת המידע','sessions':ses,'exams':exams,'deadlines':dl,'holidays':hol,'semesters':sem2}
js='// מערכת השעות והמבחנים מתחנת המידע של הקריה האקדמית אונו.\n// נוצר אוטומטית מהיומן האישי (ICS). אל תערוך ידנית – מרעננים דרך Claude.\n// sessions: [תאריך, התחלה, סיום, קורס, מרצה, סוג, חדר]\nwindow.SCHEDULE = '+json.dumps(out,ensure_ascii=False,indent=0).replace('<','\\u003c')+';\n'
open(sys.argv[3],'w',encoding='utf-8').write(js)
print(len(ses),len(exams),len(dl),len(hol),len(sem2),len(js))

