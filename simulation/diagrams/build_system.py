"""Build system.html, the polished system diagrams, from ../SPEC.md.

Run from anywhere (standard library only):
    python3 simulation/diagrams/build_system.py

When: after any change to SPEC.md section 3 (classes) or section 7 (diagrams).

Taken from SPEC section 3 automatically: the class list at the bottom of the page
(descriptions, attributes, methods).
Written by hand in this file: the four figures (which boxes, which attributes they show,
positions, arrows), the page text, `groups` (the order of the class list) and `fallback`
(descriptions for classes that have none in SPEC, or a shorter one).

The script stops with an error, and leaves the old page alone, if a name used in a figure
or in the Mermaid diagrams (SPEC section 7) is not in section 3, or if a class is missing
from `groups`. It can't tell whether an arrow or a sentence is out of date: read those
against SPEC section 7, then look at the page in a browser.

This only draws a page. It is not simulation code.
"""
import datetime,html,pathlib,re
E=html.escape
HERE=pathlib.Path(__file__).resolve().parent
t=(HERE.parent/'SPEC.md').read_text(encoding='utf-8')
s3=t[t.index('### 3.2'):t.index('## 4. Sampl')]
# ---------- parse section 3
def clean(x):
    x=re.sub(r'\*\(decided[^)]*\)\*','',x)
    x=re.sub(r' \(F\d+\)','',x); x=re.sub(r'[,;] F\d+(?=\))','',x)  # open-question codes
    x=re.sub(r'\((?:PLAN |DESIGN )?§[^()]*\)','',x)
    x=re.sub(r'\((?:R\d+(?:, )?)+\)','',x)
    x=re.sub(r'(?:^|(?<=\. ))(?:PLAN |DESIGN )?§[\d.–, §]+\.?(?: |$)','',x)
    x=re.sub(r'\(([^()§]*?)[,;]? §[\d.–]+\)',r'(\1)',x); x=re.sub(r'Placeholder values in §[\d.]+','Placeholder values',x)
    x=re.sub(r' in §[\d.–]+(?=[.,;]|$)','',x); x=re.sub(r'(?:^|(?<=\. ))R\d+\.(?: |$)','',x); x=x.replace('The check in R6:','Checks the plan:').replace(' (L1)','')
    x=re.sub(r'\s+([.,;:])',r'\1',x); x=re.sub(r'  +',' ',x).strip()
    x=E(x,quote=False)
    x=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',x); x=re.sub(r'\*(.+?)\*',r'<i>\1</i>',x); x=re.sub(r'`(.+?)`',r'<code>\1</code>',x)
    return x
classes={}
for blk in re.split(r'^#### ',s3,flags=re.M)[1:]:
    blk=re.split(r'^### ',blk,flags=re.M)[0]
    name=re.match(r'\w+',blk)[0]; at=[];me=[];desc=[];kinds=[]
    for l in blk.split('\n')[1:]:
        if l.startswith('| '):
            c=[x.strip() for x in l.strip().strip('|').split(' | ')]
            if c[0] in('Attribute','Method','Kind'): continue
            if c[0].startswith('**'): kinds.append(c)
            elif '(' in c[0]: me.append(c)
            else: at.append((c+['']*5)[:5])
        elif l.strip() and not l.startswith('|') and not l.startswith('Methods: none') and not l.startswith('Attributes: none') and not at and not me: desc.append(l)
    classes[name]=dict(at=at,me=me,desc=' '.join(desc),kinds=kinds)
    for k in kinds:
        n=k[0].strip('*'); classes[n]=dict(at=[(a,'','P, F','C','') for a in re.findall(r'`(\w+)`',k[1])],me=[],desc='One kind of SamplingStrategy. Presets in version 1: '+k[2]+'.',kinds=[])
def hidden(a,cn): return cn in('World','Patch','ObserverTruth')
# ---------- check the Mermaid diagrams in section 7 against section 3
s7=t[t.index('## 7. Diagrams'):t.index('## 8. Hypotheses')]
bad=[]
for n,body in re.findall(r'class (\w+) \{\n(.*?)\n  \}',s7,re.S):
    c=classes.get(n)
    if c is None: bad.append(n); continue
    known={a for r in c['at'] for a in r[0].split(', ')}|{m for r in c['me'] for m in re.findall(r'(\w+)\(',r[0])}
    bad+=[f'{n}.{l.strip()}' for l in body.split('\n') if not l.strip().startswith('<<') and re.match(r'\w+',l.strip())[0] not in known]
if bad: raise SystemExit('In SPEC section 7 but not in section 3: '+', '.join(bad))
# ---------- svg helpers
LH=18
class Fig:
    def __init__(s,w,h,label,mid): s.w,s.h,s.label,s.id=w,h,label,mid; s.z=[];s.l=[];s.b=[];s.box={}
    def zone(s,x,y,w,h,title,cls,dx=16):
        s.z.append(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/><text class="zl" x="{x+dx}" y="{y+24}">{E(title)}</text>')
    def cls(s,name,x,y,w,style,attrs,methods=(),stereo=None):
        c=classes[name]; A=[a for r in c['at'] for a in r[0].split(', ')]; M=[m for r in c['me'] for m in re.findall(r'\w+\([^)]*\)',r[0])]
        for a in attrs: assert a in A,(name,a)
        for m in methods: assert m in M,(name,m,M)
        hd=30+(15 if stereo else 0); h=hd+(8+LH*len(attrs)+4)+((8+LH*len(methods)+4) if methods else 0)
        o=f'<a href="#c-{name}" aria-label="{name}: full list"><rect class="{style}" x="{x}" y="{y}" width="{w}" height="{h}" rx="7"/>'
        yy=y+20
        if stereo: o+=f'<text class="st" x="{x+w/2}" y="{y+16}" text-anchor="middle">{stereo}</text>'; yy+=14
        o+=f'<text class="t" x="{x+w/2}" y="{yy}" text-anchor="middle">{name}</text>'
        y1=y+hd; o+=f'<line class="dv" x1="{x}" y1="{y1}" x2="{x+w}" y2="{y1}"/>'
        yy=y1+8+13
        for a in attrs: o+=f'<text class="{"m hid" if hidden(a,name) else "m"}" x="{x+12}" y="{yy}">{a}</text>'; yy+=LH
        if methods:
            y2=y1+8+LH*len(attrs)+4; o+=f'<line class="dv" x1="{x}" y1="{y2}" x2="{x+w}" y2="{y2}"/>'; yy=y2+21
            for a in methods: o+=f'<text class="m me" x="{x+12}" y="{yy}">{E(a)}</text>'; yy+=LH
        s.b.append(o+'</a>'); s.box[name]=(x,y,w,h); return y+h
    def plain(s,x,y,w,h,style,title,lines=()):
        n=len(lines); y0=y+h/2-(n*18)/2+6
        o=f'<rect class="{style}" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/><text class="t" x="{x+w/2}" y="{y0}" text-anchor="middle">{E(title)}</text>'
        for i,l in enumerate(lines): o+=f'<text class="d" x="{x+w/2}" y="{y0+19+18*i}" text-anchor="middle">{E(l)}</text>'
        s.b.append(o)
    def line(s,pts,end=None,start=None,dash=False,label=None,at=None,anchor='middle',cls='ar'):
        d='M'+' L'.join(f'{x} {y}' for x,y in pts)
        m=(f' marker-end="url(#{s.id}-{end})"' if end else '')+(f' marker-start="url(#{s.id}-{start})"' if start else '')
        s.l.append(f'<path class="{cls}{" ds" if dash else ""}" d="{d}"{m}/>')
        if label: s.b.append(f'<text class="lab" x="{at[0]}" y="{at[1]}" text-anchor="{anchor}">{E(label)}</text>')
    def out(s):
        def mk(n,p,cl,w,h,rx): return f'<marker id="{s.id}-{n}" viewBox="0 0 {w} {h}" refX="{rx}" refY="{h/2}" markerWidth="{w}" markerHeight="{h}" markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="{cl}" d="{p}"/></marker>'
        defs=mk('arr','M1 1 L11 6 L1 11','mo',12,12,11)+mk('own','M0 6 L9 1 L18 6 L9 11 Z','mf',18,12,18)+mk('grp','M1 6 L9 1 L17 6 L9 11 Z','mh',18,12,17)+mk('kind','M1 1 L15 8 L1 15 Z','mh',16,16,15)
        return f'<svg class="dg" id="{s.id}" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{E(s.label)}"><defs>{defs}</defs>{"".join(s.z)}{"".join(s.l)}{"".join(s.b)}</svg>'
# markers point outward at the end of the line; auto-start-reverse flips them at the start
# ---------- figure 1: flow
f=Fig(1240,670,'Information flow: only the field engine and the metrics use the hidden truth; the estimator and planner work from records and public data.','f1')
f.zone(20,44,270,216,'Hidden truth','z-wld')
f.plain(40,82,230,70,'b-wld','World',['patches, land cover, real paths'])
f.plain(40,168,230,70,'b-wld','ObserverTruth',['true d and f of every agent'])
f.plain(380,70,240,150,'b-rec','Field engine',['simulates the day,','minute by minute'])
f.plain(760,70,220,150,'b-rec','Records',['Visit, TrackPoint,','Report, Flag','(never edited)'])
f.plain(1070,70,150,150,'b-rec','Metrics',['score the belief','against the truth;','change nothing'])
f.plain(590,284,240,66,'c-grn','On-site reaction rules',['each agent’s own, during the day'])
f.zone(350,392,700,150,'The method: never sees the truth','z-res',dx=290)
f.plain(380,436,190,84,'b-res','Planner',['each morning'])
f.plain(640,436,160,84,'b-res','Belief',['map and observer','reliability'])
f.plain(870,436,160,84,'b-res','Estimator',['each night'])
f.plain(20,598,1200,58,'b-rec','Public data and settings',['parcels, land cover, suitability, roads, calendar, weather (the planner knows only who can work today)'])
f.line([(290,110),(380,110)],'arr')
f.line([(620,110),(760,110)],'arr',label='writes',at=(690,102))
f.line([(980,110),(1070,110)],'arr')
f.line([(155,44),(155,20),(1145,20),(1145,70)],'arr',dash=True,label='truth, for scoring only',at=(650,25))
f.line([(790,220),(790,284)],'arr',label='own team + open finds',at=(800,257),anchor='start')
f.line([(590,317),(520,317),(520,220)],'arr',label='reorder own path',at=(530,257),anchor='start')
f.line([(440,436),(440,220)],'arr',label='DayPlan',at=(432,320),anchor='end')
f.line([(960,220),(960,436)],'arr',label='all records so far',at=(968,330),anchor='start')
f.line([(870,478),(800,478)],'arr',label='writes',at=(835,470))
f.line([(640,478),(570,478)],'arr',label='read by',at=(605,470))
f.line([(720,520),(720,566),(1145,566),(1145,220)],'arr',dash=True)
f.line([(475,598),(475,520)],'arr'); f.line([(930,598),(930,520)],'arr')
f.line([(320,598),(320,185),(380,185)],'arr')
F1=f.out()
# ---------- figure 2: places
f=Fig(1420,640,'Class diagram of places and the hidden truth.','f2')
f.zone(1130,14,280,578,'Hidden truth','z-wld')
f.cls('StudyArea',325,20,170,'b-rec',['name','clip_area'])
f.cls('Organization',935,20,180,'b-rec',['organization_id','staff_hours_limit'])
f.cls('RoadNetwork',20,190,180,'b-rec',['nodes','edges','edge_travel_times'])
au=f.cls('AccessUnit',310,190,200,'b-rec',['unit_id','owner_category','access_permission','drone_permission','airspace','suitability','landcover_fractions','visit_history','finished_lines'])
bl=f.cls('Block',580,190,150,'b-rec',['block_id','neighbors'])
f.cls('LandCoverPolygon',760,190,170,'b-rec',['class_code','class_name'])
f.cls('Depot',960,190,140,'b-rec',['depot_id','location'])
ce=f.cls('Cell',565,450,180,'b-rec',['cell_id','landcover_fractions'])
wo=f.cls('World',1145,54,250,'b-wld',['land_cover','occupied_cells','actual_positions','actual_paths'],['patches_in_sight(path, radius)'])
pa=f.cls('Patch',1160,264,208,'b-wld',['patch_id','diameter','difficulty'],['visible_from_above(date)'])
ot=f.cls('ObserverTruth',1165,456,190,'b-wld',['agent_id','d','f','sight_radius'])
sb=20+30+12+36
f.line([(410,sb),(410,150)],start='own')
f.line([(110,190),(110,150),(990,150),(990,190)])
for x in(410,655,845): f.line([(x,150),(x,190)])
f.line([(545,150),(545,475),(565,475)])
for x,y,l in((116,184,'1'),(416,184,'many'),(661,184,'many'),(851,184,'many'),(984,184,'many')):
    f.b.append(f'<text class="mu" x="{x}" y="{y-6}" text-anchor="{"end" if x==984 else "start"}">{l}</text>')
f.line([(310,250),(200,250)],'arr',label='access_node',at=(255,242))
f.line([(410,au),(410,520),(565,520)],label='cell_overlaps',at=(480,512))
f.line([(655,bl),(655,450)],start='grp',label='5 × 5',at=(663,360),anchor='start')
f.line([(1070,sb),(1070,190)],'arr',label='depot',at=(1062,134),anchor='end')
f.line([(1250,wo),(1250,264)],start='own',label='patches',at=(1258,(wo+264)/2+7),anchor='start')
f.line([(1380,wo),(1380,510),(1355,510)],start='own')
f.b.append(f'<text class="lab" x="1372" y="{pa+32}" text-anchor="end">observer_truths</text>')
f.line([(1160,340),(1115,340),(1115,500),(745,500)],'arr',dash=True,label='decides which cells are truly occupied',at=(930,492))
F2=f.out()
# ---------- figure 3: agents and plans
f=Fig(1500,1010,'Class diagram of the planner, the day plan and its parts, the field agents and the sampling strategies.','f3')
f.cls('Planner',20,40,160,'b-resf',['lookahead','horizon_days'],['plan_day(date)'])
f.cls('DayPlan',260,40,130,'b-res',['date'],['validate()'])
te=f.cls('Team',460,40,130,'b-res',['members','site_tasks'])
st=f.cls('SiteTask',670,40,150,'b-res',['arrival','time_budget','sequence','dog_role'])
ta=f.cls('AgentTask',900,40,170,'b-res',['area','start_offset','time_budget'])
f.cls('Path',1220,40,160,'b-rec',['planned_points'])
f.cls('AccessUnit',670,220,150,'b-rec',['unit_id'])
fa=f.cls('FieldAgent',425,290,200,'c-grn',['agent_id','status','current_site','speed','energy_left','weather_limits','reaction_rules'],['travel_to(site)','execute(agent_task)','report_absence()','return_to_depot()'],stereo='abstract')
R3=fa+80
rp=f.cls('RobotProfile',20,R3,190,'c-org',['model_name','battery_minutes','speed','time_loss_share'])
do=f.cls('RobotDog',280,R3,150,'c-org',['profile'],['setup()','teardown()','swap_battery()','react(flags)'])
dr=f.cls('Drone',470,R3,210,'c-org',['footprint_width','battery_minutes','line_of_sight_range','visibility_table'],['setup()','teardown()','swap_battery()','flag(point, confidence)'])
hu=f.cls('HumanWorker',725,R3,205,'c-grn',['can_pilot_drone','survey_days_per_week_max'],['react(flags)'])
ep=f.cls('EquipmentPool',270,R3+262,170,'b-rec',['available_today'])
og=f.cls('Organization',735,R3+190,180,'b-rec',['organization_id','staff_hours_limit'])
f.cls('SamplingStrategy',1010,290,322,'b-res',['preset_name'],['planned_path(site, agent, time, inputs)'],stereo='interface')
sy=290+45+30+30
f.cls('ParallelLines',1010,sy+90,140,'b-res',['line_spacing','orientation','start_corner'])
f.cls('RandomExploration',1170,sy+90,160,'b-res',['step_length','turning_spread'])
f.cls('HotspotDirected',1350,sy+90,140,'b-res',['search_radius','visit_order','fallback'])
f.line([(180,80),(260,80)],'arr',label='writes',at=(220,72))
f.line([(390,80),(460,80)],start='own',label='teams',at=(430,72))
f.line([(590,80),(670,80)],start='own',label='site_tasks',at=(636,72))
f.line([(820,80),(900,80)],start='own',label='agent_tasks',at=(859,70))
f.line([(1220,80),(1070,80)],'arr',label='agent_task',at=(1145,72))
f.line([(745,st),(745,220)],'arr',label='site',at=(753,(st+220)/2+4),anchor='start')
f.line([(525,te),(525,290)],start='grp',label='members',at=(533,210),anchor='start')
f.line([(925,ta),(925,400),(625,400)],'arr',label='agent',at=(780,392))
f.line([(965,ta),(965,R3+50),(930,R3+50)],'arr',label='supervisor (pilot or escort)',at=(957,480),anchor='end')
f.line([(1040,ta),(1040,290)],'arr',label='strategy',at=(1048,210),anchor='start')
f.line([(525,fa),(525,R3-32)],start='kind')
f.line([(355,R3),(355,R3-32),(825,R3-32),(825,R3)]); f.line([(575,R3-32),(575,R3)])
f.line([(280,R3+55),(210,R3+55)],'arr',label='profile',at=(246,R3+47))
f.line([(355,R3+262),(355,do)],start='grp')
f.line([(440,R3+290),(575,R3+290),(575,dr)],start='grp')
f.line([(825,R3+190),(825,hu)],start='grp',label='8 workers',at=(833,(hu+R3+190)/2+4),anchor='start')
f.line([(1171,sy),(1171,sy+58)],start='kind')
f.line([(1080,sy+90),(1080,sy+58),(1420,sy+58),(1420,sy+90)],dash=True); f.line([(1250,sy+58),(1250,sy+90)],dash=True)
f.h=R3+262+70
F3=f.out()
# ---------- figure 4: one day
f=Fig(1300,560,'Timeline of one example day for a team of two humans, a drone and a robot dog.','f4')
lanes=['Planner','Human 2 (escort)','Robot dog','Human 1 (pilot)','Drone','Records','Estimator']; Y=lambda i:56+i*68
for a,b,n in((160,330,'Morning'),(338,1080,'Day, at site 1'),(1088,1290,'Night')):
    f.z.append(f'<rect class="z-col" x="{a}" y="14" width="{b-a}" height="{Y(7)-14}" rx="10"/><text class="zl" x="{(a+b)/2}" y="36" text-anchor="middle">{n}</text>')
for i,l in enumerate(lanes):
    f.z.append(f'<text class="t" x="148" y="{Y(i)+32}" text-anchor="end">{l}</text><line class="ln" x1="160" y1="{Y(i)+62}" x2="1290" y2="{Y(i)+62}"/>')
def bar(i,a,b,st,*tx):
    y=Y(i)+6; o=f'<rect class="{st}" x="{a}" y="{y}" width="{b-a}" height="46" rx="7"/>'
    for k,x in enumerate(tx): o+=f'<text class="d ink" x="{(a+b)/2}" y="{y+28 if len(tx)==1 else y+20+17*k}" text-anchor="middle">{E(x)}</text>'
    f.b.append(o)
bar(0,170,320,'b-resf','Writes one DayPlan')
for i in(1,3): bar(i,348,418,'b-rec','Travel'); bar(i,990,1072,'b-rec','Next site,','then depot')
bar(1,428,508,'c-grn','Sets up','the dog'); bar(1,518,980,'c-grn','Transects 20 m, staying next to the dog')
bar(2,428,508,'c-org','Set up'); bar(2,518,980,'c-org','Dog transects 20 m, beside its escort')
bar(3,428,640,'c-grn','Sets up and flies the drone;','can’t search meanwhile'); bar(3,690,980,'c-grn','Checks flags, nearest first,','then transects')
bar(4,508,640,'c-org','Grid survey')
bar(5,560,740,'b-rec','Flight: visit, footprint,','flags, explicit absence'); bar(5,840,1072,'b-rec','Ground: visits, tracks, reports,','explicit absences')
bar(6,1098,1280,'b-resf','Updates belief and','observer reliability')
f.line([(245,Y(0)+52),(245,Y(2)),(338,Y(2))],'arr',label='DayPlan',at=(253,Y(1)+36),anchor='start')
f.line([(640,Y(4)+29),(720,Y(4)+29),(720,Y(3)+52)],'arr',label='flags, once it lands',at=(728,Y(4)+30),anchor='start')
f.line([(600,Y(4)+52),(600,Y(5)+6)],'arr')
f.line([(850,Y(2)+52),(850,Y(3)+6)],'arr',label='',at=(0,0)); f.b.append(f'<text class="lab" x="858" y="{Y(2)+64}">its finds act as flags too</text>')
f.line([(1072,Y(5)+29),(1180,Y(5)+29),(1180,Y(6)+6)],'arr',label='all records so far',at=(1180,Y(5)+20))
f.h=Y(7)+10
F4=f.out()
# ---------- class reference
groups=[('Agents',['Planner','FieldAgent','HumanWorker','Drone','RobotDog','RobotProfile']),
('Places',['StudyArea','AccessUnit','Block','Cell','LandCoverPolygon','RoadNetwork','Depot']),('Truth (hidden)',['World','Patch','ObserverTruth']),
('Organizations and equipment',['Organization','EquipmentPool']),
('Plans',['DayPlan','Team','SiteTask','AgentTask','SamplingStrategy','ParallelLines','RandomExploration','HotspotDirected','Path']),
('Records and results',['Visit','TrackPoint','Report','Flag','Belief','ObserverPosterior']),
('Components and shared services',['WorldGenerator','FieldEngine','Estimator','Metrics','Calendar','Weather','TravelModel','Config','RandomStreams'])]
assert sorted(sum((g[1] for g in groups),[]))==sorted(classes),set(classes)^set(sum((g[1] for g in groups),[]))
fallback={'FieldAgent':'What every field agent has. HumanWorker, Drone and RobotDog add their own attributes.','WorldGenerator':'Creates the hidden World from a random seed.','FieldEngine':'Simulates what physically happens during the day. The only running part that uses the truth.','Estimator':'Turns records into the belief map and each observer’s reliability.','Metrics':'Scores and logs. Reads everything, changes nothing.','Calendar':'The season and its workdays.','TravelModel':'Travel times between places.','Config':'The settings of a run.','RandomStreams':'Separate, repeatable random numbers for each component.'}
ref=''
for g,ns in groups:
    ref+=f'<h3>{g}</h3>'
    for n in ns:
        c=classes[n]; d=clean(c['desc']) if c['desc'] else ''
        if n in fallback: d=fallback[n]
        o=f'<details id="c-{n}"><summary><b>{n}</b><span>{d}</span></summary><div class="scroll">'
        if c['at']: o+='<table><thead><tr><th>Attribute</th><th>Type / units</th><th>Notes</th></tr></thead><tbody>'+''.join(f'<tr><td><code>{E(a[0])}</code>{" <em>hidden</em>" if hidden(a[0],n) else ""}</td><td>{clean(a[1])}</td><td>{clean(a[4])}</td></tr>' for a in c['at'])+'</tbody></table>'
        if c['me']: o+='<table><thead><tr><th>Method</th><th>What it does</th></tr></thead><tbody>'+''.join(f'<tr><td><code>{E(m[0])}</code></td><td>{clean(m[2])}</td></tr>' for m in c['me'])+'</tbody></table>'
        else: o+='<p class="none">No methods: this class only holds data.</p>'
        ref+=o+'</div></details>'
css=''':root{color-scheme:light dark;
--bg:light-dark(#ffffff,#121318);--ink:light-dark(#17171c,#e9e9ef);--mute:light-dark(#55555f,#a6a6b2);--line:light-dark(#dcdce2,#33343c);
--pur:light-dark(#5a50c8,#a39cf2);--purbg:light-dark(#f1f0fc,#1e1c36);
--grn:light-dark(#3d8a50,#7cc48d);--grnbg:light-dark(#e9f4ec,#15291b);
--org:light-dark(#c4831f,#e5b260);--orgbg:light-dark(#fcf1df,#33260f);
--wld:light-dark(#8f8f97,#7b7b86);--wldbg:light-dark(#f4f4f5,#1b1c21);
--plant:light-dark(#2e6b2c,#76b971);--water:light-dark(#bcd9ef,#1f3a52);--red:light-dark(#c1121f,#ff6b6b)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 "IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}
.band{padding-block:clamp(28px,4vw,56px);padding-inline:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
h1{font-size:clamp(32px,4.4vw,48px);line-height:1.08;letter-spacing:-.02em;margin:0 0 16px;text-wrap:balance;max-width:22ch}
h2{font-size:clamp(24px,2.6vw,30px);line-height:1.15;letter-spacing:-.01em;margin:0 0 12px;text-wrap:balance}
h3{font-size:18px;margin:22px 0 6px}
p{margin:0 0 12px;max-width:70ch}
.lede{font-size:19px;max-width:62ch}
.note{font-size:14px;color:var(--mute);border-left:3px solid var(--wld);padding-left:12px;max-width:70ch}
.top{border-top:6px solid var(--pur)}
.nav{display:flex;flex-wrap:wrap;gap:6px 18px;padding-block:12px;border-block:1px solid var(--line);font-size:15px;position:sticky;top:0;background:var(--bg);z-index:2}
.nav .wrap{width:100%}
.nav a{color:var(--ink);text-decoration:none;padding:6px 0}
.nav a:hover,.nav a:focus-visible{color:var(--pur);text-decoration:underline}
section{border-top:1px solid var(--line)}
.scroll{overflow-x:auto}
figure{margin:18px 0 0}
figcaption{font-size:14.5px;color:var(--mute);margin-top:10px;max-width:80ch}
.dg{display:block;width:100%;height:auto;color:var(--ink)}
.dg text{font-family:inherit}
.dg .t{font-size:17px;font-weight:600;fill:var(--ink)}
.dg .d{font-size:14px;fill:var(--mute)}
.dg .tag{font-size:13px;fill:var(--mute)}
.dg .sq{font-size:14px;font-weight:700;fill:var(--pur)}
.dg .big{font-size:28px;font-weight:700;fill:var(--ink)}
.dg .zl{font-size:15px;font-weight:600;fill:var(--ink)}
.dg .lab{font-size:13.5px;font-style:italic;fill:var(--ink);paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round}
.dg .lw{stroke:var(--wldbg)}
.dg .lp{stroke:var(--purbg)}
.dg .ar{fill:none;stroke:var(--ink);stroke-width:1.6}
.b-wld{fill:var(--bg);stroke:var(--wld);stroke-width:1.5;stroke-dasharray:6 4}
.b-rec{fill:var(--bg);stroke:var(--wld);stroke-width:1.5}
.b-res{fill:var(--bg);stroke:var(--pur);stroke-width:1.8}
.b-resf{fill:var(--purbg);stroke:var(--pur);stroke-width:1.8}
.z-wld{fill:var(--wldbg);stroke:var(--wld);stroke-width:1.3;stroke-dasharray:7 5}
.z-res{fill:var(--purbg);stroke:var(--pur);stroke-width:1.3}
.c-grn{fill:var(--grnbg);stroke:var(--grn)}
.c-org{fill:var(--orgbg);stroke:var(--org)}
'''
css+='''
code,.m{font-family:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace}
.dg{color:var(--ink)}#f1{min-width:900px}#f2{min-width:1080px}#f3{min-width:1140px}#f4{min-width:980px}
.dg .t{font-size:15px}.dg .d{font-size:13.5px}.dg .ink{fill:var(--ink)}.dg .m{font-family:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;font-size:12.5px;fill:var(--ink)}.dg .hid{font-style:italic;fill:var(--mute)}
.dg .st{font-size:12px;fill:var(--mute)}.dg .mu{font-size:12.5px;fill:var(--mute)}.dg .dv{stroke:var(--line)}.dg .ln{stroke:var(--line)}
.dg .lab{font-size:13px}.dg .ds{stroke-dasharray:6 4}.mo{fill:none;stroke:var(--ink);stroke-width:1.6}.mf{fill:var(--ink)}.mh{fill:var(--bg);stroke:var(--ink);stroke-width:1.4}
.z-col{fill:var(--wldbg)}
.c-grn,.c-org{stroke-width:1.5}
.dg a:hover rect,.dg a:focus-visible rect{stroke-width:3}.dg a:focus{outline:none}
.key{display:flex;flex-wrap:wrap;gap:8px 26px;font-size:14px;color:var(--mute);margin-top:14px}.key span{display:inline-flex;align-items:center;gap:9px}.key .ar{fill:none;stroke:var(--ink);stroke-width:1.6}.key svg{width:44px;height:16px;overflow:visible;flex:none}.hint{font-size:14px;color:var(--mute)}
details{border-bottom:1px solid var(--line);scroll-margin-top:70px}
summary{cursor:pointer;padding:10px 4px;display:grid;grid-template-columns:190px minmax(0,1fr);gap:6px 16px}
summary span{color:var(--mute);font-size:15px}summary:hover b{color:var(--pur)}
details[open]{background:var(--wldbg)}details .scroll{padding:0 12px 14px}details table{margin-bottom:10px;min-width:560px}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;vertical-align:top;padding:7px 14px 7px 0;border-bottom:1px solid var(--line)}th{font-weight:600}th:first-child,td:first-child{width:230px}details th:nth-child(2):not(:last-child),details td:nth-child(2):not(:last-child){width:240px}td code{font-size:14px;white-space:nowrap}td em{font-size:13px;color:var(--mute)}.none{font-size:14px;color:var(--mute);margin:6px 0 0}
@media(max-width:700px){summary{grid-template-columns:minmax(0,1fr)}}
@media print{.nav{display:none}}
'''
def ksvg(inner): return f'<svg viewBox="0 0 44 16" aria-hidden="true">{inner}</svg>'
L='<path class="ar" d="M{} 8 L{} 8"/>'
key='<div class="key">'+''.join(f'<span>{ksvg(i)}{t}</span>' for i,t in[
 (L.format(16,44)+'<path class="mf" d="M0 8 L9 3 L18 8 L9 13 Z"/>','is made of'),
 (L.format(17,44)+'<path class="mh" d="M1 8 L9 3 L17 8 L9 13 Z"/>','groups things that exist on their own'),
 (L.format(14,44)+'<path class="mh" d="M1 8 L15 1 L15 15 Z"/>','has these kinds'),
 (L.format(0,43)+'<path class="mo" d="M33 3 L43 8 L33 13"/>','points to or uses')])+'</div>'
sw=lambda c,t:f'<span><svg viewBox="0 0 44 16" aria-hidden="true"><rect class="{c}" x="1" y="1" width="42" height="14" rx="4"/></svg>{t}</span>'
page=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Simulation system diagrams</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:ital@0;1&family=IBM+Plex+Sans:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">
<style>{css}</style></head><body>
<header class="band top"><div class="wrap"><h1>How the simulation fits together</h1>
<p class="lede">A computer model of people, drones and robot dogs searching Eden Prairie for buckthorn. It tests how well a planner can learn where the plants are, and how reliable each searcher is, without ever being told the truth.</p></div></header>
<nav class="nav band" style="padding-block:8px"><div class="wrap" style="display:flex;flex-wrap:wrap;gap:4px 20px"><a href="#flow">Information flow</a><a href="#places">Places and truth</a><a href="#agents">Agents and plans</a><a href="#day">One day</a><a href="#classes">All classes</a></div></nav>
<section class="band" id="flow"><div class="wrap"><h2>Only the field engine turns truth into evidence</h2>
<p>The simulation knows where every patch is and how often each searcher makes mistakes. The planner and the estimator don’t. They see only what the field engine writes down, just as they would with real field data.</p>
<figure><div class="scroll">{F1}</div><figcaption>Each day runs planner → field engine → records → estimator → belief, then back to the planner. The planner also reads past visits and reports directly (not drawn). Dashed arrows are used only for scoring.</figcaption></figure></div></section>
<section class="band" id="places"><div class="wrap"><h2>Teams are sent to sites; the map is made of cells</h2>
<p>A site (<code>AccessUnit</code>) is a parcel or part of one. The map is a separate grid of 30 m cells. The two are linked only by how much they overlap.</p>
<figure><div class="scroll">{F2}</div>{key}<figcaption>Each box is a class: its name, its main attributes, then its methods if it has any. Select a box for the full list. <i>Grey italics</i> are hidden from the planner, the estimator and the agents.</figcaption></figure></div></section>
<section class="band" id="agents"><div class="wrap"><h2>One DayPlan holds everything the planner decides</h2>
<p>The planner returns a single <code>DayPlan</code>. Inside it are the teams, each team’s sites in order, and what each person or robot does at each site.</p>
<figure><div class="scroll">{F3}</div>{key}<div class="key">{sw('b-res','plans and strategies')}{sw('c-grn','people, and what all agents share')}{sw('c-org','robots')}{sw('b-rec','other objects')}</div><figcaption>Every drone or dog task names a human supervisor, who can change from site to site. Another dog model is just another <code>RobotProfile</code>.</figcaption></figure></div></section>
<section class="band" id="day"><div class="wrap"><h2>One day with a drone and a robot dog</h2>
<p>This is one example of what the planner can choose, with the drone’s flags delivered the same day (by default they arrive the next workday): the drone scans first and guides Human 1, while Human 2 and the dog search as a pair.</p>
<figure><div class="scroll">{F4}</div><figcaption>The order matters here; the lengths are not to scale. No one searches before reaching the site. The plan doesn’t change during the day.</figcaption></figure></div></section>
<section class="band" id="classes"><div class="wrap"><h2>All {len(classes)} classes</h2><p>Open a class to see its attributes and methods. Numbers are defaults, and most are placeholders that can be changed in the settings.</p>{ref}</div></section>
<footer class="band"><div class="wrap">Drawn from the system specification (simulation/SPEC.md) as of {datetime.date.today():%d %B %Y}. That file is the source if the two ever differ.</div></footer>
<script>function o(){{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(e&&e.tagName==='DETAILS'){{e.open=true;e.scrollIntoView()}}}}addEventListener('hashchange',o);o()</script>
</body></html>'''
txt=re.sub(r'<style>.*?</style>|<[^>]+>',' ',page,flags=re.S)
codes=sorted(set(re.findall(r'§[\d.–]+|\bF\d+\b|\bR\d+\b',txt)))
(HERE/'system.html').write_text(page,encoding='utf-8')
print(f'Wrote system.html: {len(classes)} classes.')
if codes: print('Reference codes left in the text (add a rule to clean()):',', '.join(codes))
