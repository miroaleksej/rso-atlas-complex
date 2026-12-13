"""One acceptance harness. Default: standard-library math/assets/HTTP. --browser:
DOM fallback integration using actual application JS and core API in a test bridge;
WebGL and real HTTP browser navigation are separately probed, not substituted.
"""
import argparse,base64,hashlib,json,math,struct,threading,urllib.request,urllib.parse,urllib.error,sys
from pathlib import Path
import core,server
ROOT=Path(__file__).resolve().parent
results=[]
atlas_relative_receipt=None # only current audit; never persisted as a log
atlas_deep_receipt=None
atlas_twin_receipt=None
atlas_coupled_receipt=None
atlas_wheel_receipt=None
atlas_spatial_receipt=None
atlas_resource_receipt=None
atlas_diagnosis_receipt=None
atlas_engineering_receipt=None
def check(name,fn):
    try:
        fn();results.append((name,'PASS',''));print('PASS',name)
    except Exception as e:
        results.append((name,'FAIL',repr(e)));print('FAIL',name,repr(e))
def require(c,msg='assertion failed'):
    if not c:raise AssertionError(msg)
def numerical_endpoint(target,days):
    d=core.mission_preview(target,core.EPOCH,days);x=d['r1']+d['v1'];mu=core.BODIES['sun']['mu'];n=12000;h=days*86400/n
    def rhs(y):return y[3:]+core.scale(y[:3],-mu/core.norm(y[:3])**3)
    for i in range(n):
        a=rhs(x);b=rhs(core.add(x,core.scale(a,h/2)));c=rhs(core.add(x,core.scale(b,h/2)));e=rhs(core.add(x,core.scale(c,h)));x=[u+h*(a[j]+2*b[j]+2*c[j]+e[j])/6 for j,u in enumerate(x)]
    dr=core.norm(core.sub(x[:3],d['r2']));dv=core.norm(core.sub(x[3:],d['v2']));print('Lambert independent RK4',target,dr,'km',dv,'km/s');require(dr<.01 and dv<1e-6 and d['endpoint_residual_km']<.01)

def sgp4_reference():
    # Vallado AIAA 2006-6753, Rev3, App D/E. Not an ISS TLE, never loaded as operational input.
    from sgp4.api import Satrec,WGS72
    # Preserve the fixed-width official TLE record (two missing spaces in the former
    # fixture caused the year 2000 to be interpreted as 1979 by the C++ parser).
    import sgp4
    lines=Path(sgp4.__file__).with_name('SGP4-VER.TLE').read_text(encoding='ascii').splitlines()
    j=next(i for i,row in enumerate(lines) if row.startswith('1 00005U'))
    a,b=lines[j][:69],lines[j+1][:69]
    for row in (a,b):
        require(len(row)==69 and row[-1].isdigit() and sum(int(c) if c.isdigit() else 1 if c=='-' else 0 for c in row[:-1])%10==int(row[-1]),'Vallado reference TLE format/checksum')
    sat=Satrec.twoline2rv(a,b,WGS72)
    require(sat.epochyr==0 and abs(sat.epochdays-179.78495062)<1e-8,'Vallado reference epoch')
    for mins,r,v in [(0,[7022.46529266,-1400.08296755,.03995155],[1.893841015,6.405893759,4.534807250]),(360,[-7154.03120202,-3783.17682504,-3536.19412294],[4.741887409,-4.151817765,-2.093935425])]:
        e,p,q=sat.sgp4(sat.jdsatepoch,sat.jdsatepochF+mins/1440);require(e==0 and core.norm(core.sub(p,r))<2e-5 and core.norm(core.sub(q,v))<2e-7)


def sgp4_interpolation_study():
    """Finite diagnostic of the actual SGP4 package, never a continuous certificate."""
    import sys, math, json, hashlib, ast, collections, pathlib
    import sgp4, sgp4.api, sgp4.model, sgp4.propagation as prop
    from sgp4.api import Satrec as C, WGS72
    from sgp4.model import Satrec as P
    root=ROOT
    pkg=pathlib.Path(sgp4.__file__).parent
    pfile=pkg/'propagation.py'; ref=pkg/'SGP4-VER.TLE'; stations=root/'data/stations.tle'
    require(sgp4.__version__=='2.25','study requires SGP4 2.25'); require(sgp4.api.accelerated,'study cross-implementation comparison requires compiled SGP4 C++')
    sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    lines=ref.read_text().splitlines(); pairs=[(lines[i],lines[i+1]) for i in range(len(lines)-1) if lines[i].startswith('1 ')];
    # Predeclare sampling before evaluating. Reference schedules are vendor-provided, no tuning.
    # For interpolation: test one 60s/120s/30s segment at first, middle, last vendor epoch,
    # and at resonance boundaries lying inside the vendor schedule, and real station at every 60s for 6h.
    # Samples are diagnostic only. Never feed their residuals into discovery or use as certified bound.
    steps=(30,60,120); sub=32
    branch_funcs={'sgp4','sgp4init','_dpper','_dspace','_dscom','_dsinit','_initl','gstime','getgravconst'}
    trace_lines=collections.defaultdict(set);trace_edges=collections.defaultdict(set);prev={}
    def trace(f,event,arg):
     if f.f_code.co_filename!=str(pfile) or f.f_code.co_name not in branch_funcs: return None
     name=f.f_code.co_name; fid=id(f)
     if event=='line':
      trace_lines[name].add(f.f_lineno)
      if fid in prev:trace_edges[name].add((prev[fid],f.f_lineno))
      prev[fid]=f.f_lineno
     elif event=='return':prev.pop(fid,None)
     return trace
    ref_rows=[]; samples=0; matching=0; status_mismatch=[]; max_dr=[0,None];max_dv=[0,None];err_counts=collections.Counter();case_modes=collections.Counter();graphs=[]; interp={str(h):{'valid_segments':0,'unresolved_segments':0,'sample_count':0,'max_m':0.,'where':None,'by_mode':{}} for h in steps}

    def check_pair(a,b,key):
     nonlocal samples,matching
     samples+=1;err_counts[str(a[0])]+=1
     if a[0]!=b[0]:status_mismatch.append([key,a[0],b[0]]);return
     matching+=1
     if a[0] or not all(math.isfinite(x) for x in (*a[1],*a[2],*b[1],*b[2])):return
     dr=math.dist(a[1],b[1]);dv=math.dist(a[2],b[2]);
     if dr>max_dr[0]:max_dr[:]=[dr,key]
     if dv>max_dv[0]:max_dv[:]=[dv,key]

    def segment(sat,t,h,label,mode):
     d=interp[str(h)]; md=d['by_mode'].setdefault(mode,{'valid_segments':0,'unresolved_segments':0,'max_m':0.,'where':None})
     try:
      p0,v0=core.gp_propagate(sat,t,check_age=False);p1,v1=core.gp_propagate(sat,t+h,check_age=False)
      plan=core.TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':[[t,*p0,*v0],[t+h,*p1,*v1]]})
      z=[]
      for i in range(1,sub):
       x=t+h*i/sub
       r,v=core.gp_propagate(sat,x,check_age=False); y,_=core.gp_propagate(plan,x,check_age=False)
       z.append((math.dist(r,y)*1000,i))
     except (ValueError,ArithmeticError,OverflowError):
      d['unresolved_segments']+=1;md['unresolved_segments']+=1;return
     d['valid_segments']+=1;md['valid_segments']+=1;d['sample_count']+=len(z)
     m,i=max(z);where=[label,t,h,i/sub]
     for u in (d,md):
      if m>u['max_m']:u['max_m']=m;u['where']=where

    for j,(l1,l2) in enumerate(pairs):
     a=C.twoline2rv(l1,l2[:69],WGS72)
     sys.settrace(trace)
     try:b=P.twoline2rv(l1,l2[:69],WGS72)
     finally:sys.settrace(None)
     mode=f'{b.method}/isimp={b.isimp}/irez={b.irez}';case_modes[mode]+=1
     st,en,step=map(float,l2[69:].split());seq=[0.];q=st
     while q<=en:
      if q!=0:seq.append(q)
      q+=step
     if seq[-1]<en:seq.append(en)
     for q in seq:
      e=a.sgp4_tsince(q)
      sys.settrace(trace)
      try:f=b.sgp4_tsince(q)
      finally:sys.settrace(None)
      check_pair(e,f,[j,a.satnum,q])
     # choose only reference intervals with the fixed segment start in schedule, plus every 720-min boundary
     times={st,(st+en)/2,max(st,en-2)}
     if b.irez:
      times.update(q-0.5 for q in range(math.ceil(st/720)*720,math.floor(en/720)*720+1,720) if st<=q-0.5<=en-2)
     for q in sorted(times):
      for h in steps:
       if q+h/60<=en+1e-10:segment(a,core.gp_epoch(a)+q*60,h,f'VER:{j}:{a.satnum}',mode)
     ref_rows.append({'case':j,'satnum':a.satnum,'mode':mode,'schedule':[st,en,step],'sample_count':len(seq),'interpolation_starts_minutes':sorted(times)})
    # Real published local RSO catalog: no network or current measurement claim. Each object starts at own TLE epoch.
    cat=core.load_gp(stations)
    real=[]
    for n,(name,a) in sorted(cat.items()):
     t0=core.gp_epoch(a)
     for h in steps:
      for dt in range(0,21600,h): segment(a,t0+dt,h,f'RSO:{n}:{name}','RSO local 3LE')
     real.append({'norad':n,'name':name,'epoch_unix':t0})
    # Independent Python source branch inventory. Dynamic trace is not proof of coverage across all real t.
    source=pfile.read_text();tree=ast.parse(source)
    for node in tree.body:
     if not isinstance(node,ast.FunctionDef) or node.name not in branch_funcs:continue
     controls=[{'type':type(x).__name__,'line':x.lineno,'predicate':ast.unparse(x.test) if hasattr(x,'test') else ast.unparse(x.iter) if isinstance(x,ast.For) else ''} for x in ast.walk(node) if isinstance(x,(ast.If,ast.While,ast.For))]
     graphs.append({'function':node.name,'line_start':node.lineno,'line_end':node.end_lineno,'condition_count':len(controls),'conditions':controls,'visited_lines':sorted(trace_lines[node.name]),'observed_edges':[list(x) for x in sorted(trace_edges[node.name])]})
    result={'scope':'Finite experimental falsification only. No epsilon certificate. No numerical fitting. Exact nominal SGP4-vs-TrafficPlan error not physical truth. Python trace is not C++ branch proof.','version':sgp4.__version__,'accelerated':sgp4.api.accelerated,'python':sys.version,'source_sha256':sha(pfile),'verification_tle_sha256':sha(ref),'rso_catalog_sha256':sha(stations),'official_cases':ref_rows,'mode_case_counts':dict(case_modes),'cpp_python':{'comparisons':samples,'status_matches':matching,'status_mismatches':status_mismatch,'cpp_status_counts':dict(err_counts),'max_position_difference_km':max_dr,'max_velocity_difference_km_s':max_dv},'interior_points_per_segment':sub-1,'segment_steps_s':steps,'interpolation_experiment':interp,'rso_real_catalog':real,'graph_inventory':graphs}
    return result


def horizons_reference():
    # Independent service comparison (not independent planetary observations).
    # Explicit network use only. Both products can share the underlying JPL ephemeris.
    import csv,io
    et=0.0;tdb=2451545.0
    for command,target in [('399','EARTH'),('301','MOON')]:
        params={'format':'json','COMMAND':"'"+command+"'",'CENTER':"'500@10'",'EPHEM_TYPE':'VECTORS','TLIST':str(tdb),'TIME_TYPE':'TDB','REF_PLANE':'ECLIPTIC','REF_SYSTEM':'ICRF','VEC_TABLE':'2','VEC_CORR':'NONE','OUT_UNITS':'KM-S','CSV_FORMAT':'YES','OBJ_DATA':'NO'}
        url='https://ssd.jpl.nasa.gov/api/horizons.api?'+urllib.parse.urlencode(params)
        with urllib.request.urlopen(url,timeout=20) as response:data=json.load(response)
        result=data['result'];require('$$SOE' in result and '$$EOE' in result,'Horizons missing vector rows');line=result.split('$$SOE')[1].split('$$EOE')[0].strip();row=next(csv.reader(io.StringIO(line)));ref=list(map(float,row[2:8]));require(len(ref)==6 and abs(float(row[0])-tdb)<1e-8)
        with core.SPICE_LOCK:
            sp=core.spice_backend();actual=sp.spkezr(target,et,'ECLIPJ2000','NONE','SUN')[0].tolist()
        dr=core.norm(core.sub(actual[:3],ref[:3]));dv=core.norm(core.sub(actual[3:],ref[3:]));print('Horizons',target,'delta r km',dr,'delta v km/s',dv);require(dr<1 and dv<1e-5)

def tests():
    d=core.state(core.EPOCH);i=d['iss'];r=core.norm(i['r']);v=core.norm(i['v'])
    check('10 celestial bodies',lambda:require(set(d['bodies'])==set(core.BODIES) and len(d['bodies'])==10))
    def workshop_contract():
        for k,c in server.WORKSHOP_CASES.items():
            good=server.workshop_preview(k,list(c['faults']));bad=server.workshop_preview(k,[]);partial=server.workshop_preview(k,[next(iter(c['faults']))]);wrong=server.workshop_preview(k,list(c['faults'])+[next(a for a in server.WORKSHOP_ACTIONS if a not in c['faults'])]);
            require(good['dimensions']==35 and good['accepted'] and not bad['accepted'] and not partial['accepted'] and not wrong['accepted'] and not good['certified'])
            require(len(good['observed'])==len(good['nominal'])==21 and good['observed'][:12]==bad['observed'][:12])
            # State continuity at the intervention; observations can jump.
            require(good['observed'][12]['state']==bad['observed'][12]['state'] and good['residual_count']==0 and partial['residual_count']==1)
            require(all(math.isfinite(v) for sample in good['observed'] for v in sample['state']))
            require(good['observed'][-1]['state']!=good['nominal'][-1]['state'])
    check('Linked workshop: staged faults, partial/wrong repair and continuous state',workshop_contract)

    check('nominal orbit radial distance and circular speed',lambda:require(abs(r-(core.R+410))<1e-8 and abs(v-math.sqrt(core.MU/r))<1e-12))
    check('circular orbit orthogonality',lambda:require(abs(core.dot(i['r'],i['v']))<1e-8))
    check('closed orbit after one period',lambda:require(core.norm(core.sub(core.nominal_iss(core.EPOCH+i['period'])[0],i['r']))<1e-5))
    check('WGS84 equator and pole conversion',lambda:require(abs(core.geodetic([core.R+410,0,0])[2]-410)<1e-8 and abs(core.geodetic([0,0,core.B+100])[2]-100)<1e-8))
    check('earth fixed rotation preserves norm',lambda:require(abs(core.norm(i['ecef'])-r)<1e-8))
    check('ground track antimeridian split',lambda:require(all(abs(a[0]-b[0])<=180 for segs in d['track'].values() for seg in segs for a,b in zip(seg,seg[1:])) and len(core.split_track([[179,0],[-179,0]]))==2))
    check('earth map point equals track origin',lambda:require(all(abs(a-b)<1e-10 for a,b in zip(d['track']['future'][0][0],[i['lon'],i['lat']]))))
    check('Moon geocentric distance and light time',lambda:require(abs(core.norm(core.sub(d['bodies']['moon']['r'],d['bodies']['earth']['r']))-d['moon_distance'])<1e-6 and 1.1<d['light_delay']<1.5))
    check('JPL heliocentric orbital distance bounds',lambda:require(all(core.el(k,core.EPOCH)[0]*core.AU*(1-core.el(k,core.EPOCH)[1])-1e-3<=core.norm(core.planet(k,core.EPOCH))<=core.el(k,core.EPOCH)[0]*core.AU*(1+core.el(k,core.EPOCH)[1])+1e-3 for k in core.ELEMENTS)))
    check('planet paths close and have all eight planets',lambda:require(len(d['paths']['planetary'])==8 and all(core.norm(core.sub(p[0],p[-1]))<1e-5 for p in d['paths']['planetary'].values())))
    check('bounded DE440s arcs stay within coverage',lambda:require(core.bounded_arc(90,200,0,100)[0]==0 and core.bounded_arc(90,200,0,100)[-1]==100 and len(core.bounded_arc(90,200,0,100))==181))
    check('time changes state and replay is deterministic',lambda:require(core.state(core.EPOCH)==d and core.state(core.EPOCH+600)['iss']['lon']!=i['lon']))
    check('no synthetic real telemetry',lambda:require(d['telemetry'] is None and d['quality']=='EDUCATIONAL_APPROXIMATE'))
    def forecast_contract():
        samples=d['forecast'];require(len(samples)==181 and samples[0]['ecef']==i['ecef'] and samples[0]['shadow']==i['shadow']);require(abs(samples[-1]['dt']-i['period'])<1e-8)
        for j,x in enumerate(samples):
            p=core.nominal_iss(core.EPOCH+x['dt'])[0];fixed=core.to_fixed(p,core.EPOCH+x['dt']);a=core.dot(p,d['sun_inertial']);expected=a<0 and core.norm(core.sub(p,core.scale(d['sun_inertial'],a)))<core.R
            require(core.norm(core.sub(fixed,x['ecef']))<1e-8 and x['shadow']==expected and core.norm(core.sub(p,d['paths']['iss'][j]))<1e-8)
    check('CUP future samples use the existing orbital state, fixed Sun and antimeridian map',forecast_contract)
    def descent_contract():
        for h in (0,80,120,121,410):
            x=core.descent_preview(core.EPOCH,h);a=(core.R+410+core.R+h)/2;T=2*math.pi*math.sqrt(a**3/core.MU)
            require(len(x['samples'])==181 and abs(x['samples'][0]['radius_height']-410)<1e-8 and x['reaches_boundary']==(h<=120));require(abs(x['samples'][-1]['radius_height']-max(120,h))<1e-7 and 0<x['duration']<=T/2+1e-8);require(all(a['dt']<b['dt'] and a['radius_height']>=b['radius_height']-1e-8 for a,b in zip(x['samples'],x['samples'][1:])));require(all(abs(a[0]-b[0])<=180 for seg in x['track'] for a,b in zip(seg,seg[1:])))
        for v in (-1,411,float('nan')):
            try:core.descent_preview(core.EPOCH,v)
            except ValueError:pass
            else:raise AssertionError('invalid perigee accepted')
    check('CUP hypothetical descent boundary, time and invalid inputs',descent_contract)
    def gp_contract19():
        class Fixture:
            # Mathematical unit-test fixture only. Never loaded into runtime catalogue.
            jdsatepoch=2440587.5+math.floor(core.EPOCH/86400);jdsatepochF=(core.EPOCH%86400)/86400
            no_kozai=2*math.pi/92.7
            def __init__(self,delta=0):self.delta=delta
            def sgp4(self,jd,fr):
                t=((jd-2440587.5)+fr)*86400
                r,v=core.nominal_iss(t+self.delta);return 0,r,v
        cat={25544:('ISS fixture',Fixture()),123456:('other fixture',Fixture(2))}
        d=core.catalog_state(core.EPOCH,catalog=cat,selected=123456);a,b=d['catalog']['objects'];require(abs(a['lat']-d['iss']['lat'])<1e-9 and abs(a['lon']-d['iss']['lon'])<1e-9);require(a['id']==25544 and b['id']==123456 and d['telemetry'] is None);require(len(b['track'])>0 and b['quality']=='SGP4_PREDICTED_NOT_MEASURED');require(abs(core.gp_epoch(cat[25544][1])-core.EPOCH)<1e-5)
        z=core.screen_pair(core.EPOCH,123456,catalog=cat);require(15<z['distance_km']<16 and z['probability'] is None and 0<=z['dt_s']<=5400);c=core.compare_gp(core.EPOCH,25544,cat,{25544:('new fixture',Fixture(2))});require(15<c['delta_r_km']<16 and abs(math.hypot(*c['rtn_km'])-c['delta_r_km'])<1e-9)
        edge=core.catalog_state(core.EPOCH+2.99*86400,catalog=cat,selected=123456);require(len(edge['forecast'])<181 and edge['forecast'][-1]['dt']<=.01*86400+1e-5,'forecast escaped age boundary')
        try:core.catalog_state(core.EPOCH+4*86400,catalog=cat)
        except ValueError:pass
        else:raise AssertionError('stale epoch accepted')
    check('GP contract: same map/ISS coordinates, six-digit ID, epoch gate, geometric screening (analytic fixture)',gp_contract19)
    check('Published 2026-12-05 3LE: 12 distinct NORAD IDs, 24 checksums',lambda:require(len(core.validate_tle_catalog((ROOT/'data/stations.tle').read_bytes()))==12))
    def gp_actual19():
        cat=core.load_gp(ROOT/'data/stations.tle');t=core.gp_epoch(cat[25544][1]);d=core.catalog_state(t,catalog=cat);o={x['id']:x for x in d['catalog']['objects']};require(25544 in o and 68837 in o and o[68837].get('coincident_with')==25544);require(abs(o[25544]['lat']-d['iss']['lat'])<1e-10 and abs(o[25544]['lon']-d['iss']['lon'])<1e-10);require(350<o[25544]['alt']<500);require(d['telemetry'] is None)
        z=core.screen_pair(t,48274,catalog=cat);require(z['distance_km']>0 and z['probability'] is None)
    if __import__('importlib').util.find_spec('sgp4'):check('Actual published 3LE SGP4 positions, coincident spacecraft and pair screening',gp_actual19)
    else:results.append(('Actual published 3LE SGP4 positions','BLOCKED','sgp4 dependency unavailable in test environment'))

    def drag_contract19():
        a=core.drag_preview(core.EPOCH,80,step=2);b=core.drag_preview(core.EPOCH,80,step=1);require(a['reaches_boundary'] and abs(a['samples'][-1]['radius_height']-80)<1e-5 and abs(a['duration']-b['duration'])<.01);require(a['delta_v_m_s']<0 and a['final_energy_km2_s2']<a['initial_energy_km2_s2']);require(not core.drag_preview(core.EPOCH,410)['reaches_boundary'])
    check('Educational J2/drag: 80-km event, step convergence, energy, no nominal descent',drag_contract19)

    def orientation_test():
        mat=d['moon_fixed_to_j2000'];cols=list(zip(*mat));require(all(abs(core.dot(a,b)-(1 if i==j else 0))<1e-12 for i,a in enumerate(cols) for j,b in enumerate(cols)));require(core.dot(core.cross(cols[0],cols[1]),cols[2])>1-1e-12)
        rel=core.rx(core.sub(d['bodies']['moon']['r'],d['bodies']['earth']['r']),math.radians(23.439291111));require(core.dot(cols[0],core.unit(rel))<-1+1e-12)
    check('Lunar synchronous orientation, right-handed and Earth-facing',orientation_test)
    for target,days in [('mars',260),('venus',150),('jupiter',1000)]:check('Lambert independent RK4 '+target,lambda k=target,t=days:numerical_endpoint(k,t))
    import importlib.util
    if importlib.util.find_spec('sgp4'):check('SGP4 Vallado external vectors',sgp4_reference)
    else:results.append(('SGP4 Vallado external vectors','BLOCKED','package absent'))
    if not all((ROOT/'data'/name).exists() for name in ('naif0012.tls','de440s.bsp','pck00011.tpc')) or not importlib.util.find_spec('spiceypy'):results.append(('SPICE actual ephemerides','BLOCKED','kernels or package absent'))
    # Explicit online comparison is optional; absence is a blocked scientific obligation.
    if '--horizons' in sys.argv:
        try:horizons_reference();results.append(('DE440s Horizons service comparison','PASS',''))
        except (OSError,ValueError,ImportError) as e:results.append(('DE440s Horizons service comparison','BLOCKED',str(e)))
        except Exception as e:results.append(('DE440s Horizons service comparison','FAIL',repr(e)))
    else:results.append(('DE440s Horizons service comparison','BLOCKED','run --horizons with kernels and network'))
    def supplied_maps():
        manifest=json.loads((ROOT/'docs/ASSET_MANIFEST.json').read_text());items={x['id']:x for x in manifest}
        for id in ('earth_user','moon_user'):
            x=items[id];b=(ROOT/x['path']).read_bytes();require(hashlib.sha256(b).hexdigest()==x['sha256']);require(x['dimensions']==[2048,1024] and b[:4]==b'RIFF' and b[8:12]==b'WEBP')
            if importlib.util.find_spec('PIL'):
                from PIL import Image
                with Image.open(ROOT/x['path']) as im:require(im.size==(2048,1024));im.verify()
    check('Supplied Earth and Moon WebP originals',supplied_maps)
    tr=core.transfer('moon');mr=core.transfer('mars');check('Hohmann transfer and rocket equation',lambda:require(4.9<tr['days']<5.1 and 3.8<tr['dv']<4.0 and 250<mr['days']<270 and abs(tr['fuel']-20000*(1-math.exp(-tr['dv']*1000/(320*9.80665))))<1e-8))
    def glb():
        data=(ROOT/'web/assets/iss.glb').read_bytes();magic,version,n=struct.unpack_from('<4sII',data);require(magic==b'glTF' and version==2 and n==len(data));size,kind=struct.unpack_from('<II',data,12);require(kind==0x4e4f534a);g=json.loads(data[20:20+size]);meta=json.loads((ROOT/'web/assets/iss.json').read_text());require(meta['sha256']==hashlib.sha256(data).hexdigest());require({x['node'] for x in meta['parts']}=={i for i,n in enumerate(g['nodes']) if 'mesh' in n});require(len(meta['parts'])==131 and len(g['materials'])==28 and len(g['images'])==26 and len(g['meshes'])==131);require(sum(x['triangles'] for x in meta['parts'])==247547);require(all(x['id']==f"iss-n{x['node']:03}" and x['name']==g['nodes'][x['node']]['name'] for x in meta['parts']))
        start=20+size+8
        for x,m in zip(g['images'],meta['images']):
            v=g['bufferViews'][x['bufferView']];b=data[start+v.get('byteOffset',0):start+v.get('byteOffset',0)+v['byteLength']];require(hashlib.sha256(b).hexdigest()==m['sha256'])
    check('GLB original digest, 131 node IDs, 28 materials and 26 embedded images',glb)
    check('lesson links refer to existing GLB nodes',lambda:require(all(x in {p['id'] for p in json.loads((ROOT/'web/assets/iss.json').read_text())['parts']} for x in __import__('re').findall(r"part:'(iss-n\d+)'",(ROOT/'web/app.js').read_text()))))
    check('material factors preserved by runtime loader',lambda:require('x.material.roughness=' not in (ROOT/'web/app.js').read_text() and 'x.material.metalness=' not in (ROOT/'web/app.js').read_text()))
    check('Five original reference images and exact docking reference',lambda:require(all((ROOT/'docs/reference'/f'{k}.webp').is_file() for k in ['cup','orbit','atlas','training','scenarios','docking_approved']) and (ROOT/'docs/reference/docking_approved.webp').stat().st_size>10000))
    http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
    def request(path):
        try:
            with urllib.request.urlopen(base+path,timeout=5) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    try:
        def http_resources():
            require(request('/')[0]==200 and request('/app.js')[0]==200 and json.loads(request('/api/version')[1])['version']=='0.34.1')
            for name,mime in [('earth_user.webp','image/webp'),('moon.webp','image/webp'),('earth.jpg','image/jpeg')]:
                with urllib.request.urlopen(base+'/assets/'+name+'?audit=1',timeout=5) as r:
                    require(r.status==200 and r.headers.get_content_type()==mime and r.read()==(ROOT/'web/assets'/name).read_bytes(),name)
        check('HTTP index, local JS and exact Earth/Moon resource delivery',http_resources)
        check('HTTP state matches direct core',lambda:require(json.loads(request('/api/state')[1])==d))
        check('HTTP mission preview and explicit lunar exclusion',lambda:require(json.loads(request('/api/mission?target=mars&days=260')[1])==core.mission_preview('mars',core.EPOCH,260) and request('/api/mission?target=moon')[0]==422))
        check('HTTP transfer matches direct core',lambda:require(json.loads(request('/api/transfer?target=moon')[1])==tr))
        check('HTTP descent native preview, invalid input and source gate',lambda:require(json.loads(request('/api/descent?perigee=80')[1])==core.descent_preview(core.EPOCH,80) and request('/api/descent?perigee=411')[0]==422 and request('/api/descent?mode=tle')[0]==422))
        check('HTTP rejects invalid epoch and mission target',lambda:require(request('/api/state?t=nan')[0]==422 and request('/api/state?t=1e999')[0]==422 and request('/api/transfer?target=earth')[0]==422))
        check('HTTP rejects unknown scientific source',lambda:require(request('/api/state?ephemeris=unknown')[0]==422 and request('/api/state?mode=unknown')[0]==422))
        if not all((ROOT/'data'/name).exists() for name in ('naif0012.tls','de440s.bsp','pck00011.tpc')):check('SPICE missing kernels fails closed',lambda:require(request('/api/state?ephemeris=spice')[0]==422))
        else:
            def spice_test():
                ds=core.state(core.EPOCH,ephemeris='spice');require('DE440s' in ds['ephemeris_source'] and 350000<ds['moon_distance']<410000 and ds['moon_fixed_to_j2000'] is not None)
            check('SPICE kernel execution',spice_test)
        check('HTTP no invented TLE if missing',lambda:require(request('/api/state?mode=tle')[0]==422) if not (ROOT/'data/iss.tle').exists() else None)
    finally:http.shutdown()

def science_sources():
    import importlib.util,hashlib
    def readiness21():
        q=core.science_readiness(core.EPOCH);require(q['epoch']==core.EPOCH and q['sources']['gp']['sha256']==hashlib.sha256(core.gp_data_file().read_bytes()).hexdigest());require(q['pc3d']['status']=='BLOCKED' and q['observations']['status']=='BLOCKED' and q['atlas']==core.atlas_readiness() and q['atlas']['status'] in ('BLOCKED','INPUT_READY'));require(q['sources']['gp']['status'] in ('INPUT_READY','STALE','BLOCKED'));require(core.science_readiness(core.EPOCH+30*86400)['sources']['gp']['status']=='STALE')
    check('Source readiness: no false qualification, exact local digest and epoch',readiness21)
    def reject(f):
        try:f()
        except (ValueError,KeyError,FileNotFoundError):return
        raise AssertionError('invalid/missing input accepted')
    def oem_contract():
        # Artificial state rows: parser / rejection only. Never stored as actual ephemeris.
        raw=b"""CCSDS_OEM_VERS = 2.0
CREATION_DATE = 2026-12-03T17:00:00
ORIGINATOR = NASA/JSC/FOD/TOPO
META_START
OBJECT_NAME = ISS
OBJECT_ID = 1998-067-A
CENTER_NAME = Earth
REF_FRAME = EME2000
TIME_SYSTEM = UTC
START_TIME = 2026-12-03T18:00:00
STOP_TIME = 2026-12-03T18:04:00
META_STOP
2026-12-03T18:00:00 6778 0 0 0 7.6 0
2026-12-03T18:04:00 6540 1800 0 -2 7.3 0
"""
        x=core.nasa_oem_parse(raw);require(len(x['samples'])==2 and x['start']==core.EPOCH and x['stop']==core.EPOCH+240 and x['sha256']==hashlib.sha256(raw).hexdigest());reject(lambda:core.nasa_oem_parse(raw.replace(b'EME2000',b'ITRF')));reject(lambda:core.nasa_oem_parse(raw.replace(b'1998-067-A',b'2020-001A')));reject(lambda:core.nasa_oem_parse(raw.replace(b'6540',b'NaN')));reject(lambda:core.nasa_oem_parse(raw.replace(b'TIME_SYSTEM = UTC',b'TIME_SYSTEM = TAI')));reject(lambda:core.nasa_oem_compare(core.EPOCH-1,{},raw));reject(lambda:core.nasa_oem_parse(raw+b'2026-12-03T18:03:00 6778 0 0 0 7.6 0\n'))
    check('NASA TOPO OEM: strict metadata, state units, sample coverage, digest, fail closed (synthetic format fixture)',oem_contract)
    def oem_actual():
        raw=(ROOT/'data/iss_nasa.oem').read_bytes();cat,_,_=core.gp_snapshot();d=core.nasa_oem_parse(raw);epoch=core.gp_epoch(cat[25544][1]);lo=max(d['start'],epoch-3*86400);hi=min(d['stop'],epoch+3*86400)
        if lo>hi:raise ValueError('No common OEM/GP epoch')
        ts=[x[0] for x in d['samples'] if lo<=x[0]<=hi];require(bool(ts));t=min(ts,key=lambda x:abs(x-epoch));r=core.nasa_oem_compare(t,cat,raw);require(r['epoch']==t and 0<=r['delta_r_km']<float('inf'));print('TOPO vs GP estimate; not raw observation',r)
    if (ROOT/'data/iss_nasa.oem').exists() and all(importlib.util.find_spec(k) for k in ('sgp4','astropy')):check('NASA TOPO actual OEM / GP same epoch comparison',oem_actual)
    else:results.append(('NASA TOPO actual OEM / GP same epoch comparison','BLOCKED','OEM or dependencies absent'))
    def source_contract():
        raw=(ROOT/'data/soniks_iss.tle').read_bytes();mf=json.loads((ROOT/'data/download_manifest.json').read_text())['soniks'];require(mf['sha256']==hashlib.sha256(raw).hexdigest());require(core.soniks_tle(b'<pre>'+raw+b'</pre>')==raw);reject(lambda:core.soniks_tle(raw.replace(b'9995',b'9996')));reject(lambda:core.soniks_tle(b'error page'));require(len(core.validate_tle_catalog(raw))==1);z=core.soniks_compare();require(z['source']==core.SONIKS_URL and z['soniks_sha256']==mf['sha256']);
        if abs(z['primary_epoch']-z['soniks_epoch'])>6*86400:require(z['delta_r_km'] is None and 'Нет общей' in z['unavailable'])
    check('SONIKS historical source digest, strict extraction, corruption rejection',source_contract)
    def weather_contract():
        # Synthetic rows for parsing/unit contract only, never stored as weather observations.
        header='DATE,F10.7_OBS,F10.7_OBS_CENTER81,F10.7_DATA_TYPE,AP_AVG,'+','.join('AP'+str(i) for i in range(1,9))+'\n'
        rows=['2026-12-01,135,129,OBS,5,'+','.join(map(str,range(1,9))),'2026-12-02,140,130,OBS,7,'+','.join(map(str,range(9,17))),'2026-12-03,150,131,PRD,12,'+','.join(map(str,range(17,25)))];raw=(header+'\n'.join(rows)+'\n').encode();a=core.weather_inputs(raw,core.EPOCH);require(a['f107']==140 and a['f107a']==131 and a['ap']==12 and a['flux_type_today']=='PRD' and a['ap_history']==[12,23,22,21,20,15.5,7.5],repr(a));reject(lambda:core.weather_inputs(raw,core.EPOCH+86400));reject(lambda:core.weather_inputs(raw.replace(b',12,17',b',NaN,17'),core.EPOCH));reject(lambda:core.weather_rows(raw+(rows[-1]+'\n').encode()));reject(lambda:core.weather_inputs((header+'\n'.join(rows[1:])).encode(),core.EPOCH))
    check('Weather contract: previous-day F10.7, centered mean, storm-time seven Ap inputs, flags, no imputation',weather_contract)
    def historical_iss():
        # Published Astropy documentation example, independent expected coordinates (2019-12-09).
        a='1 25544U 98067A   19343.69339541  .00001764  00000-0  38792-4 0  9991';b='2 25544  51.6439 211.2001 0007417  17.6667  85.6398 15.50103472202482';sat=core.satrec((a,b));t=(2458827.362605-2440587.5)*86400;r,v=core.gp_propagate(sat,t);geo=core.geodetic(core.to_fixed(r,t));ref=[160.34199789,-24.6609379,420.17927591];require(abs(geo[0]-ref[0])<.01 and abs(geo[1]-ref[1])<.01 and abs(geo[2]-ref[2])<.1,repr(geo));print('External Astropy historical ISS reference',geo,'reference',ref)
        # Separate, precise Astropy transform where dependency exists.
        if importlib.util.find_spec('astropy'):
            x=core.gp_coordinate_check(t,25544,{25544:('ISS',sat)});require(x['delta_m']<1000 and max(abs(x['reference_wgs84'][i]-ref[i]) for i in range(2))<.001 and abs(x['reference_wgs84'][2]-ref[2])<.01,repr(x));print('PEF vs ITRS',x)
    if importlib.util.find_spec('sgp4'):check('Independent published Astropy ISS geographic reference',historical_iss)
    else:results.append(('Independent published Astropy ISS geographic reference','BLOCKED','SGP4 missing'))
    if not importlib.util.find_spec('astropy'):results.append(('Astropy IERS frame comparison','BLOCKED','Astropy unavailable'))
    def weather_actual():
        raw=(ROOT/'data/space_weather.csv').read_bytes();x=core.msis_density(core.EPOCH,30,40,400,raw);require(1e-16<x['rho_kg_m3']<1e-6 and x['sha256']==hashlib.sha256(raw).hexdigest(),repr(x));y=core.drag_preview(core.EPOCH,80,step=4,weather_raw=raw);require(y['boundary_km']==100 and y['weather_sha256']==x['sha256'] and y['atmosphere']=='NRLMSIS 2.0')
    if importlib.util.find_spec('pymsis') and (ROOT/'data/space_weather.csv').exists():check('Actual weather / NRLMSIS density and native drag trajectory',weather_actual)
    else:results.append(('Actual weather / NRLMSIS density and native drag trajectory','BLOCKED','weather file or pymsis unavailable'))
    def cdm_reference():
        import numpy as np
        # Published NASA CARA Pc3D_Hall_Example1 numerical inputs, position blocks only.
        # IDs, dates and KVN wrapper are artificial test metadata, NOT an operational CDM.
        r1=np.array([-9.841950433215101e5,3.932342044549424e5,6.991223682230414e6]);v1=np.array([4.883696742e3,5.689086045e3,3.66536159e2]);r2=np.array([-9.839696058965517e5,3.936845951174244e5,6.991219291625473e6]);v2=np.array([1.509562687e3,7.372938617e3,-1.49250943e2]);c1=np.array([[4.976545641899520e4,5.787130862568278e4,3.370410320935015e3],[5.787130862568278e4,6.730377643610841e4,3.926542932121541e3],[3.370410320935015e3,3.926542932121541e3,2.461403197221289e2]]);c2=np.array([[4.246862551076427e4,2.066374367781032e5,-5.011108933888592e3],[2.066374367781032e5,1.005854717283451e6,-2.434876491048039e4],[-5.011108933888592e3,-2.434876491048039e4,6.131274993037449e2]])
        text='CCSDS_CDM_VERS = 1.0\nCREATION_DATE = 2000-01-01T00:00:00\nTCA = 2000-01-01T00:00:01\nORIGINATOR = TEST_ONLY\nMESSAGE_ID = NASA_CARA_REFERENCE\n'
        for j,(r,v,C) in enumerate([(r1,v1,c1),(r2,v2,c2)],1):
            a=r/np.linalg.norm(r);b=np.cross(r,v);b/=np.linalg.norm(b);U=np.column_stack([a,np.cross(b,a),b]);c=U.T@C@U
            text+=f'OBJECT = OBJECT{j}\nOBJECT_DESIGNATOR = {j}\nREF_FRAME = GCRF\nCOVARIANCE_METHOD = CALCULATED\n'
            for k,x in zip(['X','Y','Z','X_DOT','Y_DOT','Z_DOT'],[*r/1000,*v/1000]):text+=f'{k} = {x:.17g}\n'
            for k,x in zip(['CR_R','CT_R','CT_T','CN_R','CN_T','CN_N'],[c[0,0],c[1,0],c[1,1],c[2,0],c[2,1],c[2,2]]):text+=f'{k} = {x:.17g} [m**2]\n'
        x=core.cdm_probability(text,20);ref=.010281653;require(abs(x['pc_2d']-ref)<5e-9,repr(x));require(core.cdm_probability(text,10)['pc_2d']<x['pc_2d']<core.cdm_probability(text,40)['pc_2d']);reject(lambda:core.cdm_probability(text,0));reject(lambda:core.cdm_probability(text.replace('REF_FRAME = GCRF','REF_FRAME = ITRF'),20));reject(lambda:core.cdm_probability(text.replace('[m**2]','[km**2]'),20));reject(lambda:core.cdm_probability(text.replace('CN_N =','BAD_CN_N ='),20));print('NASA CARA external Pc2D reference',ref,'computed',x['pc_2d'],'absolute error',abs(x['pc_2d']-ref))
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        try:
            req=urllib.request.Request(base+'/api/science/cdm',data=json.dumps({'text':text,'hbr':20}).encode(),headers={'Origin':base,'Content-Type':'application/json'});y=json.load(urllib.request.urlopen(req,timeout=8));require(y==x,'native HTTP CDM path changed result')
            try:urllib.request.urlopen(urllib.request.Request(base+'/api/science/cdm',data=b'{}'),timeout=5)
            except urllib.error.HTTPError as e:require(e.code==403)
            else:raise AssertionError('cross-origin CDM POST accepted')
        finally:http.shutdown()
    if importlib.util.find_spec('numpy') and importlib.util.find_spec('scipy'):check('NASA CARA published Pc2D, KVN RTN transform, rejection and native HTTP route',cdm_reference)
    else:results.append(('NASA CARA published Pc2D and KVN','BLOCKED','numpy/scipy missing'))
    results.append(('Operational CDM / covariance acquisition','BLOCKED','authorized live provider or operator-supplied message absent'))

def cpp_program_graph(cpp_path,clang='clang++'):
    """Strict mechanical frontend for the official propagation functions.
    No C++ code executed here. Unknown AST construct aborts; declarations with
    no initializer are None, so reading them numerically fails closed.
    C++ reference parameters are represented by explicit tuple state returns.
    """
    import re,subprocess
    defs={};locations={}
    for key in ('SGP4Funcs::sgp4','dpper','dspace'):
        raw=subprocess.run([clang,'-Xclang','-ast-dump=json','-Xclang','-ast-dump-filter='+key,'-fsyntax-only',str(cpp_path)],capture_output=True,check=True,text=True).stdout
        decoder=json.JSONDecoder()
        while raw.strip():
            raw=raw.lstrip();node,k=decoder.raw_decode(raw);raw=raw[k:]
            name=node.get('name')
            if name in ('sgp4','dpper','dspace') and any(v['kind']=='CompoundStmt' for v in node.get('inner',[])):
                if name in defs:raise ValueError('duplicate C++ definition '+name)
                defs[name]=node;locations[name]=node.get('loc',{})
    if set(defs)!= {'sgp4','dpper','dspace'}:raise ValueError('incomplete C++ graph')
    params={k:[a for a in n['inner'] if a['kind']=='ParmVarDecl'] for k,n in defs.items()}
    refs={k:[i for i,a in enumerate(ps) if a['type']['qualType']=='double &'] for k,ps in params.items()}
    counts={}
    def expr(n):
        k=n['kind'];v=n.get('inner',[])
        if k in ('ImplicitCastExpr','ParenExpr'):
            if k=='ImplicitCastExpr' and n.get('castKind') not in ('LValueToRValue','FunctionToPointerDecay','ArrayToPointerDecay','IntegralCast'):raise ValueError('open cast '+str(n.get('castKind')))
            if len(v)!=1:raise ValueError('open wrapper')
            if k=='ImplicitCastExpr' and n.get('castKind')=='IntegralCast' and (n['type']['qualType'],v[0]['type']['qualType'])!=('int','char'):raise ValueError('open integral conversion')
            return expr(v[0])
        if k=='DeclRefExpr':return n['referencedDecl']['name']
        if k=='MemberExpr' and len(v)==1 and not n.get('isArrow',False):return expr(v[0])+'.'+n['name']
        if k=='FloatingLiteral':return repr(float(n['value']))
        if k=='IntegerLiteral':return str(int(n['value']))
        if k=='CharacterLiteral':return repr(chr(n['value']))
        if k=='CXXBoolLiteralExpr':return repr(n['value'])
        if k=='ArraySubscriptExpr':
            base,idx=map(expr,v)
            if base not in ('r','v') or idx not in ('0','1','2'):raise ValueError('open array')
            return base+'_'+idx
        if k=='BinaryOperator' and n['opcode'] in ('+','-','*','/','<','>','<=','>=','==','!=','&&','||'):
            op={'&&':' and ','||':' or '}.get(n['opcode'],n['opcode']);return '('+expr(v[0])+op+expr(v[1])+')'
        if k=='UnaryOperator' and n['opcode'] in ('+','-'):return '('+n['opcode']+expr(v[0])+')'
        if k=='ConditionalOperator':return '('+expr(v[1])+' if '+expr(v[0])+' else '+expr(v[2])+')'
        if k=='CallExpr':
            name=expr(v[0]);args=[expr(x) for x in v[1:]]
            if name not in ('sin','cos','sqrt','atan2','fabs','pow','fmod'):raise ValueError('open expression call '+name)
            return ('cpp_fmod' if name=='fmod' else name)+'('+','.join(args)+')'
        raise ValueError('open expression '+k+':'+str(n.get('opcode')))
    def stmt(n,level,fn):
        k=n['kind'];v=n.get('inner',[]);counts[k]=counts.get(k,0)+1;pad='    '*level
        if k=='CompoundStmt':return [x for a in v for x in stmt(a,level,fn)] or [pad+'pass']
        if k=='DeclStmt':
            out=[]
            for a in v:
                if a['kind']!='VarDecl' or a['type']['qualType'] not in ('double','const double','int','const int'):raise ValueError('open declaration '+str(a.get('type')))
                out.append(pad+a['name']+' = '+(expr(a['inner'][0]) if a.get('inner') else 'None'))
            return out
        if k=='BinaryOperator' and n['opcode']=='=':return [pad+expr(v[0])+' = '+expr(v[1])]
        if k=='IfStmt' and len(v) in (2,3):
            return [pad+'if '+expr(v[0])+':']+stmt(v[1],level+1,fn)+([pad+'else:']+stmt(v[2],level+1,fn) if len(v)==3 else [])
        if k=='WhileStmt' and len(v)==2:return [pad+'while '+expr(v[0])+':']+stmt(v[1],level+1,fn)
        if k=='ReturnStmt' and fn=='sgp4':
            cond=expr(v[0]);
            if cond not in ('True','False'):raise ValueError('open return')
            return [pad+('return True,(r_0,r_1,r_2),(v_0,v_1,v_2)' if cond=='True' else 'return False,None,None')]
        if k=='CallExpr':
            name=expr(v[0]);args=[expr(x) for x in v[1:]]
            if name not in refs or name=='sgp4' or len(args)!=len(params[name]):raise ValueError('open statement call '+name)
            targets=[args[i] for i in refs[name]]
            if len(set(targets))!=len(targets) or any(not re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?',x) for x in targets):raise ValueError('open C++ reference alias')
            return [pad+','.join(targets)+' = cpp_'+name+'('+','.join(args)+')']
        raise ValueError('open statement '+k+':'+str(n.get('opcode')))
    out=['def cpp_fmod(x,y):','    if y <= 0:','        return unsupported_fmod_domain(x,y)','    if x < 0:','        return -((-x)%y)','    return x%y','']
    for name in ('dpper','dspace','sgp4'):
        names=[a['name'] for a in params[name]]
        if name=='sgp4':
            if names!=['satrec','tsince','r','v']:raise ValueError('open root ABI')
            names=names[:2]
        body=next(a for a in defs[name]['inner'] if a['kind']=='CompoundStmt')
        out+=['def cpp_'+name+'('+','.join(names)+'):']+stmt(body,1,name)
        if name!='sgp4':out+=['    return '+','.join(params[name][i]['name'] for i in refs[name])]
        out+=['']
    return '\n'.join(out),{'locations':locations,'statement_kinds':counts,'reference_indices':refs}


def sgp4_cpp_bridge_study(*,pieces=16,reference_cases=True,only_station=None,current=False,point_diagnostics=False,machine_composition=False,libm_error_power=-40,composition_commit=False):
    """Direct C++ source premises; reference arithmetic, never stock-libm attestation.

    This qualification uses the existing signed Atlas compiler/runtime. The
    diagnostic ABI reader only reads initialized state from the installed
    module; no alternate propagation implementation or operational route.
    """
    import ast,ctypes,inspect,os,platform,re,shutil,subprocess,sysconfig,tarfile,tempfile
    import numpy as np, scipy, scipy.interpolate._ppoly as ppoly
    from fractions import Fraction as Q
    import sgp4,sgp4.api,sgp4.vallado_cpp as cpp,sgp4.propagation as pyprop
    from sgp4.api import Satrec,WGS72
    require(type(pieces) is int and pieces>0,'positive finite subdivision allocation')
    require(not composition_commit or machine_composition,'commit requires --machine-composition')
    require(sgp4.__version__=='2.25' and sgp4.api.accelerated,'official C++ SGP4 2.25 required')
    require(platform.python_implementation()=='CPython' and sys.byteorder=='little' and ctypes.sizeof(ctypes.c_double)==8,'diagnostic ABI contract not available')
    clang=shutil.which('clang++');cxx=shutil.which('c++') or clang
    require(clang and cxx,'Clang AST frontend and C++ ABI compiler required')
    root,_=core.atlas_location();require(core.atlas_readiness()['status']=='INPUT_READY')
    sys.path.insert(0,str(root));os.environ.setdefault('PHI_STATE_DIR',str(root.parent/'research_state'))
    from evaluation.change_authority import verify_release
    from source.organs.orchestration.api import LawSpaceAPI
    seal=verify_release(root);require(seal['status']=='PASS_SIGNED_RELEASE');api=LawSpaceAPI(root)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    with tarfile.open(ROOT/'sources/sgp4-2.25.tar.gz','r:gz') as arc:
        names=('extension/SGP4.cpp','extension/SGP4.h','extension/wrapper.cpp','sgp4/SGP4-VER.TLE','sgp4/propagation.py')
        vendor={n:arc.extractfile('sgp4-2.25/'+n).read() for n in names}
    require(vendor['sgp4/propagation.py']==Path(pyprop.__file__).read_bytes(),'installed Python source differs from official source')
    # The official wrapper declares PyObject_HEAD followed by elsetrec.
    wrapper=vendor['extension/wrapper.cpp'].decode();require(re.search(r'typedef\s+struct\s*\{\s*PyObject_HEAD\s+elsetrec\s+satrec;\s*\}\s*SatrecObject;',wrapper))
    with tempfile.TemporaryDirectory(prefix='rso_cpp_bridge_') as td:
        tmp=Path(td)
        for n in ('SGP4.cpp','SGP4.h'):(tmp/n).write_bytes(vendor['extension/'+n])
        source,frontend=cpp_program_graph(tmp/'SGP4.cpp',clang)
        for loc in frontend['locations'].values():loc['file']=Path(loc['file']).name
        fields=sorted({n.attr for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='satrec'}|{'jdsatepoch','jdsatepochF','bstar','ndot','nddot','ecco','argpo','inclo','mo','no_kozai','nodeo','operationmode'})
        abi='''#include <Python.h>\n#include "SGP4.h"\n#include <cstddef>\n#include <cstdio>\n#include <type_traits>\nstruct Obj { PyObject_HEAD elsetrec satrec; };\nint main(){\n std::printf("size %zu %zu\\n",sizeof(Obj),offsetof(Obj,satrec));\n'''
        for k in fields:abi+=f' std::printf("{k} %zu %zu %d\\n",offsetof(Obj,satrec)+offsetof(elsetrec,{k}),sizeof(((elsetrec*)0)->{k}),int(std::is_same<decltype(((elsetrec*)0)->{k}),double>::value));\n'
        abi+='}\n';(tmp/'layout.cpp').write_text(abi)
        subprocess.run([cxx,'-std=c++11','-I'+sysconfig.get_path('include'),'-I'+str(tmp),str(tmp/'layout.cpp'),'-o',str(tmp/'layout')],check=True,capture_output=True)
        lines=subprocess.check_output([str(tmp/'layout')],text=True).splitlines()
    size,base=map(int,lines[0].split()[1:]);require(size==cpp.Satrec.__basicsize__==Satrec.__basicsize__ and Satrec.__itemsize__==0 and base>0,'incompatible diagnostic object layout')
    layout={k:(int(off),int(n),int(d)) for k,off,n,d in (x.split() for x in lines[1:])}
    require(set(layout)==set(fields) and all(base<=off<off+n<=size and ((d==1 and n==8) or (d==0 and n in (1,4))) for off,n,d in layout.values()),'unsupported ABI field')
    def snapshot(s):
        require(type(s) is Satrec and s.__sizeof__()==size,'diagnostic snapshot requires exact installed Satrec type')
        raw=ctypes.string_at(id(s),size);out={};public=0
        for k,(off,n,d) in layout.items():
            if d:val=struct.unpack_from('=d',raw,off)[0];require(math.isfinite(val),'nonfinite machine premise '+k)
            elif n==1:val=chr(raw[off])
            else:val=struct.unpack_from('=i',raw,off)[0]
            if hasattr(s,k):require(val==getattr(s,k),'public field ABI mismatch '+k);public+=1
            out[k]=val
        require(public>=15,'insufficient public ABI cross-checks')
        return out,public
    def enc(x):
        if type(x) in (str,bool) or x is None:return {'literal':x}
        if isinstance(x,(tuple,list)):return {'tuple':[enc(v) for v in x]}
        return [str(Q(x))]*2
    def iv(a,b):return [str(Q(a)),str(Q(b))]
    def absmax(v):return max(map(lambda x:abs(Q(x)),v))
    def ceil_sqrt_mm(q):
        q=Q(q)*10**12;u=-(-q.numerator//q.denominator);n=math.isqrt(u);return n+(n*n<u)
    # Source-bound wrapper expressions, not inferred from observed residuals.
    gw=inspect.getsource(core.gp_propagate);tw=inspect.getsource(core.TrafficPlan.sgp4)
    require('day=2440587.5+m.floor(t/86400); frac=(t%86400)/86400' in gw,'UTC source contract changed')
    require('t=((jd-2440587.5)+fr)*86400;z=t-self.traffic_window[0]' in tw,'TrafficPlan time source changed')
    match=re.search(r'double tsince\s*=\s*(.*?)\s*;',wrapper,re.S);require(match,'C++ time wrapper not found')
    cpp_time=' '.join(match.group(1).split()).replace('satrec.jdsatepochF','epoch_fraction').replace('satrec.jdsatepoch','epoch_day').replace('jd','day')
    require(cpp_time=='(day - epoch_day) * 1440.0 + (fr - epoch_fraction) * 1440.0','C++ time expression changed')
    require('(satrec.jdsatepoch + satrec.jdsatepochF) - 2433281.5' in vendor['extension/SGP4.cpp'].decode('latin-1'),'C++ initialization epoch expression changed')
    source+='''\ndef utc_minutes(t,day,epoch_day,epoch_fraction):\n    fr = (t%86400)/86400\n    return '''+cpp_time+'''\n\ndef utc_error(t,day,epoch_day,epoch_fraction):\n    machine=utc_minutes(t,day,epoch_day,epoch_fraction)\n    exact=(day-epoch_day)*1440.0+((t%86400)/86400-epoch_fraction)*1440.0\n    return machine-exact\n\ndef day_quotient(t):\n    return t/86400\n\ndef epoch_machine(epoch_day,epoch_fraction):\n    return (epoch_day+epoch_fraction)-2433281.5\n\ndef epoch_error(epoch_day,epoch_fraction):\n    return epoch_machine(epoch_day,epoch_fraction)-((epoch_day+epoch_fraction)-2433281.5)\n\ndef raw_plan_z(t,day,start):\n    fr=(t%86400)/86400\n    return ((day-2440587.5)+fr)*86400-start\n\ndef plan_time_error(t,day,start):\n    return raw_plan_z(t,day,start)-(t-start)\n\ndef bridge_error(satrec,t,day,epoch_day,epoch_fraction,start,duration,b0,b1,b2,b3):\n    ts=utc_minutes(t,day,epoch_day,epoch_fraction)\n    good,r,v=cpp_sgp4(satrec,ts)\n    if good == False:\n        return unsupported_error_code()\n    rx,ry,rz=r\n    a0,a1,a2=b0\n    b0x,b1x,b2x=b1\n    c0,c1,c2=b2\n    d0,d1,d2=b3\n    s=(t-start)/duration\n'''
    # Identical exact C20 observable to R28; no independent orbital formula.
    for axis,args in [('x',('a0','b0x','c0','d0')),('y',('a1','b1x','c1','d1')),('z',('a2','b2x','c2','d2'))]:
        a,b,c,d=args;source+=f'    h{axis}={a}+s*(3*({b}-{a})+s*(3*(({c}-{b})-({b}-{a}))+s*((({d}-{c})-({c}-{b}))-(({c}-{b})-({b}-{a})))))\n'
    source+='    ex,ey,ez=rx-hx,ry-hy,rz-hz\n    return ex,ey,ez,ex**2+ey**2+ez**2\n'
    # Exact evaluation of stored SciPy power coefficients and their derivatives
    # at segment endpoints, used as premises for existing native C20 mapping.
    source+='''\ndef stored_endpoints(a,b,c,d,h):\n    return d,d+h*(c+h*(b+h*a)),c,c+h*(2*b+3*h*a)\n\ndef stored_speed(a,b,c,h):\n    return c+h*(2*b+3*h*a)\n'''
    compiled={};graphs=[];mode='BINARY64_REFERENCE_RECORD_INTERVAL'
    for entry in ('cpp_sgp4','utc_error','day_quotient','epoch_error','plan_time_error','bridge_error','stored_endpoints','stored_speed'):
        m='EXACT_REAL_RECORD_INTERVAL' if entry.startswith('stored_') else mode
        z=api.run_autonomous_research({'question':'Source-bound C++ propagation, frozen initialized state and actual UTC observable','program_graph_research':{'source':source,'entry':entry,'arithmetic':m}})
        require(z['compilation']['status']=='THEORY_EXECUTABLE_COMPILED',entry+' compilation');compiled[entry]=z['compilation'];g=z['representation']['program'];graphs.append({'entry':entry,'mode':m,'digest':z['representation']['digest'],'compiled_digest':z['compilation']['digest'],'static_open':g['open_semantics'],'runtime_open_calls':g['runtime_open_calls']})
    def run(entry,inputs,**kwargs):
        return api.execute_phi_compiled_theory(compiled=compiled[entry],runtime_request={'inputs':inputs,'constants':{},'resource_budget':100000,'precision_bits':100,**kwargs})
    def status(z):return {'status':z['status'],'reason':z['open_reason'],'digest':z['digest'],'actions':z['actions_used'],'last':z['last_program_point'],'output':z['output_enclosure']}
    def ok(z):return z['output_enclosure'] is not None
    # Read-only observation of existing source locals, not a propagation route.
    names='xmdf argpdf nodedf tempa tempe templ am nm em nodem argpm xlm mm sinim cosim ep xincp argpp nodep mp sinip cosip axnl aynl xl u eo1 sineo1 coseo1 ecose esine el2 pl rl rdotl rvdotl betal sinu cosu rso_su_raw sin2u cos2u temp1 temp2 mrt su xnode xinc mvt rvdot sinsu cossu snod cnod sini cosi xmx xmy ux uy uz vx vy vz vkmpersec'.split()
    if machine_composition:names.append('rso_z_product')
    def checkpoint_diagnostic(sat,rec,tt,stock):
        marker='    return True,(r_0,r_1,r_2),(v_0,v_1,v_2)'
        require(source.count(marker)==1,'native success return contract changed')
        traced=source.replace(marker,marker+',('+','.join(names)+')',1)
        if machine_composition:
            zmark='        r_2 = ((mrt*uz)*satrec.radiusearthkm)';require(traced.count(zmark)==1,'Z product marker')
            traced=traced.replace(zmark,'        rso_z_product = (mrt*uz)\n        r_2 = (rso_z_product*satrec.radiusearthkm)',1)
        raw_marker='        su = atan2(sinu,cosu)';require(traced.count(raw_marker)==1,'native atan2 observation marker')
        traced=traced.replace(raw_marker,raw_marker+'\n        rso_su_raw = su',1)
        z=api.run_autonomous_research({'question':'Expose source-bound success-path local observables for independent machine comparison','program_graph_research':{'source':traced,'entry':'cpp_sgp4','arithmetic':mode}})
        require(z['compilation']['status']=='THEORY_EXECUTABLE_COMPILED','diagnostic graph compilation')
        native=api.execute_phi_compiled_theory(compiled=z['compilation'],runtime_request={'inputs':{'satrec':rec,'tsince':enc(tt)},'constants':{},'resource_budget':100000,'precision_bits':100})
        require(native['output_enclosure'] is not None and native['output_enclosure'][0]=={'literal':True},'native success path unavailable')
        text=vendor['extension/SGP4.cpp'].decode('latin-1').replace('\r\n','\n');marker_cpp='//#include "debug7.cpp"\n\t\treturn true;'
        require(text.count(marker_cpp)==1,'C++ success return marker changed')
        raw_cpp='su = atan2(sinu, cosu);';require(text.count(raw_cpp)==1,'C++ atan2 observation marker');text=text.replace(raw_cpp,raw_cpp+' rso_su_raw=su;',1)
        if machine_composition:
            zmark='r[2] = (mrt * uz)* satrec.radiusearthkm;';require(text.count(zmark)==1,'C++ Z product marker')
            text=text.replace(zmark,'rso_z_product = mrt * uz; r[2] = rso_z_product * satrec.radiusearthkm;',1)
        text='#include <cstring>\nstatic thread_local double rso_su_raw, rso_z_product;\nstatic thread_local double rso_observables['+str(len(names))+'];\n'+text.replace(marker_cpp,'\n'.join('rso_observables[%d]=%s;'%(i,k) for i,k in enumerate(names))+'\n'+marker_cpp,1)
        text+='\nextern "C" int rso_probe(const void* bytes,double t,double* out){elsetrec a;std::memcpy(&a,bytes,sizeof(a));double r[3],v[3];if(!SGP4Funcs::sgp4(a,t,r,v))return 0;for(int i=0;i<3;i++){out[i]=r[i];out[3+i]=v[i];}std::memcpy(out+6,rso_observables,sizeof(rso_observables));return 1;}\n'
        with tempfile.TemporaryDirectory(prefix='rso_cpp_checkpoint_') as td:
            tmp=Path(td);(tmp/'SGP4.cpp').write_bytes(text.encode('latin-1'));(tmp/'SGP4.h').write_bytes(vendor['extension/SGP4.h'])
            flag='-dynamiclib' if sys.platform=='darwin' else '-shared';library=tmp/('probe.dylib' if sys.platform=='darwin' else 'probe.so')
            cmd=[cxx,'-std=c++11','-O3','-ffp-contract=off','-fPIC',flag,str(tmp/'SGP4.cpp'),'-o',str(library)]
            subprocess.run(cmd,check=True,capture_output=True)
            lib=ctypes.CDLL(str(library));probe=lib.rso_probe;probe.argtypes=[ctypes.c_void_p,ctypes.c_double,ctypes.POINTER(ctypes.c_double)];probe.restype=ctypes.c_int
            buf=(ctypes.c_double*(6+len(names)))();require(probe(id(sat)+base,tt,buf)==1,'C++ diagnostic propagation failed');actual=list(buf)
        # Direct dynamic libm observation using identical binary64 arguments.
        # On macOS find_library('m') can be None; process-global symbols are used.
        from ctypes.util import find_library
        libm_name=find_library('m');libm=ctypes.CDLL(libm_name)
        atan2=libm.atan2;atan2.argtypes=[ctypes.c_double,ctypes.c_double];atan2.restype=ctypes.c_double
        measured=dict(zip(names,actual[6:]));host_angle=atan2(measured['sinu'],measured['cosu'])
        boxes=native['output_enclosure'][3];require(len(boxes)==len(names),'checkpoint shape')
        def compare(name,box,x):
            a,b=map(Q,box);q=Q(x);return {'name':name,'reference':box,'cpp_hex':x.hex(),'difference_exact':str(q-a) if a==b else None,'contained':a<=q<=b,'singleton_equal':a==b==q}
        comparison=[compare(k,v,x) for k,v,x in zip(names,boxes,actual[6:])]
        final=[compare(k,v,x) for k,v,x in zip(('rx','ry','rz','vx','vy','vz'),native['output_enclosure'][1]+native['output_enclosure'][2],actual[:6])]
        # Native exact-real elementary enclosure, without providing target angle.
        # Midpoints of adjacent binary64 numbers are rational; strict inclusion
        # avoids any assumption about tie handling or the platform libm.
        exact=api.run_autonomous_research({'question':'Enclose the elementary atan2 of the measured binary64 operands in exact-real arithmetic','program_graph_research':{'source':'def observed_angle(y,x):\n    return atan2(y,x)\n','entry':'observed_angle','arithmetic':'EXACT_REAL_RECORD_INTERVAL'}})
        require(exact['compilation']['status']=='THEORY_EXECUTABLE_COMPILED','elementary graph compilation')
        real=api.execute_phi_compiled_theory(compiled=exact['compilation'],runtime_request={'inputs':{'y':enc(measured['sinu']),'x':enc(measured['cosu'])},'constants':{},'resource_budget':100000,'precision_bits':160})
        require(real['output_enclosure'] is not None,'elementary real enclosure')
        lo,hi=map(Q,real['output_enclosure']);rlo,rhi=map(Q,boxes[names.index('rso_su_raw')]);require(rlo==rhi,'non-singleton reference angle')
        def rounding_cell(x):
            q=Q(x);return (q+Q(math.nextafter(x,-math.inf)))/2,(q+Q(math.nextafter(x,math.inf)))/2
        a,b=rounding_cell(float(rlo));c,d=rounding_cell(host_angle)
        rounding={'exact_real_enclosure':real['output_enclosure'],'native_rounding_cell':list(map(str,(a,b))),'platform_rounding_cell':list(map(str,(c,d))),'strictly_inside_native_cell':a<lo<=hi<b,'disjoint_from_platform_cell':hi<c or lo>d,'native_digest':real['digest'],'precision_bits':160}
        return {'scope':'single point, independent source diagnostic; not stock library equivalence or continuous proof','source_sha256':sha(text.encode('latin-1')),'native_graph_digest':z['representation']['digest'],'native_execution_digest':native['digest'],'compiler_flags':cmd[1:5],'probe_matches_installed_all_six':all(Q(x)==Q(y) for x,y in zip(actual[:6],stock)),'checkpoints':comparison,'output':final,'mismatch_names':[x['name'] for x in comparison if not x['contained']],'real_rounding_observation':rounding,'platform_atan2':{'library':libm_name,'inputs_hex':[measured['sinu'].hex(),measured['cosu'].hex()],'output_hex':host_angle.hex(),'matches_probe':host_angle==measured['rso_su_raw'],'matches_native':compare('atan2',boxes[names.index('rso_su_raw')],host_angle)['contained']}}
    # R56: source-bound conditional platform error experiment. No external
    # numerical propagator or inferred platform accuracy is introduced.
    composition=None
    def compose_graph():
        import copy, collections
        require(type(libm_error_power) is int and -1074<=libm_error_power<=1023,
                'finite binary64 stress allocation (not a platform guarantee)')
        eps=Q(2)**libm_error_power
        tree=ast.parse(source)
        roots={'cpp_sgp4','cpp_dpper','cpp_dspace'}
        math_names={'sin':1,'cos':1,'atan2':2,'sqrt':1,'pow':2}
        defs=[copy.deepcopy(n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in roots]
        require({n.name for n in defs}==roots,'source root set changed')
        counts=collections.Counter()
        class Perturb(ast.NodeTransformer):
            def visit_FunctionDef(self,n):
                n.name='pert_'+n.name;return self.generic_visit(n)
            def visit_Call(self,n):
                self.generic_visit(n)
                if isinstance(n.func,ast.Name):
                    name=n.func.id
                    if name in roots:n.func.id='pert_'+name
                    elif name in math_names:
                        require(len(n.args)==math_names[name] and not n.keywords,'unexpected libm arity')
                        counts[name]+=1;n.func.id='residual_'+name
                return n
        transformed=[Perturb().visit(n) for n in defs]
        # Original expressions/branches retained. The only substitution is
        # elementary function result + an explicit bounded residual. Each
        # interval use encloses every allowed residual, not one fitted value.
        suffix='\n'+ast.unparse(ast.fix_missing_locations(ast.Module(body=transformed,type_ignores=[])))+'\n'
        for name,arity in sorted(math_names.items()):
            args=','.join('xy'[:arity]);suffix+=f'def residual_{name}({args}):\n    return {name}({args})+delta_{name}\n\n'
        pair='def paired_machine_error(rec_ref,rec_pert,t,day,epoch_day,epoch_fraction):\n    ts=utc_minutes(t,day,epoch_day,epoch_fraction)\n    ok0,r0,v0=cpp_sgp4(rec_ref,ts)\n    ok1,r1,v1=pert_cpp_sgp4(rec_pert,ts)\n    if ok0 == False or ok1 == False:\n        return unsupported_error_code()\n    x0,y0,z0=r0\n    x1,y1,z1=r1\n    a0,b0,c0=v0\n    a1,b1,c1=v1\n    dx,dy,dz=x1-x0,y1-y0,z1-z0\n    da,db,dc=a1-a0,b1-b0,c1-c0\n    return (dx,dy,dz),(da,db,dc),dx**2+dy**2+dz**2,da**2+db**2+dc**2,r0,r1,v0,v1\n'
        # Recover the argument domain of the localized atan2 call without
        # prescribing a target angle or copying the point observation.
        marker='    return True,(r_0,r_1,r_2),(v_0,v_1,v_2)'
        require(source.count(marker)==1,'atan2 argument return marker')
        arg_source=source.replace(marker,marker+', (sinu,cosu)',1)
        arg_source+='\ndef angle_domain(rec,t,day,epoch_day,epoch_fraction):\n    ts=utc_minutes(t,day,epoch_day,epoch_fraction)\n    good,r,v,args=cpp_sgp4(rec,ts)\n    if good == False:\n        return unsupported_error_code()\n    return args\n'
        # Domain observer for every elementary call site in the near-earth
        # root. The Kepler loop has its own source-derived finite slot count;
        # inactive slots have seen=0, conditional slots conservatively include
        # the initial zero. Deep-space functions remain uninstrumented here.
        observed=copy.deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='cpp_sgp4'))
        loops=[n for n in ast.walk(observed) if isinstance(n,ast.While)]
        require(len(loops)==1 and any(isinstance(n,ast.Compare) and isinstance(n.left,ast.Name) and n.left.id=='ktr' and isinstance(n.ops[0],ast.LtE) and isinstance(n.comparators[0],ast.Constant) and n.comparators[0].value==10 for n in ast.walk(loops[0].test)), 'Kepler observer loop contract changed')
        require(not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in math_names for b in ast.walk(observed) if isinstance(b,(ast.If,ast.While)) for n in ast.walk(b.test)), 'domain observer would mutate a predicate')
        observers=[];observation_fields={}
        class Observe(ast.NodeTransformer):
            inside_loop=False
            def visit_While(self,n):
                require(not self.inside_loop,'nested observation loop');self.inside_loop=True
                out=self.generic_visit(n);self.inside_loop=False;return out
            def visit_Call(self,n):
                self.generic_visit(n)
                if not isinstance(n.func,ast.Name) or n.func.id not in math_names:return n
                name=n.func.id;arity=math_names[name];idx=len(observers);key=f'obs{idx}'
                args=list('xy'[:arity]);slots=list(range(1,11)) if self.inside_loop else [0]
                observers.append({'id':key,'function':name,'source_line':n.lineno,'source_expression':ast.unparse(n),'slots':slots})
                n.func.id='observe_'+key;n.args.append(ast.Name(id='obs',ctx=ast.Load()))
                if self.inside_loop:n.args.append(ast.Name(id='ktr',ctx=ast.Load()))
                for slot in slots:
                    prefix=f'{key}_{slot}';observation_fields[prefix+'_seen']=iv(0,0)
                    for arg in args:observation_fields[prefix+'_'+arg]=iv(0,0)
                return n
        observed=Observe().visit(observed);observed.name='observed_cpp_sgp4';observed.args.args.append(ast.arg(arg='obs'))
        obs_source=source+'\n'+ast.unparse(ast.fix_missing_locations(observed))+'\n'
        for item in observers:
            key=item['id'];name=item['function'];args=list('xy'[:math_names[name]]);loop=item['slots']!=[0]
            obs_source+='\ndef observe_'+key+'('+','.join(args+['obs']+(['ktr'] if loop else []))+'):\n'
            for slot in item['slots']:
                prefix=f'{key}_{slot}';pad='    '
                if loop:obs_source+=f'    if ktr == {slot}:\n';pad='        '
                obs_source+=pad+f'obs.{prefix}_seen = 1\n'
                for arg in args:obs_source+=pad+f'obs.{prefix}_{arg} = {arg}\n'
            obs_source+='    return '+name+'('+','.join(args)+')+delta_'+name+'\n'
        obs_source+='\ndef elementary_domains(rec,obs,t,day,epoch_day,epoch_fraction):\n    ts=utc_minutes(t,day,epoch_day,epoch_fraction)\n    good,r,v=observed_cpp_sgp4(rec,ts,obs)\n    if good == False:\n        return unsupported_error_code()\n    return good,r,v\n'
        artifacts={}
        for entry,src in [('paired_machine_error',source+suffix+pair),('angle_domain',arg_source),('elementary_domains',obs_source)]:
            z=api.run_autonomous_research({'question':'Source-bound conditional elementary-function perturbation and shared-axis composition; no target residual supplied','program_graph_research':{'source':src,'entry':entry,'arithmetic':mode}})
            require(z['compilation']['status']=='THEORY_EXECUTABLE_COMPILED',entry+' compilation')
            compiled[entry]=z['compilation'];artifacts[entry]={'graph':z['representation']['digest'],'compilation':z['compilation']['digest'],'source_sha256':sha(src.encode())}
        return eps,dict(sorted(counts.items())),artifacts,observers,observation_fields
    if machine_composition:
        eps,sites,artifacts,observers,observation_fields=compose_graph()
        composition={'status':'OPEN_CONDITIONAL_COMPOSITION','assumed_absolute_residual':str(eps),'source_static_call_sites':sites,'artifacts':artifacts,'near_root_observer_sites':observers,'cases':[],
            'claim_boundary':{'residual_is_hypothesis_not_measured_bound':True,'exact_source_reference_only':True,'actual_libm_domain_error_proved':False,'stock_cpp_continuous_certified':False,'operational_exclusion_authorized':False}}
    def composition_case(rec,ep,start,stop,day,l1,l2):
        # The real outer entry computes differences exactly; the two nested
        # graphs retain Atlas's native binary64 operation semantics.
        import copy
        constants={f'delta_{k}':iv(-eps,eps) for k in ('sin','cos','atan2','sqrt','pow')}
        zero={k:iv(0,0) for k in constants}
        def pair(a,b,c):
            return run('paired_machine_error',{'rec_ref':copy.deepcopy(rec),'rec_pert':copy.deepcopy(rec),'t':iv(a,b),'day':enc(day),**ep},constants=c,time_axis='t',real_observable_entry=True)
        a0=pair(start,start,zero)
        require(ok(a0) and all(Q(x)==0 for box in a0['output_enclosure'][:2] for xy in box for x in xy),'zero residual singleton identity')
        point=pair(stop,stop,constants)
        sampled=None
        if ok(point):
            actual,_=core.gp_propagate(Satrec.twoline2rv(l1,l2,WGS72),stop,check_age=False)
            sampled=all(Q(a)<=Q(x)<=Q(b) for (a,b),x in zip(point['output_enclosure'][5],actual))
        parts=[];maxr=Q(0);maxv=Q(0);covered=True;domains=[];observed_parts=[]
        for i in range(pieces):
            a=Q(start)+(Q(stop)-Q(start))*i/pieces;b=Q(start)+(Q(stop)-Q(start))*(i+1)/pieces
            z=pair(a,b,constants)
            d=run('angle_domain',{'rec':rec,'t':iv(a,b),'day':enc(day),**ep},time_axis='t',real_observable_entry=True)
            good=ok(z) and all(z['state_enclosure'][k]['record']['error']==['0','0'] for k in ('rec_ref','rec_pert'))
            covered &= good
            if good:
                maxr=max(maxr,Q(z['output_enclosure'][2][1]));maxv=max(maxv,Q(z['output_enclosure'][3][1]))
            if ok(d):domains.append(d['output_enclosure'])
            item={'time_unix':iv(a,b),'pair':status(z),'atan2_argument_domain':status(d),'success_paths_covered':good}
            if rec['record']['method']=={'literal':'n'}:
                o=run('elementary_domains',{'rec':rec,'obs':{'record':observation_fields},'t':iv(a,b),'day':enc(day),**ep},constants=constants,time_axis='t',real_observable_entry=True)
                og=ok(o) and o['state_enclosure']['rec']['record']['error']==['0','0']
                # Verify output equivalence of the two independently compiled
                # perturbed graphs by equality of the interval results. Observer
                # is not used to authorize the conditional bound if it fails.
                same=og and good and o['output_enclosure'][1]==z['output_enclosure'][5] and o['output_enclosure'][2]==z['output_enclosure'][7]
                item['elementary_domains']={**status(o),'same_perturbed_output_enclosure':same}
                if same:observed_parts.append(o['state_enclosure']['obs']['record'])
            parts.append(item)
            print('R56 composition',i+1,'/',pieces,'covered',good,'domain',ok(d),file=sys.stderr,flush=True)
        domain=[iv(min(Q(z[j][0]) for z in domains),max(Q(z[j][1]) for z in domains)) for j in range(2)] if len(domains)==pieces else None
        site_domains=[]
        if len(observed_parts)==pieces:
            for item in observers:
                for slot in item['slots']:
                    prefix=f"{item['id']}_{slot}";active=[o for o in observed_parts if Q(o[prefix+'_seen'][1])>0]
                    if not active:continue
                    args=[iv(min(Q(o[prefix+'_'+arg][0]) for o in active),max(Q(o[prefix+'_'+arg][1]) for o in active)) for arg in 'xy'[:{'sin':1,'cos':1,'atan2':2,'sqrt':1,'pow':2}[item['function']]]]
                    site_domains.append({'site':item['id'],'function':item['function'],'slot':slot,'arguments':args,'potentially_inactive_in_some_paths':any(Q(o[prefix+'_seen'][0])==0 for o in active)})
        return {'coverage_complete':covered,'parts':parts,'near_root_argument_domains_complete':len(observed_parts)==pieces,'near_root_argument_domains':site_domains,'position_squared_upper_km2' :str(maxr) if covered else None,'velocity_squared_upper_km2_s2':str(maxv) if covered else None,
            'position_upper_mm':ceil_sqrt_mm(maxr) if covered else None,'velocity_upper_mm_s':ceil_sqrt_mm(maxv) if covered else None,'reference_atan2_arguments':domain,'zero_residual_point':status(a0),'perturbed_endpoint':status(point),'stock_endpoint_position_contained_diagnostic':sampled}
    def pairs(raw):
        a=raw.decode('ascii').splitlines();return [(s[:69],a[i+1][:69]) for i,s in enumerate(a) if s.startswith('1 ')]
    stations=(ROOT/('data/stations_current.tle' if current else 'data/stations.tle')).read_bytes();sp=pairs(stations);ref=pairs(vendor['sgp4/SGP4-VER.TLE']);iss_pair=next((x,y) for x,y in sp if x.startswith('1 25544'))
    start=core.gp_epoch(Satrec.twoline2rv(*iss_pair,WGS72));stop=start+60.;day=2440587.5+math.floor(start/86400);dur=Q(stop)-Q(start);require(dur==60)
    time_inputs={'t':iv(start,stop),'day':enc(day),'start':enc(start)}
    day_proof=run('day_quotient',{'t':iv(start,stop)});require(ok(day_proof));qlo,qhi=map(Q,day_proof['output_enclosure']);require(day-2440587.5<=qlo<=qhi<day-2440587.5+1,'day branch not covered')
    ztime=run('plan_time_error',time_inputs,time_axis='t',real_observable_entry=True);require(ok(ztime));zerr=absmax(ztime['output_enclosure']);require(zerr<Q(1,100000),'TrafficPlan temporal error outside accepted endpoint tolerance')
    controls=core._traffic_continuous_replay(api,seal);matrix=[[Q(x) for x in row] for row in controls['matrix']]
    cases=[('vendor',l1,l2) for l1,l2 in ref] if reference_cases else []
    cases += [('station',l1,l2) for l1,l2 in sp if reference_cases or l1.startswith('1 25544')]
    if only_station is not None:cases=[(g,l1,l2) for g,l1,l2 in cases if g=='station' and l1[2:7].strip()==str(only_station)]
    rows=[];certs=[];plans={};point_counts={'attempted':0,'valid_cpp':0,'native_success':0,'all_six_contained':0,'all_six_singleton_equal':0,'cpp_invalid':0,'open_or_mismatch':0}
    for group,l1,l2 in cases:
        sat=Satrec.twoline2rv(l1,l2,WGS72);row={'group':group,'tle':[l1,l2],'id':str(sat.satnum),'method':sat.method,'points':[]}
        try:raw,public=snapshot(sat)
        except (ValueError,AssertionError) as e:row['snapshot_open']=str(e);rows.append(row);continue
        row['public_fields_crosschecked']=public;row['irez']=raw['irez'];row['isimp']=raw['isimp'];rec={'record':{k:enc(v) for k,v in raw.items()}};row['initialized_record']=rec
        ep={'epoch_day':enc(sat.jdsatepoch),'epoch_fraction':enc(sat.jdsatepochF)}
        epoch=run('epoch_error',ep,real_observable_entry=True);row['epoch_formula_difference_days']=status(epoch)
        times=(0.,1.,720.) if sat.method=='d' else (0.,1.)
        for tt in times:
            fresh=Satrec.twoline2rv(l1,l2,WGS72);e,r,v=fresh.sgp4_tsince(tt);point_counts['attempted']+=1
            rowp={'minutes':tt,'cpp_code':e};row['points'].append(rowp)
            if e or not all(math.isfinite(x) for x in (*r,*v)):point_counts['cpp_invalid']+=1;continue
            point_counts['valid_cpp']+=1
            zz=run('cpp_sgp4',{'satrec':rec,'tsince':enc(tt)});rowp['native']=status(zz)
            yes=ok(zz) and zz['output_enclosure'][0]=={'literal':True}
            if yes:
                point_counts['native_success']+=1;boxes=zz['output_enclosure'][1]+zz['output_enclosure'][2];vals=(*r,*v)
                contained=all(Q(a)<=Q(x)<=Q(b) for (a,b),x in zip(boxes,vals));single=all(Q(a)==Q(b)==Q(x) for (a,b),x in zip(boxes,vals))
                point_counts['all_six_contained']+=contained;point_counts['all_six_singleton_equal']+=single;rowp.update({'contained':contained,'singleton_equal':single,'actual_cpp':[list(map(str,map(Q,r))),list(map(str,map(Q,v)))]})
            else:contained=False
            point_counts['open_or_mismatch']+=not contained
            if point_diagnostics and yes and sat.method=='n' and not contained:
                try:rowp['checkpoint_diagnostic']=checkpoint_diagnostic(sat,rec,tt,vals)
                except (OSError,ValueError,AssertionError,AttributeError,RuntimeError,subprocess.CalledProcessError) as e:rowp['checkpoint_diagnostic']={'status':'OPEN_DIAGNOSTIC','detail':str(e)}
        if group=='station':
            if composition is not None:
                cc=composition_case(rec,ep,start,stop,day,l1,l2);cc['id']=str(sat.satnum);composition['cases'].append(cc)
            # Fresh initialized record for each evaluation: no assumption about
            # equality of arbitrary mutable resonance histories.
            try:
                s0=Satrec.twoline2rv(l1,l2,WGS72);s1=Satrec.twoline2rv(l1,l2,WGS72)
                p0,v0=core.gp_propagate(s0,start,check_age=False);p1,v1=core.gp_propagate(s1,stop,check_age=False)
                plan=core.TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':[[start,*p0,*v0],[stop,*p1,*v1]]})
            except (ValueError,ArithmeticError) as e:row['continuous_open']=str(e);rows.append(row);continue
            pts=core._traffic_controls(plan,matrix)[0][2];base_inputs={'satrec':rec,'day':enc(day),**ep,'start':enc(start),'duration':enc(dur),**{f'b{i}':enc(b) for i,b in enumerate(pts)}}
            te=run('utc_error',{'t':iv(start,stop),'day':enc(day),**ep},time_axis='t',real_observable_entry=True)
            parts=[];refinement_attempts=[];max2=Q(0);covered=ok(te)
            queue=[(Q(start)+dur*i/pieces,Q(start)+dur*(i+1)/pieces) for i in range(pieces)]
            remaining=4*pieces # finite allocation of refinements, not mathematical limit
            while queue:
                a,b=queue.pop(0)
                z=run('bridge_error',{**base_inputs,'t':iv(a,b)},time_axis='t',real_observable_entry=True)
                item={'time_unix':iv(a,b),**status(z)}
                good=ok(z) and z['state_enclosure']['satrec']['record']['error']==['0','0']
                if good:max2=max(max2,Q(z['output_enclosure'][-1][-1]));parts.append(item)
                elif remaining and b>a:
                    remaining-=1;refinement_attempts.append(item);mid=(a+b)/2;queue[0:0]=[(a,mid),(mid,b)]
                else:covered=False;parts.append(item)
            # Stored PPoly coefficients are binary64 values; compare their exact
            # mathematical polynomial to exact C20, including construction
            # rounding, using endpoint constraints and the native C20 mapping.
            store=[];slopes=[];coeff_error=[]
            for j in range(3):
                a,b,c,d=map(lambda x:Q(float(x)),plan.interp.c[:,0,j]);inp={k:enc(x) for k,x in zip('abcd',(a,b,c,d))}
                z=run('stored_endpoints',{**inp,'h':enc(dur)});require(ok(z))
                # Non-dyadic internal precision may give interval endpoints.
                vals=z['output_enclosure'];bounds=[(Q(x),Q(y)) for x,y in vals];bounds[2:]=[(dur*x,dur*y) for x,y in bounds[2:]]
                controls_box=[]
                for rr in matrix:
                    lo=sum(min(k*x,k*y) for k,(x,y) in zip(rr,bounds));hi=sum(max(k*x,k*y) for k,(x,y) in zip(rr,bounds));controls_box.append((lo,hi))
                emax=max(max(abs(x-pts[i][j]),abs(y-pts[i][j])) for i,(x,y) in enumerate(controls_box));coeff_error.append(emax)
                ss=run('stored_speed',{k:enc(x) for k,x in zip('abc',(a,b,c))}|{'h':iv(0,dur)});require(ok(ss));slopes.append(absmax(ss['output_enclosure']))
                store.append({'coefficients':list(map(str,(a,b,c,d))),'endpoints':status(z),'speed':status(ss),'control_error_upper_km':str(emax)})
            # Independent exact polynomial sample comparisons are diagnostics.
            observed=Q(0);interp_observed=Q(0);times_match=True
            for i in range(33):
                tt=float(Q(start)+dur*i/32);u=(Q(tt)-Q(start))/dur;w=1-u;weights=(w**3,3*u*w**2,3*u*u*w,u**3)
                h=tuple(sum(a*b[j] for a,b in zip(weights,pts)) for j in range(3));ss=Satrec.twoline2rv(l1,l2,WGS72)
                try:r,v=core.gp_propagate(ss,tt,check_age=False);hp,_=core.gp_propagate(plan,tt,check_age=False)
                except ValueError:times_match=False;continue
                direct=(day-sat.jdsatepoch)*1440.0+((tt%86400)/86400-sat.jdsatepochF)*1440.0;times_match &= ss.t==direct
                observed=max(observed,sum((Q(r[j])-h[j])**2 for j in range(3)));interp_observed=max(interp_observed,sum((Q(hp[j])-h[j])**2 for j in range(3)))
            eps=ceil_sqrt_mm(max2) if covered else None
            c={'id':str(sat.satnum),'coverage_complete':covered,'parts':parts,'refinement_attempts':refinement_attempts,'refinement_budget':4*pieces,'epsilon_reference_mm':eps,'squared_bound_km2':str(max2) if covered else None,'time_error_minutes':status(te),'controls':[[str(x) for x in p] for p in pts],'stored_polynomial':store,'stored_coeff_squared_error_km2':str(sum(x*x for x in coeff_error)),'stored_speed_squared_km2_s2':str(sum(x*x for x in slopes)),'plan_time_error_seconds':str(zerr),'finite_cpp_max_squared_error_km2':str(observed),'finite_scipy_max_squared_error_km2':str(interp_observed),'finite_cpp_wrapper_time_equal':times_match,'stock_cpp_continuous_certified':False,'operational_exclusion_authorized':False}
            certs.append(c)
            if covered:plans[str(sat.satnum)]=(pts,Q(eps,10**6))
        rows.append(row);print('R29',group,row['id'],row['method'],[(x['minutes'],x.get('contained'),x.get('singleton_equal')) for x in row['points']],('epsilon_mm='+str(certs[-1]['epsilon_reference_mm']) if group=='station' and certs and certs[-1]['id']==row['id'] else ''),file=sys.stderr,flush=True)
    # Native C20 continuous lower bounds, inflated by the proved *reference*
    # errors. This is a hypothetical source-model result, NEVER a stock C++
    # screening authorization; no operational catalog is changed.
    conditional_pairs=[]
    if '25544' in plans:
        p,e0=plans['25544']
        for row in [r for r in rows if r['group']=='station' and r['id']!='25544']:
            n=row['id'];rr={'id':n,'status':'RETAINED_UNCERTIFIED_STOCK_CPP'}
            if n in plans:
                q,e1=plans[n];rel=[tuple(a-b for a,b in zip(x,y)) for x,y in zip(p,q)];gaps=[max(Q(0),min(ax),-max(ax)) for ax in zip(*rel)];lower=sum(g*g for g in gaps);gate=Q(10)+e0+e1
                rr.update({'reference_only_lower_squared_km2':str(lower),'reference_only_inflated_gate_km':str(gate),'reference_only_exclusion':lower>gate*gate})
            conditional_pairs.append(rr)
    binary=Path(cpp.__file__);disassembly=None
    if shutil.which('objdump'):
        try:
            dump=subprocess.check_output(['objdump','-d','-C',str(binary)],text=True,stderr=subprocess.DEVNULL)
            mark=re.search(r'^.*<Satrec_sgp4\(_object\*, _object\*\)>:\n(.*?)(?=\n\s*\n)',dump,re.M|re.S)
            if mark:
                body=mark.group(1).split('SGP4Funcs::sgp4(')[0];disassembly={'before_propagation_sha256':sha(body.encode()),'scalar_arithmetic_mnemonics':re.findall(r'\b(?:v?subsd|v?mulsd|v?addsd|vfmadd\w*)\b',body)}
        except (OSError,subprocess.SubprocessError):pass
    obs=['E','x']+[f'c{i}' for i in range(4)]+[f'ep{i}' for i in range(4)]+[f'ea{i}' for i in range(4)]+[f'ez{i}' for i in range(1,4)]
    hidden=['r0','z0','R0','Z0']+['r'+str(i) for i in range(1,5)]+['R'+str(i) for i in range(1,5)]+['z'+str(i) for i in range(1,4)]+['Z'+str(i) for i in range(1,4)]+['p'+str(i) for i in range(4)]
    eq=['r0','z0-1','R0','Z0-1']
    for i in range(4):
     eq += [f'r{i+1}-r{i}-c{i}*z{i}',f'p{i}-c{i}*Z{i}-ep{i}',f'R{i+1}-R{i}-p{i}-ea{i}']
     if i<3:eq +=[f'z{i+1}-z{i}*x',f'Z{i+1}-Z{i}*x-ez{i+1}']
    eq+=['E-R4+r4'];m={'equations':eq,'hidden_variables':hidden,'observable_variables':obs,'nonzero_assumptions':[]}
    z=api.run_universal_dynamics_research(question='Find dependent arithmetic residual of the degree-three dx=0 power-basis evaluation from exact and perturbed source recurrence',specification={'kind':'exact_symbolic_algebraic','algebraic_model':m},research_budget=16,persist=False)
    c=z['exact_derivation'];v=api.verify_exact_symbolic_laws(c)
    require(v['verified'],'PPoly source recurrence native replay')
    ppoly_receipt={'premises':m,'certificate':c,'replay':v}
    if composition is not None:
        # Read both source products, introduce their actual rounding residues
        # as coordinates, and ask native elimination for the dependence. No
        # expanded target law or selected final coefficient is supplied.
        require('uz = (sini*sinsu)' in source and 'r_2 = ((mrt*uz)*satrec.radiusearthkm)' in source,'Z source recurrence changed')
        model={'equations':['u-i*s-e0','p-m*u-e1','z-R*p-e2','U-(i+di)*(s+ds)-e0-d0','P-(m+dm)*U-e1-d1','Z-R*P-e2-d2','D-Z+z'],
            'hidden_variables':['u','p','z','U','P','Z','e1','e2'],
            'observable_variables':['D','R','m','i','s','dm','di','ds','e0','d0','d1','d2'],'nonzero_assumptions':[]}
        law=api.run_universal_dynamics_research(question='Eliminate intermediate machine products and recover the dependent Z residual from the two source recurrences',specification={'kind':'exact_symbolic_algebraic','algebraic_model':model},research_budget=16,persist=False)
        cert=law['exact_derivation'];replay=api.verify_exact_symbolic_laws(cert)
        require(replay['verified'] and cert['derived_relations'],'native Z dependent residual replay')
        observations=[]
        for row in rows:
            for point in row['points']:
                diag=point.get('checkpoint_diagnostic',{})
                if not diag.get('probe_matches_installed_all_six'):continue
                ck={a['name']:a for a in diag['checkpoints']+diag['output']}
                if not all(k in ck and Q(ck[k]['reference'][0])==Q(ck[k]['reference'][1]) for k in ('mrt','sini','sinsu','uz','rso_z_product','rz')):continue
                def values(which):
                    def x(k):return Q(ck[k]['reference'][0]) if which==0 else Q(float.fromhex(ck[k]['cpp_hex']))
                    r=Q(row['initialized_record']['record']['radiusearthkm'][0]);m,i,s,u,p,z=map(x,('mrt','sini','sinsu','uz','rso_z_product','rz'))
                    return {'R':r,'m':m,'i':i,'s':s,'z':z,'e0':u-i*s,'e1':p-m*u,'e2':z-r*p}
                a,b=values(0),values(1);inp={'D':b['z']-a['z'],'R':a['R'],'m':a['m'],'i':a['i'],'s':a['s'],'e0':a['e0'],**{k:b[v]-a[v] for k,v in [('dm','m'),('di','i'),('ds','s'),('d0','e0'),('d1','e1'),('d2','e2')]}}
                # Execute the returned relation itself in the native interval
                # runtime. Exact observed products are inputs, not fit targets.
                names2=model['observable_variables'];exprs=[v['relation_zero'] for v in cert['derived_relations']]
                lawsource='def z_residual('+','.join(names2)+'):\n    return ('+','.join('('+e+')' for e in exprs)+',)\n'
                zz=api.run_autonomous_research({'question':'Evaluate independently observed exact source residual coordinates in native discovered relation','program_graph_research':{'source':lawsource,'entry':'z_residual','arithmetic':'EXACT_REAL_RECORD_INTERVAL'}})
                require(zz['compilation']['status']=='THEORY_EXECUTABLE_COMPILED','native residual relation executable')
                result=api.execute_phi_compiled_theory(compiled=zz['compilation'],runtime_request={'inputs':{k:enc(v) for k,v in inp.items()},'constants':{},'resource_budget':100000,'precision_bits':256})
                require(ok(result) and all(Q(x)==0 for xy in result['output_enclosure'] for x in xy),'exact observed Z residual failed')
                observations.append({'id':row['id'],'minutes':point['minutes'],'inputs':{k:str(v) for k,v in inp.items()},'native_replay':status(result)})
        composition['dependent_z_relation']={'premises':model,'certificate':cert,'replay':replay,'point_observations':observations}
        if composition['cases'] and all(c['coverage_complete'] for c in composition['cases']):composition['status']='PASS_SCOPED_CONDITIONAL_COMPOSITION'
        if composition_commit:
            require(composition['status']=='PASS_SCOPED_CONDITIONAL_COMPOSITION','conditional coverage incomplete; no commit')
            persisted=api.run_universal_dynamics_research(question=law['question'],specification={'kind':'exact_symbolic_algebraic','algebraic_model':model},research_budget=16,persist=True)
            require(persisted['research_receipt']['exact_derivation']['digest']==cert['digest'],'persisted derivation changed')
            composition['dependent_z_relation']['knowledge_commit']=persisted['knowledge_commit']

    return {'status':'PASS_SCOPED_CPP_SOURCE_BRIDGE' if certs and all(c['coverage_complete'] for c in certs) else 'OPEN_CPP_SOURCE_BRIDGE','machine_composition':composition,'vendor_sha256':{k:sha(v) for k,v in vendor.items()},'source_graph_sha256':sha(source.encode()),'source_graph':source,'frontend':frontend,'abi':{'size':size,'record_offset':base,'field_layout':layout,'reader_source':abi},'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'scipy':scipy.__version__,'cpp_binary_sha256':sha(binary.read_bytes()),'scipy_ppoly_binary_sha256':sha(Path(ppoly.__file__).read_bytes()),'clang':subprocess.check_output([clang,'--version'],text=True).splitlines()[0],'cxx':subprocess.check_output([cxx,'--version'],text=True).splitlines()[0],'wrapper_machine_diagnostic':disassembly},'core_time_source':gw,'core_plan_time_source':tw,'station_sha256':sha(stations),'native_c20_matrix':controls['matrix'],'native_c20_receipt':controls['replay']['digest'],'graphs':graphs,'common_interval_unix':iv(start,stop),'day_quotient':status(day_proof),'plan_time_error':status(ztime),'point_counts':point_counts,'cases':rows,'continuous_certificates':certs,'conditional_pairs':conditional_pairs,'ppoly_source_roundoff_relation':ppoly_receipt,'claim_boundary':{'fresh_frozen_initialized_records_only':True,'source_translation_and_reference_arithmetic_only':True,'platform_libm_equivalence':False,'compiled_scipy_evaluation_roundoff_certified':False,'raw_tle_parser_proved':False,'arbitrary_resonance_history_proved':False,'stock_cpp_continuous_certified':False,'operational_exclusion_authorized':False,'scientific_readiness':False}}


def sgp4_interval_study(*,pieces=16,reference_cases=True):
    """One native source-bound qualification: frozen TLE premises, exact residual.

    This is not a flight/operational exclusion certificate.  The binary64
    reference uses correctly rounded elementary functions; equivalence to the
    deployed C++/libm and the TLE parser is not established by this study.
    """
    import os,inspect,tarfile
    from fractions import Fraction as Q
    import sgp4,sgp4.propagation as prop,sgp4.earth_gravity as gravity
    from sgp4.model import Satrec as PySat
    from sgp4.api import Satrec as CSat,WGS72
    if type(pieces) is not int or pieces<1:raise ValueError('positive finite subdivision allocation')
    require(sgp4.__version__=='2.25','SGP4 2.25 required')
    root,_=core.atlas_location();require(core.atlas_readiness()['status']=='INPUT_READY')
    sys.path.insert(0,str(root));os.environ.setdefault('PHI_STATE_DIR',str(root.parent/'research_state'))
    from evaluation.change_authority import verify_release
    from source.organs.orchestration.api import LawSpaceAPI
    from evaluation.theory_compiler_qualification import run_record_program_qualification
    seal=verify_release(root);require(seal['status']=='PASS_SIGNED_RELEASE')
    qual=run_record_program_qualification(root);require(qual['status']=='PASS_RECORD_PROGRAM_QUALIFICATION',qual['status'])
    api=LawSpaceAPI(root)
    with tarfile.open(ROOT/'sources/sgp4-2.25.tar.gz','r:gz') as arc:
        vendor=arc.extractfile('sgp4-2.25/sgp4/propagation.py').read()
        reference=arc.extractfile('sgp4-2.25/sgp4/SGP4-VER.TLE').read()
    require(vendor==Path(prop.__file__).read_bytes(),'installed Python source differs from official frozen source')
    # The observable is defined, not solved externally.  The existing C20
    # native endpoint-to-Bernstein mapping supplies the four controls. This
    # stable polynomial evaluation is independently checked below.
    wrapper='''\n\ndef cubic_coordinate(s,a,b,c,d):
    p=b-a
    q=c-b
    r=d-c
    return a+s*(3*p+s*(3*(q-p)+s*((r-q)-(q-p))))

def error_graph(satrec,tsince,whichconst,start,duration,b0,b1,b2,b3):
    r,v=sgp4(satrec,tsince,whichconst)
    rx,ry,rz=r
    a0,a1,a2=b0
    b0x,b1x,b2x=b1
    c0,c1,c2=b2
    d0,d1,d2=b3
    s=(tsince-start)/duration
    hx=cubic_coordinate(s,a0,b0x,c0,d0)
    hy=cubic_coordinate(s,a1,b1x,c1,d1)
    hz=cubic_coordinate(s,a2,b2x,c2,d2)
    ex,ey,ez=rx-hx,ry-hy,rz-hz
    return ex,ey,ez,ex**2+ey**2+ez**2
'''
    # The exact observable entry in the reference mode must not call a local
    # machine helper for polynomial evaluation. Inline the same source premise.
    wrapper=wrapper[wrapper.index('\n\ndef error_graph'):]
    for axis,args in [('x',('a0','b0x','c0','d0')),('y',('a1','b1x','c1','d1')),('z',('a2','b2x','c2','d2'))]:
        a,b,c,d=args
        wrapper=wrapper.replace('h'+axis+'=cubic_coordinate(s,'+','.join(args)+')',f'h{axis}={a}+s*(3*({b}-{a})+s*(3*(({c}-{b})-({b}-{a}))+s*((({d}-{c})-({c}-{b}))-(({c}-{b})-({b}-{a})))))')
    source=vendor.decode()+wrapper
    controls=core._traffic_continuous_replay(api,seal)
    matrix=[[Q(x) for x in row] for row in controls['matrix']]
    def box(x):return [str(Q(x))]*2
    def encode(v):
        if type(v) in (float,int) or isinstance(v,Q):return box(v)
        if type(v) in (str,bool) or v is None:return {'literal':v}
        if isinstance(v,tuple):return {'tuple':[encode(x) for x in v]}
        raise ValueError('unsupported explicit premise type')
    constants={n:encode(getattr(prop,n)) for n in ('pi','twopi','deg2rad','true')}
    modes=('EXACT_REAL_RECORD_INTERVAL','BINARY64_REFERENCE_RECORD_INTERVAL')
    compiled={};graphs=[]
    for mode in modes:
        for entry in ('sgp4init','sgp4','error_graph'):
            out=api.run_autonomous_research({'question':'Source-bound SGP4 initialization, propagation and direct interpolation residual',
                     'program_graph_research':{'source':source,'entry':entry,'arithmetic':mode}})
            art=out['representation'];ir=out['compilation'];require(ir['status']=='THEORY_EXECUTABLE_COMPILED')
            compiled[mode,entry]=ir;g=art['program'];graphs.append({'entry':entry,'mode':mode,'digest':art['digest'],'compiled_digest':ir['digest'],'static_open':g['open_semantics'],'runtime_open_calls':g['runtime_open_calls']})
    def execute(mode,entry,inputs,**kwargs):
        return api.execute_phi_compiled_theory(compiled=compiled[mode,entry],runtime_request={'inputs':inputs,'constants':constants,'resource_budget':100000,'precision_bits':100,**kwargs})
    def status(z):return {'status':z['status'],'reason':z['open_reason'],'digest':z['digest'],'actions':z['actions_used'],'last':z['last_program_point']}
    def ok(z):return z['output_enclosure'] is not None and z['state_enclosure']['satrec']['record']['error']==['0','0']
    def pairs(raw):
        lines=raw.decode('ascii').splitlines();return [(s[:69],lines[i+1][:69]) for i,s in enumerate(lines) if s.startswith('1 ')]
    station_raw=(ROOT/'data/stations.tle').read_bytes();station_pairs=pairs(station_raw)
    cases=[('vendor',l1,l2) for l1,l2 in pairs(reference)] if reference_cases else []
    cases += [('station',l1,l2) for l1,l2 in station_pairs if reference_cases or l1.startswith('1 25544')]
    rows=[];certs=[]
    for group,l1,l2 in cases:
        sat=PySat.twoline2rv(l1,l2,WGS72);csat=CSat.twoline2rv(l1,l2,WGS72)
        row={'group':group,'tle':[l1,l2],'id':sat.satnum_str,'method':sat.method,'irez':sat.irez,'isimp':sat.isimp,'modes':{}}
        # TLE decoding is an input premise, not a proved parser. Freeze exact
        # binary64 values and the exact sum of its split epoch components.
        vals=(gravity.wgs72,'i',sat.satnum_str,Q(sat.jdsatepoch)+Q(sat.jdsatepochF)-Q('2433281.5'),sat.bstar,sat.ndot,sat.nddot,sat.ecco,sat.argpo,sat.inclo,sat.mo,sat.no_kozai,sat.nodeo)
        inp={k:encode(v) for k,v in zip(inspect.signature(prop.sgp4init).parameters,vals)};inp['satrec']={'record':{}}
        row['initialization_inputs']=inp
        ce,cr,cv=csat.sgp4_tsince(0)
        for mode in modes:
            rr=execute(mode,'sgp4init',inp);res={'initialization':status(rr)};row['modes'][mode]=res
            if not ok(rr):continue
            rec=rr['state_enclosure']['satrec'];res['initialized_record_digest']=hashlib.sha256(json.dumps(rec,sort_keys=True).encode()).hexdigest()
            z=execute(mode,'sgp4',{'satrec':rec,'tsince':box(0),'whichconst':{'literal':None}},time_axis='tsince');res['epoch']=status(z)
            if ok(z):
                pos=z['output_enclosure'][0];res['epoch_position_box']=pos
                res['cpp_epoch_contained']=ce==0 and all(Q(lo)<=Q(v)<=Q(hi) for (lo,hi),v in zip(pos,cr))
            # Full continuous one-minute proof for ISS.  Other catalogue and
            # vendor cases are initialized/propagated at epoch, not silently
            # counted as continuous coverage.
            if group!='station' or sat.satnum_str!='25544' or ce!=0:continue
            e1,r1,v1=csat.sgp4_tsince(1)
            if e1:continue
            r0,r1,v0,v1=map(lambda a:tuple(map(Q,a)),(cr,r1,cv,v1));dur=Q(60)
            # Use existing TrafficPlan data owner and native C20 mapping.
            plan=core.TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':[[0,*map(float,r0),*map(float,v0)],[60,*map(float,r1),*map(float,v1)]]})
            pts=core._traffic_controls(plan,matrix)[0][2]
            base={'satrec':rec,'whichconst':{'literal':None},'start':box(0),'duration':box(1),**{f'b{i}':encode(b) for i,b in enumerate(pts)}}
            parts=[];max2=Q(0);covered=True
            for i in range(pieces):
                interval=[str(Q(i,pieces)),str(Q(i+1,pieces))]
                x=execute(mode,'error_graph',{**base,'tsince':interval},time_axis='tsince',real_observable_entry=mode==modes[1]);part={'interval_minutes':interval,**status(x)}
                if ok(x):
                    part['squared_error_box_km2']=x['output_enclosure'][-1];max2=max(max2,Q(x['output_enclosure'][-1][1]))
                else:covered=False
                parts.append(part)
            # Independent exact evaluation of the same Bernstein polynomial
            # at frozen finite sample times and actual C++ states. No sample
            # supplies a proof bound or adjusts the allocation.
            obs=Q(0);sample_ok=True
            for i in range(33):
                u=Q(i,32);err,r,v=csat.sgp4_tsince(float(u))
                if err:sample_ok=False;continue
                w=1-u;weights=(w**3,3*u*w**2,3*u**2*w,u**3)
                h=tuple(sum(a*b[j] for a,b in zip(weights,pts)) for j in range(3))
                obs=max(obs,sum((Q(r[j])-h[j])**2 for j in range(3)))
            # Decimal outward bound is integer millimetres, no reliance on a
            # floating sqrt for the certified maximum.
            if covered:
                mm2=max2*10**12;ceil2=-(-mm2.numerator//mm2.denominator);mm=math.isqrt(ceil2);mm+=mm*mm<ceil2
            else:mm=None
            certs.append({'id':sat.satnum_str,'mode':mode,'coverage_complete':covered,'controls':[[str(v) for v in b] for b in pts],'parts':parts,'epsilon_upper_mm':mm,'squared_bound_km2':str(max2) if covered else None,'finite_cpp_samples':33,'finite_cpp_max_squared_error_km2':str(obs),'finite_cpp_sample_comparison':bool(covered and sample_ok and obs<=max2),'actual_cpp_continuous_certified':False})
        rows.append(row)
        print('R28',group,row['id'],[(m,row['modes'][m]['initialization']['status'],row['modes'][m].get('epoch',{}).get('status')) for m in modes],file=sys.stderr,flush=True)
    return {'status':'PASS_SOURCE_BOUND_REFERENCE_STUDY' if len(certs)==2 and all(c['coverage_complete'] for c in certs) else 'OPEN_SOURCE_BOUND_REFERENCE_STUDY',
            'vendor_source_sha256':hashlib.sha256(vendor).hexdigest(),'study_source_sha256':hashlib.sha256(source.encode()).hexdigest(),'vendor_tle_sha256':hashlib.sha256(reference).hexdigest(),'station_tle_sha256':hashlib.sha256(station_raw).hexdigest(),
            'source_observable':wrapper,'native_c20_matrix':controls['matrix'],'native_c20_receipt':controls['replay']['digest'],'qualification':qual,'graphs':graphs,'cases':rows,'continuous_certificates':certs,'actual_cpp_binary64_certified':False,'operational_exclusion_authorized':False,'scientific_readiness':False}

def program_graph_study():
    """Replay the source-bound graph through the same signed Atlas subprocess.

    This is a research/qualification route, not a screening algorithm.
    """
    import os,subprocess,tarfile
    from fractions import Fraction as Q
    import sgp4,sgp4.propagation as propagation
    require(sgp4.__version__=='2.25','graph research requires vendor SGP4 2.25')
    vendor=ROOT/'sources/sgp4-2.25.tar.gz'
    with tarfile.open(vendor,'r:gz') as archive:
        source_bytes=archive.extractfile('sgp4-2.25/sgp4/propagation.py').read()
    require(source_bytes==Path(propagation.__file__).read_bytes(),'installed propagation source differs from frozen vendor package')
    source=source_bytes.decode('utf-8'); sha=hashlib.sha256(source_bytes).hexdigest()
    arith='EXACT_REAL_DECIMAL_RATIONAL_INTERVAL'
    boxes={'jdut1':['2451545','2451545000001/1000000']}
    constants={n:[str(Q.from_float(getattr(propagation,n)))]*2 for n in ('deg2rad','twopi')}
    items=[]
    for entry,arithmetic in [('sgp4',arith),('sgp4init',arith),('sgp4','BINARY64'),('gstime',arith)]:
        q={'question':'Research the frozen SGP4 source graph, preserving unknown semantics',
           'program_graph_research':{'source':source,'entry':entry,'arithmetic':arithmetic}}
        if entry=='gstime':q['runtime_request']={'inputs':boxes,'constants':constants,'resource_budget':4096}
        items.append(q)
    root,python=core.atlas_location();ready=core.atlas_readiness();require(ready['status']=='INPUT_READY',ready['detail'])
    require(core.atlas_fingerprints(root)['RELEASE_MANIFEST.json'] in (core.ATLAS_R92_GRAPH_MANIFEST,core.ATLAS_R92_RECORD_MANIFEST),'source graph study requires authorized graph release')
    env=dict(os.environ);env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None);env.setdefault('PHI_STATE_DIR',str(root.parent/'research_state'))
    proc=subprocess.run([python,'-I','-B',str(ROOT/'core.py'),'--atlas-worker',str(root)],input=json.dumps({'task':'program_graph_study','research_requests':items}),text=True,capture_output=True,timeout=180,cwd=str(root),env=env)
    require(proc.returncode==0,proc.stderr[-1500:]);out=json.loads(proc.stdout)
    require(out['status']=='PASS_PROGRAM_GRAPH_QUALIFICATION' and out['seal']['controlled_contents_valid'])
    require(all(r['source_sha256']==sha and len(r['function_names'])==9 and not r['open_control'] for r in out['rows']))
    require(all(r['compilation_status']=='THEORY_NOT_EXECUTABLE' and r['execution'] is None for r in out['rows'][:3]))
    g=out['rows'][-1];execution=g['execution'];require(g['compilation_status']=='THEORY_EXECUTABLE_COMPILED' and execution['status']=='EXACT_RATIONAL_PROGRAM_ENCLOSURE')
    require(not execution['claim_boundary']['binary64_certified'] and not out['continuous_SGP4_certified'])
    # Separate numerical sanity check only, not a certificate for machine arithmetic.
    lo,hi=map(Q,execution['output_enclosure']); require(lo<=hi)
    out['vendor_source_sha256']=sha;out['vendor_archive_sha256']=hashlib.sha256(vendor.read_bytes()).hexdigest()
    out['gstime_exact_real_input_boxes']=boxes;out['gstime_exact_real_constant_boxes']=constants
    return out

def atlas_program_graph():
    def run():
        out=program_graph_study(); print('Native source graph qualification:',out['qualification']['passed'],'/',out['qualification']['total'],[(r['entry'],r['arithmetic'],r['open_semantics_count']) for r in out['rows']],flush=True)
        record=out.get('record_qualification')
        if record is not None:
            print('Native record qualification:',record['status'],record['passed'],'/',record['total'],flush=True)
            if record['status']=='BLOCKED_MPFR':results.append(('Atlas dependent interval research','BLOCKED','Optional MPFR LP64 unavailable'))
            else:require(record['status']=='PASS_RECORD_PROGRAM_QUALIFICATION',repr(record))
    if core.atlas_readiness()['status']!='INPUT_READY':
        results.append(('Atlas source graph study','BLOCKED',core.atlas_readiness()['detail']));return
    if core.atlas_fingerprints(core.atlas_location()[0])['RELEASE_MANIFEST.json']==core.ATLAS_R92_MANIFEST:
        results.append(('Atlas source graph study','BLOCKED','historical R92R: this new graph qualification requires R27-G'));return
    try: import sgp4
    except ImportError:
        results.append(('Atlas source graph study','BLOCKED','SGP4 2.25 dependency absent'));return
    check('Atlas source graph, rational branches and explicit SGP4/binary64 open semantics',run)

def atlas_native_circular():
    import os
    from unittest.mock import patch
    def reject_route():
        with patch.dict(os.environ,{'RSO_ATLAS_ROOT':str(ROOT/'nonexistent-atlas')}):
            require(core.atlas_readiness()['status']=='BLOCKED')
            try:core.atlas_execute(core.EPOCH)
            except ValueError:return
            raise AssertionError('missing Atlas accepted')
    check('Atlas missing release fails closed',reject_route)
    if core.atlas_readiness()['status']!='INPUT_READY':
        results.append(('Atlas R92R native mathematical route / HTTP','BLOCKED',core.atlas_readiness()['detail']));return
    def native_http():
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        def post(body,origin=True):
            headers={'Content-Type':'application/json'}
            if origin:headers['Origin']=base
            try:
                with urllib.request.urlopen(urllib.request.Request(base+'/api/science/atlas',data=json.dumps(body).encode(),headers=headers),timeout=340) as r:return r.status,json.load(r)
            except urllib.error.HTTPError as e:return e.code,None
        try:
            request={'task':'circular_regression','t':core.EPOCH+1234,'mode':'study'}
            require(post(request,False)[0]==403);require(post(dict(request,mode='catalog'))[0]==422);require(post(dict(request,task='arbitrary_code'))[0]==422)
            code,x=post(request);require(code==200,repr(code));require(x['status']=='PASS_CONDITIONAL_REGRESSION' and x['research']['status']=='CONDITIONAL_ALGEBRAIC_THEOREM_REPLAYED' and x['seal']['controlled_contents_valid'] and x['replay']['verified']);require(x['input']==core.atlas_circular_input(request['t']) and not x['box_check']['rows'][0]['excluded'] and x['box_check']['rows'][1]['excluded']);require(x['research']['scientific_laws_promoted']==0 and not x['research']['external_world_attested'])
            print('Native Atlas certificate',x['certificate']['digest'],x['research']['digest'],x['dependencies'])
            global atlas_relative_receipt,atlas_deep_receipt
            request['task']='relative_research';require(post(dict(request,mode='catalog'))[0]==422)
            code,d=post(request);require(code==200,repr(code));require(d['status']=='PASS_SCOPED_RELATIVE_RESEARCH' and d['input']==core.atlas_relative_input(request['t']) and d['seal']['controlled_contents_valid'])
            verify_relative_runtime(d);atlas_relative_receipt=d
            print('Native Atlas relative research',d['invariants']['digest'],d['operator_research']['digest'],d['correction']['certificate']['digest'])
            request['task']='deep_research';require(post(dict(request,allocation={'degree':0}))[0]==422)
            code,d=post(request);require(code==200,repr(code));require(d['status']=='EXACT_SCOPED_DEEP_RESEARCH_WITH_OPEN_FRONTIER' and d['input']==core.atlas_deep_input(request['t']) and d['seal']['controlled_contents_valid'])
            verify_relative_runtime(d);verify_deep_runtime(d);atlas_deep_receipt=d
            import os
            if os.environ.get('RSO_ATLAS_RECEIPT_EXPORT'):Path(os.environ['RSO_ATLAS_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
            print('Native deep research: degree, full Lie kernel, born axis relations, controlled Lie closure, resumed differential prefix and fair connectors passed')
        finally:http.shutdown()
    check('Atlas R92R signed release, orchestration, native certificate, interval rejection, HTTP and origin gate',native_http)

def verify_relative_runtime(d):
    """Independent numerical check against original browser functions, not a discovery route."""
    import subprocess,numpy as np,sympy as sp
    from fractions import Fraction
    require(d['invariants']['full_lie_kernel_basis_complete'] and len(d['invariant_replay'])==d['invariants']['kernel_dimension'] and all(x['verification']['verified'] for x in d['invariant_replay']))
    alg=d['operator_research']['generated_candidate'];require(alg['formal_verification']['verified'] and not alg['exact_operator_algebra']['pending_pairs'])
    require(len(d['covariance']['rows'])==21 and all(x['verification']['verified'] for x in d['covariance']['rows']) and d['correction']['replay']['verified'] and d['drag']['verification']['verified'])
    text=(ROOT/'web/app.js').read_text();pick=lambda name:text[text.index(name):text.index('\n',text.index(name))]
    code='\n'.join([pick('const dadd='),pick('function dockGravity('),text[text.index('const navEye='):text.index('function navScalar(')]])
    p=d['correction']['certificate']['native_result']['certificate']['primal'];u=[float(Fraction(p[i])-Fraction(p[i+3])) for i in range(3)]
    # All inputs are declared, nonsymmetric and distinct from the LP initial state.
    code+='\nconst impulse='+json.dumps(u)+';\n'+r"""
const h=.25,n=1,zero=[0,0,0],P0=navEye().map((r,i)=>r.map((v,j)=>v*(i+1)+(i===j?0:.05))),F=navTrans(navEye().map(v=>navAdvance(v,n,zero,h))),y0=[.3,-.6,.9,-.2,.7,-.4];
const result=navPredict({P:P0,y:y0,t:0},n,zero,h);const field=y0.slice(3).concat(dockGravity({n},y0.slice(0,3),y0.slice(3)));
const target=navAdvance([0,0,0,...impulse],n,zero,h);
function advance(h){let y=y0.slice();for(let i=0;i<Math.round(1/h);i++)y=navAdvance(y,n,zero,h);return y}
console.log(JSON.stringify({F,P0,P:result.P,y0,field,target,coarse:advance(.25),fine:advance(.125)}));
"""
    out=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=10));M=lambda a:np.array([[float(Fraction(x)) for x in row] for row in a]);F=M(d['correction']['transition_rk4']);require(np.max(np.abs(F-out['F']))<2e-15,'native RK4 transition differs from runtime')
    require(np.max(np.abs(np.asarray(out['target'][:3])-[float(Fraction(x)) for x in d['input']['correction_experiment']['target_position']]))<2e-15,'native LP endpoint differs from runtime')
    y=np.asarray(out['y0']);f=np.asarray(out['field']);pairs=d['covariance']['pairs'];mom=np.array([y[i]*y[j] for i,j in pairs]);dm=np.array([f[i]*y[j]+y[i]*f[j] for i,j in pairs]);require(np.max(np.abs(M(d['covariance']['generator'])@mom-dm))<2e-15,'native 21 moments differ from runtime field')
    # Check homogeneous covariance by a centered deterministic ensemble; the
    # current process Q is only an existing double-integrator approximation.
    P0=np.asarray(out['P0']);L=np.linalg.cholesky(P0);samples=np.concatenate([np.sqrt(6)*L.T,-np.sqrt(6)*L.T]);prop=samples@np.asarray(out['F']).T;emp=prop.T@prop/12
    Q=np.zeros((6,6));h=.25;q=.00002**2
    for i in range(3):Q[i,i]=q*h**3/3;Q[i+3,i+3]=q*h;Q[i,i+3]=Q[i+3,i]=q*h*h/2
    err=float(np.max(np.abs(np.asarray(out['P'])-emp-Q)));require(err<1e-13,'covariance propagation mismatch');require(np.linalg.eigvalsh(out['P']).min()>0)
    xs=sp.symbols(' '.join(d['input']['coordinates']));polys=[sp.lambdify(xs,sp.sympify(b['polynomial']),modules='math') for b in d['invariant_replay']]
    err_coarse=max(abs(fun(*out['coarse'])-fun(*y)) for fun in polys);err_fine=max(abs(fun(*out['fine'])-fun(*y)) for fun in polys);require(err_fine<err_coarse and err_coarse>0,'RK4 invariant drift must decrease with step; not exact conservation')
    print('Independent JS runtime / certified Atlas input: covariance residual',err,'invariant drift',err_coarse,err_fine,'LP target error',max(abs(out['target'][i]-float(Fraction(d['input']['correction_experiment']['target_position'][i]))) for i in range(3)))

def verify_deep_runtime(d):
    import subprocess,numpy as np
    from fractions import Fraction as Q
    z=d['deep'];p=z['polynomial'];require(p['search']['full_lie_kernel_basis_complete'] and len(p['formal_replay'])==p['search']['kernel_dimension'] and all(x['verification']['verified'] for x in p['formal_replay']))
    require(z['born_axis_relations']['replay']['verified'] and bool(z['born_axis_relations']['certificate']['derived_relations']))
    control=z['controlled_flow']['executed_research']['generated_candidate'];require(control['formal_verification']['verified'] and len(control['exact_operator_algebra']['basis'])>=4)
    t=z['differential']['tranches'];require(all(x['replay']['verified'] for x in t) and all(t[i]['certificate']['relations'][:len(t[i-1]['certificate']['relations'])]==t[i-1]['certificate']['relations'] for i in range(1,len(t))))
    con=z['connectors'];require(con['next_index']==d['input']['allocation']['connector_count'] and all(x['replay'].get('replay_identical') or x['status']=='OPEN_FINITE_TIME_ALLOCATION' for x in con['trials']));require(any(x['replay']['verified'] and x['certificate']['arity']>=2 for x in con['trials']) and con['deferred_indices'])
    # Native result used by the same JS model without changing its code.
    a=z['avoidance'];require(a['replay']['verified'] and a['certificate']['status']=='EXACT_OPTIMUM');ex=a['input'];v=a['certificate']['native_result']['certificate']['primal'];u=[float(Q(v[i])-Q(v[i+3])) for i in range(3)]
    text=(ROOT/'web/app.js').read_text();pick=lambda name:text[text.index(name):text.index('\n',text.index(name))]
    code='\n'.join([pick('const dadd='),pick('function dockGravity('),pick('function navAdvance(')])
    code+='\nlet y='+json.dumps([float(Q(x)) for x in ex['initial_state']])+';const u='+json.dumps(u)+';for(let i=0;i<3;i++)y[i+3]+=u[i];let rows=[];for(let j=0;j<'+str(ex['steps'])+';j++){y=navAdvance(y,1,[0,0,0],'+str(float(Q(ex['step'])))+');rows.push(y)}console.log(JSON.stringify(rows));'
    states=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=10));require(all(y[ex['axis']]>=float(Q(ex['lower_bound']))-1e-14 for y in states),'native avoidance optimum fails runtime checkpoints')
    cont=core.atlas_deep_input(d['input']['epoch'],{'connector_count':0},d);require(cont['previous_differential']['certificate']['digest']==t[-1]['certificate']['digest'] and cont['allocation']['connector_start']==con['next_index'] and cont['previous_connectors']['deferred_indices']==con['deferred_indices'] and cont['allocation']['degree']==d['input']['allocation']['degree']+1)
    print('Native discrete half-space checkpoint verification', [y[ex['axis']] for y in states], 'lower bound',ex['lower_bound'])


def atlas_native_twin():
    if core.atlas_readiness()['status']!='INPUT_READY':
        results.append(('Atlas twin native quotient and runtime controls','BLOCKED',core.atlas_readiness()['detail']));return
    import subprocess
    def native_twin():
        global atlas_twin_receipt
        from fractions import Fraction as Q
        import numpy as np,sympy as sp
        src=(ROOT/'web/app.js').read_text();pick=lambda name:src[src.index(name):src.index('\n',src.index(name))]
        # Execute the shipped JS scenario and CW functions; data is never used
        # to discover the relations. Test addresses are frozen, not selected
        # after seeing the results.
        prefix=src[src.index('const scenarioDefs='):src.index('function subsystemState(')]+'\n'+pick('function twinSamples(')
        samples=json.loads(subprocess.check_output(['node','--input-type=module','-e',prefix+'\nconsole.log(JSON.stringify([0,17,120,600,3600,10000].map(twinSamples)));'],text=True,timeout=10))
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        req={'task':'twin_research','t':core.EPOCH,'mode':'study','allocation':{'samples':samples,'budget':8}}
        try:
            with urllib.request.urlopen(urllib.request.Request(base+'/api/science/atlas',data=json.dumps(req).encode(),headers={'Origin':base,'Content-Type':'application/json'}),timeout=310) as response:d=json.load(response)
        finally:http.shutdown()
        require(d['status']=='PASS_SCOPED_TWIN_RESEARCH' and d['input']==core.atlas_twin_input(core.EPOCH,req['allocation']) and d['seal']['controlled_contents_valid'])
        j=d['joint']['executed_research'];c=j['exact_derivation'];f=j['connector_feedback_candidate'];require(j['exact_replay']['verified'] and c['source_dimension']==10 and c['quotient_dimension']==6 and c['born_axis_count']==1 and c['generator_count']==8)
        require(f['connector_frontier']['arity']==2 and len(f['connector_frontier']['addresses'])==8 and all(x['formal_verification']['verified'] for x in f['exact_graph_closure_research']+f['exact_morphism_composition_research']))
        for key in ('clock_free','clock_bound'):
            q=d['diagnosis'][key];require(q['replay']['verified']);rows=q['checks']['rows'];require(len(rows)==36)
            for x in rows:
                expect=not x['row_id'].endswith('_unmodified') and not (key=='clock_free' and x['row_id'].endswith('_clock'))
                require(x['excluded']==expect,(key,x['row_id'],x['excluded']))
        # Independent comparison of the reduced numerical model with the
        # EXISTING JS navAdvance and scenarioSample for all eight modes.
        P=np.array([[float(Q(x)) for x in row] for row in c['projection_rows']]);qs=sp.symbols(' '.join(c['reduced_coordinates']));local=dict(zip(c['reduced_coordinates'],qs));n=float(Q(d['input']['n']))
        code=prefix+'\n'+'\n'.join(pick(k) for k in ('const dadd=','function dockGravity(','function navAdvance('))+'\n'+f'const n={n!r};'+r"""
const modes={idle:[null,null],energy_before:['energy',null],nominal_before:['nominal',null],heat_before:['heat',null],heat_after:['heat',120],leak_before:['leak',null],gas_before:['co2',null],gas_after:['co2',120]};
const sys=(kind,t,a)=>{const y=[8,22,101.3,1000],k={energy:0,nominal:0,heat:1,leak:2,co2:3}[kind];if(kind)y[k]=scenarioSample(kind,t,a).value;return y};let rows=[];
for(const [mode,[kind,a]] of Object.entries(modes))for(let j=0;j<8;j++){let y=Array.from({length:6},(_,i)=>Math.sin((j+1)*(i+1))* (i<3?100:0.1));let t=150+j*11,initial=y.concat(sys(kind,t,a));for(let k=0;k<6;k++)y=navAdvance(y,n,[0,0,0],10);rows.push({mode,initial,final:y.concat(sys(kind,t+60,a))});}
console.log(JSON.stringify(rows));"""
        held=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=10));error=np.zeros(6)
        for x in held:
            v=P@np.array(x['initial']);expr=sp.Matrix([sp.sympify(c['reduced_evolutions'][x['mode']][k],locals=local) for k in c['reduced_coordinates']]);J=expr.jacobian(qs);A=np.array(J,dtype=float);b=np.array(expr.subs(dict.fromkeys(qs,0)),dtype=float).reshape(-1);h=10.;F=lambda v:A@v+b
            for _ in range(6):
                aa=F(v);bb=F(v+h*aa/2);cc=F(v+h*bb/2);dd=F(v+h*cc);v=v+h*(aa+2*bb+2*cc+dd)/6
            error=np.maximum(error,np.abs(v-P@np.array(x['final'])))
        require(len(held)==64 and max(error)<1e-7,error)
        # Compare native centered-product equations to an independent moment
        # propagation identity, with nonzero cross-covariances. Not CDM data.
        rng=np.random.default_rng(20261206);max_cov=0.;pairs=[(i,j) for i in range(6) for j in range(i,6)]
        for label,q in d['moments'].items():
            v=sp.Matrix([sp.sympify(q['centered_field'][k],locals=local) for k in c['reduced_coordinates']]);A=np.array(v.jacobian(qs),dtype=float)
            require(len(q['rows'])==21)
            for _ in range(8):
                R=rng.normal(size=(6,6));C=R@R.T;expected=A@C+C@A.T
                for (i,j),r in zip(pairs,q['rows']):
                    require(r['exact_identity_verified']);p=sp.Poly(sp.sympify(r['derivative'],locals=local),*qs);value=sum(float(p.coeff_monomial(qs[a]*qs[b]))*C[a,b] for a,b in pairs);max_cov=max(max_cov,abs(value-expected[i,j]))
        require(max_cov<1e-10,max_cov)
        # Generic numeric UI evaluator uses only native serialized polynomial
        # coefficients; check a withheld actual sample and corrupt one reading.
        x=samples[3];bad=dict(x,temp=x['temp']+1);code=pick('function twinResidual(')+'\n'+f'const rows={json.dumps(d["runtime_monitors"]["clock"]["rows"])}; console.log(JSON.stringify([twinResidual(rows,{json.dumps(x)},1e-9),twinResidual(rows,{json.dumps(bad)},1e-9)]));'
        control=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=10));require(control==[{'checked':4,'failed':0},{'checked':4,'failed':1}],control)
        print('Exact quotient: 64 independent shipped-JS trajectory comparisons, maximum projected errors',error.tolist(),'moment residual',max_cov,'6 clean + 24 channel errors + 6 clock errors, clock-free blind spot verified',flush=True)
        d['independent_runtime_check']={'cases':len(held),'axes':c['axis_expressions'],'max_abs_errors':error.tolist(),'moment_cases':len(d['moments'])*8*21,'max_moment_error':max_cov,'samples':len(samples),'channel_injections':len(samples)*4,'clock_injections':len(samples),'scope':'Educational frozen model; same RK4 step, no physical measurements'}
        atlas_twin_receipt=d
        import os
        if os.environ.get('RSO_TWIN_RECEIPT_EXPORT'):Path(os.environ['RSO_TWIN_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    check('Atlas native quotient, recursive products, clock diagnostics, 64 shipped JS comparisons and centered moments',native_twin)

def coupled_model():
    t=core.EPOCH+2400;params=core.coupled_parameters()
    def physics():
        a=core.coupled_preview(t,0,150,120);b=core.coupled_preview(t,90,150,120);c=core.coupled_preview(t,0,300,120);fine=core.coupled_preview(t,0,150,120,.5)
        require(not a['environment']['shadow'] and a['samples'][0]['state']==b['samples'][0]['state']==c['samples'][0]['state'])
        ia,ib,ic=[x['samples'][0]['observations'] for x in (a,b,c)]
        require(abs(ia['gen']-ib['gen'])>100 and abs(ia['drag']-ib['drag'])>1e-5,'orientation must affect both solar and drag')
        require(ic['edot']<ia['edot'] and ic['tdot']>ia['tdot'] and ic['cdot']<ia['cdot'],'power-to-heat-to-CO2 coupling')
        require(core.norm(core.sub(a['samples'][-1]['state'][:6],b['samples'][-1]['state'][:6]))>1e-8,'drag feeds back into the propagated orbit')
        for p in (a,b,c,fine):
            x=p['samples'][0]['state'];y=p['samples'][-1]['state'];require(abs((y[6]-x[6])+params['heat_capacity']*(y[7]-x[7])-(y[9]-x[9]))<1e-5,'integrated energy balance')
        x=a['samples'][-1]['state'];y=fine['samples'][-1]['state'];require(core.norm(core.sub(x[:3],y[:3]))<1e-4 and abs(x[7]-y[7])<1e-6 and abs(x[8]-y[8])<1e-6)
        # Independent numerical integration of the same physical RHS (not observation).
        import numpy as np
        from scipy.integrate import solve_ivp
        env=a['environment'];ref=solve_ivp(lambda t,y:core.coupled_rates(y,env,0,150,params)[0],(0,120),env['initial'],method='DOP853',rtol=1e-12,atol=1e-10)
        require(ref.success);diff=np.abs(np.array(x)-ref.y[:,-1]);require(max(diff[:3])<1e-4 and max(diff[3:6])<1e-6 and diff[6]<.01 and max(diff[7:9])<1e-6 and diff[9]<.01,diff.tolist())
        night=core.coupled_preview(core.EPOCH,90,150,120);require(all(x['observations']['gen']==0 for x in night['samples']))
        for args in [(t,0,-1,120),(t,0,150,301)]:
            try:core.coupled_preview(*args)
            except ValueError:pass
            else:raise AssertionError('out-of-domain input accepted')
        print('Coupled orbit/resource integration: DOP853 residual',diff.tolist(),flush=True)
    check('Coupled orbit, orientation, energy, thermal and CO2: shared RK4, physical interventions, balance and independent DOP853',physics)
    if core.atlas_readiness()['status']!='INPUT_READY':
        results.append(('Atlas coupled physical model','BLOCKED',core.atlas_readiness()['detail']));return
    def native():
        global atlas_coupled_receipt
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        payload={'task':'coupled_research','t':t,'mode':'study','allocation':{'angle':0,'fan':150,'duration':120}}
        try:
            request=urllib.request.Request(base+'/api/science/atlas',data=json.dumps(payload).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=180) as f:d=json.load(f)
            require(d['status']=='PASS_SCOPED_COUPLED_RESEARCH' and d['seal']['status']=='PASS_SIGNED_RELEASE')
            for k,n in [('full',6),('partial',2)]:
                v=d['views'][k];require(v['replay']['verified'] and len(v['certificate']['derived_relations'])==n and v['clean']==[3,3] and v['faults']==[12,12],str((k,v['clean'],v['faults'])))
            with urllib.request.urlopen(base+'/api/science/coupled?'+urllib.parse.urlencode({'t':t,'mode':'study','angle':0,'fan':150,'duration':120})) as f:require(json.load(f)==d['input']['preview'],'HTTP preview differs from native-check input')
            # Refuse the catalog mode on the independent hypothetical preview.
            try:urllib.request.urlopen(base+'/api/science/coupled?'+urllib.parse.urlencode({'t':t,'mode':'catalog','angle':0,'fan':150,'duration':120}))
            except urllib.error.HTTPError as e:require(e.code==422)
            else:raise AssertionError('catalog mode accepted')
            atlas_coupled_receipt=d
            import os
            if os.environ.get('RSO_COUPLED_RECEIPT_EXPORT'):Path(os.environ['RSO_COUPLED_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2))
        finally:http.shutdown();http.server_close()
    check('Atlas physical coupling: native autonomous route, exact proof/replay, two observation projections and HTTP contract',native)

    def wheel():
        global atlas_wheel_receipt
        import numpy as np
        from scipy.integrate import solve_ivp
        p=core.coupled_preview(t,0,150,120,torque=.5);x,y=p['samples'][0]['state'],p['samples'][-1]['state'];par=params
        kinetic=lambda v:.5*par['body_inertia']*v[11]**2+.5*v[12]**2/par['wheel_inertia']
        require(abs(y[6]-x[6]+par['heat_capacity']*(y[7]-x[7])+kinetic(y)-kinetic(x)-(y[9]-x[9]))<1e-5,'coupled electrical/heat/rotor balance')
        require(abs(par['volume']*(y[8]-x[8])+y[13]-x[13]-par['co2_source']*120)<1e-7,'gas tracer balance')
        require(abs(par['body_inertia']*y[11]+y[12])<1e-9 and y[14]>0 and abs(y[10]-x[10])>.1)
        ref=solve_ivp(lambda t,y:core.coupled_rates(y,p['environment'],0,150,par,torque=.5)[0],(0,120),x,method='DOP853',rtol=1e-12,atol=1e-10)
        require(ref.success);diff=np.abs(np.array(y)-ref.y[:,-1]);require(max(diff[:6])<1e-5 and diff[6]<.01 and max(diff[7:9])<1e-6 and diff[9]<.01 and max(diff[10:])<1e-6,diff.tolist())
        try:core.coupled_preview(t,0,150,120,torque=1)
        except ValueError:pass
        else:raise AssertionError('wheel saturation accepted')
        d=core.atlas_execute(t,'coupled_research',{'angle':0,'fan':150,'duration':120,'torque':.5,'uncertainty_scale':1,'tradeoff':True})
        require(set(d['views'])=={'full','partial'} and all(v['replay']['verified'] and v['clean']==[3,3] for v in d['views'].values()))
        inv=d['attitude'];require(inv['search']['full_lie_kernel_basis_complete'] and len(inv['proofs'])>0 and all(r['verification']['verified'] for r in inv['proofs']));bal=d['balance'];require(len(bal['input_independent_proofs'])>0 and {r['axis'] for r in bal['reduction_rules']}=={'h','external','removed'} and all(v['reduced_dimension']==12 and v['max_abs_difference_mixed_units']<1e-5 for v in bal['comparison']))
        u=d['input']['uncertainty'];ci=np.array(u['cov_initial']);cf=np.array(u['cov_final']);ids=[u['state_axes'].index(k) for k in u['initial_active_axes']];require(u['atoms']==24 and np.allclose(ci[np.ix_(ids,ids)],np.diag(np.square(u['initial_sigmas'])),rtol=1e-7,atol=1e-9));require(np.allclose(cf,cf.T) and np.linalg.eigvalsh(cf).min()>-1e-7 and u['max_scaled_covariance_difference']<.01 and abs(cf[6,10])>0)
        require(len(d['optimization']['results'])==5 and all(v['replay']['verified'] and v['certificate']['status']=='EXACT_OPTIMUM' and v['support'] for v in d['optimization']['results']))
        atlas_wheel_receipt=d
        print('Coupled wheel: DOP853',diff.tolist(),'invariants',len(inv['proofs']),'covariance scaled difference',u['max_scaled_covariance_difference'],flush=True)
        import os
        if os.environ.get('RSO_WHEEL_RECEIPT_EXPORT'):Path(os.environ['RSO_WHEEL_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2))
    check('Coupled wheel, integrated balances, DOP853, native invariants, joint uncertainty and finite resource tradeoff',wheel)

    def spatial_feedback():
        global atlas_spatial_receipt
        import numpy as np
        from scipy.integrate import solve_ivp
        a={'angle':0,'fan':150,'duration':120,'control':{'target':[10,15,20],'torque_limit':.5},'spatial_degree':3,'spatial_budget':285,'uncertainty_scale':1,'tradeoff':True}
        p=core.coupled_preview(t,0,150,120,control=a['control']);x,y=p['samples'][0]['state'],p['samples'][-1]['state'];par=params
        require(len(y)==22 and p['samples'][-1]['observations']['pointing_deg']<p['samples'][0]['observations']['pointing_deg'] and abs(core.norm(y[10:14])-1)<1e-7)
        kinetic=lambda v:sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,v[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,v[17:20]))
        energy_error=abs(y[6]-x[6]+par['heat_capacity']*(y[7]-x[7])+kinetic(y)-kinetic(x)-(y[9]-x[9]));gas_error=abs(par['volume']*(y[8]-x[8])+y[20]-x[20]-par['co2_source']*120)
        require(energy_error<1e-4 and gas_error<1e-7 and max(p['momentum_envelope_Nms'])<=par['wheel_momentum_limit'])
        ref=solve_ivp(lambda t,y:core.coupled_rates(y,p['environment'],0,150,par,control=p['control'])[0],(0,120),x,method='DOP853',rtol=1e-12,atol=1e-10)
        diff=np.abs(np.array(y)-ref.y[:,-1]);require(ref.success and max(diff[:6])<1e-5 and diff[6]<.01 and max(diff[7:9])<1e-6 and diff[9]<.01 and max(diff[10:21])<1e-6 and diff[21]<.01,diff.tolist())
        try:core.coupled_preview(t,0,150,120,control={'target':[10,15,20],'torque_limit':1})
        except ValueError:pass
        else:raise AssertionError('unsafe conservative envelope accepted')
        d=core.atlas_execute(t,'coupled_research',a)
        require(all(v['replay']['verified'] and v['clean']==[3,3] and v['faults']==[12,12] and all(q['excluded'] for q in v['combined_checks']['rows']) and len(v['diagnostic_signature_classes'])==5 for v in d['views'].values()))
        sp=d['spatial'];require(sp['search']['full_lie_kernel_basis_complete'] and len(sp['proofs'])==5 and all(q['verification']['verified'] for q in sp['proofs']))
        require(sp['reconstruction']['native_determinant_constant']=='1' and sp['reconstruction']['determinant_replay']['verified'] and len(sp['comparison'])==2 and all(v['reduced_dimension']==19 and v['max_abs_difference_mixed_units']<1e-4 for v in sp['comparison']))
        u=d['input']['uncertainty'];cf=np.array(u['cov_final']);scale=np.maximum(np.sqrt(np.diag(cf)),1e-12);normalized=cf/np.outer(scale,scale);require(u['atoms']==36 and np.allclose(cf,cf.T) and np.linalg.eigvalsh(normalized).min()>-1e-8 and u['max_scaled_covariance_difference']<.01)
        require(len(d['optimization']['results'])==6 and all(q['replay']['verified'] and q['certificate']['status']=='EXACT_OPTIMUM' and q['support'] for q in d['optimization']['results']))
        atlas_spatial_receipt=d
        import os
        if os.environ.get('RSO_SPATIAL_RECEIPT_EXPORT'):Path(os.environ['RSO_SPATIAL_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2))
        print('Spatial: independent DOP853',diff.tolist(),'balance',energy_error,gas_error,'native determinant',sp['reconstruction']['native_determinant_constant'],flush=True)
    check('Three-axis feedback: continuous wheel envelope, balances, DOP853, native reduction, uncertainty, signatures and finite tradeoff',spatial_feedback)

    def resource_feedback():
        global atlas_resource_receipt
        import numpy as np
        from scipy.integrate import solve_ivp
        a={'angle':0,'fan':150,'duration':120,'control':{'target':[10,15,20],'torque_limit':.5,'extended':True},'spatial_degree':3,'spatial_budget':285,'uncertainty_scale':1,'tradeoff':True}
        p=core.coupled_preview(t,0,150,120,control=a['control']);x,y=[np.array(p['samples'][i]['state']) for i in [0,-1]];par=params
        require(len(y)==35 and y[31]<x[31] and y[27]>0 and y[28]>0 and y[30]>0)
        energy=lambda v:v[6]+par['heat_capacity']*v[7]+sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,v[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,v[17:20]))+v[30]-v[9]
        e=abs(energy(y)-energy(x));g=abs(y[8]-1e6*y[24]/sum(y[22:25]));require(e<1e-4 and g<1e-7,(e,g))
        for f in (lambda v:v[25]+v[26]+v[27],lambda v:v[24]+v[28]-v[29],lambda v:v[22]+v[29]-v[27]/2,lambda v:v[23]):require(abs(f(y)-f(x))<1e-7)
        ref=solve_ivp(lambda t,y:core.coupled_rates(y,p['environment'],0,150,par,control=p['control'])[0],(0,120),x,method='DOP853',rtol=1e-12,atol=1e-10,dense_output=True)
        diff=np.abs(y-ref.y[:,-1]);require(ref.success and max(diff[:6])<1e-6 and diff[6]<.01 and max(diff[7:9])<1e-6 and diff[9]<.01 and max(diff[10:21])<1e-6 and diff[21]<.01 and max(diff[22:])<1e-5,diff.tolist())
        states=ref.sol(np.linspace(0,120,241));b=p['resource_envelope'];require(min(states[6])>=b['energy_J_min'] and max(states[6])<=b['energy_J_max'] and min(states[7])>=b['temperature_K_min'] and max(states[7])<=b['temperature_K_max']);require(min(states[22])>=b['oxygen_mol_min']-1e-8 and min(states[25])>=b['water_mol_min']-1e-8 and min(states[31])>=b['fuel_kg_min']-1e-8)
        # Fail closed for insufficient initial resource and for isolated momentum reconstruction.
        for kw in ({'initial_delta':[0.]*25+[-5000.]+[0.]*9},{'reduction':{'schema':'native_spatial_momentum_reconstruction'}}):
            try:core.coupled_preview(t,0,150,120,control=a['control'],**kw)
            except ValueError:pass
            else:raise AssertionError('unsafe resource or invalid reduction accepted')
        d=core.atlas_execute(t,'coupled_research',a)
        require(all(v['replay']['verified'] and v['clean']==[3,3] and v['faults']==[12,12] for v in d['views'].values()))
        f=d['forced'];require(f['status']=='EXACT_FORCED_MOMENTUM_SCOPED' and len(f['proofs'])==3 and len(f['impulse_proofs'])==9 and all(v['verification']['verified'] for v in f['proofs']) and max(v['max_residual'] for v in f['checks'])<1e-5)
        u=d['input']['uncertainty'];cf=np.array(u['cov_final']);scale=np.maximum(np.sqrt(np.diag(cf)),1e-12);require(u['atoms']==44 and cf.shape==(35,35) and np.linalg.eigvalsh(cf/np.outer(scale,scale)).min()>-1e-8)
        require(len(d['optimization']['results'])==6 and all(q['replay']['verified'] for q in d['optimization']['results']))
        atlas_resource_receipt=d
        print('Resource/forced feedback: DOP853',diff.tolist(),'energy residual',e,'molar/tracer residual',g,'native',len(d['views']['full']['certificate']['derived_relations']),len(d['views']['partial']['certificate']['derived_relations']),'uncertainty',u['atoms'],flush=True)
    check('Spatial resources: external impulse, gas/water/energy ledgers, conditional continuous envelopes, native replay and joint uncertainty',resource_feedback)

    def inverse_diagnosis():
        global atlas_diagnosis_receipt
        import numpy as np
        from scipy.integrate import solve_ivp
        faults={'f_electro':-.0002,'f_resp':0.,'f_capture':-.0001,'f_draw':.0003,'f_recovery':-.0002,'f_load':80.,'f_radiator':-60.}
        payload={'task':'diagnosis_research','t':t,'mode':'study','allocation':{'duration':120,'jet_order':2,'faults':faults}}
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        try:
            def post(req):
                request=urllib.request.Request(base+'/api/science/atlas',data=json.dumps(req).encode(),headers={'Origin':base,'Content-Type':'application/json'})
                with urllib.request.urlopen(request,timeout=240) as f:return json.load(f)
            d=post(payload)
            try:post({**payload,'mode':'catalog'})
            except urllib.error.HTTPError as ex:require(ex.code==422)
            else:raise AssertionError('diagnosis accepted catalog mode')
        finally:http.shutdown();http.server_close()
        require(d['status']=='PASS_SCOPED_INVERSE_DIAGNOSIS' and d['seal']['status']=='PASS_SIGNED_RELEASE')
        require(d['rank']['generic_jacobian_rank']==6 and len(d['input']['axes'])==7 and d['rank']['rank_progression']==[6,6,6])
        require({k:v['generic_jacobian_rank'] for k,v in d['additional_ranks'].items()}=={'d_electro_power':6,'d_capture':6,'d_draw':7,'d_recovery':7})
        require(set(d['fibers'])=={'f_draw','f_recovery'} and d['fiber_replay']['verified'] and d['example']['base_max_difference']<1e-10 and d['example']['additional_difference']>0)
        require(len(d['views']['partial']['rules'])==5 and len(d['views']['augmented']['rules'])==7 and all(v['replay']['verified'] for v in d['views'].values()))
        require(len(d['trials'])==24 and all(v<=d['tolerances'][k] for k,v in d['max_errors'].items()))
        require(d['measurement_projection']['replay']['verified'] and not d['measurement_projection']['box_check']['rows'][0]['excluded'] and d['measurement_projection']['box_check']['rows'][1]['excluded'])
        n=d['nonlinear_capture'];require(n['replay']['verified'] and n['degenerate_replay']['verified'] and len(n['trials'])==15 and n['equal_baseline_status']=='NONIDENTIFIABLE_ABSTAIN' and all(v['replay']['verified'] for v in n['projections'].values()))
        require(len(d['actions']['partial']['rules'])==5 and len(d['actions']['augmented']['rules'])==7 and all(v['replay']['verified'] for v in d['actions'].values()) and d['post_action']['replay']['verified'])
        e=d['example'];require(e['restored_max_difference']<1e-5 and all(abs(e['faulted_endpoint_estimate'][k]-v)<=d['tolerances'][k] for k,v in faults.items()))
        p=core.coupled_preview(t,0,150,120,control={'extended':True});x=p['samples'][0]['state'];env=p['environment'];par=core.coupled_parameters();control=p['control']
        remaining={k:faults[k]+e['ideal_flux_correction']['a_'+k[2:]] for k in faults}
        # Independent integration of the faulted and ideal-restored plant, not
        # substitution of sensor offsets into a saved trajectory.
        refs=[]
        for f,expected in [(faults,e['faulted_final']),(remaining,e['restored_final'])]:
            ref=solve_ivp(lambda t,y:core.coupled_rates(y,env,0,150,par,control=control,resource_faults=f)[0],(0,120),x,method='DOP853',rtol=1e-12,atol=1e-10,dense_output=True)
            diff=np.abs(np.array(expected)-ref.y[:,-1]);require(ref.success and max(diff[:6])<1e-6 and diff[6]<.01 and max(diff[7:9])<1e-6 and diff[9]<.01 and max(diff[10:21])<1e-6 and diff[21]<.01 and max(diff[22:])<1e-5,diff.tolist());refs.append(diff.tolist())
        z=ref.sol(np.linspace(0,120,241));b=e['nominal_conditional_envelope'];require(z[6].min()>=b['energy_J_min'] and z[6].max()<=b['energy_J_max'] and z[7].min()>=b['temperature_K_min'] and z[7].max()<=b['temperature_K_max'] and z[22].min()>=b['oxygen_mol_min']-1e-8 and z[25].min()>=b['water_mol_min']-1e-8 and z[31].min()>=b['fuel_kg_min']-1e-8)
        try:core.coupled_rates(x,env,0,150,par,control=control,resource_faults={'f_electro':-1.})
        except ValueError:pass
        else:raise AssertionError('negative physical electrolysis flow accepted')
        atlas_diagnosis_receipt=d
        print('Inverse diagnosis: native rank 6 -> 7; 24 physical snapshots, 15 nonlinear heldout; independent DOP853',refs,'restored',e['restored_max_difference'],flush=True)
        import os
        if os.environ.get('RSO_DIAGNOSIS_RECEIPT_EXPORT'):Path(os.environ['RSO_DIAGNOSIS_RECEIPT_EXPORT']).write_text(json.dumps(d,ensure_ascii=False,indent=2))
    check('Inverse physical diagnosis: exact observation fibers, additional measurement, nonlinear gain/offset, native ideal intervention, independent DOP853 and mode interlock',inverse_diagnosis)


def integrated_workspace():
    def run():
        entries=core.workspace_catalog()[0];require(len(entries)==21 and sum(x['status']=='DIGEST_MATCH' for x in entries)==18,repr(entries))
        req={'mode':'study','op':'simulate','t':1796323200,'duration':120,'delay':60,'faults':{'f_electro':-.0002,'f_capture':-.0001,'f_draw':.0003,'f_recovery':-.0002,'f_load':80,'f_radiator':-60}}
        r=core.workspace_run(req);require(r['provenance']['status']=='PASS_WORKSPACE_REPLAY' and len(r['provenance']['digests'])==16)
        require(len(r['nominal'])==len(r['faulted'])==len(r['repaired'])==61)
        require(r['diagnosis']['status']=='IDENTIFIED_CONDITIONAL' and r['diagnosis']['rank']==7)
        require(all(a['state']==b['state'] for a,b in zip(r['faulted'][:31],r['repaired'][:31])),'state reset at intervention')
        require(r['nominal'][-1]['state'][8]<r['repaired'][-1]['state'][8]<r['faulted'][-1]['state'][8])
        require(len(r['nominal'][-1]['balances'])==13 and all(x['consistent'] for x in r['nominal'][-1]['balances']))
        require(r['faulted'][-1]['balances'] is None and len(r['repaired'][-1]['momentum'])==9)
        require(core.workspace_run({**req,'probe':False})['repaired'] is None)
        require(core.workspace_run({**req,'bias':100})['diagnosis']['status']=='INCONSISTENT_ABSTAIN')
        a=core.workspace_run({'mode':'study','op':'capture','fan1':100,'fan2':200,'offset':50,'gain':-20});require(a['status']=='IDENTIFIED_CONDITIONAL' and a['estimate'] is not None,repr(a))
        b=core.workspace_run({'mode':'study','op':'capture','fan1':100,'fan2':100,'offset':50,'gain':-20});require(b['status']=='NONIDENTIFIABLE_ABSTAIN')
        require(all(x['consistent'] for x in core.workspace_run({'mode':'study','op':'orbit'})['residuals']))
        cw=core.workspace_run({'mode':'study','op':'relative'});require(len(cw['samples'])==101 and len(cw['covariance_final'])==21 and len(cw['samples'][0]['residuals'])==6)
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        def post(body,origin):
            q=urllib.request.Request(base+'/api/science/workspace',data=json.dumps(body).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(q,timeout=60) as z:return z.status,json.loads(z.read())
            except urllib.error.HTTPError as e:return e.code,None
        try:
            status,data=post(req,base);require(status==200 and data['id']==r['id']);require(post({**req,'mode':'catalog'},base)[0]==422 and post(req,'http://other')[0]==403)
        finally:http.shutdown();http.server_close()
    check('Atlas workspace: archive digests, native replay, delay, abstention, CW, two-flow inverse and HTTP',run)

def traffic_operations():
    """Independent analytic geometry fixtures, not a catalog of real objects."""
    import numpy as np,time,tempfile
    class Linear:
        def __init__(self,r,v,epoch=core.EPOCH):
            self.r=np.array(r,dtype=float);self.v=np.array(v,dtype=float);self.jdsatepoch=2440587.5+math.floor(epoch/86400);self.jdsatepochF=(epoch%86400)/86400
        def sgp4(self,jd,fr):
            dt=((jd-2440587.5)+fr)*86400-core.EPOCH;return 0,(self.r+dt*self.v).tolist(),self.v.tolist()
        def sgp4_array(self,jd,fr):
            dt=((jd-2440587.5)+fr)*86400-core.EPOCH;return np.zeros(len(dt),dtype=int),self.r+dt[:,None]*self.v,np.broadcast_to(self.v,(len(dt),3))
    t=core.EPOCH;primary=Linear([7000,0,0],[0,0,0]);a=Linear([7000-12*27,.1,0],[12,0,0]);b=Linear([7000+5*93,0,.2],[-5,0,0]);far=Linear([7000,4,0],[0,0,0]);stale=Linear([7000,0,0],[0,0,0],epoch=t-4*86400)
    cat={25544:('ISS TEST ONLY',primary),123456:('STARLINK TEST ONLY',a),123457:('DEB TEST ONLY',b),123458:('FAR TEST ONLY',far),123459:('STALE TEST ONLY',stale)}
    def run():
        cert=core.traffic_certificate();require(cert['status']=='PASS_TRAFFIC_KINEMATIC_REPLAY' and cert['certificate']['exact_identity_verified'])
        out=core.traffic_screen(t,180,cat,gate_km=.5,step=60);found={e['id']:e for e in out['events']};require(set(found)=={123456,123457},repr(out));require(abs(found[123456]['tca']-t-27)<1e-4 and abs(found[123456]['distance_km']-.1)<1e-7 and abs(found[123457]['tca']-t-93)<1e-4);require(out['checked']==3 and out['full']==3 and out['excluded'][0]['id']==123459 and all(e['probability'] is None for e in out['events']))
        plan={'frame':'TEME','units':'km,km/s','protected':25544,'samples':[[t,7000,1,1,0,0,0],[t+90,7000,1,1,0,0,0],[t+180,7000,1,1,0,0,0]]};rev=core.traffic_plan_review(plan,cat,gate_km=.5,step=60);require(len(rev['baseline']['events'])==2 and not rev['revised']['events'] and rev['clearance'] is False)
        # Simultaneous nominal vectors, degenerate RTN/plane, and certified finite ranking.
        for e in found.values():
            g=e['geometry'];require(g['frame']=='TEME' and abs(np.linalg.norm(g['relative_position_km'])-e['distance_km'])<1e-10)
            require(abs(np.linalg.norm(g['relative_velocity_km_s'])-e['relative_speed_km_s'])<1e-10)
            plane=g['plane'];U=np.array(plane['basis_teme']);require(np.max(np.abs(U@U.T-np.eye(3)))<1e-12 and abs(np.dot(U[2],g['relative_velocity_km_s'])-e['relative_speed_km_s'])<1e-12)
            require(abs(g['range_rate_km_s'])<1e-2 and g['rtn'] is None)
        rt=core.traffic_geometry([7000,0,0],[0,7,0],[7001,2,3],[0,7,0],0.);require(rt['plane'] is None and rt['rtn']['position_km']==[1,2,3])
        baseplan={'frame':'TEME','units':'km,km/s','protected':25544,'samples':[[t,7000,0,0,0,0,0],[t+90,7000,0,0,0,0,0],[t+180,7000,0,0,0,0,0]]}
        eligible={k:v for k,v in cat.items() if k!=123459};ranking=core.traffic_plan_set({'plans':[baseplan,plan]},eligible,gate_km=.5,step=60);require(ranking['ranking']['status']=='PASS_FINITE_GEOMETRY_RANK' and ranking['ranking']['support']==[1] and ranking['clearance'] is False)
        incomplete=core.traffic_plan_set({'plans':[baseplan,plan]},cat,gate_km=.5,step=60);require(incomplete['ranking'] is None and incomplete['ranking_unavailable'])
        partial=core.traffic_screen(t,7*86400,{25544:cat[25544],123458:cat[123458]},step=120,use_atlas=False);require(partial['primary_stop']==t+3*86400 and partial['full']==0 and len(partial['partial'])==1)
        # An analytically solvable crossing: deterministic velocity; two
        # orthogonal independent Gaussian components, sigma=HBR=1 m.
        req={'ids':[25544,123456],'epoch':t,'frame':'GCRF','window_s':[-10,10],'hbr_m':1,'relative_state_m':[0,0,0,1000,0,0],'covariance_si':np.diag([0,1,1,0,0,0]).tolist(),'samples':100000,'seed':73};mc=core.traffic_pc_linear(req);truth=1-math.exp(-.5);require(mc['ci95'][0]<truth<mc['ci95'][1],repr(mc));zero=core.traffic_pc_linear({**req,'relative_state_m':[0,1000,1000,1000,0,0],'samples':1000});require(zero['hits']==0 and zero['ci95'][1]>0)
        # Many analytic fixtures, each fully sampled on a 24h time grid.
        many={25544:cat[25544],123456:cat[123456],123457:cat[123457]}
        for k in range(9998):many[200000+k]=('SYNTHETIC BENCHMARK',Linear([7000,10+k*.01,0],[0,0,0]))
        perf=core.traffic_screen(t,86400,many,gate_km=.5,step=60);require(perf['checked']==10000 and perf['sample_count']==10000*1441 and {e['id'] for e in perf['events']}=={123456,123457},repr({k:v for k,v in perf.items() if k not in ('events','partial','excluded')}))
        print('CATALOG ANALYTIC BENCHMARK',perf['checked'],perf['sample_count'],perf['seconds'],'s; NOT real SGP4; crossing TCA',found[123456]['tca']-t,found[123457]['tca']-t,'MC',mc['pc_linear'],mc['ci95'])
        # Source parser fixtures (not actual observations).
        kp=core.environment_parse('kp',b'[{"time_tag":"2026-12-06T12:00:00Z","kp_index":3}]');require(kp['kp']==3)
        neo=core.environment_parse('neo',b'{"fields":["des","cd","dist","dist_min","dist_max","v_rel"],"data":[["TEST","2026-Dec-08 12:00","0.01","0.009","0.011","12"]]}');require(neo['events'][0]['distance_au']==.01)
        # Real HTTP job/poll, with an explicitly substituted analytic catalog.
        original=core.traffic_snapshot;core.traffic_snapshot=lambda:(cat,'fixture',ROOT/'data/stations.tle',{'sources':[],'missing_groups':['fixture'],'membership':{}})
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        try:
            request=urllib.request.Request(base+'/api/traffic/scan',data=json.dumps({'t':t,'horizon':180,'gate':.5,'step':60,'sha':'fixture'}).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=10) as r:j=json.loads(r.read())
            for i in range(100):
                with urllib.request.urlopen(base+'/api/traffic/scan?job='+j['job'],timeout=10) as r:z=json.loads(r.read())
                if z['status']!='RUNNING':break
                time.sleep(.02)
            require(z['status']=='COMPLETE' and z['result']['sha256']=='fixture' and len(z['result']['events'])==2,repr(z))
            plan_request=urllib.request.Request(base+'/api/traffic/scan',data=json.dumps({'t':t,'horizon':180,'gate':.5,'step':60,'sha':'fixture','plan':plan}).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(plan_request,timeout=10) as r:j=json.loads(r.read())
            for i in range(100):
                with urllib.request.urlopen(base+'/api/traffic/scan?job='+j['job'],timeout=10) as r:z=json.loads(r.read())
                if z['status']!='RUNNING':break
                time.sleep(.02)
            require(z['status']=='COMPLETE' and z['result']['sha256']=='fixture' and len(z['result']['baseline']['events'])==2 and not z['result']['revised']['events'] and z['result']['clearance'] is False,repr(z))
            # HTTP set uses the same server job and refuses ranking with a stale object.
            set_request=urllib.request.Request(base+'/api/traffic/scan',data=json.dumps({'t':t,'horizon':180,'gate':.5,'step':60,'sha':'fixture','plan':{'plans':[baseplan,plan]}}).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(set_request,timeout=10) as r:j=json.loads(r.read())
            for i in range(100):
                with urllib.request.urlopen(base+'/api/traffic/scan?job='+j['job'],timeout=10) as r:z=json.loads(r.read())
                if z['status']!='RUNNING':break
                time.sleep(.02)
            require(z['status']=='COMPLETE' and z['result']['status']=='FINITE_GEOMETRY_COMPARISON_ONLY' and z['result']['ranking'] is None and len(z['result']['alternatives'])==2,repr(z))
            pc_request=urllib.request.Request(base+'/api/traffic/pc-linear',data=json.dumps(req).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(pc_request,timeout=10) as r:z=json.loads(r.read())
            require(z['status']=='CONDITIONAL_LINEAR_3D_MC' and z['hits']==mc['hits'] and z['ci95']==mc['ci95'],repr(z))
        finally:core.traffic_snapshot=original;http.shutdown();http.server_close()
    check('Traffic: Atlas replay, off-grid TCA, 10k analytic catalog, epoch coverage, plan rescreen, linear 3D MC and HTTP',run)


def traffic_continuous_operations():
    """Independent exact Sturm check; production bounds never use this oracle."""
    def run():
        import random,time,sympy as sp
        from fractions import Fraction as Q
        t=core.EPOCH;u=sp.Symbol('u');rng=random.Random(63234)
        def row(n,name,knots):return {'id':n,'name':name,'samples':knots}
        def sample(z,x,v=0):return [t+z,7000+x,0,0,v,0,0]
        ref=row(25544,'ISS',[sample(0,0),sample(60,0)])
        cross=row(1,'off-grid double crossing',[sample(0,2,1/60),sample(60,3,25/60)])
        touch=row(2,'boundary',[sample(0,1),sample(60,1)])
        far=row(3,'far',[sample(0,20),sample(60,20)])
        partial=row(4,'missing coverage',[sample(10,30),sample(60,30)])
        mismatch=row(5,'different knots',[sample(0,5),sample(20,0),sample(60,5)])
        randoms=[row(100+j,'random',[sample(0,rng.randint(-8,8),rng.randint(-4,4)/8),sample(60,rng.randint(-8,8),rng.randint(-4,4)/8)]) for j in range(100)]
        def payload(rows):return {'frame':'TEME','units':'km,km/s','protected':25544,'ephemerides':[ref,*rows]}
        obj=payload([cross,touch,far,partial,mismatch,*randoms]);z=core.traffic_ephemerides(obj,1.)
        require(z['atlas']['status']=='PASS_NATIVE_CUBIC_CONTROLS' and not z['clearance']);p={x['id']:x for x in z['pairs']}
        require(p[1]['status']=='RETAINED' and p[2]['status']=='RETAINED' and p[3]['status']=='CERTIFIED_EXCLUDED' and p[4]['uncovered_intervals'] and p[5]['status']=='RETAINED')
        # Independent exact Hermite polynomial via endpoint linear equations,
        # then a Sturm test of squared range minus gate^2 on every excluded interval.
        a,b,c,d=sp.symbols('a b c d');h=a+b*u+c*u**2+d*u**3
        def rat(x):return sp.Rational(Q(float(x)).numerator,Q(float(x)).denominator)
        def check_poly(raw):
            v0,v1=raw['samples'];dt=rat(v1[0])-rat(v0[0]);f=h.subs(sp.solve([h.subs(u,0)-(rat(v0[1])-7000),h.subs(u,1)-(rat(v1[1])-7000),sp.diff(h,u).subs(u,0)-dt*rat(v0[4]),sp.diff(h,u).subs(u,1)-dt*rat(v1[4])],[a,b,c,d]));f=sp.Poly(f**2-1,u)
            result=p[raw['id']];potential=f.eval(0)<=0 or f.eval(1)<=0 or f.count_roots(0,1)>0
            require(not (potential and result['status']=='CERTIFIED_EXCLUDED'),repr(result))
            for seg in result['excluded_intervals']:
                lo=(sp.Rational(seg['start_exact'])-rat(v0[0]))/dt;hi=(sp.Rational(seg['stop_exact'])-rat(v0[0]))/dt
                require(f.eval(lo)>0 and f.eval(hi)>0 and f.count_roots(lo,hi)==0,repr(seg))
            return bool(potential)
        hits=sum(check_poly(x) for x in [cross,touch,far,*randoms]);require(hits>0)
        for pair in z['pairs']:
            intervals=sorted((Q(a['start_exact']),Q(a['stop_exact'])) for key in ('excluded_intervals','candidate_intervals','uncovered_intervals') for a in pair[key]);require(intervals[0][0]==Q(t) and intervals[-1][1]==Q(t+60) and all(a[1]==b[0] for a,b in zip(intervals,intervals[1:])),repr(pair))
        # A second holdout exercises three axes, two moving trajectories, and
        # dissimilar knot grids. Reconstruct the Hermite pieces independently.
        def randrow(n,epochs):
            return row(n,'3D moving',[[t+k,7000+rng.randint(-6,6),rng.randint(-6,6),rng.randint(-6,6),*(rng.randint(-4,4)/8 for _ in range(3))] for k in epochs])
        moving=randrow(25544,[0,20,60]);others=[randrow(200+j,[0,30,60]) for j in range(30)]
        zz=core.traffic_ephemerides({'frame':'TEME','units':'km,km/s','protected':25544,'ephemerides':[moving,*others]},1.)
        def pieces(raw):
            out=[]
            for v0,v1 in zip(raw['samples'],raw['samples'][1:]):
                lo,hi=rat(v0[0]),rat(v1[0]);dt=hi-lo;coords=[]
                for axis in range(3):
                    # Independent power-basis endpoint solve in global offset time.
                    f=h.subs(sp.solve([h.subs(u,0)-rat(v0[axis+1]),h.subs(u,1)-rat(v1[axis+1]),sp.diff(h,u).subs(u,0)-dt*rat(v0[axis+4]),sp.diff(h,u).subs(u,1)-dt*rat(v1[axis+4])],[a,b,c,d]));coords.append(f.subs(u,(u-(lo-rat(t)))/dt))
                out.append((lo,hi,coords))
            return out
        primary=pieces(moving);hit3=0
        for raw,result in zip(others,zz['pairs']):
            secondary=pieces(raw);danger=False
            for l,hp,pv in primary:
                for a0,b0,qv in secondary:
                    lo,hi=max(l,a0),min(hp,b0)
                    if lo>=hi:continue
                    f=sp.Poly(sum((x-y)**2 for x,y in zip(pv,qv))-1,u);aa,bb=lo-rat(t),hi-rat(t)
                    danger|=bool(f.eval(aa)<=0 or f.eval(bb)<=0 or f.count_roots(aa,bb)>0)
                    for seg in result['excluded_intervals']:
                        a1,b1=sp.Rational(seg['start_exact']),sp.Rational(seg['stop_exact'])
                        aa,bb=max(lo,a1)-rat(t),min(hi,b1)-rat(t)
                        if aa<bb:require(f.eval(aa)>0 and f.eval(bb)>0 and f.count_roots(aa,bb)==0,repr(seg))
            hit3+=danger;require(not (danger and result['status']=='CERTIFIED_EXCLUDED'),repr(result))
        print('3D moving dissimilar-knot Sturm holdout:',len(others),'pairs;',hit3,'threshold pairs; zero false exclusions')
        # Actual previous failing counterexample at 100 m; both separated windows retained.
        exact=core.traffic_ephemerides(payload([cross]),.1);intervals=exact['pairs'][0]['candidate_intervals'];require(len(intervals)>=2 and exact['retained']==1)
        limited=core.traffic_ephemerides(payload([cross]),.1,node_budget=0);require(limited['retained']==1 and limited['pairs'][0]['candidate_intervals'][0]['reason']=='RESOURCE_OPEN')
        # Exercise the existing HTTP job with the GP loader disabled, no mock of math.
        original=core.traffic_snapshot
        def unavailable():raise ValueError('GP unavailable')
        core.traffic_snapshot=unavailable
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}'
        try:
            req=urllib.request.Request(base+'/api/traffic/scan',data=json.dumps({'ephemerides':payload([cross,far]),'gate':.1}).encode(),headers={'Origin':base,'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=10) as r:j=json.loads(r.read())
            for _ in range(100):
                with urllib.request.urlopen(base+'/api/traffic/scan?job='+j['job'],timeout=10) as r:out=json.loads(r.read())
                if out['status']!='RUNNING':break
                time.sleep(.02)
            require(out['status']=='COMPLETE' and out['result']['certified_excluded']==1 and out['result']['retained']==1,repr(out))
        finally:core.traffic_snapshot=original;http.shutdown();http.server_close()
        print('Continuous cubic independent Sturm:',103,'pairs;',hits,'threshold pairs; zero false exclusions; complete interval partition; offline HTTP PASS')
        # Same prepared catalog for the old and new representations; no real SGP4.
        catalog={25544:('ISS',core.TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':ref['samples']}))}
        for raw in [cross,touch,*[row(i,'far',[sample(0,20+i%100),sample(60,20+i%100)]) for i in range(3,10001)]]:
            catalog[raw['id']]=(raw['name'],core.TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':raw['samples']}))
        core.traffic_certificate();old=core.traffic_screen(t,60,catalog,1.,60.,planned_primary=catalog[25544][1]);new=core.traffic_continuous(t,60,catalog,1.)
        require(new['certified_excluded']==9998 and new['retained']==2 and not any(e['id']==1 for e in old['events']))
        print('Identical synthetic 10k cubic catalog: sampled seconds',old['seconds'],'continuous seconds',new['seconds'],'excluded',new['certified_excluded'],'retained',new['retained'])

    check('Continuous imported ephemerides: native replay, exact Sturm, coverage, resource-open, offline HTTP',run)


def spatial_geometry(render=False):
    """Native Three.js geometry execution in Node; optional independent VTK/EGL rasterization."""
    import subprocess,shutil,tempfile
    if not shutil.which('node'):
        results.append(('Three.js spatial geometry','BLOCKED','Node not installed'));return
    src=(ROOT/'web/app.js').read_text();lab=src[src.index('function makeAirLab()'):src.index('function loadEarthMap()')];frame=src[src.index('function localFrame('):src.index('function setViewFill(')];snapshot={'iss':{k:core.state(core.EPOCH)['iss'][k] for k in ('r','v')}};next_snapshot={'iss':{k:core.state(core.EPOCH+1200)['iss'][k] for k in ('r','v')}}
    code='import fs from "node:fs"; import * as T from '+json.dumps((ROOT/'web/vendor/three.module.min.js').as_uri())+';\nconst assetFile='+json.dumps(str(ROOT/'web/assets/iss.glb'))+';\n'+"let labCutaway,labShell,labFan,labFlowGroup,labArrows,labLabels; const toV=r=>new T.Vector3(r[0],r[2],-r[1]);\n"+lab+frame+'\n'+"const d="+json.dumps(snapshot)+",next="+json.dumps(next_snapshot)+";\n"+r"""
const f=localFrame(d),n=localFrame(next),dq=n.q.clone().multiply(f.q.clone().invert());const g=makeAirLab();g.updateMatrixWorld(true);
const {dir:view,up}=cameraDirection(d,"horizon");
const out={orthogonality:[f.radial.dot(f.along),f.radial.dot(f.normal),f.along.dot(f.normal)],handedness:f.normal.clone().cross(f.along).dot(f.radial),tracking:f.radial.clone().applyQuaternion(dq).distanceTo(n.radial),upDot:up.dot(view),limbAngle:Math.acos(view.dot(f.radial))*180/Math.PI,bedLabels:labLabels.length,arrows:labArrows.length,beads:0,meshes:0,worldBounds:new T.Box3().setFromObject(g).getSize(new T.Vector3()).toArray()};
g.traverse(o=>{if(o.isMesh)out.meshes++;if(o.isInstancedMesh)out.beads+=o.count});
const bytes=fs.readFileSync(assetFile),doc=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());const local=[];const partPoints=[];const primitiveBounds=[];
function walk(idx,parent){const n=doc.nodes[idx],mat=n.matrix?new T.Matrix4().fromArray(n.matrix):new T.Matrix4().compose(new T.Vector3(...(n.translation||[0,0,0])),new T.Quaternion(...(n.rotation||[0,0,0,1])),new T.Vector3(...(n.scale||[1,1,1]))),world=parent.clone().multiply(mat);if(n.mesh!==undefined)for(const prim of doc.meshes[n.mesh].primitives){const a=doc.accessors[prim.attributes.POSITION];if(!a.min||!a.max)throw Error('Missing accessor bounds');const cb=boxCorners(new T.Box3(new T.Vector3(...a.min),new T.Vector3(...a.max))).map(p=>p.applyMatrix4(world));primitiveBounds.push([idx,new T.Box3().setFromPoints(cb)]);for(const v of cb){local.push(v);if(idx===22)partPoints.push(v.clone());}}for(const child of n.children||[])walk(child,world);}
for(const idx of doc.scenes[doc.scene||0].nodes)walk(idx,new T.Matrix4());const mid=new T.Box3().setFromPoints(local).getCenter(new T.Vector3());out.hull=primitiveBounds.map(([id,b])=>[id,...b.min.clone().sub(mid).toArray().map(v=>Math.floor(v*1000)/1000),...b.max.clone().sub(mid).toArray().map(v=>Math.ceil(v*1000)/1000)]);const points=local.map(v=>v.clone().sub(mid).multiplyScalar(.001).applyQuaternion(f.q));out.fitPoints=points.length;out.frames=[];out.partFrames=[];const pp=partPoints.map(v=>v.clone().sub(mid).multiplyScalar(.001).applyQuaternion(f.q));const pb=new T.Box3().setFromPoints(pp),pc=pb.getCenter(new T.Vector3());
for(const aspect of [1.15,1.8,2.4,3.0]){const {dir,up}=cameraDirection(d,'horizon'),dist=frameDistance(boxCorners(pb),pc,dir,up,42,aspect,.83,.80),cam=new T.PerspectiveCamera(42,aspect,.00005,20000);cam.position.copy(pc).addScaledVector(dir,dist);cam.up.copy(up);cam.lookAt(pc);cam.updateMatrixWorld(true);const p=pp.map(v=>v.clone().project(cam));out.partFrames.push({aspect,dist,maxX:Math.max(...p.map(v=>Math.abs(v.x))),maxY:Math.max(...p.map(v=>Math.abs(v.y)))});}

for(const aspect of [1.15,1.8,2.4,3.0])for(const preset of ['horizon','nadir','side']){const {dir,up}=cameraDirection(d,preset),center=new T.Vector3(),dist=frameDistance(points,center,dir,up,42,aspect,.89,.89),cam=new T.PerspectiveCamera(42,aspect,.00005,20000);cam.position.copy(dir).multiplyScalar(dist);cam.up.copy(up);cam.lookAt(center);cam.updateMatrixWorld(true);const p=points.map(v=>v.clone().project(cam));out.frames.push({aspect,preset,dist,maxX:Math.max(...p.map(v=>Math.abs(v.x))),maxY:Math.max(...p.map(v=>Math.abs(v.y))),minDepth:Math.min(...p.map(v=>v.z)),maxDepth:Math.max(...p.map(v=>v.z))});}
function exportView(cut){labCutaway.visible=cut;labShell.visible=!cut;labFlowGroup.visible=false;g.updateMatrixWorld(true);const buckets=new Map(),v=new T.Vector3(),m=new T.Matrix4(),w=new T.Matrix4();g.traverseVisible(o=>{if(!o.isMesh)return;const geom=o.geometry,pos=geom.attributes.position,idx=geom.index,mat=o.material,col=mat.color?.toArray()||[.4,.4,.4],key=JSON.stringify(col),a=buckets.get(key)||{color:col,vertices:[],indices:[]};buckets.set(key,a);for(let z=0;z<(o.isInstancedMesh?o.count:1);z++){w.copy(o.matrixWorld);if(o.isInstancedMesh){o.getMatrixAt(z,m);w.multiply(m)}let base=a.vertices.length/3;for(let i=0;i<pos.count;i++){v.fromBufferAttribute(pos,i).applyMatrix4(w).multiplyScalar(1000);a.vertices.push(v.x,v.y,v.z)}for(let i=0;i<(idx?idx.count:pos.count);i++)a.indices.push(base+(idx?idx.getX(i):i));}});return [...buckets.values()];}
if(process.argv[1]==='render'){out.closed=exportView(false);out.cutaway=exportView(true)}console.log(JSON.stringify(out));
"""
    equipment=src[src.index('const interiorSpecs='):src.index('function makeDockCraft(')]+'\n'+src[src.index('function buildTrainingEquipment('):src.index('function getTrainingEquipment(')]
    equipment+= '\n'+src[src.index('function schoolAssemblyApply('):src.index('function schoolAssemblyHTML(')]
    equipment_check=r"""
const scene=new T.Scene(),equipmentModels=new Map();out.training={};
for(const key of ['eps','thermal','water','oga','pressure','cmg','radio','capture',...completionModels]){
 const m=buildTrainingEquipment(key),fallback=buildTrainingEquipment(key,false);m.group.updateMatrixWorld(true);
 const bounds=new T.Box3().setFromObject(m.group);let meshes=0,triangles=0;
 m.group.traverse(o=>{if(!o.isMesh)return;const p=o.geometry.attributes.position,ix=o.geometry.index;meshes++;triangles+=(ix?ix.count:p.count)/3;if(!Array.from(p.array).every(Number.isFinite)||ix&&Array.from(ix.array).some(i=>i<0||i>=p.count))throw Error(key+' invalid mesh');});
 for(let j=0;j<m.parts.length;j++){let count=0;m.parts[j].object.traverse(o=>{if(o.isMesh){count++;if(o.userData.trainingPart!==j)throw Error(key+' part map');}});if(!count||m.parts[j].name!==fallback.parts[j].name||m.parts[j].desc!==fallback.parts[j].desc)throw Error(key+' metadata');}
 if(m.parts.length<3||!meshes||bounds.isEmpty()||!bounds.getSize(new T.Vector3()).toArray().every(v=>v>0&&v<(m.completion?.030:.01)))throw Error(key+' bounds');
 const st={spread:1,isolated:null,removed:[]};schoolAssemblyApply(m,st);if(m.parts.every(p=>p.object.position.distanceTo(new T.Vector3(...p.pos))===0))throw Error(key+' not exploded');st.isolated=1;schoolAssemblyApply(m,st);if(m.parts.filter(p=>p.object.visible).length!==1||!m.parts[1].object.visible)throw Error(key+' isolate');st.isolated=null;st.removed=[0];schoolAssemblyApply(m,st);if(m.parts[0].object.visible||!m.parts[1].object.visible)throw Error(key+' remove');st.spread=0;st.removed=[];schoolAssemblyApply(m,st);if(m.parts.some(p=>!p.object.visible||p.object.position.distanceTo(new T.Vector3(...p.pos))>1e-12)||m.group.children.some(p=>!p.visible&&!m.flowMarkers.some(f=>f.markers.includes(p))))throw Error(key+' reset');if(!m.completion){st.section=true;schoolAssemblyApply(m,st);if(!m.section?.visible||!m.section.children.length||m.normal.some(o=>o.visible))throw Error(key+' section');st.section=false;schoolAssemblyApply(m,st);if(m.section.visible||m.normal.some(o=>!o.visible))throw Error(key+' section reset');}
 if(m.completion){const dims=bounds.getSize(new T.Vector3()).multiplyScalar(1000).toArray();const seen=new Set();for(const p of m.parts){const own=new Set();p.object.traverse(o=>{if(o.isMesh)own.add(o.material)});for(const mat of own){if(seen.has(mat))throw Error(key+' shared highlight material');seen.add(mat);}}if(key.endsWith('_ms')&&(Math.abs(dims[0]-10.7)>.03||Math.abs(dims[2]-7.42)>.03||Math.abs(bounds.min.z)>1e-8))throw Error(key+' nominal extent '+dims+' nose '+bounds.min.z);if(key==='prichal'&&m.parts.length!==7)throw Error('six ports');if(key==='nauka_prichal'&&m.parts.length!==11)throw Error('module assembly');for(const aspect of [1.15,1.8,2.4]){const center=bounds.getCenter(new T.Vector3()),dir=new T.Vector3(.42,.18,1).normalize(),up=new T.Vector3(0,1,0),dist=frameDistance(boxCorners(bounds),center,dir,up,42,aspect,.84,.83),cam=new T.PerspectiveCamera(42,aspect,.00001,1);cam.position.copy(center).addScaledVector(dir,dist);cam.lookAt(center);cam.updateMatrixWorld(true);if(boxCorners(bounds).map(v=>v.project(cam)).some(v=>Math.abs(v.x)>.841||Math.abs(v.y)>.831))throw Error(key+' framing');}}
 out.training[key]={parts:m.parts.length,meshes,triangles,bounds_m:bounds.getSize(new T.Vector3()).multiplyScalar(1000).toArray()};
}
"""
    code=code.replace('console.log(JSON.stringify(out));',equipment+'\n'+equipment_check+'\nconsole.log(JSON.stringify(out));')
    def run():
        data=json.loads(subprocess.check_output(['node','--input-type=module','-e',code,'render' if render else 'test'],text=True,timeout=45));require(max(map(abs,data['orthogonality']))<1e-12 and data['handedness']>1-1e-12 and data['tracking']<1e-12 and abs(data['upDot'])<1e-12 and 58<data['limbAngle']<68 and all(x['maxX']<=.89 and x['maxY']<=.89 and -1<x['minDepth']<=x['maxDepth']<1 for x in data['frames']) and data['fitPoints']>=2000 and all(x['maxX']<=.83 and x['maxY']<=.80 for x in data['partFrames']),repr(data));require(data['bedLabels']==4 and data['arrows']==7 and data['beads']>300 and data['meshes']>150 and all(0<x<.004 for x in data['worldBounds']),repr({k:v for k,v in data.items() if k not in ('closed','cutaway')}));require(data['hull']==json.loads(src.split('const DOCK_HULL=',1)[1].split(';',1)[0]),'hull cache provenance');print('Three geometry:',{k:v for k,v in data.items() if k not in ('closed','cutaway','hull')})
        if render:
            render_geometry_evidence(data)
    check('Native Three.js geometry and local orbital camera frame',run)
    def celestial_geometry():
        # Execute actual browser helper source with Three.js; recorder checks pass order, not GPU pixels.
        import random
        rng=random.Random(41);epochs=[946728000,0,core.EPOCH]+[rng.uniform(1700000000,2000000000) for _ in range(100)]
        expected=[[t,core.gmst(t)] for t in epochs]
        helper=src[src.index('// R42: offline real J2000'):src.index('function init3D()')]
        rotation=src[src.index('function smoothEarthRotation()'):src.index('function requestDraw()')]
        setup=r"""
let celestialScene=null,celestialCamera=null,celestialStars=null,celestialBodies={},celestialReport=null,earthVisualRotation=NaN;
const scene=new T.Scene();scene.background=new T.Color(0x020811);const camera=new T.PerspectiveCamera(42,1.6,.00005,20000);camera.lookAt(0,0,-1);const planetMeshes={};
for(const [k,r,pos] of [['moon',1737.4,[0,0,-384400]],['sun',695700,[0,0,-149597870.7]]]){const m=new T.Mesh(new T.SphereGeometry(1,16,8),new T.MeshBasicMaterial());m.scale.setScalar(r);m.position.set(...pos);planetMeshes[k]=m;scene.add(m);}
const earth=new T.Mesh(),cloudMesh=new T.Mesh(),S={snapshot:{epoch:1796750000},focus:'iss',playing:false,t:1796750000,speed:60},document={hidden:false};let lab=false;const trainingLabActive=()=>lab;let last=performance.now();
const trace=[];let fail=false;const renderer={toneMappingExposure:1.15,autoClear:true,render:(s,c)=>{trace.push([s===scene?'local':'sky',renderer.autoClear,s.background!==null,planetMeshes.moon.visible,planetMeshes.sun.visible]);if(fail&&s===scene)throw Error('test');},clearDepth:()=>trace.push(['depth'])};
"""
        test=r"""
initCelestialLayer();assert.equal(celestialStars.geometry.attributes.position.count,58);assert.equal(celestialStars.material.depthWrite,false);
assert.ok(skyDirection(0,0).distanceTo(new T.Vector3(1,0,0))<1e-14);assert.ok(skyDirection(6,0).distanceTo(new T.Vector3(0,0,-1))<1e-14);assert.ok(skyDirection(0,90).distanceTo(new T.Vector3(0,1,0))<1e-14);
assert.ok(skyDirection(6.752464167,-16.716108333).distanceTo(skyDirection(...skyNavigationRows[17].slice(0,2)))<1e-7);assert.throws(()=>skyStarGeometry([[24,0,0]]));assert.throws(()=>skyStarGeometry([[0,91,0]]));assert.throws(()=>skyStarGeometry([[0,0,NaN]]));
const c2=new T.PerspectiveCamera(42,1.6,.01,20000);c2.lookAt(0,0,-1);c2.updateMatrixWorld(true);const eye=c2.position.clone();const lit=skyExposureTarget(c2,eye);c2.lookAt(0,0,1);c2.updateMatrixWorld(true);const dark=skyExposureTarget(c2,eye);assert.ok(lit.sunVisible&&!dark.sunVisible&&lit.target<dark.target);assert.equal(skyExposureStep(c2,2.4,0),2.4);const down=skyExposureStep(c2,.22,300);assert.ok(down>.22&&down<2.4);const up=skyExposureStep(c2,2.4,600);assert.ok(up>down&&up<2.4);
const ep=new T.Mesh();ep.position.set(0,0,-10000);ep.scale.setScalar(6378);planetMeshes.earth=ep;c2.lookAt(0,0,-1);c2.updateMatrixWorld(true);assert.ok(!skyExposureTarget(c2,eye).sunVisible);ep.position.set(6378,0,-10000);const partial=skyExposureTarget(c2,eye).sunFraction;assert.ok(partial>0&&partial<1,'partial photosphere '+partial);delete planetMeshes.earth;
let maxerr=0;for(const [t,e] of expected){const d=visualEarthAngle(t)-e;maxerr=Math.max(maxerr,Math.abs(Math.atan2(Math.sin(d),Math.cos(d))))}assert.ok(maxerr<1e-7,maxerr);
for(const k of ['moon','sun']){const m=planetMeshes[k],a=celestialAngularPlacement(m.position,m.scale.x,camera.position,k==='moon'?3:6);assert.ok(Math.abs(a.radius/a.position.length()-m.scale.x/a.distance)<1e-14);assert.ok(Math.abs(a.diameter*180/Math.PI-.52)<.02);}
const original=Object.fromEntries(Object.entries(planetMeshes).map(([k,m])=>[k,m.position.clone()]));
renderSpaceFrame(camera);assert.deepEqual(trace,[['sky',true,true,false,false],['depth'],['local',false,false,false,false]]);assert.ok(celestialReport.bodies.moon.inView&&celestialReport.bodies.sun.inView);assert.equal(celestialReport.bodies.moon.layer,'angular');assert.equal(celestialReport.bodies.sun.layer,'angular');assert.ok(planetMeshes.moon.visible&&planetMeshes.sun.visible&&scene.background&&renderer.autoClear);for(const [k,m] of Object.entries(planetMeshes))assert.ok(m.position.equals(original[k]));
camera.lookAt(0,0,1);renderSpaceFrame(camera);assert.ok(!celestialReport.bodies.moon.inView&&!celestialReport.bodies.sun.inView);camera.lookAt(0,0,-1);camera.far=1e6;renderSpaceFrame(camera);assert.equal(celestialReport.bodies.moon.layer,'physical');assert.equal(celestialReport.bodies.sun.layer,'angular');
fail=true;try{renderSpaceFrame(camera)}catch(e){assert.equal(e.message,'test')}assert.ok(planetMeshes.moon.visible&&planetMeshes.sun.visible&&scene.background&&renderer.autoClear);assert.equal(renderer.toneMappingExposure,1.15);fail=false;
trace.length=0;lab=true;renderSpaceFrame(camera);assert.equal(trace.length,1);assert.equal(trace[0][0],'local');lab=false;
assert.equal(smoothEarthRotation(),false);assert.equal(earth.rotation.y,visualEarthAngle(S.snapshot.epoch));S.playing=true;S.t+=600;last=performance.now();assert.equal(smoothEarthRotation(),true);assert.ok(Math.abs(earth.rotation.y-visualEarthAngle(S.t))<.001);assert.equal(earth.rotation.y,cloudMesh.rotation.y);S.playing=false;assert.equal(smoothEarthRotation(),false);assert.equal(earth.rotation.y,visualEarthAngle(S.snapshot.epoch));console.log(JSON.stringify({gmstMaxRad:maxerr,epochs:expected.length,stars:58,skyDepthAndVisibility:true,pauseAndClouds:true}));
"""
        js='import * as T from '+json.dumps((ROOT/'web/vendor/three.module.min.js').as_uri())+';import assert from "node:assert/strict";const expected='+json.dumps(expected)+';\n'+setup+helper+rotation+test
        print('Celestial render contract (no GPU):',json.loads(subprocess.check_output(['node','--input-type=module','-e',js],text=True,timeout=20)))
    check('Inertial sky geometry, angular projection, render-state isolation and continuous GMST (Node)',celestial_geometry)
    def docking_physics():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        test=r"""
const require=(p,m)=>{if(!p)throw Error(m)};let result=[];
for(const port of Object.keys(DOCK_PORTS)){
 const s={port,n:.00113,start:0,events:[{t:0,kind:'mode',value:'auto'}],cache:null};let x=dockReplay(s,1000);require(x.contact==='none'&&x.phase===2,'must hold for permission');s.events.push({t:1000,kind:'approach'});s.cache=null;x=dockReplay(s,1300);const start=dockRead(dockInitial(port));require(start.rho>900&&start.lat>500&&!start.inside,'not offset');require(x.contact==='soft'&&!x.failure,'automatic did not capture '+port);let captured=x.contactTime;s.events.push({t:1300,kind:'latch'});s.cache=null;x=dockReplay(s,1300);require(x.contact==='hard','latch');let a=dockReplay(s,500);require(a.contact==='none','rewind');let b=dockReplay(s,1300);require(b.contact==='hard'&&b.contactTime===captured,'deterministic replay');result.push({port,captured,initial:start.rho,offset:start.lat});}
let c=dockInitial(),r=c.r.slice(),v=c.v.slice(),n=c.n,t=200,C=Math.cos(n*t),S=Math.sin(n*t);let expected=[(4-3*C)*r[0]+S/n*v[0]+2*(1-C)/n*v[1],6*(S-n*t)*r[0]+r[1]-2*(1-C)/n*v[0]+(4*S-3*n*t)/n*v[1],C*r[2]+S/n*v[2]];for(let i=0;i<800;i++)dockStep(c,.25);let err=dnorm(dsub(c.r,expected));require(err<1e-6,'CW analytic '+err);
let f=dockInitial();dockCommand(f,{kind:'mode',value:'auto'});dockCommand(f,{kind:'fault',value:'kurs'});require(f.mode==='hold','Kurs fault');dockCommand(f,{kind:'mode',value:'toru'});require(f.mode==='hold','TORU not allowed for Soyuz');let pr=dockInitial('zvezda',.00113,undefined,'progress');dockCommand(pr,{kind:'mode',value:'toru'});dockCommand(pr,{kind:'fault',value:'video'});require(pr.mode==='hold','video fault');let z=dockInitial();dockCommand(z,{kind:'latch'});require(z.contact==='none','premature latch');let b=dockBasis('zvezda');z.r=dadd(b.offset,dockToRTN(b,[.01,1,0]));z.v=dockToRTN(b,[-1,0,0]);dockStep(z,.25);require(z.failure&&z.contact==='none','bad contact');console.log(JSON.stringify({result,err}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+test],text=True,timeout=45));print('Docking independently checked:',out)
    check('Docking CW analytic coast, off-axis start, 3 automatic approaches, latch, deterministic replay, fault and invalid contact',docking_physics)
    def preparation_lifecycle():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        test=r"""
const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
const sw=(x,k,on=true)=>dockCommand(x,{kind:'prepSwitch',value:k,enabled:on});
const sys=(x,k,on=true)=>dockCommand(x,{kind:'system',value:k,enabled:on});
const x=dockInitial('zvezda',.00113,undefined,'soyuz',true);
assert(!dockBus(x)&&!dockOn(x,'thrust')&&!x.nav,'cold state');
sw(x,'arm');sys(x,'thrust');dockCommand(x,{kind:'prepConfirm'});dockCommand(x,{kind:'mode',value:'auto'});dockCommand(x,{kind:'pulse',axis:0,sign:1,duration:1});
assert(!x.prep.arm&&!x.systems.thrust&&!x.prep.confirmed&&x.mode==='coast'&&!x.pulse,'out of order rejected');
for(const k of ['source','bus','comm','feed','arm'])sw(x,k);
for(const k of Object.keys(DOCK_SYSTEMS))sys(x,k);
assert(dockPrepChecks(x).every(a=>a[1])&&!dockOn(x,'thrust'),'ready but not confirmed');
dockCommand(x,{kind:'mode',value:'auto'});assert(x.mode==='coast','confirmation required');
dockCommand(x,{kind:'prepConfirm'});assert(x.prep.confirmed&&dockOn(x,'thrust'),'confirmed');
dockCommand(x,{kind:'mode',value:'auto'});let phaseSeen=new Set(),turnSeen=false,permitAt=null;for(let i=0;i<6000;i++){if(!x.prep.turned&&x.mode==='auto')turnSeen=true;if(permitAt===null&&dockApproachReady(x)){permitAt=x.t;dockCommand(x,{kind:'approach'});}dockStep(x,.25);phaseSeen.add(x.phase)}
assert(!x.failure&&x.contact==='soft'&&x.propellant>0&&phaseSeen.size===4&&turnSeen&&x.prep.turned,'cold start through turn to soft contact');
dockCommand(x,{kind:'latch'});assert(x.contact==='hard','latch');dockCommand(x,{kind:'prepSecure'});assert(!x.prep.secured,'premature completion blocked');
sys(x,'thrust',false);sw(x,'arm',false);sw(x,'feed',false);dockCommand(x,{kind:'prepSecure'});assert(x.prep.secured&&x.contact==='hard'&&x.actuation.total===0,'secured after latch');
const y=dockInitial('zvezda',.00113,undefined,'soyuz',true);for(const k of ['source','bus','comm','feed','arm'])sw(y,k);for(const k of Object.keys(DOCK_SYSTEMS))sys(y,k);dockCommand(y,{kind:'prepConfirm'});dockCommand(y,{kind:'mode',value:'manual'});dockCommand(y,{kind:'pulse',axis:0,sign:1,duration:2});dockStep(y,.25);assert(y.actuation.total>0,'pre-cut thrust');sw(y,'bus',false);assert(!y.prep.confirmed&&!y.nav&&!y.pulse&&!dockOn(y,'thrust')&&y.actuation.total===0,'bus isolation');dockStep(y,.25);assert(y.actuation.total===0,'no thrust after cut');
const fallback=dockInitial('zvezda',.00113,undefined,'soyuz',true);for(const k of ['source','bus','comm','feed','arm'])sw(fallback,k);for(const k of Object.keys(DOCK_SYSTEMS))sys(fallback,k);dockCommand(fallback,{kind:'prepConfirm'});dockCommand(fallback,{kind:'mode',value:'auto'});dockCommand(fallback,{kind:'fault',value:'kurs'});assert(fallback.mode==='coast'&&!navReport(fallback).valid&&fallback.prep.confirmed,'radio fault disarms auto, not prepared propulsion');dockCommand(fallback,{kind:'mode',value:'manual'});dockCommand(fallback,{kind:'pulse',axis:0,sign:1,duration:.25});dockStep(fallback,.25);assert(fallback.actuation.total>0,'degraded manual fallback');
const z=dockInitial('zvezda',.00113,undefined,'soyuz',true);sw(z,'source');sw(z,'bus');z.prep.energy=.000001;dockStep(z,.25);assert(!dockBus(z)&&z.prep.energy===0,'energy exhaustion');
const ev=[...['source','bus','comm','feed','arm'].map(value=>({t:0,kind:'prepSwitch',value,enabled:true})),...Object.keys(DOCK_SYSTEMS).map(value=>({t:0,kind:'system',value,enabled:true})),{t:0,kind:'prepConfirm'},{t:0,kind:'mode',value:'manual'},{t:0,kind:'pulse',axis:0,sign:1,duration:1},{t:2,kind:'prepSwitch',value:'bus',enabled:false}];let ss={port:'zvezda',n:.00113,start:0,cold:true,events:ev,cache:null};let end=JSON.stringify(dockReplay(ss,4));dockReplay(ss,1);assert(JSON.stringify(dockReplay(ss,4))===end,'cold replay');
console.log(JSON.stringify({contact:x.contact,secured:x.prep.secured,energy:x.prep.energy,propellant:x.propellant,permitAt,contactTime:x.contactTime,phases:[...phaseSeen]}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+test],text=True,timeout=45));print('Cold lifecycle:',out)
    check('Cold preparation, turn, capture and shutdown, manual fallback, invalid order, power depletion and deterministic replay',preparation_lifecycle)
    def docking_replay_operator():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        guidance=src[src.index('function dockNextAction('):src.index('function dockUpdate(')]
        test=r"""
const assert=(p,m)=>{if(!p)throw Error(m)};
const prep=[...['source','bus','comm','feed','arm'].map(value=>({t:0,kind:'prepSwitch',value,enabled:true})),...Object.keys(DOCK_SYSTEMS).map(value=>({t:0,kind:'system',value,enabled:true})),{t:0,kind:'prepConfirm'},{t:0,kind:'mode',value:'auto'}];
let timings=[];
for(const ship of Object.keys(DOCK_SHIPS))for(const port of Object.keys(DOCK_PORTS)){
 const s={port,ship,n:.00113,start:0,cold:true,events:structuredClone(prep),cache:null};let x,permitAt=null,contactAt=null,latchAt=null;for(let t=0;t<=1700;t+=.25){x=dockReplay(s,t);if(permitAt===null&&dockApproachReady(x)){permitAt=t;assert(dockNextAction(x,true).includes('ДОПУСК'),'permit hint');s.events.push({t,kind:'approach'});dockInvalidateAbsolute(s,t);x=dockReplay(s,t);}if(x.contact==='soft'&&contactAt===null)contactAt=t;if(dockLatchReady(x)){latchAt=t;assert(dockNextAction(x,true).includes('СЦЕПЛЕНИЕ'),'latch hint');s.events.push({t,kind:'latch'});dockInvalidateAbsolute(s,t);x=dockReplay(s,t);break;}if(x.failure)throw Error(port+' '+ship+' '+x.failure);}
 assert(x.contact==='hard'&&permitAt!==null&&contactAt!==null&&latchAt!==null,'complete');for(const c of [{kind:'system',value:'thrust',enabled:false},{kind:'prepSwitch',value:'arm',enabled:false},{kind:'prepSwitch',value:'feed',enabled:false},{kind:'prepSecure'}])dockCommand(x,c);assert(x.prep.secured,'secure');timings.push({ship,port,permitAt,contactAt,latchAt});
}
const s={port:'zvezda',ship:'soyuz',n:.00113,start:0,cold:true,events:structuredClone(prep),cache:null};dockReplay(s,1000);let before=JSON.stringify(s.cache);for(let t=990;t<=999;t+=.5){const x=dockAbsoluteAt(s,t);const ref=dockReplay({...s,cache:null},t);assert(JSON.stringify(x)===JSON.stringify(ref),'absolute mismatch '+t);}assert(JSON.stringify(s.cache)===before,'live state corrupted');s.absolute=null;const a=performance.now();for(let t=990;t<=999;t+=.5)dockReplay({...s,cache:null},t);const old=performance.now()-a;s.absolute=null;const b=performance.now();for(let t=990;t<=999;t+=.5)dockAbsoluteAt(s,t);const fast=performance.now()-b;
const x=dockReplay(s,1000);s.events.push({t:1000,kind:'approach'});dockInvalidateAbsolute(s,1000);dockReplay(s,1001);const after=dockAbsoluteAt(s,1000.5);assert(JSON.stringify(after)===JSON.stringify(dockReplay({...s,cache:null},1000.5)),'event invalidation');const rew=dockAbsoluteAt(s,800);assert(JSON.stringify(rew)===JSON.stringify(dockReplay({...s,cache:null},800)),'rewind');console.log(JSON.stringify({timings,old,fast,ratio:old/fast,exactCompare:true,liveUnchanged:true}));

"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+guidance+test],text=True,timeout=90));require(len(out['timings'])==6 and out['exactCompare'] and out['liveUnchanged'],repr(out));print('Docking operator replay:',out)
    check('Cold operator lifecycle on both ships/all ports, incremental snapshot replay, event invalidation and rewind',docking_replay_operator)
    def engineering_dynamics():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        pad=src[src.index('function dockGamepadAxes('):src.index('\nlet dockPadTick=')]
        code=r"""
const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
// Independent torque-free rigid-body invariants in inertial (n=0) frame.
let x=dockInitial('zvezda',0);x.w=[.08,-.05,.13];const I=DOCK_SHIPS[x.ship].inertia, E=x=>.5*ddot(x.w,x.w.map((w,i)=>w*I[i])),H=x=>qrot(x.q,x.w.map((w,i)=>w*I[i]));const e0=E(x),h0=H(x);for(let i=0;i<4000;i++)dockRotate(x,.01,[0,0,0]);const energy=Math.abs(E(x)-e0)/e0, momentum=dnorm(dsub(H(x),h0))/dnorm(h0);assert(energy<1e-9&&momentum<1e-9&&Math.abs(dnorm(x.q)-1)<1e-12,'rigid body invariants');
// Correct inverse-frame geometry and general attitude versus the established Euler reference.
for(let i=0;i<30;i++){const a=[.3*i-.5,.02*i-.35,.05*i-.7],v=[.1,.2,-.4],z=qrot(dockQ(a),[v[1],v[2],v[0]]),b=dockBodyVector(v,a);assert(dnorm(dsub([z[2],z[0],z[1]],b))<1e-12,'attitude basis');}
// Held samples, independent laser gating, channel failure and cross-mode command rejection.
let f=dockInitial(),s0=dockSensors(f);dockStep(f,.25);let s1=dockSensors(f);assert(s1.range===s0.range&&s1.age===.25,'sample clock');dockCommand(f,{kind:'fault',value:'kurs'});assert(dockSensors(f).range===null&&dockSensors(f).closing===null,'radio failure');dockCommand(f,{kind:'mode',value:'toru'});assert(f.mode==='coast','wrong ship');dockCommand(f,{kind:'pulse',axis:0,sign:1,duration:1});assert(!f.pulse,'manual command in coast');
// Geometry-based no-go, distinct from port-only check.
let c=dockInitial('zvezda'),b=dockBasis(c.port);c.q=[0,0,0,1];c.ang=[0,0,0];c.r=[0,0,0];c.v=[0,0,0];const margin=dockHullClearance(c).otherMargin;assert(margin<0,'station hull overlap');dockStep(c,.25);assert(c.failure,'hull must block');
// All ports, both spacecraft; capture permission, propellant and peak model contact load.
let rows=[];for(const ship of Object.keys(DOCK_SHIPS))for(const port of Object.keys(DOCK_PORTS)){let a=dockInitial(port,.00113,undefined,ship);dockCommand(a,{kind:'mode',value:'auto'});for(let i=0;i<5200;i++){if(a.t===1000)dockCommand(a,{kind:'approach'});dockStep(a,.25)}assert(!a.failure&&a.contact==='soft'&&a.peakLoad>0&&a.propellant>0&&a.propellant<350,'contact '+port+' '+ship);dockCommand(a,{kind:'latch'});assert(a.contact==='hard'&&dnorm(a.v)===0&&dockRead(a).rho===0,'hard constraint');rows.push({port,ship,t:a.contactTime,load:a.peakLoad,propellant:a.propellant});}
let g={mapping:'standard',axes:[.5,-.5,.4,-.3],buttons:Array.from({length:8},()=>({pressed:false,value:0}))};assert(dnorm(dockGamepadAxes(g))===0,'deadman');g.buttons[0].pressed=true;g.buttons[7].value=.8;assert(dockGamepadAxes(g)[0]===.8&&dockGamepadAxes(g)[1]>0,'mapping');let j=dockInitial();dockCommand(j,{kind:'mode',value:'manual'});dockCommand(j,{kind:'vector',axes:[.5,0,0,0,0,0]});assert(j.pulse&&j.pulse.until===.25,'vector duration');dockCommand(j,{kind:'cancel'});assert(!j.pulse,'cancel');console.log(JSON.stringify({energy,momentum,margin,rows}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+pad+code],text=True,timeout=60));print('Engineering dynamics:',out)
    check('Rigid-body invariants, sampled sensors, hull gate, both ship families, hard constraint and input contract',engineering_dynamics)
    def independent_navigation():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        code=r"""
const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
function covariance(P){const L=navEye().map(r=>r.map(()=>0));for(let i=0;i<6;i++)for(let j=0;j<=i;j++){assert(Number.isFinite(P[i][j])&&Math.abs(P[i][j]-P[j][i])<1e-10,'covariance symmetry');let v=P[i][j];for(let k=0;k<j;k++)v-=L[i][k]*L[j][k];if(i===j){assert(v>0,'nonpositive covariance');L[i][j]=Math.sqrt(v)}else L[i][j]=v/L[j][j];}}
let rows=[];for(const ship of Object.keys(DOCK_SHIPS))for(const port of Object.keys(DOCK_PORTS)){let x=dockInitial(port,.00113,undefined,ship);assert(dnorm(dsub(x.nav.y.slice(3),x.v))>.05,'initial velocity leaked truth');dockCommand(x,{kind:'mode',value:'auto'});let ep=0,ev=0;for(let i=0;i<5200;i++){if(x.t===1000){assert(dockApproachReady(x),'estimated permission');dockCommand(x,{kind:'approach'});}dockStep(x,.25);if(x.t>30&&x.contact==='none'){ep=Math.max(ep,dnorm(dsub(x.nav.y.slice(0,3),x.r)));ev=Math.max(ev,dnorm(dsub(x.nav.y.slice(3),x.v)));if(i%100===0)covariance(x.nav.P);}}assert(!x.failure&&x.contact==='soft'&&ep<.15&&ev<.015,'measurement-guided capture '+port+' '+ship);rows.push({port,ship,positionMax:ep,velocityMax:ev,contact:x.contactTime});}
let x=dockInitial();for(let i=0;i<200;i++)dockStep(x,.25);const a=x.nav,prior=navPredict(a,x.n,[0,0,0],1),sample={...dockMeasure(x),t:x.t+1,range:1e6};const corrupt=navCorrect(prior,sample,x.q,x.port);assert(corrupt.last===prior.last&&corrupt.rejected>prior.rejected&&dnorm(dsub(corrupt.y,prior.y))===0,'outlier must not update state or freshness');assert(navCorrect(prior,{...sample,range:-1},x.q,x.port)===prior,'negative range');covariance(prior.P);
let f=dockInitial();dockCommand(f,{kind:'mode',value:'auto'});for(let i=0;i<200;i++)dockStep(f,.25);let prev=f.nav.last;dockCommand(f,{kind:'fault',value:'kurs'});assert(f.mode==='hold'&&!navReport(f).valid,'fault disarms auto');for(let i=0;i<48;i++)dockStep(f,.25);assert(f.mode==='coast'&&f.nav.last===prev&&!f.permission,'dead reckoning timeout');dockCommand(f,{kind:'fault',value:'none'});for(let i=0;i<8;i++)dockStep(f,.25);assert(navReport(f).valid&&f.mode==='coast','no automatic rearming');
// An estimator's inputs are only prior, command, reference and sample; corrupting truth while preserving those inputs must not alter nav output.
let u=[.001,.002,-.001],state=dockInitial(),z=dockMeasure(state),p=navPredict(state.nav,state.n,u,1);z.t=1;let r=navCorrect(p,z,state.q,state.port);state.r=[9000,9000,9000];state.v=[9,9,9];let r2=navCorrect(p,z,state.q,state.port);assert(JSON.stringify(r)===JSON.stringify(r2),'independent estimate contract');console.log(JSON.stringify({rows,outlierRejected:corrupt.rejected-prior.rejected,holdTimeout:10}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+code],text=True,timeout=60));print('Independent navigation:',out)
    check('Independent navigation: six estimated-state approaches, covariance, outliers, fault timeout and recovery',independent_navigation)
    def equipment_activation():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        code=r"""
const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
let x=dockInitial(),z=dockAttitudeMeasure(x),a=dockAttitudeUpdate(null,z,x.n,x.port);const fixed=JSON.stringify(a);x.q=[1,0,0,0];x.w=[3,4,5];assert(JSON.stringify(dockAttitudeUpdate(null,z,x.n,x.port))===fixed,'attitude estimator independent of truth given same readings');
let f=dockInitial();dockCommand(f,{kind:'mode',value:'auto'});let max=0;for(let i=0;i<400;i++){dockStep(f,.25);max=Math.max(max,dnorm(dockRotError(f.attEst.q,f.q))*180/Math.PI);}assert(max<.08,'attitude estimation '+max);
for(const key of ['gyro','attitude','kurs']){let k=dockInitial();dockCommand(k,{kind:'mode',value:'auto'});dockCommand(k,{kind:'system',value:key,enabled:false});assert(k.mode==='hold'&&!navReport(k).valid&&!dockApproachReady(k),'navigation interlock '+key);for(let i=0;i<48;i++)dockStep(k,.25);assert(k.mode==='coast'&&!k.permission,'timeout '+key);dockCommand(k,{kind:'system',value:key,enabled:true});for(let i=0;i<12;i++)dockStep(k,.25);assert(navReport(k).valid&&k.mode==='coast','no auto rearm '+key);}
for(let axis=0;axis<6;axis++)for(let sign of [-1,1]){let a=dockInitial(),b=dockInitial();dockCommand(a,{kind:'mode',value:'manual'});dockCommand(b,{kind:'mode',value:'manual'});dockCommand(a,{kind:'pulse',axis,sign,duration:1});dockStep(a,.25);dockStep(b,.25);if(axis<3){const v=dsub(a.v,b.v);const basis=dockBasis(a.port),body=qrot(qcon(b.q),[dockToPort(basis,v)[1],dockToPort(basis,v)[2],dockToPort(basis,v)[0]]);assert(body[[2,0,1][axis]]*sign>.005,'physical translation '+axis+' '+sign)}else{assert((a.w[[1,0,2][axis-3]]-b.w[[1,0,2][axis-3]])*sign>.002,'physical rotation '+axis+' '+sign)}}
let g=dockInitial();g.mode='auto';g.phase=3;g.permission=true;dockCommand(g,{kind:'system',value:'capture',enabled:false});dockStep(g,.25);assert(g.mode==='hold'&&!g.permission,'capture power cuts final approach');
let m=dockInitial();dockCommand(m,{kind:'mode',value:'manual'});for(let i=0;i<6;i++)for(let sign of [-1,1]){dockCommand(m,{kind:'pulse',axis:i,sign,duration:1});assert(m.pulse?.axis===i&&m.pulse.sign===sign,'all 12 buttons');dockCommand(m,{kind:'cancel'});assert(!m.pulse,'cancel');}dockCommand(m,{kind:'pulse',axis:0,sign:1,duration:2});dockCommand(m,{kind:'system',value:'thrust',enabled:false});let used=m.used;dockStep(m,.25);assert(m.mode==='coast'&&!m.pulse&&m.used===used,'thrust power');
let k=dockInitial('zvezda',.00113,undefined,'progress');dockCommand(k,{kind:'mode',value:'toru'});dockCommand(k,{kind:'system',value:'video',enabled:false});assert(k.mode==='coast'&&!dockSensors(k).video,'TORU TV interlock');for(const key of ['laser','visor','assist','capture']){dockCommand(k,{kind:'system',value:key,enabled:false});assert(!dockOn(k,key),'disable '+key);dockCommand(k,{kind:'system',value:key,enabled:true});assert(dockOn(k,key),'enable '+key);}k.permission=true;dockCommand(k,{kind:'revoke'});assert(!k.permission,'revoke');
let hist={port:'zvezda',n:.00113,start:0,events:[{t:0,kind:'mode',value:'auto'},{t:4,kind:'fault',value:'gyro'},{t:8,kind:'fault',value:'none'}],cache:null};let h=dockReplay(hist,12);assert(h.cabinHistory.some(v=>v.t===5&&v.range===null&&v.angle===null),'trend invalid gap');const frozen=JSON.stringify(h.cabinHistory);dockReplay(hist,2);assert(JSON.stringify(dockReplay(hist,12).cabinHistory)===frozen,'trend replay');for(const key of Object.keys(DOCK_SYSTEMS)){let f=dockInitial();dockCommand(f,{kind:'fault',value:key});assert(!dockOn(f,key),'instructor fault '+key);dockCommand(f,{kind:'system',value:key,enabled:true});assert(!dockOn(f,key),'power must not clear fault '+key);dockCommand(f,{kind:'fault',value:'none'});assert(dockOn(f,key),'fault recovery '+key);} let session={port:'zvezda',n:.00113,start:0,events:[{t:0,kind:'system',value:'laser',enabled:false},{t:2,kind:'system',value:'laser',enabled:true}],cache:null};assert(dockReplay(session,3).systems.laser&& !dockReplay(session,1).systems.laser&&dockReplay(session,3).systems.laser,'power replay');console.log(JSON.stringify({maxAttitudeDeg:max,systems:Object.keys(DOCK_SYSTEMS).length,pulseButtons:12}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+code],text=True,timeout=60));print('Equipment and attitude:',out)
    check('Nine equipment switches, 12 pulse buttons, attitude estimation, interlocks and replay',equipment_activation)
    def actuator_contact():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        code=r"""
const assert=(c,m)=>{if(!c)throw Error(m)};
let x=dockInitial(),mass=DOCK_SHIPS[x.ship].mass, maxResidual=0;assert(DOCK_JETS.length===24,'jet count');
for(let axis=0;axis<6;axis++)for(let sign of [-1,1]){let F=[0,0,0],M=[0,0,0];if(axis<3)F[axis]=sign*180;else M[axis-3]=sign*300;const a=dockAllocate(x,dscale(dockBodyToRTN(x,F,x.attEst.q),1/mass),M,.25);maxResidual=Math.max(maxResidual,a.forceError,a.momentError);assert(dnorm(dsub(a.force,F))<1e-8&&dnorm(dsub(a.moment,M))<1e-8,'force moment reconstruction');const f=a.jets.reduce((s,j)=>s+j.thrust,0);assert(Math.abs(a.flow-f/(DOCK_SHIPS[x.ship].isp*9.80665))<1e-12,'mass flow');}
let r=dockInitial();dockCommand(r,{kind:'mode',value:'manual'});dockCommand(r,{kind:'pulse',axis:3,sign:1,duration:1});dockStep(r,.25);assert(r.propellant>0&&r.used<1e-12&&dnorm(r.actuation.force)<1e-9&&dnorm(r.actuation.moment)>0,'pure rotation must consume fuel without net translation');let rotationFuel=r.propellant;
for(const j of DOCK_JETS){let a=dockInitial();dockCommand(a,{kind:'mode',value:'auto'});dockCommand(a,{kind:'jet',value:j.id,enabled:false});assert(a.mode==='coast'&&!a.permission&&a.jetFaults.includes(j.id),'failure interlock');let F=[0,0,0],M=[0,0,0];(j.type==='F'?F:M)[j.axis]=j.sign*200;let out=dockAllocate(a,dscale(dockBodyToRTN(a,F,a.attEst.q),1*1/DOCK_SHIPS[a.ship].mass),M,.25);assert(out.jets.find(k=>k.id===j.id).thrust===0&&out.jets.filter(k=>k.pairOff).length===2,'pair off');assert(j.type==='F'?out.forceError>199:out.momentError>199,'fault residual');dockCommand(a,{kind:'jet',value:j.id,enabled:true});assert(!a.jetFaults.length&&a.mode==='coast','no auto restart');}
let e=dockInitial();e.propellant=349.999;e.fuel=100*(350-e.propellant)/350;dockCommand(e,{kind:'mode',value:'manual'});dockCommand(e,{kind:'pulse',axis:3,sign:1,duration:2});dockStep(e,.25);assert(e.propellant<=350&&e.fuel===0,'fuel bound');dockStep(e,.25);assert(e.actuation.total===0&&e.propellant===350,'empty tank');
let a=dockInitial('zvezda',0),b=dockBasis(a.port);a.contact='soft';a.contactTime=0;a.r=dadd(b.offset,dockToRTN(b,[.003,.01,0]));a.v=[0,0,0];a.q=dockQ([.02,-.01,.01]);a.w=[0,0,0];let p=a.propellant;dockContactStep(a,.25);assert(a.peakMoment>1&&a.peakLoad>1&&dnorm(a.w)>0&&a.propellant===p,'coupled passive contact');let peak=a.peakMoment;for(let i=0;i<240;i++)dockContactStep(a,.25);assert(a.contactDeflection<1e-6&&dnorm(a.v)<1e-6&&dockRead(a).att<.001,'contact settles');
console.log(JSON.stringify({jets:24,maxResidual,rotationFuel,contactPeakMoment:peak,contactResidual:a.contactDeflection}));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',body+code],text=True,timeout=60));print('Actuator and coupled contact:',out)
    check('Individual thrusters: reconstructed wrench, all 24 failures, angular fuel, empty tank and coupled capture',actuator_contact)
    def docking_camera_geometry():
        body=src[src.index('const DOCK_PORTS='):src.index('function dockNew(')]
        local=src[src.index('function localFrame('):src.index('\n',src.index('function localFrame('))]
        dc=src[src.index('function dockCamera('):src.index('\n',src.index('function dockCamera('))]
        dc=src[src.index('function dockAuxCamera('):src.index('\n',src.index('function dockAuxCamera('))]+'\n'+dc
        code='import * as T from '+json.dumps((ROOT/'web/vendor/three.module.min.js').as_uri())+';\n'+body+'\n'+local+'\n'+dc+'\n'+"const snapshot="+json.dumps(snapshot)+r""";
const toV=r=>new T.Vector3(r[0],r[2],-r[1]);const $=()=>null;let stationLoaded=true,dockCraft={position:new T.Vector3(),quaternion:new T.Quaternion(),visible:false};const camera=new T.PerspectiveCamera(42,1.8,.000005,20000),controls={target:new T.Vector3(),enabled:true};const S={sceneOK:true,snapshot,docking:{port:'zvezda',n:.00113,start:0,events:[{t:0,kind:'mode',value:'auto'}],cache:null},dockView:'pilot',t:0};const f=localFrame(snapshot),b=dockBasis('zvezda'),port=f.radial.clone().multiplyScalar(b.offset[0]/1000).addScaledVector(f.along,b.offset[1]/1000).addScaledVector(f.normal,-b.offset[2]/1000);let vals=[];for(const t of [0,500,1000]){S.t=t;dockCamera();const p=port.clone().project(camera),a=port.clone().sub(camera.position).normalize(),dir=camera.getWorldDirection(new T.Vector3());vals.push({t,centerError:Math.hypot(p.x,p.y),losAngle:Math.acos(Math.max(-1,Math.min(1,dir.dot(a))))*180/Math.PI,range:camera.position.distanceTo(port)*1000,craft:dockCraft.visible});}const mainQ=camera.quaternion.clone(),mainP=camera.position.clone(),tv=dockAuxCamera('pilot',dockReplay(S.docking,S.t),2),opt=dockAuxCamera('visor',dockReplay(S.docking,S.t),2);if(tv.fov!==42||opt.fov!==28||tv.position.distanceTo(opt.position)<.000059||tv.quaternion.angleTo(opt.quaternion)>1e-7||camera.quaternion.angleTo(mainQ)>1e-7||camera.position.distanceTo(mainP)>1e-12)throw Error('independent camera pose');S.dockView='external';dockCamera();if(!dockCraft.visible)throw Error('craft hidden in external view');if(!(vals[0].centerError>.1&&vals[0].range>900&&vals[2].centerError<.03&&vals[2].range<11&&vals.every(x=>!x.craft)))throw Error(JSON.stringify(vals));console.log(JSON.stringify(vals));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=45));print('Docking actual Three camera projection:',out)
    check('Docking camera fixed to ship attitude; noncentered target, close alignment and external craft visibility',docking_camera_geometry)

    def craft_geometry():
        maker=src[src.index('const interiorSpecs='):src.index('\nfunction dockCamera(')]
        code='import * as T from '+json.dumps((ROOT/'web/vendor/three.module.min.js').as_uri())+';\nconst scene=new T.Scene();\n'+maker+r"""
const out={};for(const ship of ['soyuz','progress']){const g=makeDockCraft(ship);g.visible=true;g.updateMatrixWorld(true);const box=new T.Box3().setFromObject(g),center=box.getCenter(new T.Vector3()),buckets=new Map();let count=0;g.traverse(o=>{if(!o.isMesh)return;count++;if(process.argv[1]!=='render')return;const mat=o.material,key=JSON.stringify(mat.color.toArray()),b=buckets.get(key)||{color:mat.color.toArray(),vertices:[],indices:[]},pos=o.geometry.attributes.position,idx=o.geometry.index,base=b.vertices.length/3;for(let i=0;i<pos.count;i++)b.vertices.push(...new T.Vector3().fromBufferAttribute(pos,i).applyMatrix4(o.matrixWorld).sub(center).multiplyScalar(1000).toArray());for(let i=0;i<(idx?idx.count:pos.count);i++)b.indices.push(base+(idx?idx.getX(i):i));buckets.set(key,b)});out[ship]={count,bounds:box.getSize(new T.Vector3()).multiplyScalar(1000).toArray(),meshes:[...buckets.values()]};}
console.log(JSON.stringify(out));
"""
        out=json.loads(subprocess.check_output(['node','--input-type=module','-e',code,'render' if render else 'test'],text=True,timeout=45));require(all(7<x['bounds'][2]<8 and 9<x['bounds'][0]<12 and x['count']>50 for x in out.values()));require(out['soyuz']['count']!=out['progress']['count']);print('Distinct craft geometry:',{k:{'count':v['count'],'bounds':v['bounds']} for k,v in out.items()})
        if render:render_geometry_evidence({'closed':out['soyuz']['meshes'],'cutaway':out['progress']['meshes']},craft=True)
    check('Distinct native Soyuz and Progress teaching geometry',craft_geometry)



def render_geometry_evidence(data,craft=False):
    # Diagnostic render from the exact authored meshes; no claim about the WebGL renderer.
    import vtk,numpy as np
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(1440,840);win.SetMultiSamples(4)
    for i,name in enumerate(('closed','cutaway')):
        ren=vtk.vtkRenderer();ren.SetViewport(i*.5,0,(i+1)*.5,1);ren.SetBackground(.025,.055,.085);win.AddRenderer(ren)
        for part in data[name]:
            v=np.asarray(part['vertices'],dtype=np.float32).reshape(-1,3);inds=np.asarray(part['indices'],dtype=np.int64).reshape(-1,3);pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(v,deep=True));polys=vtk.vtkCellArray();polys.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*len(inds)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(inds.reshape(-1),deep=True));mesh=vtk.vtkPolyData();mesh.SetPoints(pts);mesh.SetPolys(polys);norm=vtk.vtkPolyDataNormals();norm.SetInputData(mesh);norm.ConsistencyOn();norm.SplittingOn();norm.ComputePointNormalsOn();norm.Update();mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());actor=vtk.vtkActor();actor.SetMapper(mapper);col=tuple(max(0,min(1,x))**(1/2.2) for x in part['color']);actor.GetProperty().SetColor(*col);actor.GetProperty().SetAmbient(.27);actor.GetProperty().SetDiffuse(.75);actor.GetProperty().SetSpecular(.45);actor.GetProperty().SetSpecularPower(24);ren.AddActor(actor)
        cam=ren.GetActiveCamera();cam.SetPosition(*( (15,10,-28) if craft else (3.0,1.15,5.6)));cam.SetFocalPoint(0,0,0);cam.SetViewUp(0,1,0);cam.SetViewAngle(34 if craft else 28);ren.ResetCameraClippingRange();ren.AutomaticLightCreationOff()
        for pos,intensity in [((3,4,5),.95),((-3,2,2),.55),((0,-3,1),.30)]:
            l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,0);l.SetIntensity(intensity);ren.AddLight(l)
        text=vtk.vtkTextActor();text.SetInput(('SOYUZ - TEACHING GEOMETRY' if i==0 else 'PROGRESS - TEACHING GEOMETRY') if craft else ('TEACHING RACK' if i==0 else 'ADSORBENT CUTAWAY'));text.SetPosition(24,18);text.GetTextProperty().SetFontSize(19);text.GetTextProperty().SetColor(.75,.92,.95);ren.AddActor2D(text)
    win.Render();w=vtk.vtkWindowToImageFilter();w.SetInput(win);w.Update();out=ROOT/'docs'/('docking_craft_geometry.png' if craft else 'air_lab_geometry_evidence.png');writer=vtk.vtkPNGWriter();writer.SetFileName(str(out));writer.SetInputConnection(w.GetOutputPort());writer.Write();require(out.stat().st_size>10000);print('Independent VTK/EGL lab geometry evidence:',out)

def browser(headed=False):
    (ROOT/'docs'/'layout_evidence').mkdir(parents=True,exist_ok=True)
    from playwright.sync_api import sync_playwright
    import os
    chrome=os.environ.get('RSO_CHROME') or next((x for x in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/chromium') if Path(x).exists()),None)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=chrome,headless=not headed,args=[] if sys.platform=='darwin' else (['--no-sandbox','--disable-dev-shm-usage'] if headed else ['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']))
        page=b.new_page(viewport={'width':1600,'height':920});errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
        # Real WebGL probe, not the DOM shim.
        page.set_content('<canvas id="c"></canvas>');gl=page.evaluate('!!document.querySelector("canvas").getContext("webgl2")');results.append(('WebGL2','PASS' if gl else 'BLOCKED','real context probe'));print('WebGL2',gl)
        # Actual HTTP navigation is attempted independently.
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start()
        try:
            page.goto(f'http://127.0.0.1:{http.server_port}/?mode=study',wait_until='domcontentloaded',timeout=8000);results.append(('browser real HTTP','PASS',''))
        except Exception as e:results.append(('browser real HTTP','BLOCKED',str(e).splitlines()[0]));print('HTTP browser blocked')
        else:
            if gl:
                def visual():
                    page.wait_for_function('window.rso?.state.stationOK && window.rso?.state.moonMap && window.rso?.state.snapshot && window.rso.visualReport().earthTexture',timeout=90000)
                    out=ROOT/'docs'/'visual_local';out.mkdir(exist_ok=True);frames={}
                    page.set_viewport_size({'width':1533,'height':832})
                    for name in ['cup','orbit','atlas','training','scenarios','docking']:
                        page.locator(f'#nav [data-page={name}]').click()
                        if name=='cup':page.locator('[data-view=3d]').click()
                        if name=='training':page.locator('[data-lesson=air]').click()
                        if name=='scenarios':page.locator('[data-scenario=leak]').click()
                        page.wait_for_timeout(900);v=page.evaluate('window.rso.visualReport()');require(v['available'] and not v['contextLost'] and v['renderCalls']>0,repr(v));frames[name]=v
                        if name in ['cup','orbit','atlas','docking']:
                            sky=v.get('sky');require(sky is not None and sky['stars']>=58 and sky['synthetic'] is False,repr(sky))
                        if name in ['cup','orbit','atlas']:
                            e=v['stationExtent'];require(e is not None and max(abs(e[k]) for k in ['minX','maxX','minY','maxY'])<1.01,repr(v))
                        if name=='scenarios':
                            e=v['partExtent'];require(v['selected']=='iss-n022' and e is not None and max(abs(e[k]) for k in ['minX','maxX','minY','maxY'])<1.01,repr(v))
                        page.screenshot(path=str(out/(name+'.png')))
                    page.locator('#nav [data-page=docking]').click();page.locator('[data-dock-view=external]').click()
                    page.wait_for_function("window.rso.visualReport().docking?.view==='external' && window.rso.visualReport().docking?.craftVisible && window.rso.visualReport().renderCalls>0",timeout=30000)
                    frames['docking_external']=page.evaluate('window.rso.visualReport()');page.screenshot(path=str(out/'docking_external.png'))
                    page.locator('#nav [data-page=atlas]').click();page.locator('[data-r51-model=iss_scan]').click()
                    page.wait_for_function("window.rso.trainingReport().model==='iss_scan' && document.querySelector('[data-r53-scan=overview]')?.disabled===false && window.rso.visualReport().renderCalls>0",timeout=90000)
                    v=page.evaluate('window.rso.visualReport()');require(v['available'] and not v['contextLost'],repr(v));frames['interior_original']=v;page.screenshot(path=str(out/'interior_original.png'))
                    for name in ['telemetry','journal','settings']:
                        page.locator(f'#nav [data-page={name}]').click();page.wait_for_function('(name)=>window.rso.state.page===name',arg=name);require(page.locator('#mainContent').is_visible());page.screenshot(path=str(out/(name+'.png')))
                    page.locator('#nav [data-page=orbit]').click();page.locator('#focus').select_option('moon');page.wait_for_timeout(900);page.screenshot(path=str(out/'moon.png'));frames['moon']=page.evaluate('window.rso.visualReport()')
                    page.locator('#nav [data-page=cup]').click();page.locator('[data-view=map]').click();page.wait_for_timeout(350);page.screenshot(path=str(out/'map.png'))
                    page.locator('#cupWatchSelect0').select_option('earth');page.locator('#focus').select_option('earth');page.wait_for_function('document.querySelector("#cupWatchMsg0").hidden',timeout=20000);require(page.evaluate("[0].every(i=>{const c=document.querySelector('#cupWatchCanvas'+i),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;return d.some((v,j)=>j%4===3&&v>0)})"),'watch frames must contain actual pixels');page.screenshot(path=str(out/'cup_watch.png'))
                    (out/'frames.json').write_text(json.dumps(frames,ensure_ascii=False,indent=2));require(not errs,repr(errs))
                check('Actual WebGL scene capture (manual review required)',visual)
        finally:http.shutdown()
        # New blank page: GPU adapter deliberately rejected; test actual JS UI fallback, using real core.
        page.close();page=b.new_page(viewport={'width':1600,'height':920});page.on('pageerror',lambda e:errs.append(str(e)))
        # Bridge only the real local HTTP responses through a test origin, because this
        # runtime can forbid browser loopback navigation. Do not substitute image data URIs.
        asset_http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=asset_http.serve_forever,daemon=True).start()
        asset_base=f'http://127.0.0.1:{asset_http.server_port}';asset_fault={'earth':False}
        import tempfile
        resource_tmp=tempfile.TemporaryDirectory()
        def asset_route(route):
            u=urllib.parse.urlsplit(route.request.url)
            if u.path not in ('/assets/earth_user.webp','/assets/earth.jpg','/assets/moon.webp','/assets/equipment_atlas.webp','/assets/iss_interior_r53.webp','/assets/iss_interior_r53.glb') and not u.path.startswith('/vendor/'):return route.abort()
            if asset_fault['earth'] and u.path=='/assets/earth_user.webp':return route.fulfill(status=404,headers={'Access-Control-Allow-Origin':'*'},body='test missing asset')
            with urllib.request.urlopen(asset_base+u.path+('?' +u.query if u.query else ''),timeout=5) as r:
                route.fulfill(status=r.status,content_type=r.headers.get_content_type(),headers={'Access-Control-Allow-Origin':'*'},body=r.read())
        # Browser-native image decoding and bundled GLTFLoader, not a WebGL claim.
        def original_scan_cpu():
            probe=b.new_page();probe.route('https://rso-assets.test/**',asset_route)
            try:
                probe.set_content('<html><head><base href="https://rso-assets.test/"><script type="importmap">{"imports":{"three":"https://rso-assets.test/vendor/three.module.min.js","three/addons/":"https://rso-assets.test/vendor/addons/"}}</script></head><body></body></html>')
                decoded=probe.evaluate("""async()=>{const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');const g=await new GLTFLoader().loadAsync('https://rso-assets.test/assets/iss_interior_r53.glb');let rows=[];g.scene.traverse(o=>{if(o.isMesh)rows.push({mesh:g.parser.associations.get(o)?.meshes,verts:o.geometry.attributes.position.count,uv:o.geometry.attributes.uv?.count,map:o.material.map?[o.material.map.image.width,o.material.map.image.height]:null})});return {rows,info:g.parser.json.asset.extras.rsoInterior}}""")
                info=decoded['info'];rows=decoded['rows'];require(len(rows)==info['display_primitives'] and set(r['mesh'] for r in rows)==set(range(8)),repr(rows));require(sum(r['verts'] for r in rows)==info['raw_vertices']+info['decoded_vertices'] and all(r['verts']==r['uv'] for r in rows),repr(rows));require(sum(r['map'] is not None for r in rows)>0 and all(r['map'] is None or r['map'] in [i['display_px'] for i in info['images']] for r in rows),repr(rows));print('Original scan browser CPU',[(r['mesh'],r['verts'],r['map']) for r in rows])
            finally:probe.close()
        check('Original interior: real bundled GLTFLoader, UV and browser texture decode (no GPU)',original_scan_cpu)
        page.route('https://rso-assets.test/**',asset_route)
        # Bind the actual shipped stylesheet and module regardless of their cache query.
        # Never silently run an unstyled fallback when the release label changes.
        import re
        html=(ROOT/'web/index.html').read_text();html=html.replace('<head>','<head><base href="https://rso-assets.test/">',1)
        html,n_css=re.subn(r'<link rel="stylesheet" href="style\.css(?:\?[^"]*)?">',lambda _: '<style>'+(ROOT/'web/style.css').read_text()+'</style>',html)
        html,n_js=re.subn(r'<script type="module" src="app\.js(?:\?[^"]*)?"></script>','',html)
        require(n_css==n_js==1,'Shipped stylesheet/module not bound exactly once')
        page.set_content(html)
        fixture_gp={'enabled':False}
        class GPFixture19:
            # Test only; not a real satellite and not stored as a source file.
            no_kozai=2*math.pi/92.7
            def __init__(self,t,offset=0):
                self.jdsatepoch=2440587.5+math.floor(t/86400);self.jdsatepochF=(t%86400)/86400;self.offset=offset
            def sgp4(self,jd,fr):
                r,v=core.nominal_iss(((jd-2440587.5)+fr)*86400+self.offset);return 0,r,v
        def fixture_catalog(t):return {25544:('ISS TEST ONLY',GPFixture19(t)),123456:('OBJECT TEST ONLY',GPFixture19(t,2))}
        traffic_jobs={}
        def bridge(url,opts=None):
            u=urllib.parse.urlparse(url);q=urllib.parse.parse_qs(u.query)
            if u.path=='/api/state':
                if q.get('mode',['study'])[0]=='catalog' and fixture_gp['enabled']:
                    t=float(q['t'][0]);d=core.catalog_state(t,catalog=fixture_catalog(t),selected=int(q.get('selected',[25544])[0]));d['catalog'].update({'source':'TEST ONLY fixture','format':'TEST ONLY','sha256':'fixture','comparison_available':True});return {'ok':True,'data':d}
                if q.get('mode',['study'])[0] in ('tle','catalog'):return {'ok':False,'data':{'error':'Орбитальный источник не установлен'}}
                try:return {'ok':True,'data':core.state(float(q.get('t',[core.EPOCH])[0]),ephemeris=q.get('ephemeris',['approx'])[0])}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/orbits/screen' and fixture_gp['enabled']:
                t=float(q['t'][0]);d=core.screen_pair(t,int(q['id'][0]),catalog=fixture_catalog(t));d['sha256']='fixture';return {'ok':True,'data':d}
            if u.path=='/api/orbits/compare' and fixture_gp['enabled']:
                t=float(q['t'][0]);n=int(q['id'][0]);a=fixture_catalog(t);b=dict(a);b[n]=('TEST ONLY new',GPFixture19(t,3));d=core.compare_gp(t,n,a,b);d['sha256']='fixture';return {'ok':True,'data':d}
            if u.path=='/api/traffic/scan' and (((opts or {}).get('method')=='POST' and 'ephemerides' in json.loads(opts['body'])) or (q.get('job') and len(q['job'][0])==64)):
                try:
                    body=(opts or {}).get('body');request=urllib.request.Request(asset_base+u.path+('?' +u.query if u.query else ''),data=body.encode() if body is not None else None,headers={'Origin':asset_base,'Content-Type':'application/json'})
                    with urllib.request.urlopen(request,timeout=60) as rr:return {'ok':True,'data':json.loads(rr.read())}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/traffic/scan' and fixture_gp['enabled']:
                try:
                    if (opts or {}).get('method')=='POST':
                        req=json.loads(opts['body']);cat=fixture_catalog(req['t']);r=core.traffic_plan_review(req['plan'],cat,req['gate'],req['step']) if req.get('plan') else core.traffic_screen(req['t'],req['horizon'],cat,req['gate'],req['step']);r['sha256']='fixture';j=str(len(traffic_jobs)+1);traffic_jobs[j]=r;return {'ok':True,'data':{'job':j,'status':'QUEUED'}}
                    return {'ok':True,'data':{'status':'COMPLETE','result':traffic_jobs[q['job'][0]],'done':2,'total':2}}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/traffic/launches':return {'ok':True,'data':core.traffic_launches()}
            if u.path=='/api/traffic/environment':return {'ok':True,'data':core.traffic_environment()}
            if u.path=='/api/science/workshop':
                try:
                    with urllib.request.urlopen(asset_base+u.path+'?'+u.query,timeout=15) as rr:return {'ok':True,'data':json.loads(rr.read())}
                except urllib.error.HTTPError as e:return {'ok':False,'data':json.loads(e.read())}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/science/workspace':
                try:
                    req=json.loads(opts['body'])
                    if str(req.get('op','')).startswith('session_'):
                        from unittest.mock import patch
                        with patch.object(server,'RESOURCE_STATE',Path(resource_tmp.name)/'state.json'):
                            q=urllib.request.Request(asset_base+u.path,data=opts['body'].encode(),headers={'Origin':asset_base,'Content-Type':'application/json'})
                            with urllib.request.urlopen(q,timeout=30) as rr:return {'ok':True,'data':json.loads(rr.read())}
                    return {'ok':True,'data':core.workspace_run(req)}
                except urllib.error.HTTPError as e:return {'ok':False,'data':json.loads(e.read())}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/science/coupled':
                try:return {'ok':True,'data':core.coupled_preview(float(q['t'][0]),float(q['angle'][0]),float(q['fan'][0]),float(q['duration'][0]),torque=float(q['torque'][0]) if 'torque' in q else None,control=json.loads(q['control'][0]) if 'control' in q else None)}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/science/atlas':
                try:
                    req=json.loads(opts['body']);
                    if req['task']=='relative_research' and atlas_relative_receipt is not None:return {'ok':True,'data':atlas_relative_receipt} # UI replay of actual earlier HTTP receipt
                    if req['task']=='deep_research' and atlas_deep_receipt is not None:return {'ok':True,'data':atlas_deep_receipt}
                    if req['task']=='twin_research' and atlas_twin_receipt is not None:return {'ok':True,'data':atlas_twin_receipt}
                    if req['task']=='diagnosis_research' and atlas_diagnosis_receipt is not None and req['t']==atlas_diagnosis_receipt['input']['epoch'] and all(atlas_diagnosis_receipt['input']['allocation'].get(k)==v for k,v in req.get('allocation',{}).items()):return {'ok':True,'data':atlas_diagnosis_receipt}
                    if req['task']=='coupled_research' and atlas_resource_receipt is not None and req['t']==atlas_resource_receipt['input']['epoch'] and req.get('allocation',{}).get('control',{}).get('extended'):return {'ok':True,'data':atlas_resource_receipt}
                    if req['task']=='coupled_research' and atlas_spatial_receipt is not None and req['t']==atlas_spatial_receipt['input']['epoch'] and 'control' in req.get('allocation',{}):return {'ok':True,'data':atlas_spatial_receipt}
                    if req['task']=='coupled_research' and atlas_wheel_receipt is not None and req['t']==atlas_wheel_receipt['input']['epoch'] and all(atlas_wheel_receipt['input']['allocation'].get(k)==v for k,v in req.get('allocation',{}).items()) and 'torque' in req.get('allocation',{}):return {'ok':True,'data':atlas_wheel_receipt}
                    if req['task']=='coupled_research' and atlas_coupled_receipt is not None and req['t']==atlas_coupled_receipt['input']['epoch'] and req.get('allocation')==atlas_coupled_receipt['input']['allocation']:return {'ok':True,'data':atlas_coupled_receipt}
                    return {'ok':True,'data':core.atlas_execute(float(req['t']),req['task'],req.get('allocation'))}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/science/readiness':
                return {'ok':True,'data':core.science_readiness(float(q.get('t',[core.EPOCH])[0]))}
            if u.path=='/api/science/soniks':
                try:return {'ok':True,'data':core.soniks_compare()}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/descent':
                try:
                    if q.get('mode',['study'])[0]!='study':raise ValueError('Сход доступен только на учебной орбите')
                    return {'ok':True,'data':core.descent_preview(float(q.get('t',[core.EPOCH])[0]),float(q.get('perigee',[80])[0]))}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/transfer':
                try:return {'ok':True,'data':core.transfer(q.get('target',['moon'])[0],float(q.get('parking',[410])[0]),float(q.get('isp',[320])[0]),float(q.get('mass',[20000])[0]))}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path=='/api/mission':
                try:return {'ok':True,'data':core.mission_preview(q.get('target',['mars'])[0],float(q.get('t',[core.EPOCH])[0]),float(q.get('days',[260])[0]),q.get('ephemeris',['approx'])[0])}
                except Exception as e:return {'ok':False,'data':{'error':str(e)}}
            if u.path.endswith('iss.json'):return {'ok':True,'data':json.loads((ROOT/'web/assets/iss.json').read_text())}
            return {'ok':False,'data':{}}
        page.expose_function('rsoTestFetch',bridge)
        app=(ROOT/'web/app.js').read_text();app='\n'.join(x for x in app.splitlines() if not x.startswith('import '));prefix="const T={TextureLoader:class{},WebGLRenderer:class{constructor(){throw Error('GPU disabled in DOM fallback harness')}}};window.fetch=async (u,o)=>{let r=await window.rsoTestFetch(String(u),o||{});return {ok:r.ok,json:async()=>r.data}};"
        page.add_script_tag(content=prefix+app);page.wait_for_function('window.rso && window.rso.state.dataError',timeout=15000)
        page.wait_for_function('window.rso.mapAssetReport().earth && window.rso.mapAssetReport().moon',timeout=15000)
        def actual_map_assets():
            resized=page.evaluate("()=>{const r=window.rso,i=new Image();i.crossOrigin='anonymous';return new Promise((resolve,reject)=>{i.onload=()=>{const c=r.surfaceImageForLimit(i,1024);resolve([c.width,c.height,c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,j)=>j%4===3&&v>0)])};i.onerror=reject;i.src='https://rso-assets.test/assets/earth.jpg'})}");require(resized==[1024,512,True],repr(resized))
            x=page.evaluate('window.rso.mapAssetReport()');require(x['earth']['width']==2048 and x['earth']['height']==1024 and 'earth_user.webp' in x['earth']['source'] and x['moon']=={'width':2048,'height':1024} and x['globe'],repr(x))
            page.locator('#cupWatchSelect0').select_option('earth');require(page.locator('#cupWatchMeta0').inner_text()=='Blue Marble · статическая карта' and page.locator('#cupWatchSelect0 option[value=moon]').count()==0 and page.locator('#cupWatchSelect1').count()==0)
            # Surface pixels must be present even without an orbit snapshot; the map must not be a blank grid.
            require(page.evaluate('''()=>{let c=document.querySelector('#map'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,s=new Set();for(let i=0;i<d.length;i+=400)s.add([d[i],d[i+1],d[i+2]].join());return s.size>100}'''),'map pixel variation')
            asset_fault['earth']=True
            try:
                page.evaluate("mapAssetUrls.user='./assets/earth_user.webp?audit=missing';loadCupMap()");page.wait_for_function('window.rso.mapAssetReport().earth?.source?.includes("earth.jpg")');require('Резервная карта' in page.locator('#cupMapAsset').inner_text())
            finally:
                asset_fault['earth']=False;page.evaluate("mapAssetUrls.user='./assets/earth_user.webp?v=c3b79547';loadCupMap()");page.wait_for_function('window.rso.mapAssetReport().earth?.source?.includes("earth_user.webp")')
        check('CUP real HTTP asset bytes, browser decode, lunar texture decode outside CUP, independent Earth fallback',actual_map_assets)
        require(page.evaluate('getComputedStyle(document.body).display')=='grid','fallback must use real stylesheet')
        def stable_source_recovery():
            require(page.evaluate('window.rso.state.mode')=='catalog' and not page.evaluate('window.rso.state.snapshot'),'startup must fail closed')
            for size in ((1600,920),(1024,768),(1920,1080)):
                page.set_viewport_size(dict(width=size[0],height=size[1]));page.wait_for_timeout(250)
                frames=page.evaluate("""async()=>{let a=[];for(let i=0;i<12;i++){await new Promise(r=>requestAnimationFrame(r));let r=document.querySelector('#sourceRecovery').getBoundingClientRect();a.push([r.x,r.y,r.width,r.height]);}return a}""")
                require(max(abs(x[i]-frames[0][i]) for x in frames for i in range(4))<=1,'recovery layout unstable '+repr(frames));require(0<=frames[-1][1] and frames[-1][1]+frames[-1][3]<=size[1],'recovery outside viewport')
            page.set_viewport_size({'width':1600,'height':920});page.locator('#sourceRecovery').click();page.wait_for_function('window.rso && window.rso.state.snapshot && window.rso.state.assetMeta',timeout=15000)
        check('R62 source recovery: real stylesheet and stable geometry at 3 resolutions',stable_source_recovery)
        require(page.evaluate('!!window.rso.state.snapshot'),'source recovery prerequisite')
        page.wait_for_function('window.rso && window.rso.state.snapshot && window.rso.state.assetMeta',timeout=15000)
        def nav(id):page.locator(f'#nav [data-page="{id}"]').click()
        def allpages():
            for id in ['orbit','atlas','training','scenarios','docking','station','telemetry','journal','settings','cup']:
                nav(id);require(page.evaluate('window.rso.state.page')==id)
            nav('settings');page.locator('[data-operator-guide]').click();require(page.locator('#operatorGuide [data-page]').count()==10)
            page.locator('#operatorEquipmentRead').click();page.wait_for_function('document.querySelector("#operatorEquipmentResult")?.innerText.includes("DESIGN_ASSUMPTIONS_NOT_IDENTIFIED")');require(page.locator('#operatorEquipmentResult a').count()==4)
            page.locator('[data-operator-atlas=identification]').click();page.wait_for_function('document.querySelector("#operatorResearchResult")?.innerText.includes("Ранг 3/3")',timeout=90000);require('PASS_SIGNED_RELEASE' in page.locator('#operatorResearchResult').inner_text() and not page.locator('[data-operator-atlas=export]').is_disabled())
            page.locator('[data-operator-atlas=passive]').click();page.wait_for_function('document.querySelector("#operatorResearchResult")?.innerText.includes("REJECTED_ENERGY_DISSIPATION_CANDIDATE")',timeout=90000);require('OPEN' in page.locator('#operatorResearchResult').inner_text())
            page.locator('#operatorGuide [data-operator-resource]').click();require(page.evaluate('window.rso.state.page')=='scenarios' and page.locator('#resourceSessionPanel').is_visible());require(page.locator('#resourceSessionPanel [data-resource-op=start]').count()==1 and 'Следующий' in page.locator('#resourceSessionPanel').inner_text())
            nav('atlas');page.locator('[data-r51-model=iss_scan]').click();require(page.evaluate('window.rso.state.page')=='training');require(page.locator('#r53ScanStatus').count()==1)
            page.wait_for_function('document.querySelector("img[src*=iss_interior_r53] ")?.naturalWidth>0',timeout=15000)
            require(page.locator('[data-r53-scan=registration]').is_disabled(),'unavailable geometry must not enable registration')
            page.locator('[data-training-part]').first.click();require(page.locator('#trainingPartInfo').inner_text()!='Выберите группу для пространственного осмотра.')
            page.locator('#trainingEquipmentPanel [data-lesson=water]').click();require(page.evaluate('window.rso.state.lesson')=='water');nav('cup')
        check('DOM all ten routes and original interior fallback',allpages)
        def gp_missing19():
            nav('cup');page.locator('#gpMode').click();page.wait_for_function('window.rso.state.dataError!==null');require(page.locator('#mapDataMessage').is_visible() and page.locator('#gpSelect').is_disabled() and page.locator('#malt').inner_text()=='—');page.locator('#gpStudy').click();page.wait_for_function('!!window.rso.state.snapshot');require(page.evaluate('window.rso.state.mode')=='study')
        check('DOM GP source unavailable: no synthetic map marker; explicit study recovery',gp_missing19)
        def gp_success19():
            fixture_gp['enabled']=True
            try:
                nav('cup');page.locator('#gpMode').click();page.wait_for_function('window.rso.state.snapshot?.catalog?.sha256==="fixture"');require(page.locator('#gpSelect option').count()==2 and page.locator('#menergy').inner_text()=='—');page.locator('#gpSelect').select_option('123456');page.wait_for_function('window.rso.state.snapshot?.catalog?.objects.find(o=>o.id===123456)?.track?.length>0');require('123456' in page.locator('#gpObject').inner_text());require('123456' in page.locator('#cupTarget').inner_text());require(page.locator('#cupSun').inner_text()=='—');page.locator('[data-cup-mode=risk]').click();page.locator('#gpScreenRun').click();page.wait_for_function('document.querySelector("#gpScreenResult")?.innerText.includes("Минимум номинальной дальности")');require(not page.locator('#cupConjunction').count() or page.locator('#cupConjunction').is_disabled());page.locator('[data-cup-mode=review]').click();page.locator('#gpCompareRun').click();page.wait_for_function('document.querySelector("#gpCompareResult")?.innerText.includes("Δr")');nav('docking');page.wait_for_function('window.rso.state.mode==="study" && !!window.rso.state.snapshot');nav('cup');page.wait_for_function('window.rso.state.mode==="catalog" && !!window.rso.state.snapshot?.catalog');require(page.locator('#gpSelect option').count()==2)
            finally:
                fixture_gp['enabled']=False;nav('cup');page.locator('#gpStudy').click(timeout=5000);page.wait_for_function('window.rso.state.mode==="study" && !!window.rso.state.snapshot');page.locator('[data-cup-mode=nominal]').click()
        check('DOM GP selected track, screen, comparison, and docking source isolation (explicit fixture)',gp_success19)
        def science_panel20():
            nav('cup');page.locator('.science-panel > summary').click();require(page.locator('#soniksCompare').is_visible());page.locator('#scienceReady').click();page.wait_for_function('document.querySelector("#scienceReadyResult")?.innerText.includes("Pc₃D")');require('Нет независимых измерений' in page.locator('#scienceReadyResult').inner_text() and 'Паспортные ориентиры доступны' in page.locator('#scienceReadyResult').inner_text());page.locator('#soniksCompare').click();page.wait_for_function('document.querySelector("#scienceResult")?.innerText.includes("Эпоха СОНИКС")');require('Δr' in page.locator('#scienceResult').inner_text());page.locator('#dragMSIS').check();require(page.evaluate('window.rso.state.dragMSIS===true'));page.locator('#cdmRun').click();require('Выберите KVN' in page.locator('#scienceResult').inner_text());page.locator('#dragMSIS').uncheck();page.locator('.science-panel > summary').click();nav('docking');require(page.locator('.science-panel').count()==0);nav('cup');require(page.locator('.science-panel').count()==1)
        check('DOM science panel, actual stale-source metadata, invalid CDM input, docking isolation',science_panel20)
        def atlas_panel22():
            nav('cup');page.locator('#gpStudy').click();page.wait_for_function('!!window.rso.state.snapshot');page.locator('.science-panel > summary').click();page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=100000)
            if core.atlas_readiness()['status']=='INPUT_READY':
                require('PASS_SIGNED_RELEASE' in page.locator('#atlasResult').inner_text() and 'Исключён' in page.locator('#atlasResult').inner_text());require(page.locator('#atlasExport').is_enabled())
                page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_relative_receipt is not None:
                    page.locator('#atlasTask').select_option('relative_research');page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000)
                    text=page.locator('#atlasResult').inner_text();require('21 / 21' in text and 'EXACT_OPTIMUM' in text and 'Pc₃D' in text and page.locator('#atlasExport').is_enabled());page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_deep_receipt is not None:
                    page.locator('#atlasTask').select_option('deep_research');page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000)
                    text=page.locator('#atlasResult').inner_text();require('25 / 209' in text and '1880 OPEN' in text and 'Дискретное разделение' in text and page.locator('#atlasExport').is_enabled(),text);page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_twin_receipt is not None:
                    page.locator('#atlasTask').select_option('twin_research');page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000)
                    text=page.locator('#atlasResult').inner_text();require('10 → 6' in text and '168' in text and '30/30' in text and page.locator('#atlasExport').is_enabled(),text)
                    require('Atlas · модель' in page.locator('#cupNow').inner_text());bad=page.evaluate("()=>{const s=window.rso.state,old=s.snapshot.iss.v;s.snapshot.iss.v=old.map(v=>v*1.01);updateCup();const t=document.querySelector('#cupStatusTitle').textContent;s.snapshot.iss.v=old;updateCup();return t}");require(bad=='НЕСОГЛАСОВАННОСТЬ МОДЕЛИ',bad);page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_coupled_receipt is not None:
                    page.evaluate('(t)=>{window.rso.state.playing=false;window.rso.seek(t)}',core.EPOCH+2400);page.wait_for_function('(t)=>window.rso.state.snapshot?.epoch===t',arg=core.EPOCH+2400)
                    page.locator('#atlasTask').select_option('coupled_research');require(page.locator('#coupledFan').is_visible() and not page.locator('#atlasDegree').is_visible() and not page.locator('#twinArity').is_visible());page.locator('#coupledFan').fill('150');page.locator('#coupledPreview').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled');require('Генерация' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_disabled())
                    page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000);require('6 отношений' in page.locator('#atlasResult').inner_text() and '12/12' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_enabled());page.locator('#coupledAttitude').select_option('wheel');require(page.locator('#coupledTorque').is_visible());page.locator('#coupledTorque').fill('0.5');page.locator('#coupledPreview').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled');require('Энергия привода' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_disabled(),page.locator('#atlasResult').inner_text());page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000);require('15 → 12' in page.locator('#atlasResult').inner_text() and '24 учебных атомов' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_enabled(),page.locator('#atlasResult').inner_text());page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_spatial_receipt is not None:
                    page.locator('#coupledAttitude').select_option('wheel3d');require(page.locator('#coupledRoll').is_visible() and not page.locator('#coupledTorque').is_visible());page.locator('#coupledPreview').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled');require('Ошибка ориентации' in page.locator('#atlasResult').inner_text());page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000);require('22 → 19' in page.locator('#atlasResult').inner_text() and '36 учебных атомов' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_enabled(),page.locator('#atlasResult').inner_text());page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_native.png'))
                if atlas_resource_receipt is not None:
                    page.locator('#coupledAttitude').select_option('resources');require(page.locator('#coupledRoll').is_visible());page.locator('#coupledPreview').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled');require('Парциальное O₂' in page.locator('#atlasResult').inner_text() and 'Топливо разгрузки' in page.locator('#atlasResult').inner_text());page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000);require('Баланс внешнего импульса' in page.locator('#atlasResult').inner_text() and '44 учебных атомов' in page.locator('#atlasResult').inner_text() and page.locator('#atlasExport').is_enabled(),page.locator('#atlasResult').inner_text());page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_resources.png'))
                if atlas_diagnosis_receipt is not None:
                    page.evaluate('(t)=>{window.rso.state.playing=false;window.rso.seek(t)}',core.EPOCH+2400);page.wait_for_function('(t)=>window.rso.state.snapshot?.epoch===t',arg=core.EPOCH+2400)
                    page.locator('#atlasTask').select_option('diagnosis_research');require(page.locator('#diagnosisDuration').is_visible() and not page.locator('#coupledFan').is_visible());page.locator('#atlasRun').click();page.wait_for_function('!document.querySelector("#atlasRun").disabled',timeout=200000)
                    txt=page.locator('#atlasResult').inner_text();require('6 / 7' in txt and '7 / 7' in txt and 'НЕРАЗЛИЧИМО' in txt and '24 / 24 PASS' in txt and '15 / 15 PASS' in txt and page.locator('#atlasExport').is_enabled(),txt)
                    page.locator('#atlasResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/atlas_diagnosis.png'));page.locator('#diagnosisDuration').fill('100');require(page.locator('#atlasExport').is_disabled() and 'Условия изменены' in page.locator('#atlasResult').inner_text())
            else:require(page.locator('#atlasExport').is_disabled())
            page.locator('.science-panel > summary').click();nav('docking');require(page.locator('#atlasRun').count()==0 and page.locator('#coupledPreview').count()==0);nav('cup')
        check('DOM Atlas native result / export, explicit study gate, docking isolation',atlas_panel22)


        def ready():
            page.locator('#dockAllSystems').click()
            for k in ['source','bus','comm','feed','arm']:
                btn=page.locator('[data-prep-switch='+k+']')
                if btn.get_attribute('aria-pressed')!='true':btn.click()
            for k in ['kurs','gyro','attitude','laser','video','visor','thrust','capture','assist']:
                btn=page.locator('[data-dock-system='+k+']')
                if btn.get_attribute('aria-pressed')!='true':btn.click()
            if not page.evaluate('window.rso.state.docking.cache.prep.confirmed'):
                if page.locator('#dockPrepConfirm').is_disabled():page.locator('#dockStep').click()
                page.locator('#dockPrepConfirm').click()
            page.locator('[data-deck-format=nav]').click()
            require(page.evaluate('window.rso.state.docking.cache.prep.confirmed'),'explicit readiness')
        def cold_start_ui():
            nav('docking');page.locator('#dockReset').click()
            require(page.locator('[data-dock-mode=auto]').is_disabled() and page.locator('[data-dock-axis]').first.is_disabled())
            require(page.locator('[data-prep-switch=arm]').is_disabled() and page.locator('[data-dock-system=thrust]').is_disabled())
            require(page.locator('#dockPrep').is_visible() and page.locator('#dockPrepConfirm').is_disabled())
            require(page.locator('.dock-aux-grid').count()==0 and page.locator('#dockScene').count()==1)
            page.evaluate('document.activeElement.blur()');page.keyboard.press('i');require(page.locator('#dockPrep').is_visible())
            # Execute every actual switch; verify each has a unique shortcut and use it to switch on.
            for k in ['source','bus','comm','feed','arm']:
                btn=page.locator('[data-prep-switch='+k+']');hint=btn.get_attribute('data-key-hint');require(hint and hint.startswith('K'),repr(hint))
                for key in hint.lower():page.keyboard.press(key)
                require(btn.get_attribute('aria-pressed')=='true',k)
            require(page.locator('[data-dock-mode=auto]').is_disabled(),'power does not authorize thrust')
            ready();page.locator('[data-dock-mode=manual]').click();page.locator('[data-dock-axis="0"][data-sign="1"]').click()
            require(page.evaluate('!!window.rso.state.docking.cache.pulse'))
            page.locator('#dockAllSystems').click();page.locator('[data-prep-switch=bus]').click()
            require(page.evaluate('!window.rso.state.docking.cache.pulse && !window.rso.state.docking.cache.prep.confirmed && !window.rso.state.docking.cache.nav'))
            require(page.locator('[data-dock-mode=auto]').is_disabled() and page.locator('[data-dock-axis]').first.is_disabled())
            ready();require(page.evaluate('window.rso.state.docking.cache.mode')=='coast','no automatic resume');nav('cup')
        check('Cold-start preparation, keyboard switches, power cut and no automatic restart',cold_start_ui)
        def full_docking_operator_ui():
            nav('docking');page.locator('#dockShip').select_option('soyuz');page.locator('#dockPort').select_option('zvezda');page.locator('#dockReset').click();ready();page.locator('[data-dock-mode=auto]').click()
            start=page.evaluate('window.rso.state.docking.start')
            def advance(t):
                page.evaluate('(t)=>window.rso.seek(t)',start+t);page.wait_for_function('(t)=>Math.abs((window.rso.state.snapshot?.epoch??0)-t)<.01',arg=start+t,timeout=15000)
            advance(1000)
            for i in range(25):
                if page.locator('#dockPermit').is_enabled():break
                page.locator('#dockStep10').click()
            require(page.locator('#dockPermit').is_enabled() and 'ДОПУСК' in page.locator('#dockPinned').inner_text(),'operator gate not ready')
            permit_t=page.evaluate('window.rso.state.docking.cache.t');page.locator('#dockPermit').click();require(page.evaluate('window.rso.state.docking.cache.permission'))
            advance(permit_t+250);require(page.evaluate('window.rso.state.docking.cache.contact')=='soft' and page.locator('#dockLatch').is_enabled(),'soft capture / latch not ready')
            require('СЦЕПЛЕНИЕ' in page.locator('#dockPinned').inner_text());page.locator('#dockLatch').click();require(page.evaluate('window.rso.state.docking.cache.contact')=='hard')
            page.locator('[data-dock-system=thrust]').click();page.locator('[data-prep-switch=arm]').click();page.locator('[data-prep-switch=feed]').click();page.locator('#dockPrepSecure').click();require(page.evaluate('window.rso.state.docking.cache.prep.secured'),'shutdown')
            t=page.evaluate('window.rso.state.t');nav('cup');page.evaluate('(t)=>window.rso.seek(t+600)',t);nav('docking');page.wait_for_function('(t)=>Math.abs(window.rso.state.snapshot?.epoch-t)<.01',arg=t,timeout=15000);require(page.evaluate('window.rso.state.t')==t and page.evaluate('window.rso.state.docking.cache.prep.secured'),'resume must not use new global epoch');nav('cup')
        check('DOM full operator automatic approach, permit, contact, latch, secure and session resume',full_docking_operator_ui)
        def docking_audio_ui():
            report=lambda:page.evaluate('window.rso.dockAudioReport()')
            nav('settings');page.locator('#dockSoundEnabled').check();page.locator('#dockSoundVolume').fill('45')
            nav('docking');page.locator('#dockReset').click();page.locator('#dockAllSystems').click()
            require(report()['enabled'] and not report()['failed'],repr(report()))
            before=report()['fxCount'];page.locator('[data-prep-switch=source]').click();page.wait_for_function('window.rso.dockAudioReport().context==="running"',timeout=8000)
            require(report()['fxCount']>before and report()['channels']['bus']==0,repr(report()))
            page.locator('[data-prep-switch=bus]').click();r=report();require(r['lastKind']=='power-on' and r['channels']['bus']>0 and r['channels']['cabin']>0,repr(r))
            page.locator('[data-prep-switch=feed]').click();r=report();require(r['lastKind']=='valve' and r['channels']['feed']>0,repr(r))
            before=r['fxCount'];page.evaluate('dockUpdate();dockUpdate();dockUpdate()');require(report()['fxCount']==before,'repeat rendering must be silent')
            page.evaluate("dockEvent({kind:'latch'})");require(report()['fxCount']==before,'rejected latch must be silent')
            ready();page.locator('[data-dock-mode=auto]').click();page.locator('#dockRun').click()
            page.wait_for_function('window.rso.state.docking.cache.actuation.total>0 && window.rso.dockAudioReport().channels.jet>0',timeout=15000)
            page.locator('#dockRun').click();require(report()['channels']['jet']==0 and report()['channels']['vibration']==0,'paused engine')
            start=page.evaluate('window.rso.state.docking.start');page.evaluate('(t)=>window.rso.seek(t)',start+1000);page.wait_for_function('(t)=>Math.abs((window.rso.state.snapshot?.epoch??0)-t)<.01',arg=start+1000,timeout=15000)
            for i in range(25):
                if page.locator('#dockPermit').is_enabled():break
                page.locator('#dockStep10').click()
            page.locator('#dockPermit').click();require(report()['lastKind']=='permission','permit cue')
            # Advance the actual replay without a seek, to test the live contact transition.
            page.evaluate('S.t+=250;dockUpdate()');require(page.evaluate('S.docking.cache.contact')=='soft' and report()['lastKind']=='soft',repr(report()))
            page.locator('#dockLatch').click();require(report()['lastKind']=='hard' and page.evaluate('S.docking.cache.contact')=='hard',repr(report()))
            nav('settings');r=report();require(all(v==0 for v in r['channels'].values()) and r['master']==0,'navigation mute')
            page.locator('#dockSoundEnabled').uncheck();nav('docking');page.locator('#dockReset').click();page.locator('#dockAllSystems').click();before=report()['fxCount'];page.locator('[data-prep-switch=source]').click();page.locator('[data-prep-switch=bus]').click();require(report()['fxCount']==before and all(v==0 for v in report()['channels'].values()),'disabled audio')
            nav('settings');require(not page.locator('#dockSoundEnabled').is_checked(),'saved setting in session');page.locator('#dockSoundEnabled').check();nav('cup');require(not report()['failed'],repr(report()))
        check('DOM state-driven cabin audio: real Web Audio context, switch/relay/feed, actual thrust, contact/latch, mute and navigation',docking_audio_ui)
        def docking_audio_render():
            # Render the actual Web Audio graph (not a mocked audio API) with the original physics functions.
            source=(ROOT/'web/app.js').read_text()
            audio=source[source.index('// R30-A: cabin acoustics'):source.index('const DOCK_PORTS=')]
            physics=source[source.index('const DOCK_PORTS='):source.index('function dockNew(')]
            setup="const S={page:'docking',mode:'study',playing:false,docking:{id:1}};window.AudioContext=function(){return window._offline=new OfflineAudioContext(1,88200,44100)};"
            cases={
            'cold':"let x=dockInitial('zvezda',.00113,undefined,'soyuz',true);dockSound.observe(x);dockSound.unlock();dockSound.observe(x);",
            'power':"let x=dockInitial('zvezda',.00113,undefined,'soyuz',true);dockSound.observe(x);dockSound.unlock();dockCommand(x,{kind:'prepSwitch',value:'source',enabled:true});dockSound.observe(x);dockCommand(x,{kind:'prepSwitch',value:'bus',enabled:true});dockSound.observe(x);",
            'feed':"let x=dockInitial('zvezda',.00113,undefined,'soyuz',true);dockCommand(x,{kind:'prepSwitch',value:'source',enabled:true});dockCommand(x,{kind:'prepSwitch',value:'bus',enabled:true});dockSound.observe(x);dockSound.unlock();dockCommand(x,{kind:'prepSwitch',value:'feed',enabled:true});dockSound.observe(x);",
            'engine':"let x=dockInitial();dockCommand(x,{kind:'mode',value:'auto'});dockSound.observe(x);dockSound.unlock();S.playing=true;for(let i=0;i<4;i++)dockStep(x,.25);if(!(x.actuation.total>0))throw Error('no model thrust');dockSound.observe(x);",
            'contact':"let session={port:'zvezda',n:.00113,start:0,events:[{t:0,kind:'mode',value:'auto'},{t:1000,kind:'approach'}],cache:null};let x=dockReplay(session,1000);dockSound.observe(x);dockSound.unlock();x=dockReplay(session,1300);if(x.contact!=='soft')throw Error('no soft contact');dockSound.observe(x);",
            'hard':"let session={port:'zvezda',n:.00113,start:0,events:[{t:0,kind:'mode',value:'auto'},{t:1000,kind:'approach'}],cache:null};let x=dockReplay(session,1300);if(x.contact!=='soft')throw Error('no soft contact');dockSound.observe(x);dockSound.unlock();dockCommand(x,{kind:'latch'});if(x.contact!=='hard')throw Error('no hard capture');dockSound.observe(x);",
            'mute':"let x=dockInitial();dockSound.observe(x);dockSound.unlock();dockSound.configure(false,.45);dockSound.observe(x);"
            }
            output={}
            for k,cmd in cases.items():
                pg=b.new_page()
                try:
                    pg.set_content('<html><body></body></html>');pg.add_script_tag(content=setup+physics+audio+cmd)
                    r=pg.evaluate("""async()=>{const r=dockSound.report(),b=await window._offline.startRendering(),d=b.getChannelData(0);let q=0,peak=0;for(let v of d){peak=Math.max(peak,Math.abs(v));q+=v*v}return {rms:Math.sqrt(q/d.length),peak,fx:r.lastKind,failed:r.failed}}""");output[k]=r
                    require(not r['failed'] and r['peak']<.98,repr((k,r)))
                    require(r['peak']<1e-8 if k in ('cold','mute') else r['rms']>1e-4,repr((k,r)))
                finally:pg.close()
            require(output['contact']['fx']=='soft' and output['hard']['fx']=='hard',repr(output))
            print('Cabin audio PCM:',output)
        check('Web Audio offline waveform rendering: cold/mute silent, five operational sounds nonzero and unclipped',docking_audio_render)
        def docking_ui():
            nav('docking');page.locator('#dockReset').click();ready();page.wait_for_function('document.querySelector("#dockMetrics").innerText.includes("943")')
            require(page.locator('#dockLatch').is_disabled() and page.locator('#dockPermit').is_disabled());require('оценка' in page.locator('#dockMetrics').inner_text() and 'Коррекция по приборам' in page.locator('#dockNavEstimate').inner_text());before=page.evaluate('window.rso.dockRead(window.rso.state.docking.cache).rho');page.locator('[data-dock-mode=auto]').click();page.locator('#dockStep10').click();page.wait_for_function('window.rso.state.docking.cache.t>=10');require(page.evaluate('window.rso.dockRead(window.rso.state.docking.cache).rho')<before)
            page.locator('#dockInstructor').evaluate('e=>e.open=true');page.locator('#dockFault').select_option('kurs');require(page.evaluate('window.rso.state.docking.cache.mode')=='coast');require('Нет свежей оценки' in page.locator('#dockMap').inner_text() and page.locator('#dockPermit').is_disabled());page.locator('#dockInstructor').evaluate('e=>e.open=true');page.locator('#dockFault').select_option('none');require(page.locator('[data-dock-mode=toru]').is_disabled());page.locator('#dockShip').select_option('progress');page.locator('#dockReset').click();ready();page.locator('[data-dock-mode=toru]').click();page.locator('[data-dock-axis="1"][data-sign="1"]').click();require(page.evaluate('window.rso.state.docking.cache.mode')=='toru');page.locator('#dockStep').click();page.wait_for_function('window.rso.state.docking.cache.t>=1');page.locator('#dockReset').click();ready();require(page.evaluate('window.rso.state.docking.cache.t')==0)
            page.locator('#dockContactV').evaluate("e=>{e.value=.1;e.dispatchEvent(new Event('input',{bubbles:true}))}");require('2 880' in page.locator('#dockContactLab').inner_text() or '2880' in page.locator('#dockContactLab').inner_text().replace(' ','').replace('\u00a0',''));page.locator('#dockGotoMonitor').click();page.screenshot(path=str(ROOT/'docs/layout_evidence/docking.png'));nav('cup')
        check('DOM docking controls, mode/fault, clock, reset',docking_ui)
        def docking_power_ui():
            nav('docking');page.locator('#dockReset').click();ready();buttons=page.locator('[data-dock-system]');require(buttons.count()==9)
            for i in range(9):
                b=buttons.nth(i);key=b.get_attribute('data-dock-system');b.click();require(b.get_attribute('aria-pressed')=='false');require(page.evaluate('(k)=>window.rso.state.docking.cache.systems[k]',key)==False);b.click();require(b.get_attribute('aria-pressed')=='true')
            page.locator('#dockReticleToggle').click();require(page.locator('#dockReticleToggle').get_attribute('aria-pressed')=='false');page.locator('#dockReticleToggle').click();page.locator('#dockMarkerToggle').click();require(page.locator('#dockMarkerToggle').get_attribute('aria-pressed')=='false');page.locator('#dockMarkerToggle').click()
            for view in ['visor','external','pilot']:
                page.locator('[data-dock-view='+view+']').click();require(page.evaluate('window.rso.state.dockView')==view)
            page.locator('#dockShip').select_option('soyuz');page.locator('#dockReset').click();ready();page.locator('[data-dock-mode=manual]').click()
            for i in range(6):
                for sign in [-1,1]:
                    page.locator(f'[data-dock-axis="{i}"][data-sign="{sign}"]').click();require(page.evaluate('window.rso.state.docking.cache.pulse.axis')==i);page.locator('#dockCancel').click();require(page.evaluate('window.rso.state.docking.cache.pulse') is None)
            page.locator('[data-dock-system=thrust]').click();require(page.locator('[data-dock-axis]').first.is_disabled());ready();require(page.locator('[data-dock-system=thrust]').get_attribute('aria-pressed')=='true');page.locator('#dockGotoJets').click();jets=page.locator('[data-dock-jet]');require(jets.count()==24);j=jets.first;key=j.get_attribute('data-dock-jet');j.click();require(j.get_attribute('aria-pressed')=='false' and page.evaluate('(k)=>window.rso.state.docking.cache.jetFaults.includes(k)',key));j.click();require(j.get_attribute('aria-pressed')=='true');require('Топливо' in page.locator('#dockFlightSummary').inner_text() and 'Момент XYZ' in page.locator('#dockActuation').inner_text());page.locator('#dockGotoPult').click();require(page.locator('#dockPinned').is_visible() and 'Дальность' in page.locator('#dockPinned').inner_text() and 'Топливо' in page.locator('#dockPinned').inner_text());require(page.evaluate('document.querySelector("#dockPinned").getBoundingClientRect().top>=document.querySelector("#workspace").getBoundingClientRect().bottom-1'));page.screenshot(path=str(ROOT/'docs/layout_evidence/docking.png'));nav('cup');require(not page.locator('#dockPinned').is_visible())
        check('DOM all equipment switches, all 12 RUD/RUO buttons, cancellation and all-on',docking_power_ui)
        def cockpit_contract():
            nav('docking');page.locator('#dockShip').select_option('soyuz');page.locator('#dockReset').click();ready();page.locator('button[data-dock-view=pilot]').click();page.set_viewport_size({'width':1533,'height':832});page.evaluate('document.querySelector("#workspace").scrollTop=0;document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0');
            require(page.locator('.dock-optic').count()==0 and page.locator('#dockScene').count()==1 and page.locator('#dockJetGraphic .jet-cell').count()==24 and page.locator('#dockTrends .dock-trend').count()==6)
            # Both independent optics exist concurrently; a fault clears only the affected channel.
            page.locator('[data-dock-view=visor]').click();page.locator('[data-dock-system=visor]').click();require('ВИЗИР ОТКЛЮЧЁН' in page.locator('#dockVideoLost').inner_text());page.locator('[data-dock-system=visor]').click();page.locator('[data-dock-view=pilot]').click();page.locator('[data-dock-system=video]').click();require('НЕТ СИГНАЛА' in page.locator('#dockVideoLost').inner_text());page.locator('[data-dock-system=video]').click();ready()
            page.locator('[data-dock-mode=manual]').click();page.locator('#dockAnalog summary').click();page.locator('#dockAnalog3').evaluate("e=>{e.value=50;e.dispatchEvent(new Event('input',{bubbles:true}))}");page.locator('#dockAnalogSend').click();require(page.evaluate('window.rso.state.docking.cache.pulse.axes[3]')==.5);page.locator('#dockStep').click();require(page.evaluate('window.rso.state.docking.cache.propellant')>0);require('Вектор' in page.locator('#dockCommandLog').inner_text() or 'вектор' in page.locator('#dockCommandLog').inner_text());page.locator('#dockAnalogZero').click();require(page.locator('#dockAnalog3').input_value()=='0');page.locator('#dockAnalog summary').click()
            # Faults use the same physical command route as the existing system. Restoring equipment does not resume automatic approach.
            page.locator('#dockInstructor').evaluate('e=>e.open=true');page.locator('#dockFault').select_option('gyro');require('Отказ' in page.locator('#dockPinned').inner_text() and page.locator('[data-dock-mode=auto]').is_disabled());page.locator('#dockInstructor').evaluate('e=>e.open=true');page.locator('#dockFault').select_option('none');page.locator('#dockStep').click();require(page.locator('#dockFault option').count()==10)
            page.locator('#dockInstructor').evaluate('e=>e.open=false');page.evaluate('document.querySelector("#workspace").scrollTop=0;document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0');page.wait_for_timeout(200)
            coords=page.evaluate("""()=>{const r=s=>document.querySelector(s).getBoundingClientRect();return {controls:Math.max(...Array.from(document.querySelectorAll('[data-dock-axis]')).map(e=>e.getBoundingClientRect().bottom)),pult:r('#dockPult').top,workspaceTop:r('#workspace').top,workspaceBottom:r('#workspace').bottom,nav:r('#dockMap').bottom,scene:r('#dockScene').bottom,globe:r('#dockGlobe').bottom}}""");require(coords['pult']>=coords['workspaceTop']-1 and max(coords[k] for k in ['controls','nav','scene','globe'])<=coords['workspaceBottom']+1,repr(coords));print('Cockpit first-screen bounds',coords);require(page.evaluate('document.querySelector("#dockMap svg").getBoundingClientRect().bottom<=document.querySelector("#dockMetrics").getBoundingClientRect().top+1'), 'navigation SVG overlaps metrics');require(page.evaluate('document.querySelector("[data-dock-system=assist]").getBoundingClientRect().bottom<=document.querySelector("#dockAllSystems").getBoundingClientRect().top+1'), 'readiness overflow');require(page.evaluate('Array.from(document.querySelectorAll(".deck-ready [data-dock-system]")).every(e=>e.getBoundingClientRect().height>=12)'), 'readiness keys too small')
            page.screenshot(path=str(ROOT/'docs/layout_evidence/docking.png'));page.set_viewport_size({'width':1600,'height':920});nav('cup')
        check('Cockpit single full monitor, channel loss, analog vector, trend/log and desktop visibility',cockpit_contract)
        def ink_contract():
            nav('docking');page.locator('#dockShip').select_option('soyuz');page.locator('#dockReset').click();ready();page.locator('[data-dock-profile=cmd]').click();page.wait_for_function("document.querySelector('#dockGlobeData').innerText.includes('UTC') && document.querySelector('#dockGlobeData').innerText.includes('● КА')")
            result=page.evaluate("""()=>{const r=window.rso,x=r.state.docking.cache,d=r.state.snapshot,g=r.dockGlobeState(d,x);const q=structuredClone(x);q.r=q.r.map(a=>a+100000);q.v=q.v.map(a=>a+200);const changed=r.dockGlobeState(d,q);return {g,changed,nav:x.nav.y,i:d.iss,theta:d.earth_rotation,epoch:d.epoch}}""")
            require(result['g']['ship'] is not None and result['g']==result['changed'],'INK must use estimate, not truth')
            import numpy as np
            d=result['i'];r=np.array(d['r']);v=np.array(d['v']);R=r/np.linalg.norm(r);N=np.cross(r,v);N=N/np.linalg.norm(N);A=np.cross(N,R);sr=r+np.column_stack([R,A,N])@np.array(result['nav'][:3])/1000
            for name,p in [('station',r),('ship',sr)]:
                lon,lat,h=core.geodetic(core.to_fixed(p.tolist(),result['epoch']));got=result['g'][name];require(abs(got['lat']-lat)<1e-8 and abs(got['lon']-lon)<1e-8 and abs(got['alt']-h)<1e-6,repr((name,got,lon,lat,h)))
            for k in ['orb','rel','ori','jets','res','scheme','nav']:
                page.locator('[data-deck-format='+k+']').click();require(page.evaluate('window.rso.state.dockFormat')==k)
                if k!='nav':require(page.locator('#deckFormatDetail').is_visible() and len(page.locator('#deckFormatDetail').inner_text())>10)
            page.locator('[data-dock-profile=eng]').click();require(page.evaluate('window.rso.state.dockFormat')=='scheme');page.locator('[data-dock-profile=cmd]').click()
            page.locator('[data-dock-system=kurs]').click();require(page.evaluate('window.rso.dockGlobeState(window.rso.state.snapshot,window.rso.state.docking.cache).ship') is None and '● КА —' in page.locator('#dockGlobeData').inner_text());page.locator('[data-dock-system=kurs]').click();page.locator('#dockReset').click()
            page.set_viewport_size({'width':1533,'height':832});page.locator('#dockGotoPult').click();page.wait_for_timeout(300);page.screenshot(path=str(ROOT/'docs/layout_evidence/docking.png'));page.set_viewport_size({'width':1600,'height':920});nav('cup')
        check('INK geodetic position, truth isolation, channel loss, seven formats and crew profiles',ink_contract)
        def keyboard_contract():
            nav('docking');page.locator('#dockShip').select_option('soyuz');page.locator('#dockReset').click();ready();page.locator('[data-dock-mode=manual]').click();page.evaluate('document.activeElement.blur()');page.wait_for_timeout(100)
            before=page.evaluate('window.rso.state.docking.events.length')
            # Every panel button has a unique visible hint; keyboard dispatch uses actual controls.
            hints=page.evaluate("Array.from(document.querySelectorAll('button')).filter(b=>b.getClientRects().length).map(b=>b.dataset.keyHint||null)")
            require(all(hints) and len(hints)==len(set(hints)),repr(hints))
            for key,axis,sign in [('ArrowUp',0,1),('ArrowDown',0,-1),('ArrowLeft',1,-1),('ArrowRight',1,1),('PageUp',2,1),('PageDown',2,-1),('Shift+ArrowUp',4,1),('Shift+ArrowDown',4,-1),('Shift+ArrowLeft',3,-1),('Shift+ArrowRight',3,1),('Shift+PageUp',5,1),('Shift+PageDown',5,-1)]:
                page.keyboard.press(key);require(page.evaluate('window.rso.state.docking.cache.pulse.axis')==axis and page.evaluate('window.rso.state.docking.cache.pulse.sign')==sign,key);page.keyboard.press('Escape');require(page.evaluate('window.rso.state.docking.cache.pulse') is None,key)
            for i,k in enumerate(['nav','orb','rel','ori','jets','res','scheme'],1):
                page.keyboard.press(str(i));require(page.evaluate('window.rso.state.dockFormat')==k,k)
            for k,view in [('v','pilot'),('o','visor'),('e','external')]:
                page.keyboard.press(k);require(page.evaluate('window.rso.state.dockView')==view,k)
            for i,k in enumerate(['kurs','gyro','attitude','laser','video','visor','thrust','capture','assist'],1):
                seq=f'{i:02}';page.keyboard.press('k');page.keyboard.press(seq[0]);page.keyboard.press(seq[1]);require(not page.evaluate('(k)=>window.rso.state.docking.cache.systems[k]',k),k);page.keyboard.press('k');page.keyboard.press(seq[0]);page.keyboard.press(seq[1]);require(page.evaluate('(k)=>window.rso.state.docking.cache.systems[k]',k),k)
            for i,key in enumerate(page.locator('[data-dock-jet]').evaluate_all('els=>els.map(e=>e.dataset.dockJet)'),10):
                seq=f'{i:02}';page.keyboard.press('k');page.keyboard.press(seq[0]);page.keyboard.press(seq[1]);require(page.evaluate('(k)=>window.rso.state.docking.cache.jetFaults.includes(k)',key),key);page.keyboard.press('k');page.keyboard.press(seq[0]);page.keyboard.press(seq[1]);require(not page.evaluate('(k)=>window.rso.state.docking.cache.jetFaults.includes(k)',key),key)
            page.locator('#dockSystemsFace').click();require(page.evaluate('window.rso.state.dockFormat')=='scheme');page.locator('#dockOpticParams').click();require(page.locator('#dockOpticDialog').is_visible());page.keyboard.press('Escape');require(not page.locator('#dockOpticDialog').is_visible());page.locator('#dockPulse').fill('.5');page.locator('#dockApplyPulse').click();ready();page.evaluate('document.activeElement.blur()');page.keyboard.press('m');page.keyboard.press('ArrowUp');require(abs(page.evaluate('window.rso.state.docking.cache.pulse.until-window.rso.state.docking.cache.t')-.5)<1e-8,'committed duration');page.keyboard.press('Escape');page.keyboard.press('a');require(page.evaluate('window.rso.state.docking.cache.mode')=='auto');page.keyboard.press('Escape');require(page.evaluate('window.rso.state.docking.cache.mode')=='coast','stop auto actuation');
            ready();page.evaluate('document.activeElement.blur()');page.keyboard.press('m');page.locator('#dockPulse').focus();count=page.evaluate('window.rso.state.docking.events.length');page.keyboard.press('ArrowUp');require(page.evaluate('window.rso.state.docking.events.length')==count,'input focus must not send thrust');page.evaluate('document.activeElement.blur()')
            page.keyboard.press('Space');page.keyboard.down('ArrowUp');page.wait_for_timeout(500);require(page.evaluate('window.rso.state.docking.cache.pulse?.axes?.[0]')==1,'held RUD');page.keyboard.up('ArrowUp');require(page.evaluate('window.rso.state.docking.cache.pulse') is None,'release');page.keyboard.press('Space')
            page.keyboard.press('q');require(page.locator('#dockKeyboardDialog').is_visible());page.keyboard.press('Escape');require(not page.locator('#dockKeyboardDialog').is_visible());page.keyboard.press('c');page.keyboard.press('ArrowUp');require(page.evaluate('window.rso.state.docking.cache.pulse') is None,'disabled pulse')
            page.locator('#dockReset').click();ready();page.locator('[data-dock-mode=manual]').click();page.locator('[data-deck-format=nav]').click();page.locator('[data-dock-view=pilot]').click();page.wait_for_function("document.querySelector('#dockGlobeData').innerText.includes('● КА') && !document.querySelector('#dockGlobeData').innerText.includes('● КА —')");page.set_viewport_size({'width':1533,'height':832});page.locator('#dockGotoPult').click();page.wait_for_timeout(200);page.screenshot(path=str(ROOT/'docs/layout_evidence/docking.png'));page.set_viewport_size({'width':1600,'height':920});nav('cup')
        check('Keyboard full button coverage, 12 axes, formats, 9 systems, hold/release, focus and guard',keyboard_contract)





        def maptest():
            nav('cup');page.locator('[data-view="map"]').click();page.wait_for_function('document.getElementById("map").width>0');before=page.evaluate('window.rso.state.snapshot.iss.lon');page.locator('#forward').click();page.wait_for_function(f'window.rso.state.snapshot.iss.lon!=={before}');require(page.locator('#malt').inner_text()!='—');page.wait_for_timeout(300);page.screenshot(path=str(ROOT/'docs/map_dom_evidence.png'))
        check('DOM map/time coupling and map frame',maptest)
        def orbit():
            nav('orbit');page.locator('#focus').select_option('solar');require(page.evaluate('window.rso.state.focus')=='solar');page.locator('#target').select_option('mars');page.locator('#calc').click();page.wait_for_function('document.querySelector("#transferResult").innerText.includes("сут")');require('Δv' in page.locator('#transferResult').inner_text())
        check('DOM focus and transfer result',orbit)
        def live_transfer():
            nav('orbit');page.locator('#target').select_option('moon');page.locator('[data-transfer=mass]').fill('30000');page.wait_for_function('document.querySelector("#transferResult")?.innerText.includes("Остаточная масса")');require(page.locator('#mass').input_value()=='30000');expected=core.transfer('moon',410,320,30000)['fuel'];page.wait_for_function('(x)=>document.querySelector("#transferResult").innerText.replace(/\\s/g, "").includes(String(Math.round(x)))',arg=expected)
        check('DOM live server-authoritative transfer sliders',live_transfer)

        def plan():
            page.locator('#target').select_option('mars');page.locator('#lambert').click();page.wait_for_function('!!window.rso.state.missionPlan');require(page.evaluate('window.rso.state.missionPlan.path.length')==181 and 'C3' in page.locator('#lambertResult').inner_text())
        check('DOM dated Lambert preview',plan)
        def atlas():
            nav('atlas');require(page.locator('#parts button').count()==131);page.locator('#searchParts').fill('iss-n022');require(page.locator('#parts button').count()==1);page.locator('#parts button').click();require(page.evaluate('window.rso.state.selected')=='iss-n022');nav('training');require(page.evaluate('window.rso.state.selected')=='iss-n022');page.locator('[data-lesson="energy"]').click();page.locator('#answer').fill('-60');page.locator('#checkAnswer').click();require(page.locator('#feedback').inner_text().startswith('Верно'))
        check('DOM atlas selection and lesson assessment',atlas)
        def expanded_course():
            require(page.locator('[data-lesson]').count()==14)
            for k in ('energy','orbit','pressure','structure','thermal','air','water','attitude','radio','robot','docking','moon','mission','science'):
                page.locator(f'[data-lesson={k}]').click();require(page.locator('#courseReading section').count()==3 and page.locator('#courseQuiz button').count()==3,k)
                page.locator('[data-course-answer="1"]').click();require('Повторите' in page.locator('#courseQuizFeedback').inner_text(),k)
                page.locator('[data-course-answer="0"]').click();require('Верно' in page.locator('#courseQuizFeedback').inner_text(),k)
                if k in ('energy','pressure','thermal','water','attitude','radio','docking'):
                    require(page.locator('[data-training-part]').count()>=3,k);page.locator('[data-training-part="0"]').click();require(page.locator('[data-training-part="0"]').get_attribute('aria-pressed')=='true' and len(page.locator('#trainingPartInfo').inner_text())>10,k)
                if k=='water':
                    page.locator('#trainingEquipmentSelect').select_option('oga');require(page.locator('[data-training-part]').count()==4 and page.evaluate('rso.trainingReport().model')=='oga')
            page.locator('[data-lesson=air]').click();require('сорбент' in page.locator('#observeLesson').inner_text());require(page.locator('#lessonDiagram svg').count()==1);require(page.evaluate('window.rso.state.lab'));page.locator('#answer').fill('1000');page.locator('#checkAnswer').click();require(page.locator('#feedback').inner_text().startswith('Верно'));page.locator('#labToggle').click()
        check('DOM 14 lessons and air lab controls',expanded_course)
        def school_workflow():
            nav('training');page.locator('[data-lesson=air]').click();page.locator('[data-lesson-step="4"]').click()
            page.locator('[data-school=start]').click();page.locator('[data-school=probe]').click();page.locator('[data-school-diagnosis="-1"]').click();require('не подтверждён' in page.locator('#schoolMessage').inner_text())
            page.locator('[data-school-diagnosis="0"]').click();page.locator('[data-school=verify]').click();require('Не восстановлено' in page.locator('#schoolMessage').inner_text())
            page.locator('[data-school-field=x]').fill('4');page.locator('[data-school=apply]').click();page.locator('[data-school=verify]').click();require('Зачёт' in page.locator('#schoolMessage').inner_text())
        check('DOM school diagnostic workflow and negative control',school_workflow)
        def exam_workflow():
            nav('training');page.locator('[data-exam=begin]').click();page.locator('[data-exam=finish]').click();require('Заполните' in page.locator('#examFeedback').inner_text())
            page.locator('[data-exam-answer=concept]').first.check();page.locator('[data-exam-answer=number]').fill('123');page.locator('[data-exam-answer=diagnosis]').first.check();page.locator('[data-exam=next]').click();page.locator('[data-exam=previous]').click();require(page.locator('[data-exam-answer=number]').input_value()=='123')
            # Fill the actual generated tickets using their frozen oracle only in the audit.
            page.evaluate("for(const t of examSession.tickets){t.answers={concept:t.question[2],number:String(t.metric[1]),diagnosis:t.caseIndex}};examRender()")
            page.locator('[data-exam=finish]').click();require('14/14 глав' in page.locator('#examHost').inner_text() and 'ЗАЧЁТ' in page.locator('#examHost').inner_text())
            nav('docking');require(page.locator('#examHost').count()==0);nav('telemetry');require(page.locator('#examHost').count()==0);nav('training');require('14/14 глав' in page.locator('#examHost').inner_text())
        check('DOM R43 exam incomplete rejection, navigation, grading and workspace isolation',exam_workflow)
        def workshop_workflow():
            nav('training');page.locator('[data-lesson=energy]').click();page.locator('[data-lesson-step="5"]').click()
            page.locator('[data-workshop=start]').click();page.wait_for_selector('#workshopTime',timeout=20000)
            page.locator('[data-workshop-action=f_load]').check();page.locator('[data-workshop=repair]').click();page.wait_for_function("document.getElementById('workshopStatus').textContent.includes('Не зачтено')",timeout=20000)
            page.locator('[data-workshop-action=f_capture_gain]').check();page.locator('[data-workshop=repair]').click();page.wait_for_function("document.getElementById('workshopStatus').textContent.includes('Зачёт')",timeout=20000)
            require(page.locator('.workshop-flow svg').count()==1)
        check('DOM linked workshop and partial repair rejection',workshop_workflow)
        def maintenance_workflow():
            nav('training');page.locator('[data-lesson=water]').click();page.locator('[data-lesson-step="5"]').click()
            page.locator('#workshopCase').select_option('oga_replacement');page.locator('[data-workshop=start]').click();page.wait_for_function('workshop.result?.case==="oga_replacement" && !workshop.busy')
            page.locator('#workshopMaintenanceChoice').select_option('energize');page.locator('[data-workshop=maintenance]').click();page.wait_for_function('!workshop.busy && !!workshop.error');require(page.evaluate('workshop.result.actions.length')==0)
            for j,k in enumerate(server.WORKSHOP_MAINTENANCE):
                page.locator('#workshopMaintenanceChoice').select_option(k);page.locator('[data-workshop=maintenance]').click();page.wait_for_function('(n)=>!workshop.busy && workshop.result.actions.length===n',arg=j+1);require(page.evaluate('workshop.result.accepted')==(j==6))
            page.locator('[data-workshop=publish]').click();nav('telemetry');require('МАСТЕРСКАЯ' in page.locator('#tmScope').inner_text());require(page.evaluate('rso.telemetrySeries("energy").values.at(-1)===workshop.result.observed[workshop.index].state[6]/3600000'))
            page.locator('[data-tele-view=observations]').first.click();require('ИЗМЕРЕНИЯ' in page.locator('#tmScope').inner_text() and page.evaluate('rso.telemetrySeries("energy")===null'));page.locator('[data-tele-view=simulation]').first.click()
            nav('cup');require('МАСТЕРСКАЯ' in page.locator('.cup-system .cup-strip-head b').inner_text());nav('docking');require(page.locator('#dockResources progress').count()==1 and page.locator('.tm-channel,.workshop,.dock-dial').count()==0);nav('telemetry');require('МАСТЕРСКАЯ' in page.locator('#tmScope').inner_text())
            nav('training');page.locator('[data-lesson-step="5"]').click();page.locator('[data-workshop=publish]').click()
        check('DOM R44 ordered maintenance, shared telemetry and frozen docking desk',maintenance_workflow)
        def linked_maintenance_workflow():
            nav('training');page.locator('[data-lesson=water]').click();page.locator('[data-lesson-step="5"]').click()
            page.locator('#workshopCase').select_option('linked_maintenance');page.locator('[data-workshop=start]').click();page.wait_for_function('workshop.result?.case==="linked_maintenance" && !workshop.busy')
            page.locator('#linkedOperation').select_option('energize');page.locator('[data-workshop=linked-command]').click();page.wait_for_function('!workshop.busy && !!workshop.error');require(page.evaluate('workshop.result.actions.length')==0)
            page.locator('#linkedOperation').select_option('isolate');page.locator('[data-workshop=linked-command]').click();page.wait_for_function('!workshop.busy && workshop.result.actions.length===1')
            if not page.locator('#linkedArmPanel').evaluate('(el)=>el.open'):page.locator('#linkedArmPanel > summary').click()
            page.locator('#linkedJoint0').fill('5');page.locator('[data-workshop=arm-joints]').click();page.wait_for_function('!workshop.busy && workshop.result.actions.length===2');require(page.evaluate('workshop.result.arm_angles[0]')==5)
            page.locator('[data-workshop=arm-stand]').click();require(page.evaluate('rso.state.lesson')=='robot' and page.evaluate('workshop.result.actions.length')==2)
            page.locator('#linkedDevice').select_option('thermal');page.locator('[data-workshop=linked-command]').click();page.wait_for_function('!workshop.busy && workshop.result.actions.length===3')
            page.locator('[data-workshop=linked-stand]').click();require(page.evaluate('rso.state.lesson')=='thermal')
            page.locator('#workshopGraphChannel').select_option('14');page.locator('[data-workshop=publish]').click();nav('telemetry');require('МАСТЕРСКАЯ' in page.locator('#tmScope').inner_text())
            page.locator('[data-tele-view=observations]').first.click();require('ИЗМЕРЕНИЯ' in page.locator('#tmScope').inner_text());page.locator('[data-tele-view=simulation]').first.click();nav('cup');require('МАСТЕРСКАЯ' in page.locator('.cup-system .cup-strip-head b').inner_text());nav('docking');require(page.locator('#dockResources progress').count()==1 and page.locator('.tm-channel,.workshop,.dock-dial').count()==0)
            nav('training');page.locator('[data-lesson-step="5"]').click();page.locator('[data-workshop=publish]').click();page.locator('#workshopCase').select_option('power_air')
        check('DOM R45 interleaved commands, 7R joints, graph, shared data and docking isolation',linked_maintenance_workflow)


        def scenario():
            nav('scenarios');page.locator('[data-scenario=leak]').click();page.locator('#startScenario').click();page.locator('#observe').click();page.locator('#modelStep').click();page.locator('#forward').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');page.locator('#isolate').click();page.locator('#scenarioAdvance').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');page.locator('#verify').click();require('Критерий выполнен' in page.locator('#scenarioValues').inner_text(),'scenario: '+page.locator('#scenarioValues').inner_text());nav('telemetry');page.locator('[data-tele-view=observations]').first.click();
            if not page.locator('.telemetry-raw').evaluate('(e)=>e.open'):page.locator('.telemetry-raw summary').click()
            require('НЕТ ТМИ' in page.locator('#teleRows').inner_text(),'telemetry: '+page.locator('#teleRows').inner_text());nav('journal');require('Учебный критерий выполнен' in page.locator('#journalRows').inner_text(),'journal missing verified result')
        check('DOM scenario → telemetry → journal',scenario)
        def badsource():
            nav('settings');page.locator('#dataMode').select_option('tle');page.wait_for_function('window.rso.state.snapshot===null');require('Нет допустимого снимка' in page.locator('#status').inner_text());page.locator('#dataMode').select_option('study');page.wait_for_function('!!window.rso.state.snapshot')
        check('DOM missing TLE source fails closed',badsource)
        def badspice():
            nav('settings');page.locator('#ephemeris').select_option('spice');page.wait_for_function('window.rso.state.snapshot===null');require('Нет допустимого снимка' in page.locator('#status').inner_text());page.locator('#ephemeris').select_option('approx');page.wait_for_function('!!window.rso.state.snapshot')
        if not all((ROOT/'data'/name).exists() for name in ('naif0012.tls','de440s.bsp','pck00011.tpc')):check('DOM strict ephemeris selection',badspice)
        def special_layouts():
            nav('cup');page.locator('[data-cup-tab=complex]').click();require(page.locator('.systemlist').count()==1);page.locator('[data-cup-tab=orbit]').click();require(page.evaluate('window.rso.state.view')=='map');page.locator('[data-cup-tab=object]').click();require(page.locator('.object-identity').count()==1)
            nav('orbit');page.locator('[data-orbit-tab=light]').click();require(page.locator('[data-opt=shadows]').count()==1);page.locator('[data-orbit-tab=scene]').click();require(page.locator('#earthMap').count()==1)
            nav('atlas');page.locator('[data-cat=power]').click();require(0<page.locator('#parts button').count()<131);page.locator('[data-cat=all]').click();require(page.locator('#parts button').count()==131)
            nav('training');page.locator('[data-lesson=energy]').click();page.locator('#lessonRead').check();page.locator('#lessonInspect').check();require('3/3' in page.locator('#lessonProgress').inner_text())
        check('DOM specialized workspace controls',special_layouts)
        def scenario_models():
            nav('scenarios');require(page.locator('[data-scenario]').count()==8)
            for k in ['leak','energy','heat','co2','radio','dock','conjunction','nominal']:
                before=page.evaluate(f'window.rso.scenarioSample("{k}",120,null)');after=page.evaluate(f'window.rso.scenarioSample("{k}",180,120)');require(not before['success'] and after['success'],k)
            page.locator('[data-scenario=energy]').click();page.locator('#startScenario').click();require(page.locator('#isolate').is_disabled());page.locator('#observe').click();page.locator('#modelStep').click();page.locator('#forward').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');page.locator('#isolate').click();page.locator('#forward').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');page.locator('#verify').click();require('Критерий выполнен' in page.locator('#scenarioValues').inner_text())
        check('DOM eight scenario laws and full energy route',scenario_models)
        def layout_evidence():
            out=ROOT/'docs'/'layout_evidence';out.mkdir(exist_ok=True)
            ids=['cup','orbit','atlas','training','scenarios','telemetry','journal','settings']
            page.set_viewport_size({'width':1533,'height':832})
            for id in ids:
                nav(id)
                if id=='cup':page.locator('[data-cup-tab=complex]').click();page.locator('[data-view=map]').click()
                if id=='training':page.locator('[data-lesson=air]').click()
                if id=='scenarios':page.locator('[data-scenario=leak]').click()
                page.wait_for_timeout(150)
                require(page.locator('#instrumentStrip').is_visible() and page.locator('#instrumentStrip .instrument-cell').count()==4,id)
                require(page.locator('#nav [aria-current=page]').count()==1 and page.locator('#nav [aria-current=page]').get_attribute('data-page')==id,id)
                v=page.evaluate("""()=>({overflow:document.documentElement.scrollWidth>innerWidth,left:document.querySelector('#mainContent').clientWidth,right:document.querySelector('#inspector').clientWidth,unique:[...document.querySelectorAll('[id]')].map(e=>e.id)})""")
                require(not v['overflow'] and min(v['left'],v['right'])>100 and len(v['unique'])==len(set(v['unique'])),repr((id,v['left'],v['right'],v['overflow'])))
                page.evaluate('document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0')
                page.screenshot(path=str(out/(id+'.png')))
            require(page.locator('[data-opt=clouds]').count()==1,'duplicate cloud setting')
            nav('cup');page.locator('[data-view=map]').click();page.locator('[data-cup-tab=object]').click();require(page.evaluate('window.rso.state.view')=='map','object selection must preserve monitor')
            nav('settings');page.locator('#dataMode').select_option('tle');page.wait_for_function('window.rso.state.dataError!==null');require(page.locator('#instrumentSnapshot').inner_text()=='Источник недоступен');page.locator('#sourceRecovery').click();page.wait_for_function('!!window.rso.state.snapshot');require('расчёт' in page.locator('#instrumentSnapshot').inner_text())
            nav('scenarios');page.locator('[data-scenario=leak]').click();page.locator('#startScenario').click();require('в работе' in page.locator('#instrumentProcedure').inner_text());nav('cup');require('в работе' in page.locator('#instrumentProcedure').inner_text());page.locator('.instrument-procedure').click();require(page.evaluate('window.rso.state.page')=='scenarios')
            nav('docking');require(not page.locator('#instrumentStrip').is_visible(),'approved deck must be isolated');nav('cup');require(page.locator('#instrumentStrip').is_visible())
            require(all((out/(id+'.png')).is_file() for id in ids))
            page.set_viewport_size({'width':1600,'height':920})

        def subsystem_coupling():
            nav('scenarios');page.locator('[data-scenario=energy]').click();page.locator('#startScenario').click();page.locator('#observe').click();page.locator('#modelStep').click();page.locator('#forward').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');before=page.evaluate('window.rso.subsystemState()');require(abs(before['load']-4)<1e-10 and before['energy']<8);page.locator('#isolate').click();page.locator('#forward').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');after=page.evaluate('window.rso.subsystemState()');require(abs(after['load']-2)<1e-10 and abs(after['energy']-before['energy'])<1e-10);nav('cup');page.locator('[data-cup-tab=complex]').click();require('2,0' in page.locator('#menergy').inner_text());page.locator('[data-tele-view=observations]').click();require(page.locator('#menergy').inner_text()=='—');page.locator('[data-tele-view=simulation]').click();require('2,0' in page.locator('#menergy').inner_text());nav('telemetry');
            if not page.locator('.telemetry-raw').evaluate('(e)=>e.open'):page.locator('.telemetry-raw summary').click()
            require('Учебная модель' in page.locator('#modelRows').inner_text() and 'НЕТ ТМИ' in page.locator('#teleRows').inner_text(),'raw SIM/observation separation')
        check('DOM unified simulated subsystem channels and strict observation split',subsystem_coupling)
        def site_geometry():
            require(abs(page.evaluate('window.rso.siteElevation([6788.137,0,0],0,0)')-90)<1e-8);require(page.evaluate('window.rso.siteElevation([-6788.137,0,0],0,0)')<0)
            nav('cup');page.locator('[data-cup-tab=orbit]').click();page.locator('[data-opt=groundSite]').check();require('Угол возвышения' in page.locator('#siteResult').inner_text());page.locator('#siteLat').fill('0');page.locator('#siteLat').dispatch_event('change');require(page.evaluate('window.rso.state.siteLat')==0)
        check('DOM geodetic ground station elevation and map layer',site_geometry)
        def experiments():
            nav('training');page.locator('[data-lesson=air]').click();require(page.locator('details.experiment').get_attribute('open') is not None);page.locator('#experimentInput').fill('4');require(abs(page.evaluate('window.rso.experiment("air",4)[0]')-500)<1e-10 and '500' in page.locator('#experimentOutput').inner_text());require(abs(page.evaluate('window.rso.experiment("energy",2.5)[0]')+60)<1e-10);require(not page.evaluate('window.rso.scenarioSample("conjunction",2000,1500).success'))
        check('DOM lesson experiments and irreversible crossing guard',experiments)
        def interactive_labs():
            nav('training');page.locator('[data-lesson=air]').click();page.locator('#quickExperiment').fill('4.4');require(page.locator('#experimentInput').input_value()=='4.4' and '455' in page.locator('#quickMetrics').inner_text());require('455' in page.locator('#experimentOutput').inner_text());require('22,7' in page.locator('#experimentMetrics').inner_text());require(page.locator('#experimentGraph').count()==1)
            before=page.evaluate('document.getElementById("experimentGraph").toDataURL()');page.locator('#exp-volume').fill('200');after=page.evaluate('document.getElementById("experimentGraph").toDataURL()');require(before!=after and '45,5' in page.locator('#experimentMetrics').inner_text())
            v=page.evaluate('window.rso.experimentResult("air",{x:4.4,volume:100,initial:2000,minutes:60,g:.002}).metrics');require(abs(v[0][1]-2000/4.4)<1e-10 and abs(v[1][1]-100/4.4)<1e-10 and abs(v[2][1]-(2000/4.4+(2000-2000/4.4)*math.exp(-60*4.4/100)))<1e-9)
            page.locator('#experimentSave').click();nav('journal');require('Учебный эксперимент air' in page.locator('#journalRows').inner_text());nav('training');require(page.locator('#exp-volume').input_value()=='200');page.locator('#experimentReset').click();require(page.locator('#exp-volume').input_value()=='100')
            for k in ['energy','orbit','pressure','structure','thermal','air','water','attitude','radio','robot','docking','moon','mission','science']:
                page.locator(f'[data-lesson={k}]').click();require(page.locator('details.experiment').get_attribute('open') is not None and page.locator('#experimentMetrics strong').count()>=2,k)
                result=page.evaluate(f'window.rso.experimentResult("{k}")');require(all(math.isfinite(x[1]) for x in result['metrics']),k)
                el=page.locator('#experimentInput');lo=el.get_attribute('min');hi=el.get_attribute('max');el.fill(lo);first=page.locator('#experimentOutput').inner_text();el.fill(hi);second=page.locator('#experimentOutput').inner_text();require(first!=second or k=='science',k);
                if k=='science':el.fill('100');require(page.locator('#experimentOutput').inner_text()!=first)
            page.locator('[data-lesson=air]').click();page.locator('#experimentReset').click();page.locator('#experimentInput').fill('4.4');page.locator('#lessonTask').scroll_into_view_if_needed();page.locator('details.experiment').screenshot(path=str(ROOT/'docs/layout_evidence/interactive_co2.png'))
        check('DOM all 14 interactive laboratories, CO2 trajectory and persistent input',interactive_labs)

        def operator_visual_contract():
            for w,h in [(1533,832),(1648,850),(1280,720)]:
                page.set_viewport_size({'width':w,'height':h})
                for name in ['cup','orbit','atlas','training','scenarios']:
                    nav(name)
                    if name=='cup':page.locator('[data-view=map]').click()
                    if name=='training':page.locator('[data-lesson=air]').click()
                    if name=='scenarios':page.locator('[data-scenario=leak]').click()
                    v=page.evaluate("""()=>{const v=document.querySelector('#mainContent .view'),n=v.nextElementSibling,c=v.querySelector('.scene,.mapbox'),r=v.getBoundingClientRect(),b=c.getBoundingClientRect(),q=n?.getBoundingClientRect();return {height:r.height,child:b.height,overlap:q?b.bottom-q.top:0,childBottom:b.bottom-r.bottom,overflow:document.documentElement.scrollWidth>innerWidth}}""")
                    require((name=='cup' or v['height']>=240 and v['child']>=240) and v['overlap']<=1 and v['childBottom']<=1 and not v['overflow'],repr((w,h,name,v)))
            page.set_viewport_size({'width':1600,'height':920});nav('atlas');page.locator('[data-part=iss-n026]').first.click();nav('scenarios');require(page.evaluate('window.rso.state.selected')=='iss-n022');require('101,300' in page.locator('#scenarioMetric').inner_text() or '101,3' in page.locator('#scenarioMetric').inner_text())
            nav('settings');page.locator('#dataMode').select_option('tle');page.wait_for_function('window.rso.state.dataError!==null');nav('orbit');require(page.locator('#sceneDataMessage').is_visible() and page.locator('#sourceRecovery').is_visible() and page.locator('#malt').inner_text()=='—');page.locator('#sourceRecovery').click();page.wait_for_function('!!window.rso.state.snapshot');require(not page.locator('#sceneDataMessage').is_visible() and page.locator('#malt').inner_text()!='—');nav('settings');require(page.locator('#dataMode').input_value()=='study')
            nav('scenarios');page.locator('[data-scenario=leak]').click();page.locator('#startScenario').click();page.locator('#observe').click();page.locator('#modelStep').click();page.locator('#isolate').click();require(page.locator('#branchNoAction').inner_text()!=page.locator('#branchAction').inner_text());old=page.evaluate('window.rso.state.t');page.locator('#scenarioAdvance').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');require(abs(page.evaluate('window.rso.state.t')-old-60)<1e-8);page.locator('#verify').click();require('Критерий выполнен' in page.locator('#scenarioValues').inner_text())
        check('Operator visual contract: 3 viewport sizes, scenario context, explicit source recovery',operator_visual_contract)
        def fit21():
            nav('cup');page.locator('.cup-modekeys [data-cup-mode=nominal]').click();page.locator('[data-view=map]').click()
            for w,h in [(1920,1080),(1533,832),(1533,860),(1280,720),(1024,768)]:
                page.set_viewport_size({'width':w,'height':h});page.evaluate('document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0');page.wait_for_timeout(160)
                q=page.evaluate('''()=>{const m=document.querySelector('#mapBox').getBoundingClientRect(),p=document.querySelector('#mainContent').getBoundingClientRect(),c=document.querySelector('.cup-instruments').getBoundingClientRect(),a=document.querySelector('#cupStatus').getBoundingClientRect(),b=document.querySelector('#gpInfo').getBoundingClientRect(),watch=document.querySelector('#inspector .cup-watch').getBoundingClientRect(),right=document.querySelector('#inspector').getBoundingClientRect(),rail=document.querySelector('#cupMapRack').getBoundingClientRect();return {w:m.width,h:m.height,bottom:m.bottom,limit:p.bottom,priority:a.top<b.top,watchBottom:watch.bottom,rightBottom:right.bottom,railX:rail.x,mapRight:m.right,mapLeft:m.left,pLeft:p.left,pRight:p.right,overflow:document.documentElement.scrollWidth>innerWidth}}''')
                require(abs(q['w']/q['h']-2)<.02 and q['priority'] and not q['overflow'],repr((w,h,q)))
                require(q['bottom']<=q['limit']+3 and q['mapLeft']>=q['pLeft']-1 and q['mapRight']<=q['pRight']+1,repr((w,h,q)))
                require(page.locator('#cupSourceHost #gpSelect').count()==1 and page.locator('#cupLunarCanvas,#cupWatchSelect0 option[value=moon]').count()==0 and page.locator('#inspector .cup-watch canvas').count()==1,'single source rack, single observation channel')
                require(page.locator('.cup-numbers .cup-drill').count()==16,'instrument navigation')
            page.locator('.cup-flight .cup-drill').first.click();require(page.evaluate('window.rso.state.page')=='orbit');nav('cup');page.locator('.cup-system .cup-drill').first.click();require(page.evaluate('window.rso.state.page')=='telemetry');nav('cup')
            page.set_viewport_size({'width':1600,'height':920})
        check('CUP map-first adaptive 2:1, no overlap, retained observation and instrument navigation at five sizes',fit21)
        check('Unified instrument shell: eight DOM frames, live status, source recovery, route and docking isolation',layout_evidence)
        def specialized_station():
            nav('cup');page.locator('[data-view=map]').click();page.locator('[data-cup-tab=complex]').click();page.set_viewport_size({'width':1533,'height':832});page.wait_for_timeout(200)
            geometry=lambda:page.evaluate("()=>{const el=document.querySelector('#mapBox');return window.rso.mapGeometry(el.clientWidth,el.clientHeight)}")
            g=geometry();require(page.evaluate('()=>document.querySelector("#mapBox").getBoundingClientRect().bottom<=document.querySelector("#mainContent").getBoundingClientRect().bottom+3'), 'Complete world map must be visible; telemetry retained below');require(abs(g['mw']-g['cw'])<1e-8 and g['mh']*2==g['mw'] and not g['cropped'] and abs(page.locator('#mapBox').bounding_box()['width']/page.locator('#mapBox').bounding_box()['height']-2)<.02,repr(g));old=page.locator('#mapBox').bounding_box();page.locator('#cupExpand').click();page.wait_for_timeout(200);new=page.locator('#mapBox').bounding_box();require(new['width']>old['width']+100 and new['height']>old['height'] and not page.locator('#inspector').is_visible(),repr((old,new)));page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_expanded.png'));page.keyboard.press('Escape');require(page.locator('#inspector').is_visible());g=geometry();require(not g['cropped'] and g['mw']<=g['cw'] and g['mh']<=g['ch']+1e-9,repr(g));page.locator('#cupPickSite').click();page.evaluate("()=>{const el=document.querySelector('#mapBox'),r=el.getBoundingClientRect(),g=window.rso.mapGeometry(el.clientWidth,el.clientHeight);el.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+el.clientLeft+g.x0+g.mw*.625,clientY:r.top+el.clientTop+g.y0+g.mh/3}))}");site=page.evaluate('({lat:window.rso.state.siteLat,lon:window.rso.state.siteLon,on:window.rso.state.groundSite})');require(site['on'] and abs(site['lat']-30)<.5 and abs(site['lon']-45)<.5 and 'Угол возвышения' in page.locator('#siteResult').inner_text(),repr(site))
            page.locator('#cupWatchSelect0').select_option('earth');require(page.locator('#cupWatchMsg0').inner_text()=='3D недоступно · WebGL2' and page.locator('#cupWatchSelect1').count()==0);page.locator('[data-cup-tab=object]').click();require(page.locator('#cupWatchSelect0').input_value()=='earth');nav('docking');require(page.locator('#cupWatchCanvas0').count()==0 and page.locator('#dockResources progress').count()==1);nav('cup');require(page.locator('#cupWatchSelect0').input_value()=='earth');page.locator('#cupWatchSelect0').select_option('station')
            nav('settings');page.locator('#dataMode').select_option('tle');page.wait_for_function('window.rso.state.dataError!==null');nav('cup');require(page.locator('#cupWatchMsg0').inner_text()=='Нет допустимого снимка' and page.locator('#cupPickSite').is_disabled());page.locator('#sourceRecovery').click();page.wait_for_function('!!window.rso.state.snapshot');require(page.locator('#cupWatchMsg0').inner_text()=='3D недоступно · WebGL2');nav('telemetry');page.locator('[data-tele-view=simulation]').click();page.locator('#teleTrendSelect').select_option('energy');require(page.evaluate('window.rso.telemetrySeries("energy").values.at(-1)===window.rso.subsystemState().energy'));page.locator('[data-tele-view=observations]').click();require(page.evaluate('window.rso.telemetrySeries("energy")===null') and page.locator('#teleTrendValue').inner_text()=='Нет данных' and page.locator('#tmSystems .tm-channel.missing').count()==7 and page.locator('#tmCraft .tm-channel.missing').count()==2);page.locator('[data-tele-view=simulation]').click();require(page.locator('#tmSystems .tm-channel.available').count()>=5 and page.locator('#tmCraft .tm-channel.available').count()==2);nav('journal');page.locator('#journalSearch').fill('zz_no_match_rso');require(page.locator('#journalMatch').inner_text()=='0');page.locator('#journalSearch').fill('');require(page.locator('#journalMatch').inner_text()==page.locator('#journalTotal').inner_text());nav('atlas');require(not page.locator('#partCategory').is_visible());nav('settings');require(page.locator('#importNight').count()==1 and page.locator('#importCloud').count()==1);page.set_viewport_size({'width':1600,'height':920});nav('cup')
        check('Specialized stations: adaptive map, inverse picking, independent watch selection, source interlock, trend and journal',specialized_station)
        def frozen_workspaces():
            nav('telemetry');require(page.locator('.telemetry-board').count()==1 and page.locator('#tmSystems .tm-channel').count()==7,'R36 telemetry board')
            nav('training');page.locator('[data-lesson=energy]').click();page.locator('[data-lesson-step="5"]').click()
            nav('docking');require(page.locator('#dockResources progress').count()==1 and page.locator('.dock-dial,.dock-resources-grid,.telemetry-board,.tm-channel,.workshop').count()==0,'Frozen docking desk: old resource table, no telemetry or workshop instruments')
            require('Окислитель' in page.locator('#dockResources').inner_text(),'Frozen resource fields')
            nav('telemetry');require(page.locator('.telemetry-board').count()==1 and page.locator('#dockResources').count()==0,'Telemetry isolated from docking')
        check('Frozen R36 workspace separation after workshop navigation',frozen_workspaces)
        def mission_control():
            nav('cup');page.locator('[data-view=map]').click();page.locator('[data-cup-mode=nominal]').click();page.locator('[data-cup-tab=complex]').click();require(page.locator('#cupClock svg polygon').count()==42 and page.locator('#cupClockDate').inner_text()==page.locator('#utc').inner_text()[:10]);require(page.locator('#cupStatus').get_attribute('data-level') in ('unknown','attention','danger','neutral'),page.locator('#cupStatus').inner_text());require(page.locator('#cupEvents').is_visible() and page.locator('.cup-numbers .metric').count()==16);require(page.locator('#keyValues').count()==0 and page.locator('#modelTelemetry').count()==0)
            page.locator('[data-cup-mode=risk]').click();r=page.evaluate('window.rso.cupEncounter(window.rso.state.snapshot,0)');require(r is not None and r['distance']<.5,repr(r));r=page.evaluate('window.rso.cupEncounter(window.rso.state.snapshot,30)');require(r is not None and abs(r['distance']-30)<.01,repr(r));page.locator('#cupPerigeeInput').fill('80');page.locator('#cupDescentRun').click();page.wait_for_function('window.rso.state.cupDescent?.reaches_boundary===true');require('Граница 120 км' in page.locator('#cupDescentOutput').inner_text());require(abs(page.evaluate('Math.hypot(...window.rso.state.snapshot.iss.r)')-(core.R+410))<1e-8,'nominal orbit changed by preview');page.locator('#cupConjunction').click();require(page.evaluate('window.rso.state.scenario.kind')=='conjunction');require(page.locator('#isolate').is_disabled());page.locator('#observe').click();page.locator('#modelStep').click();page.locator('#isolate').click();page.locator('#scenarioAdvance').click();page.wait_for_function('window.rso.state.snapshot.epoch===window.rso.state.t');page.locator('#verify').click();require(page.evaluate('window.rso.state.scenario.verified'));page.locator('#cupDescentClear').click();require(page.evaluate('window.rso.state.cupDescent===null'));page.locator('[data-cup-mode=review]').click();require('последние события' in page.locator('.cup-mode-detail').inner_text().lower() and page.locator('#cupReview').count()==1);page.locator('[data-cup-mode=approach]').click();require(page.locator('#cupApproach').is_visible());nav('docking');require(page.locator('#cupClock').count()==0 and page.locator('[data-cup-mode]').count()==0);nav('cup');page.locator('[data-cup-mode=nominal]').click();page.locator('[data-cup-tab=complex]').click();page.locator('[data-view=map]').click();page.set_viewport_size({'width':1533,'height':832});page.wait_for_timeout(200);page.evaluate('document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0');page.screenshot(path=str(ROOT/'docs/layout_evidence/cup.png'));page.locator('[data-cup-mode=risk]').click();page.locator('#cupPerigeeInput').fill('80');page.locator('#cupDescentRun').click();page.wait_for_function('!!window.rso.state.cupDescent');page.evaluate('document.querySelector("#mainContent").scrollTop=0;document.querySelector("#inspector").scrollTop=0');page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_risk.png'));page.locator('#cupDescentClear').click();page.locator('[data-cup-mode=nominal]').click()
        check('Mission control: clock, concise state, native hazard workflow, projections and docking isolation',mission_control)
        def auxiliary_restore():
            # Execute actual auxiliary function against a controlled renderer contract. No GPU claim.
            js=(ROOT/'web/app.js').read_text();body=js[js.index('function auxiliary('):js.index('\nfunction auxFrame(')]
            result=page.evaluate("(src)=>{let calls=[],ratio=1.5,size=[800,500];const renderer={getPixelRatio:()=>ratio,setPixelRatio:v=>ratio=v,shadowMap:{enabled:true},setSize:(w,h)=>size=[w,h],render:()=>calls.push('main')},pathGroup={visible:true},atmosphere={visible:true},cloudMesh={visible:false},labFlowGroup={visible:false},selectedMesh={visible:true},station={visible:true},labGroup={visible:false},scene={},camera={},S={cupPoints:{visible:true}},renderSpaceFrame=cam=>renderer.render(scene,cam);eval(src+';auxiliary(800,500,()=>{pathGroup.visible=false;atmosphere.visible=false;cloudMesh.visible=true;labFlowGroup.visible=true;selectedMesh.visible=false;station.visible=false;labGroup.visible=true;renderer.setSize(160,94);throw Error(\"synthetic failure\")})');return {ratio,size,shadow:renderer.shadowMap.enabled,vis:[pathGroup.visible,atmosphere.visible,cloudMesh.visible,labFlowGroup.visible,selectedMesh.visible,station.visible,labGroup.visible],calls}}",body)
            require(result=={'ratio':1.5,'size':[800,500],'shadow':True,'vis':[True,True,False,False,True,True,False],'calls':['main']},repr(result))
        check('Auxiliary render state restoration on exception (mock contract)',auxiliary_restore)
        def workspace_operator():
            nav('scenarios');page.locator('#workspaceScenarioSelect').click();require(page.locator('#workspaceScenarioInspector').is_visible() and not page.locator('#startScenario').is_visible());page.locator('[data-ws-op=simulate]').click();page.wait_for_function('!!window.rso.state.workspace?.record',timeout=90000);id=page.evaluate('window.rso.state.workspace.record.id');require(len(id)==64);page.locator('[data-ws=time]').fill('60');require(page.evaluate('window.rso.state.workspace.time')==60)
            page.locator('#workspacePanel').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/workspace_scenarios.png'))
            nav('training');require(id[:12] in page.locator('[data-ws-identity]').inner_text());
            # Navigate to the existing air lesson, not a duplicate lab.
            page.locator('[data-lesson=air]').first.click();page.locator('[data-ws-op=capture]').click();page.wait_for_function('!!window.rso.state.workspace.captureResult',timeout=30000);page.locator('[data-ws=fan2]').fill('100');page.wait_for_function('window.rso.state.workspace.captureResult?.status==="NONIDENTIFIABLE_ABSTAIN"',timeout=30000);page.locator('[data-ws=fan2]').fill('200');page.wait_for_function('window.rso.state.workspace.captureResult?.status==="IDENTIFIED_CONDITIONAL"',timeout=30000);page.locator('#workspaceCaptureResult').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/workspace_air.png'))
            nav('telemetry');page.locator('[data-tele-view=simulation]').click();require(id[:12] in page.locator('[data-ws-identity]').inner_text());page.locator('[data-tele-view=observations]').click();require(not page.locator('#workspaceValues').is_visible());page.locator('[data-tele-view=simulation]').click();require(page.locator('#workspaceValues').is_visible());page.locator('#workspacePanel').scroll_into_view_if_needed();page.screenshot(path=str(ROOT/'docs/layout_evidence/workspace_telemetry.png'))
            nav('cup');page.locator('[data-ws-op=active]').click();require('СВЯЗАННЫЙ ОПЫТ' in page.locator('.cup-system .cup-strip-head b').inner_text());nav('atlas');require(page.locator('#workspaceEquipment').count()==1);nav('orbit');page.locator('#workspacePanel details summary').click();page.locator('[data-ws-op=relative]').click();page.wait_for_function('!!window.rso.state.workspace.relativeResult',timeout=30000)
            nav('journal');require(id[:12] in page.locator('[data-ws-identity]').inner_text() and page.locator('[data-ws-op=export]').is_enabled());nav('settings');page.locator('[data-ws-op=catalog]').click();page.wait_for_function('window.rso.state.workspace.catalog?.catalog?.length===21',timeout=30000);nav('docking');require(page.locator('#workspacePanel').count()==0);nav('scenarios');require(id[:12] in page.locator('#workspacePanel [data-ws-identity]').inner_text());page.locator('[data-scenario=leak]').click();require(page.locator('#startScenario').is_visible() and not page.locator('#workspacePanel').is_visible());nav('cup')
        check('DOM shared Atlas workspace: same experiment across pages, lab, source isolation, diagnosis and navigation',workspace_operator)
        def resource_operator():
            nav('scenarios');page.locator('#workspaceScenarioSelect').click();page.locator('#resourceSessionPanel').locator('..').locator('summary').click();page.locator('[data-resource-op=start]').click();page.wait_for_function('window.rso.state.resourceSession?.record?.elapsed===10',timeout=30000);page.locator('[data-resource-op=advance]').click();page.wait_for_function('window.rso.state.resourceSession?.record?.elapsed===20',timeout=30000);page.locator('[data-resource-op=publish]').click();require(page.evaluate('window.rso.state.resourceSession.active && !window.rso.state.workspace.active'),'exclusive source')
            nav('cup');page.locator('[data-cup-tab=complex]').click();require('T+20' in page.locator('.cup-system .cup-strip-head b').inner_text(),'resource CUP time');nav('telemetry');require('T+20' in page.locator('#tmScope').inner_text(),'resource telemetry time');page.locator('[data-tele-view=observations]').click();require('ИЗМЕРЕНИЯ' in page.locator('#tmScope').inner_text(),'no simulated resource values in observations');page.locator('[data-tele-view=simulation]').click();require('T+20' in page.locator('#tmScope').inner_text());nav('scenarios');page.locator('[data-scenario=energy]').click();page.locator('#startScenario').click();require(not page.evaluate('window.rso.state.resourceSession.active'),'scenario owns publication')
        check('R57/R58 DOM resource checkpoint through real HTTP, exclusive publication and observation isolation',resource_operator)
        def resource_integrated_operator():
            nav('scenarios');page.locator('#workspaceScenarioSelect').click();summary=page.locator('#resourceSessionPanel').locator('..').locator('summary')
            if not page.locator('#resourceSessionPanel').is_visible():summary.click()
            require(page.evaluate('window.rso.state.resourceSession.record.dimensions')==46)
            page.locator('[data-resource-op=fault]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_oga===0.5');page.locator('[data-resource-op=maintenance]').click();page.wait_for_function('window.rso.state.resourceSession.record.maintenance.oga===1');require(page.evaluate('window.rso.state.resourceSession.record.observed.at(-1).observations.electro_rate')==0)
            page.locator('[data-resource-op=run]').click();page.wait_for_function('window.rso.state.resourceSession.running===true',timeout=30000);page.locator('[data-resource-op=run]').click();page.wait_for_function('window.rso.state.resourceSession.running===false',timeout=30000);require(not page.evaluate('window.rso.state.resourceSession.record.clock.running'))
            nav('telemetry');require('Ресурсный сеанс' in page.locator('#tmSystems').inner_text() and 'Видимая доля Солнца' in page.locator('#tmSystems').inner_text() and 'Панели / корпус' in page.locator('#tmSystems').inner_text());page.locator('[data-tele-view=observations]').click();require('Ресурсный сеанс' not in page.locator('#tmSystems').inner_text());page.locator('[data-tele-view=simulation]').click();nav('training');page.locator('[data-lesson=thermal]').first.click();require('опубликованный учебный ресурсный сеанс' in page.locator('#r59TrainingSource').inner_text())
        check('R59 DOM equipment intervention, server clock and shared telemetry',resource_integrated_operator)
        def distributed_operator():
            nav('scenarios');page.locator('#workspaceScenarioSelect').click();summary=page.locator('#resourceSessionPanel').locator('..').locator('summary')
            if not page.locator('#resourceSessionPanel').is_visible():summary.click()
            page.locator('[data-resource-field=distributed]').check();page.once('dialog',lambda dialog:dialog.accept());page.locator('[data-resource-op=reset]').click()
            page.wait_for_function('window.rso.state.resourceSession.record.dimensions===50',timeout=30000)
            if not page.evaluate('window.rso.state.resourceSession.active'):page.locator('[data-resource-op=publish]').click()
            nav('telemetry');require('Земное ИК / альбедо' in page.locator('#tmSystems').inner_text() and 'Destiny · учебный узел' in page.locator('#tmSystems').inner_text())
            nav('training');page.locator('[data-lesson=thermal]').first.click();require('Вода / аммиак' in page.locator('#r59TrainingSource').inner_text())
            nav('atlas');page.locator('[data-r51-model=zvezda_interior]').click();require('Распределённая нагрузка' in page.locator('#r59TrainingSource').inner_text())
            nav('telemetry');page.locator('[data-tele-view=observations]').click();require('Земное ИК / альбедо' not in page.locator('#tmSystems').inner_text());page.locator('[data-tele-view=simulation]').click()
        check('R60 DOM distributed state, module interior, coolant and SIM boundary',distributed_operator)
        def physical_operator():
            nav('scenarios');page.locator('#workspaceScenarioSelect').click();summary=page.locator('#resourceSessionPanel').locator('..').locator('summary')
            if not page.locator('#resourceSessionPanel').is_visible():summary.click()
            page.locator('[data-resource-field=physical]').check();page.once('dialog',lambda dialog:dialog.accept());page.locator('[data-resource-op=reset]').click()
            page.wait_for_function('window.rso.state.resourceSession.record.physical_network===true',timeout=30000)
            if not page.evaluate('window.rso.state.resourceSession.active'):page.locator('[data-resource-op=publish]').click()
            nav('telemetry');require('Потери преобразователей' in page.locator('#tmSystems').inner_text() and 'Вода / аммиак · расходы' in page.locator('#tmSystems').inner_text())
            nav('training');page.locator('[data-lesson=thermal]').first.click();require('Расход вода / аммиак' in page.locator('#r59TrainingSource').inner_text())
            nav('atlas');page.locator('[data-r51-model=zvezda_interior]').click();require('Шина · проектная' in page.locator('#r59TrainingSource').inner_text())
            page.locator('[data-r62-anchor=iss-n022]').click();require(page.evaluate('window.rso.state.page')=='atlas' and page.evaluate('window.rso.state.selected')=='iss-n022')
            page.locator('[data-r51-model=destiny_interior]').click();page.locator('[data-r62-anchor=iss-n097]').click();require(page.evaluate('window.rso.state.page')=='atlas' and page.evaluate('window.rso.state.selected')=='iss-n097')
            nav('telemetry');page.locator('[data-tele-view=observations]').click();require('Потери преобразователей' not in page.locator('#tmSystems').inner_text());page.locator('[data-tele-view=simulation]').click()
        check('R61 DOM two feeder/coolant readouts, module interior and SIM boundary',physical_operator)
        def station_operator():
            nav('station');require(page.locator('#st64Scope').inner_text().startswith('SIM'));page.locator('#st68Session').evaluate('(e)=>e.open=true')
            page.locator('[data-st64-op=load]').click();page.wait_for_function('!window.rso.state.resourceSession.busy && !window.rso.state.stationDesk.commandPending')
            page.locator('#st64Model').select_option('61')
            if page.locator('[data-st64-op=start]').is_enabled():page.locator('[data-st64-op=start]').click()
            else:
                page.once('dialog',lambda dialog:dialog.accept());page.locator('[data-st64-op=reset]').click()
            page.wait_for_function('window.rso.state.resourceSession.record?.physical_network && window.rso.state.resourceSession.record.elapsed===10 && !window.rso.state.stationDesk.commandPending',timeout=30000)
            require(page.locator('#st64Kpis .st68-gauge').count()==10 and page.locator('#st64Kpis .st68-gauge').first.locator('b').inner_text()!='—');require(page.locator('#st68Pinned').is_visible());page.locator('#st68Maneuver').click();require(page.locator('#st68ManeuverDialog').is_visible());page.locator('#st68ManX').fill('12');page.locator('#st68ManApply').click();page.wait_for_function('window.rso.state.resourceSession.record.config.control.target[0]===12 && !window.rso.state.stationDesk.commandPending');page.locator('[data-st68-module=destiny]').click();require('Destiny' in page.locator('#st68ModuleContext').inner_text());page.locator('[data-st68-module=all]').click()
            page.locator('.st64-tabs [data-st64-layer=overview]').click();page.locator('#st64Att0').fill('12');page.locator('[data-st64-op=orientation]').click();page.wait_for_function('window.rso.state.resourceSession.record.config.control.target[0]===12 && !window.rso.state.stationDesk.commandPending')
            page.locator('.st64-tabs [data-st64-layer=power]').click();require('28,00 В' in page.locator('[data-st64-value=zvoltage]').inner_text() and '120,00 В' in page.locator('[data-st64-value=dvoltage]').inner_text())
            page.locator('[data-st64-device=battery1]').first.click();page.locator('[data-st64-op=deviceOff]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_battery===0.5 && !window.rso.state.stationDesk.commandPending');require(page.locator('[data-st64-value=branches]').inner_text()=='1,00')
            page.locator('[data-st64-ack=battery]').click();require(page.locator('[data-st64-ack=battery]').is_disabled());require(page.evaluate('window.rso.state.resourceSession.record.faults.eq_battery')==.5)
            page.locator('[data-st64-op=deviceOn]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_battery===1 && !window.rso.state.stationDesk.commandPending')
            page.locator('[data-st64-device=battery2]').first.click();page.locator('[data-st64-op=deviceOff]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_battery_remaining===1 && !window.rso.state.stationDesk.commandPending');require(page.locator('[data-st64-value=connected1]').inner_text()=='ВКЛ' and page.locator('[data-st64-value=connected2]').inner_text()=='ИЗОЛ' and page.locator('[data-st64-op=deviceOff]').is_disabled());page.locator('[data-st64-op=deviceOn]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_battery===1 && !window.rso.state.stationDesk.commandPending')
            page.locator('.st64-tabs [data-st64-layer=thermal]').click();require('кг/с' in page.locator('[data-st64-value=waterFlow]').inner_text());page.locator('[data-st64-device=thermal]').first.click();page.locator('#st64Setting').fill('0.5');page.locator('[data-st64-op=deviceApply]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_thermal===0.5 && !window.rso.state.stationDesk.commandPending')
            page.locator('[data-st64-device=waterLoop]').click();page.locator('[data-st64-op=deviceOff]').click();page.wait_for_function('window.rso.state.resourceSession.record.observed.at(-1).observations.water_coolant_flow_kg_s===0 && !window.rso.state.stationDesk.commandPending');require(page.evaluate('window.rso.state.resourceSession.record.observed.at(-1).observations.ammonia_coolant_flow_kg_s>0'));page.locator('[data-st64-op=deviceOn]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_loop_water===1 && !window.rso.state.stationDesk.commandPending')
            page.locator('[data-st64-device=ammoniaLoop]').click();page.locator('[data-st64-op=deviceOff]').click();page.wait_for_function('window.rso.state.resourceSession.record.observed.at(-1).observations.ammonia_coolant_flow_kg_s===0 && !window.rso.state.stationDesk.commandPending');require(page.evaluate('window.rso.state.resourceSession.record.observed.at(-1).observations.water_coolant_flow_kg_s>0'));page.locator('[data-st64-op=deviceOn]').click();page.wait_for_function('window.rso.state.resourceSession.record.faults.eq_loop_ammonia===1 && !window.rso.state.stationDesk.commandPending')
            page.locator('.st64-tabs [data-st64-layer=life]').click();page.locator('[data-st64-device=fan]').click();page.locator('#st64Setting').fill('200');page.locator('[data-st64-op=deviceApply]').click();page.wait_for_function('window.rso.state.resourceSession.record.config.fan===200 && !window.rso.state.stationDesk.commandPending')
            page.locator('[data-st64-device=oga]').click();page.locator('[data-st64-op=deviceOff]').click();page.wait_for_function('window.rso.state.resourceSession.record.observed.at(-1).observations.electro_rate===0 && !window.rso.state.stationDesk.commandPending')
            page.locator('[data-st64-op=equipmentView]').click();require(page.evaluate('window.rso.state.page')=='training' and page.evaluate('window.rso.trainingReport().model')=='oga');nav('station')
            page.locator('.st64-tabs [data-st64-layer=procedures]').click();page.locator('[data-st64-device=oga]').click();
            for i in range(1,8):
                page.locator('#st64Maintenance').click();page.wait_for_function('(i)=>window.rso.state.resourceSession.record.maintenance.oga===i && !window.rso.state.stationDesk.commandPending',arg=i,timeout=30000)
            require(page.evaluate('window.rso.state.resourceSession.record.faults.eq_oga')==1)
            page.locator('#st68Session').evaluate('(e)=>e.open=true');page.locator('[data-st64-op=run]').click();page.wait_for_function('window.rso.state.resourceSession.running && !window.rso.state.stationDesk.commandPending');page.locator('[data-st64-op=pause]').click();page.wait_for_function('!window.rso.state.resourceSession.running && !window.rso.state.stationDesk.commandPending')
            elapsed=page.evaluate('window.rso.state.resourceSession.record.elapsed');nav('telemetry');require('T+'+str(elapsed) in page.locator('#tmScope').inner_text());page.locator('[data-tele-view=observations]').click();nav('station');require(page.locator('[data-st64-op=advance]').is_disabled() and '—' in page.locator('#st64Kpis').inner_text());page.locator('#st68Maneuver').click();require(page.locator('#st68ManApply').is_disabled());page.locator('#st68ManClose').click();page.locator('#st68Session').evaluate('(e)=>e.open=true');page.locator('[data-st64-op=study]').click();page.wait_for_function('window.rso.state.snapshot && window.rso.state.telemetryView==="simulation"')
            page.locator('.st64-tabs [data-st64-layer=overview]').click();page.locator('[data-st64-spatial=zvezda_interior]').click();require(page.evaluate('window.rso.state.page')=='training' and page.evaluate('window.rso.trainingReport().model')=='zvezda_interior');nav('station')
            for size in [(1600,920),(1280,800),(1024,768)]:
                page.set_viewport_size(dict(width=size[0],height=size[1]));page.locator('.st64-tabs [data-st64-layer=power]').click();require(page.evaluate("document.querySelector('#mainContent').scrollWidth<=document.querySelector('#mainContent').clientWidth+2"),'station overflow')
            page.set_viewport_size(dict(width=1600,height=920));page.locator('.st64-tabs [data-st64-layer=overview]').click();page.screenshot(path=str(ROOT/'docs'/'layout_evidence'/'station.png'))
            page.locator('.st64-tabs [data-st64-layer=power]').click();page.screenshot(path=str(ROOT/'docs'/'layout_evidence'/'station_power.png'))
            page.locator('.st64-tabs [data-st64-layer=thermal]').click();page.screenshot(path=str(ROOT/'docs'/'layout_evidence'/'station_thermal.png'))
            page.locator('#st68Session').evaluate('(e)=>e.open=true');page.locator('#st64Model').select_option('59');page.locator('#st64Arm').check();page.once('dialog',lambda dialog:dialog.accept());page.locator('[data-st64-op=reset]').click();page.wait_for_function('window.rso.state.resourceSession.record.live_arm && !window.rso.state.stationDesk.commandPending',timeout=90000)
            page.locator('.st64-tabs [data-st64-layer=arm]').click();page.locator('#st64J0').fill('0.1');page.locator('[data-st64-op=arm]').click();page.wait_for_function('window.rso.state.resourceSession.record.arm_target[0]===0.1 && !window.rso.state.stationDesk.commandPending',timeout=90000);require(page.locator('[data-st64-value=j0]').inner_text()!='—');nav('cup')
        check('R64 station layers, actual resource commands, procedures, clock, 7R, publication and SIM interlock',station_operator)


        def traffic_operator():
            nav('cup');fixture_gp['enabled']=True
            try:
                page.locator('#gpMode').click();page.wait_for_function('window.rso.state.snapshot?.catalog?.sha256==="fixture"');page.locator('#trafficAuto').uncheck();page.locator('#trafficGate').fill('20');page.locator('#trafficGate').press('Tab');page.locator('#trafficHorizon').select_option('21600');page.locator('#trafficScan').click();page.wait_for_function('window.rso.state.traffic?.result?.checked===1',timeout=30000);require(page.evaluate('window.rso.state.traffic.result.events.length>0 && window.rso.state.traffic.result.clusters.length===1'));require(page.locator('#trafficExport').is_enabled());page.locator('#trafficEvents [data-traffic-event]').first.click();page.wait_for_function('window.rso.state.cupMode==="risk"');require(page.locator('#trafficSelected').inner_text().find('Нет связанного CDM')>=0);require(page.locator('#cupEncounterPlane svg').count()==1);page.locator('.cup-modekeys [data-cup-mode=approach]').click();require(page.locator('#trafficSpatial svg').count()==3);page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_spatial.png'));page.locator('.cup-modekeys [data-cup-mode=nominal]').click();page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_traffic.png'));page.locator('.cup-modekeys [data-cup-mode=catalog]').click();require(page.locator('#trafficRows tr').count()==2);page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_catalog.png'));page.locator('.cup-modekeys [data-cup-mode=maneuver]').click();require(page.locator('#trafficPlanFile').is_visible());page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_plan.png'));page.locator('.cup-modekeys [data-cup-mode=environment]').click();require(page.locator('#trafficEnvironment').is_visible())
            finally:
                fixture_gp['enabled']=False;nav('cup');page.locator('#gpStudy').click();page.wait_for_function('window.rso.state.mode==="study" && !!window.rso.state.snapshot');page.locator('.cup-modekeys [data-cup-mode=nominal]').click()
        check('DOM catalog screening, threat register, timeline and specialist monitors (explicit fixture)',traffic_operator)
        def traffic_map_dense():
            fixture_gp['enabled']=True
            try:
                nav('cup');page.locator('#gpMode').click();page.wait_for_function('window.rso.state.snapshot?.catalog?.sha256==="fixture"');page.locator('#trafficAuto').uncheck()
                page.evaluate("S.gpFollowNow=false;S.cupMode='nominal';S.view='map';renderPage();")
                page.set_viewport_size({'width':1533,'height':832});page.wait_for_timeout(200)
                report=page.evaluate("""()=>{const cat=S.snapshot.catalog,base=cat.objects[1];cat.objects=[cat.objects[0],...Array.from({length:10000},(_,i)=>({...base,id:200000+i,name:'TEST ONLY '+i,lon:((Math.imul(i+1,2654435761)>>>0)/4294967296)*360-180,lat:((Math.imul(i+1,1597334677)>>>0)/4294967296)*180-90,class:['station','starlink','satellite','debris'][i%4],track:[],coincident_with:undefined}))];cat.count=cat.objects.length;const q=trafficUI();q.layers={station:true,starlink:true,satellite:true,debris:true};q.result=null;q.mapMode='auto';S.gpObject=25544;updateCup();updateGP();const times=[];for(let i=0;i<5;i++){const t=performance.now();drawMap();times.push(performance.now()-t)}trafficRender();return {stats:q.mapStats,times}}""");require(report['stats']['visible']==10000 and report['stats']['aggregate'] and report['stats']['bins']<4000,repr(report));print('DOM DENSE CATALOG 10000 synthetic positions',report,flush=True)
                page.screenshot(path=str(ROOT/'docs/layout_evidence/cup_dense_catalog.png'))
                page.evaluate("trafficUI().layers.starlink=false;drawMap();")
                require(page.evaluate('trafficUI().mapStats.visible')==7500)
                page.evaluate("trafficUI().mapMode='points';drawMap();");require(not page.evaluate('trafficUI().mapStats.aggregate'));page.evaluate("trafficUI().mapMode='auto';drawMap();")
                page.evaluate("trafficUI().layers.starlink=true;drawMap();trafficRender();")
                # Hit-test actual map projection and ensure selection list stays tied to catalog digest.
                # Select an interior point, not the edge of the projection.
                coords=page.evaluate("""()=>{const o=S.snapshot.catalog.objects[5001],r=mapEl.getBoundingClientRect(),g=mapGeometry(mapEl.clientWidth,mapEl.clientHeight);return [r.left+mapEl.clientLeft+g.x0+(o.lon+180)*g.mw/360,r.top+mapEl.clientTop+g.y0+(90-o.lat)*g.mh/180]}""")
                page.mouse.click(*coords);require(page.evaluate('trafficUI().mapPicked.some(x=>x.id===205000)'))
                page.locator('#cupMapContext [data-map-object]').first.wait_for()
            finally:
                fixture_gp['enabled']=False;nav('cup');page.locator('#gpStudy').click();page.wait_for_function('window.rso.state.mode==="study" && !!window.rso.state.snapshot');page.locator('.cup-modekeys [data-cup-mode=nominal]').click()
        check('DOM dense 10k catalog, layers and map object hit-test (synthetic positions)',traffic_map_dense)
        def traffic_offline_operator():
            nav('cup');fixture_gp['enabled']=False
            page.locator('.cup-modekeys [data-cup-mode=maneuver]').click()
            t=core.EPOCH;payload={'frame':'TEME','units':'km,km/s','protected':25544,'ephemerides':[{'id':25544,'name':'ISS TEST','samples':[[t,7000,0,0,0,0,0],[t+60,7000,0,0,0,0,0]]},{'id':5,'name':'Cross TEST','samples':[[t,7002,0,0,1/60,0,0],[t+60,7003,0,0,25/60,0,0]]},{'id':6,'name':'Far TEST','samples':[[t,7200,0,0,0,0,0],[t+60,7200,0,0,0,0,0]]}]}
            page.locator('#trafficPlanFile').set_input_files({'name':'test.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
            require(page.locator('#trafficPlanRun').is_enabled());page.locator('#trafficPlanRun').click()
            page.wait_for_function('window.rso.state.traffic?.planResult?.status==="NOMINAL_CUBIC_CONTINUOUS_SCREEN"',timeout=30000)
            require(page.evaluate('window.rso.state.traffic.planResult.retained===1 && window.rso.state.traffic.planResult.certified_excluded===1'))
            require('Доказательно исключено' in page.locator('#trafficPlanResult').inner_text() and page.locator('#trafficPlanExport').is_enabled())
            page.locator('.cup-modekeys [data-cup-mode=nominal]').click()
        check('DOM offline continuous import/export, no GP, actual HTTP job',traffic_offline_operator)


        check('DOM uncaught JS errors',lambda:require(not errs,repr(errs)))
        asset_http.shutdown();asset_http.server_close();resource_tmp.cleanup();b.close()
def cup_multilayer_operations():
    """Offline provider-contract test; fixtures never enter the shipped catalog."""
    import io,tempfile,fetch_assets,gzip
    from unittest.mock import patch
    def launch_contract():
        rows={'results':[{'id':'TEST','name':'TEST ONLY','net':'2026-12-07T21:00:00Z','status':{'id':1,'name':'Go'},'net_precision':{'id':0},'pad':{'latitude':'28.6','longitude':'-80.6'}}]}
        raw=json.dumps(rows).encode();out=core.launch_schedule_parse(raw)
        require(len(out)==1 and out[0]['lat']==28.6 and out[0]['status_id']==1)
        try:core.launch_schedule_parse(b'{}')
        except ValueError:pass
        else:raise AssertionError('missing results accepted')
        with tempfile.TemporaryDirectory() as d:
            response=io.BytesIO(gzip.compress(raw));response.status=200;response.headers={'Content-Encoding':'gzip'}
            with patch.object(fetch_assets,'ROOT',Path(d)),patch.object(fetch_assets.urllib.request,'urlopen',return_value=response):
                fetch_assets.download('launches');manifest=json.loads((Path(d)/'data/download_manifest.json').read_text());require(manifest['launches']['last_attempt_utc'])
                require(manifest['launches']['sha256']==hashlib.sha256(raw).hexdigest())
                try:fetch_assets.download('launches')
                except ValueError as ex:require('Пауза источника' in str(ex))
                else:raise AssertionError('rate limit failed')
    check('R31 LL2 parse / offline HTTP fixture / cache SHA256 / rate control',launch_contract)
    def source_contract():
        # The provider samples are deliberately synthetic, held only in a temporary directory.
        from datetime import datetime,timezone
        csv=b'NORAD_CAT_ID,OBJECT_NAME,OBJECT_TYPE,OWNER\n100001,TEST ONLY,PAY,TEST\n'
        require(core.satcat_rows(csv)[100001]['OBJECT_TYPE']=='PAY')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'data').mkdir();now=datetime.now(timezone.utc).isoformat();manifest={}
            def store(key,name,raw):
                (root/'data'/name).write_bytes(raw);manifest[key]={'source':'TEST ONLY','sha256':hashlib.sha256(raw).hexdigest(),'retrieved_utc':now,'last_attempt_utc':now}
            store('satcat','satcat.csv',csv)
            def event(status,updated):
                return json.dumps({'count':1,'next':None,'results':[{'id':'TEST','name':'TEST ONLY','net':'2026-12-07T21:00:00Z','last_updated':updated,'status':{'id':status},'pad':{'latitude':'28.6','longitude':'-80.6'}}]}).encode()
            store('launches','launches.json',event(1,'2026-12-07T19:00:00Z'))
            store('launches_flight','launches_flight.json',event(6,'2026-12-07T20:00:00Z'))
            (root/'data/download_manifest.json').write_text(json.dumps(manifest))
            with patch.object(core,'ROOT',root):
                inv=core.source_inventory();require(inv['release']==core.RELEASE and inv['sources']['satcat']['status']=='CACHED' and inv['sources']['stations']['status']=='MISSING')
                z=core.traffic_launches();require(len(z['events'])==1 and z['events'][0]['status_id']==6 and z['status']=='PARTIAL' and z['feeds']['launches_previous']['status']=='UNAVAILABLE')
                require(core.satellite_metadata()[1]['status']=='CACHED')
                (root/'data/satcat.csv').write_bytes(csv.replace(b'TEST ONLY',b'ALTERED'))
                require(core.source_inventory()['sources']['satcat']['status']=='LOCAL_UNVERIFIED')
        from urllib.error import URLError,HTTPError
        keys=['stations','active','satcat','launches']
        with patch.object(fetch_assets,'download',side_effect=[ValueError('bad resource'),None,HTTPError('https://celestrak.org',429,'rate',{},None),None]):
            require([z['status'] for z in fetch_assets.download_batch(keys)['outcomes']]==['UNAVAILABLE','DOWNLOADED','UNAVAILABLE','DOWNLOADED'])
        with patch.object(fetch_assets,'download',side_effect=[URLError('DNS'),None]):
            require([z['status'] for z in fetch_assets.download_batch(keys)['outcomes']]==['UNAVAILABLE','NOT_ATTEMPTED','NOT_ATTEMPTED','DOWNLOADED'])
        with tempfile.TemporaryDirectory() as d,patch.object(fetch_assets,'ROOT',Path(d)),patch.object(fetch_assets,'download',side_effect=ValueError('Пауза источника: test')):
            root=Path(d)/'data';root.mkdir();p=root/'stations.json';p.write_bytes(b'[]');(root/'download_manifest.json').write_text(json.dumps({'stations':{'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}}))
            require(fetch_assets.download_batch(['stations'])['outcomes'][0]['status']=='CACHE_RATE_LIMIT');p.write_bytes(b'{}');require(fetch_assets.download_batch(['stations'])['outcomes'][0]['status']=='RATE_LIMIT_NO_VALID_CACHE')
        try:cat,_,_,_=core.traffic_snapshot()
        except (ImportError,ValueError):return
        t=core.gp_epoch(cat[25544][1]);z=core.traffic_state(t)['catalog'];require(z['coverage']['gp_total']==len(cat) and not z['coverage']['global_population_complete'])
        r=core.traffic_screen(t,3600,catalog=cat,use_atlas=False);c=r['coverage'];require(c['independent_pairs']==len(cat)-1-len(r['coincident']) and not c['continuous_no_miss_certified'])
    check('R33 integrated source state, SATCAT validation, LL2 merge and truthful coverage',source_contract)


def cup_map_environment_contract():
    """Independent ephemeris context and actual JS geometric shadow, not eclipse certification."""
    import subprocess,shutil
    from unittest.mock import patch
    def run():
        t=core.EPOCH
        with patch.object(core,'iss',side_effect=AssertionError('orbit must not be used')),patch.object(core,'traffic_snapshot',side_effect=AssertionError('catalog must not be used')):
            env=core.map_environment(t)
        d=core.state(t);require(core.norm(core.sub(env['sun_fixed'],d['sun_fixed']))<1e-12)
        require('iss' not in env and 'catalog' not in env and env['quality']=='GEOMETRIC_CONTEXT_NOT_TELEMETRY')
        require(core.norm(core.sub(env['moon_vector_fixed'],core.to_fixed(core.rx(core.sub(d['bodies']['moon']['r'],d['bodies']['earth']['r']),math.radians(23.439291111)),t)))<1e-6)
        require(shutil.which('node'),'Node needed for actual map geometry')
        src=(ROOT/'web/app.js').read_text();v=src[src.index('const dadd='):src.index('\n',src.index('const dadd='))];a=src[src.index('const cupAngle='):src.index('let cupShadowCache=')]
        code=v+'\n'+a+"""\nconst s=[149597870,0,0],m=[360000,0,0],f=cupShadowFraction(s,[360000,1600,0],0,0);if(!(cupShadowFraction(s,m,0,0)>.99&&f>0&&f<1&&cupShadowFraction(s,[-360000,0,0],0,0)===0&&cupShadowFraction(s,m,Math.PI,0)===0&&cupShadowPossible(s,m)&&!cupShadowPossible(s,[-360000,0,0])))throw Error('map shadow geometry');"""
        subprocess.run(['node','--input-type=module','-e',code],check=True,timeout=15)
        try:cat,_,_,_=core.traffic_snapshot()
        except (ImportError,ValueError):return # dependency status covered by the existing GP audit
        d=core.traffic_state(core.gp_epoch(cat[25544][1]));objects=d['catalog']['objects'];near=[o for o in objects if o.get('track_role')=='nearby'];require(len(near)==min(3,sum(o['id']!=25544 and not o.get('coincident_with') for o in objects)));require(all(o.get('track') for o in near))
    check('R32 independent map ephemeris, synthetic total/partial/no eclipse controls, actual nearest SGP4 tracks',run)

def catalog_qualification(epoch=None, synthetic_count=0):
    """Measure actual local HTTP and catalog generation; synthetic load is separate.
    No downloads, logs, flight clearance, or persistent test inputs."""
    import time,gzip,platform,tempfile,shutil
    from unittest.mock import patch
    from sgp4.api import accelerated
    from sgp4.exporter import export_omm
    def measure(t):
        a=time.perf_counter();cat,sha,_,meta=core._traffic_snapshot_uncached();cold=time.perf_counter()-a
        a=time.perf_counter();c2,sha2,_,m2=core.traffic_snapshot();first=time.perf_counter()-a
        a=time.perf_counter();c3,sha3,_,m3=core.traffic_snapshot();warm=time.perf_counter()-a
        require(sha==sha2==sha3 and set(cat)==set(c2)==set(c3) and meta==m2==m3,'generation contract')
        require(all(core.gp_signature(cat[n][1])==core.gp_signature(c3[n][1]) for n in cat),'element identity')
        out={'epoch':t,'objects':len(cat),'sha256':sha,'sources':meta['sources'],'missing_groups':meta['missing_groups'],'group_errors':meta['group_errors'],'conflicts':meta['conflicting_ids'],'uncached_union_s':cold,'first_snapshot_s':first,'cached_union_s':warm}
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{http.server_port}/api/state?t={t}&mode=catalog'
        try:
            def call(enc):
                start=time.perf_counter();req=urllib.request.Request(base,headers={'Accept-Encoding':enc})
                with urllib.request.urlopen(req,timeout=180) as r:raw=r.read();compressed=r.headers.get('Content-Encoding')=='gzip'
                elapsed=time.perf_counter()-start;before=time.perf_counter();data=json.loads(gzip.decompress(raw) if compressed else raw);decode=time.perf_counter()-before
                return data,{'bytes':len(raw),'http_s':elapsed,'decode_s':decode,'gzip':compressed}
            plain,p=call('identity');compressed,g=call('gzip');require(plain==compressed,'gzip preserves complete snapshot')
            disabled,z=call('gzip; q=0');require(not z['gzip'] and disabled==plain,'gzip q=0')
            cov=plain['catalog']['coverage'];out.update({'status':'PASS_LOCAL_HTTP','identity':p,'gzip':g,'coverage':cov,'continuous_no_miss_certified':False})
        except urllib.error.HTTPError as e:out.update({'status':'NO_VALID_SNAPSHOT','http_status':e.code,'detail':e.read().decode()})
        finally:http.shutdown();http.server_close();thread.join()
        return out
    now=time.time();t=now if epoch is None else float(epoch);require(math.isfinite(t),'epoch must be finite')
    inventory=core.source_inventory(t)
    report={'release':core.RELEASE,'platform':platform.platform(),'python':sys.version,'backend':'C++' if accelerated else 'Python','inventory':inventory,'scope':'Local measurements; not a current external catalog or safety proof.'}
    try:report['local']=measure(t)
    except (ValueError,OSError) as e:report['local']={'status':'NO_VALID_CATALOG','detail':str(e)}
    if synthetic_count:
        require(2<=synthetic_count<=200000,'finite benchmark allocation 2..200000; not scientific scope')
        cat,_,_,_=core.traffic_snapshot();src=export_omm(cat[25544][1],'TEST ONLY');tt=core.gp_epoch(cat[25544][1])
        with tempfile.TemporaryDirectory(prefix='rso_catalog_qualification_') as td:
            root=Path(td);(root/'data').mkdir();rows=[src]+[{**src,'NORAD_CAT_ID':100000+i,'OBJECT_NAME':f'TEST ONLY {i}','MEAN_ANOMALY':(src['MEAN_ANOMALY']+i*.017)%360} for i in range(synthetic_count-1)]
            path=root/'data/gp_imported.json';path.write_text(json.dumps(rows))
            with patch.object(core,'ROOT',root):
                report['synthetic']=measure(tt);report['synthetic']['scope']='SYNTHETIC LOAD ONLY; no real spacecraft or safety claims'
                # Explicit generation invalidation, including same-size replacement.
                old=core.traffic_snapshot()[1];rows[-1]['OBJECT_NAME']='Z'+rows[-1]['OBJECT_NAME'][1:];stage=path.with_suffix('.part');stage.write_text(json.dumps(rows));stage.replace(path)
                fresh=core.traffic_snapshot();require(fresh[1]!=old and fresh[0][rows[-1]['NORAD_CAT_ID']][0]==rows[-1]['OBJECT_NAME'],'atomic replacement invalidation')
                # Metadata returned to callers cannot mutate the shared generation.
                fresh[3]['membership'][25544].clear();require(core.traffic_snapshot()[3]['membership'][25544]==['imported'],'metadata isolation')
                report['synthetic']['cache_invalidation']='PASS'
    return report


def r43_qualification():
    """Finite reference validation and educational assessment, not flight accreditation."""
    import subprocess,tempfile,io,time,gzip,fetch_assets
    from unittest.mock import patch
    from urllib.error import HTTPError
    def sgp4_vallado_suite():
        import sgp4,sgp4.api
        require(sgp4.__version__=='2.25')
        subprocess.run([sys.executable,'-B','-m','sgp4.tests'],check=True,timeout=60)
    check('R43 official SGP4 reference suite (including published 700-line Vallado table)',sgp4_vallado_suite)
    def provider_contract():
        with tempfile.TemporaryDirectory() as d,patch.object(fetch_assets,'ROOT',Path(d)),patch.object(core,'ROOT',Path(d)):
            root=Path(d)/'data';root.mkdir();raw=b'NORAD_CAT_ID,OBJECT_NAME,OBJECT_TYPE,OWNER\n100001,TEST ONLY,PAY,TEST\n';path=root/'satcat.csv';path.write_bytes(raw)
            manifest=root/'download_manifest.json';manifest.write_text(json.dumps({'satcat':{'sha256':hashlib.sha256(raw).hexdigest()}}))
            with patch.object(fetch_assets.urllib.request,'build_opener') as op:
                op.return_value.open.side_effect=HTTPError('https://celestrak.org',503,'test',{'Retry-After':'1200'},None)
                report=fetch_assets.download_batch(['active','starlink','satcat']);require([x['status'] for x in report['outcomes']]==['UNAVAILABLE','NOT_ATTEMPTED','NOT_ATTEMPTED']);require(op.return_value.open.call_count==1)
                require(path.read_bytes()==raw);record=json.loads(manifest.read_text());require(fetch_assets.provider_next_attempt('https://celestrak.org/test',record)>=time.time()+1195)
                require(core.source_inventory()['sources']['satcat']['next_attempt']>=time.time()+1195)
                report=fetch_assets.download_batch(['satcat','active']);require([x['status'] for x in report['outcomes']]==['CACHE_RATE_LIMIT','NOT_ATTEMPTED']);require(op.return_value.open.call_count==1)
            with patch.object(fetch_assets,'download',side_effect=[HTTPError('https://celestrak.org',404,'test',{},None),None]):
                require([x['status'] for x in fetch_assets.download_batch(['stations','active','launches'])['outcomes']]==['UNAVAILABLE','NOT_ATTEMPTED','DOWNLOADED'])
    check('R43 persistent provider backoff, no retry after non-200, cache preservation',provider_contract)
    def exam_contract():
        src=(ROOT/'web/app.js').read_text();lesson=src[src.index('const lessons='):src.index('// R37: teaching content')];course=src[src.index('const courseDetails='):src.index('\n};',src.index('const courseDetails='))+3];exp=src[src.index('const experiments='):src.index('function experimentHTML')];cases=src[src.index('const schoolCases='):src.index('const schoolSessions=')];exam=src[src.index('function examShuffle('):src.index('function examBegin(')];test=r'''
let seed=43;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
let count=0;for(const k of Object.keys(lessons))for(let i=0;i<100;i++){const t=examTicket(k,rng);if(!Number.isFinite(t.metric[1])||!t.diagnoses.some(d=>d.id===t.caseIndex))throw Error(k+' invalid');if(examGrade(t).passed)throw Error('empty pass');t.answers={concept:t.question[2],number:String(t.metric[1]),diagnosis:t.caseIndex};if(!examGrade(t).passed)throw Error(k+' correct rejected');t.answers.number='';if(examGrade(t).passed)throw Error('blank accepted');t.answers.number=String(t.metric[1]);t.answers.diagnosis=-1;if(examGrade(t).passed)throw Error('false diagnosis accepted');count++;}if(count!==1400)throw Error('coverage');console.log(count+' generated tickets checked');
'''
        subprocess.run(['node','--input-type=module','-e',lesson+'\n'+course+'\n'+exp+'\n'+cases+'\n'+exam+'\n'+test],check=True,timeout=30)
    check('R43 generated examination, 14 chapters / 1400 ticket tests, negative controls',exam_contract)

def r44_qualification():
    """Finite maintenance and solar reference checks; no flight accreditation."""
    import subprocess
    def maintenance_contract():
        rows=[server.workshop_preview('oga_replacement',list(server.WORKSHOP_MAINTENANCE[:i])) for i in range(8)]
        for i,r in enumerate(rows):
            require(r['accepted']==(i==7) and r['dimensions']==35 and not r['certified'])
            ss=r['observed'];a=ss[0]['state'];at=next(z for z in ss if z['dt']==r['maintenance_time']);expected=.0005 if i==0 else 0. if i<6 else .001
            require(abs(at['observations']['electro_rate']-expected)<1e-12)
            if i:
                before=rows[i-1]['observed'];require(all(x['state']==y['state'] for x,y in zip(ss,before) if x['dt']<=r['maintenance_time']),'State reset at command')
            for f in (lambda y:y[22]+y[29]-y[30]/480000,lambda y:y[24]+y[28]-y[29],lambda y:y[25]+y[26]+y[27],lambda y:y[27]-2*y[30]/480000):
                require(max(abs(f(z['state'])-f(a)) for z in ss)<1e-8,'Resource ledger')
        for wrong in (['energize'],['isolate','remove'],['isolate','disconnect','remove','replace','energize'],['isolate','isolate']):
            try:server.workshop_preview('oga_replacement',wrong)
            except ValueError:pass
            else:raise AssertionError('Invalid order accepted')
        require(rows[-1]['observed'][-1]['state']!=rows[-1]['nominal'][-1]['state'],'No hidden reset')
    check('R44 maintenance: 8 legal prefixes, 4 illegal orders, continuity and molar balances',maintenance_contract)
    def solar_contract():
        src=(ROOT/'web/app.js').read_text();helper=src[src.index('// R42: offline real J2000'):src.index('function init3D()')]
        code="""let celestialScene,celestialCamera,celestialStars,celestialBodies={},celestialReport;const S={focus:'iss',snapshot:{iss:{shadow:false}}};const planetMeshes={};
"""+helper+"""
const q=SUN_AU_KM/SUN_RADIUS_KM,rel=q*q;assert.equal(solarFluxRatio(SUN_AU_KM),1);assert.equal(solarFluxRatio(2*SUN_AU_KM),.25);assert.equal(solarFluxRatio(SUN_AU_KM/2),4);assert.ok(Math.abs(2*Math.asin(1/q)*180/Math.PI-.5329)<.001);assert.ok(solarRadianceRelative(1)>solarRadianceRelative(0));let integral=0;for(let i=0;i<100000;i++)integral+=solarRadianceRelative(Math.sqrt(1-(i+.5)/100000))/100000;assert.ok(Math.abs(integral/rel-1)<1e-7);const material=makeSolarMaterial();assert.equal(material.uniforms.radiance.value,solarRadianceRelative(1));assert.ok(material.fragmentShader.includes('tonemapping_fragment'));const sun=new T.Mesh();sun.position.set(0,0,-SUN_AU_KM);sun.scale.setScalar(SUN_RADIUS_KM);planetMeshes.sun=sun;const earth=new T.Mesh();earth.position.set(0,0,-10000);earth.scale.setScalar(6378);planetMeshes.earth=earth;const eye=new T.Vector3(),cam=new T.PerspectiveCamera(42,1.6,.01,20000);cam.lookAt(0,0,-1);cam.updateMatrixWorld(true);assert.equal(skySolarVisibleFraction(null,eye,earth,sun,true),0);earth.position.x=6378;const fraction=skySolarVisibleFraction(null,eye,earth,sun,true);assert.ok(fraction>0&&fraction<1);earth.position.x=20000;assert.equal(skySolarVisibleFraction(null,eye,earth,sun,true),1);const meter=skyExposureTarget(cam,eye);assert.ok(meter.solarMeter>0&&meter.solarFluxFraction===1);cam.lookAt(0,0,1);cam.updateMatrixWorld(true);assert.equal(skyExposureTarget(cam,eye).solarMeter,0);console.log(JSON.stringify({radianceRatio:rel,angularDiameterDeg:2*Math.asin(1/q)*180/Math.PI,discMeanRelative:integral/rel,partialFraction:fraction}));
"""
        code='import * as T from '+json.dumps((ROOT/'web/vendor/three.module.min.js').as_uri())+';import assert from "node:assert/strict";\n'+code
        print(subprocess.check_output(['node','--input-type=module','-e',code],text=True,timeout=20).strip())
    check('R44 nominal solar flux, integrated limb profile, angular size and occultation (no GPU)',solar_contract)

def r45_qualification():
    """Finite engineering qualification; no new native Atlas theorem or flight certification."""
    def linked_contract():
        keys=list(server.LINKED_DEVICES);actions=[{'device':k,'op':op} for op in server.WORKSHOP_MAINTENANCE for k in keys]
        # Interleaved repair, not four independent trajectories.
        actions.insert(3,{'device':'arm','op':'move','angles':[5,-20,0,40,0,-20,0]})
        r=server.linked_maintenance(actions);samples=r['observed'];nom=r['nominal'];require(r['accepted'] and r['dimensions']==35 and not r['certified'] and len(samples)==len(nom)==241)
        before=server.linked_maintenance(actions[:3]);at=r['events'][3]['dt'];require(all(x==y for x,y in zip(before['observed'],samples) if x['dt']<at));require(before['observed'][int(at)]['state']==samples[int(at)]['state'])
        # Entire legal prefix family; earlier physical state bitwise preserved.
        prior=server.linked_maintenance([])
        for n in range(1,len(actions)+1):
            v=server.linked_maintenance(actions[:n]);dt=v['events'][-1]['dt'];require(all(a['state']==b['state'] for a,b in zip(prior['observed'],v['observed']) if a['dt']<=dt),'past state changed');prior=v
        require(prior==r and samples[-1]['state']!=nom[-1]['state'])
        par=core.coupled_parameters();energy=lambda y:y[6]+par['heat_capacity']*y[7]+sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))+y[30]-y[9]
        ledgers=(energy,lambda y:y[22]+y[29]-y[30]/480000,lambda y:y[24]+y[28]-y[29],lambda y:y[25]+y[26]+y[27],lambda y:y[27]-2*y[30]/480000)
        errors=[max(abs(f(z['state'])-f(samples[0]['state'])) for z in samples) for f in ledgers];require(errors[0]<1e-4 and max(errors[1:])<1e-8,errors)
        electrical=0.
        for z in samples:
            y,o=z['state'],z['observations'];require(all(math.isfinite(x) for x in y) and min(y[22:32])>=-1e-8)
            require(abs(o['heat_exchanger_residual_w'])<1e-8,'thermal closure')
            electrical=max(electrical,abs(o['equipment_bus_net_w']+o['battery_terminal_v']*o['battery_current_a']),abs(o['edot']-o['equipment_bus_net_w']+o['battery_loss_w']))
        require(electrical<1e-8,electrical)
        require(samples[20]['observations']['coolant_flow_kg_s']==.06 and samples[20]['observations']['recovery_rate']==.0012 and samples[20]['observations']['water_filter_resistance_ratio']==7 and samples[20]['observations']['equipment_battery_branches']==1)
        require(samples[int(at)]['observations']['equipment_arm_power_w']>0 and samples[int(at)+4]['observations']['equipment_arm_power_w']>0 and samples[int(at)+5]['observations']['equipment_arm_power_w']==0)
        require(samples[int(at)+2]['arm']['angles_deg'][0]==2 and samples[int(at)+5]['arm']['angles_deg'][0]==5)
        for command in ([{'device':'oga','op':'energize'}],[{'device':'battery','op':'remove'}],[{'device':'arm','op':'move','angles':[90,0,0,0,0,0,0]}],[{'device':'arm','op':'move','target':[50,0,0]}]):
            try:server.linked_maintenance(command)
            except ValueError:pass
            else:raise AssertionError('Invalid command accepted')
        print('R45 linked ledger residuals',errors,'electrical',electrical,'prefixes',len(actions)+1)
    check('R45 interleaved shared maintenance, arm energy, all prefixes and physical ledgers',linked_contract)
    def arm_contract():
        angles=[12,-30,18,55,-12,20,7];f=core.arm_fk(angles);h=1e-6;j=f['jacobian_m_rad'];err=0.
        for i in range(7):
            a=angles[:];b=angles[:];a[i]+=math.degrees(h);b[i]-=math.degrees(h);d=core.scale(core.sub(core.arm_fk(a)['tip_m'],core.arm_fk(b)['tip_m']),.5/h);err=max(err,max(abs(d[k]-j[k][i]) for k in range(3)))
        require(err<1e-7 and abs(core.norm(f['quaternion'])-1)<1e-12 and max(abs(core.norm(core.sub(b,a))-l) for a,b,l in zip(f['points_m'],f['points_m'][1:],core.ARM_OFFSETS))<1e-12)
        target=core.arm_fk([3,-21,0,39,0,-20,0])['tip_m'];q=core.arm_inverse(target,core.ARM_INITIAL);require(core.norm(core.sub(core.arm_fk(q)['tip_m'],target))<1e-4);core.arm_motion(core.ARM_INITIAL,q)
        print('R45 7R Jacobian central difference max',err,'IK error',core.norm(core.sub(core.arm_fk(q)['tip_m'],target)))
    check('R45 seven-joint rigid chain, analytic Jacobian vs finite difference and local IK',arm_contract)
    def linked_http():
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}/api/science/workshop?'
        try:
            with urllib.request.urlopen(base+urllib.parse.urlencode({'mode':'study','case':'linked_maintenance','actions':'[]'}),timeout=10) as f:r=json.load(f)
            require(r['case']=='linked_maintenance' and len(r['observed'])==241 and not r['certified'])
            for params in ({'mode':'catalog','case':'linked_maintenance','actions':'[]'},{'mode':'study','case':'linked_maintenance','actions':'[{"device":"oga","op":"remove"}]'}):
                try:urllib.request.urlopen(base+urllib.parse.urlencode(params),timeout=10)
                except urllib.error.HTTPError as e:require(e.code==422)
                else:raise AssertionError('Illegal HTTP command accepted')
        finally:http.shutdown();http.server_close()
    check('R45 shared workshop API and SIM/REAL rejection',linked_http)

def r46_qualification(*,native=True):
    """One existing acceptance harness; local dynamics and independent native law replay."""
    def rigid_chain():
        q=[12,-30,18,55,-12,20,7];v=[.01,.02,-.015,.03,.02,-.01,.01];a=[.005,.003,.001,-.002,.01,.004,-.007];force=[5.,-2.,1.]
        d=core.arm_inverse_dynamics(q,v,a,force);M=core.arm_mass_matrix(q)
        sym=max(abs(M[i][j]-M[j][i]) for i in range(7) for j in range(7));kin=abs(d['kinetic_j']-.5*sum(v[i]*M[i][j]*v[j] for i in range(7) for j in range(7)))
        acc=max(abs(x-y) for x,y in zip(a,core.arm_forward_acceleration(q,v,d['joint_torque_nm'],force)))
        h=1e-5;dp=core.arm_inverse_dynamics(core.add(q,core.scale(v,180/math.pi*h)),core.add(v,core.scale(a,h)),a);dm=core.arm_inverse_dynamics(core.sub(q,core.scale(v,180/math.pi*h)),core.sub(v,core.scale(a,h)),a)
        power=abs((dp['kinetic_j']-dm['kinetic_j'])/(2*h)-d['kinetic_rate_w']);require(sym<1e-8 and kin<1e-8 and acc<1e-10 and power<1e-6)
        require(core.R46_TOOL_K*(core.R46_TOOL_STROKE-core.R46_TOOL_GAP)+core.R46_TOOL_D*core.R46_TOOL_STROKE*math.pi/core.ARM_MOVE_S<100)
        print('R46 7R residuals: mass symmetry, kinetic quadratic, acceleration, work',sym,kin,acc,power)
    check('R46 rigid 7R mass, inverse/forward instantaneous dynamics and contact bound',rigid_chain)
    shared={}
    def trajectory():
        actions=[]
        for op in server.WORKSHOP_MAINTENANCE:
            if op=='remove':actions.extend({'device':k,'op':'tool'} for k in server.LINKED_DEVICES)
            actions.extend({'device':k,'op':op} for k in server.LINKED_DEVICES)
        actions.insert(3,{'device':'arm','op':'move','angles':[5,-20,0,40,0,-20,0]})
        r=server.linked_maintenance(actions,dynamic=True);shared['r']=r;S=r['observed'];require(r['accepted'] and r['dimensions']==44 and len(S)==241 and all(x['tool_completed'] for x in r['devices']))
        for n in (3,8,12,24):
            prior=server.linked_maintenance(actions[:n],dynamic=True);t=r['events'][n]['dt'];require(all(x['state']==y['state'] for x,y in zip(prior['observed'],S) if x['dt']<=t),'physical history rewritten')
        require(server.workshop_preview(r['case'],r['actions'])==r,'checkpoint replay mismatch')
        for bad in ([{'device':'oga','op':'tool'}],[{'device':'oga','op':'isolate'},{'device':'oga','op':'disconnect'},{'device':'oga','op':'remove'}]):
            try:server.linked_maintenance(bad,dynamic=True)
            except ValueError:pass
            else:raise AssertionError('unsafe procedure accepted')
        kin=max(abs(z['state'][40]-z['arm']['kinetic_j']) for z in S);elas=max(abs(z['state'][41]-z['arm']['elastic_j']) for z in S)
        require(kin<.003 and elas<.0001 and all(z['arm']['heat_w']>=-1e-8 for z in S))
        require(all(z['state'][35]==S[20]['state'][35] for z in S[20:next(int(x['dt']) for x in r['events'] if x['device']=='battery' and x['op']=='energize')+1]))
        require(all(z['state'][43]>=-1e-10 for z in S));print('R46 history/checkpoint, max kinetic/elastic integration error',kin,elas)
    check('R46 33 commands, 44-state continuity, checkpoint replay and local contact',trajectory)
    if native:
        def native_contract():
            global atlas_engineering_receipt
            import sympy as sp
            r=shared['r'];S=r['observed'];receipt=core.atlas_execute(core.EPOCH,'engineering_research');require(receipt['seal']['status']=='PASS_SIGNED_RELEASE');atlas_engineering_receipt=receipt
            by={x['id']:x for x in receipt['results']};out={}
            def values(z,case):
                y=z['state'];rot=sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))
                return {'branch_split':{'e':y[6],'e1':y[35],'e2':y[36]},'tool_compression':{'x':z['arm']['contact_depth_m'],'h':y[43],'w':y[42]},'full_energy_exchange':{'e':y[6],'t':y[7],'r':y[37],'rot':rot,'chem':y[30],'kin':y[40],'elas':y[41],'u':y[9]}}[case]
            for k,tol in [('branch_split',1e-6),('tool_compression',1e-4),('full_energy_exchange',1e-5)]:
                proofs=by[k]['arbitrary_input_invariants'];require(bool(proofs),'no native invariant '+k);errs=[]
                for proof in proofs:
                    require(proof['formal_check']['verified']);expr=sp.sympify(proof['expression']);symbols=sorted(expr.free_symbols,key=str);f=sp.lambdify(symbols,expr,modules='math');vals=[float(f(*(values(z,k)[str(x)] for x in symbols))) for z in S];errs.append(max(abs(v-vals[0]) for v in vals))
                require(max(errs)<tol,k);out[k]=errs
            require(len(by)==5 and all(a['arbitrary_input_invariants'] for a in by.values()));print('R46 native invariant numerical residuals',out)
        try:import sympy,numpy,scipy,cryptography
        except ImportError as e:results.append(('R46 native Atlas invariant replay','BLOCKED',str(e)));print('BLOCKED R46 native Atlas: --setup-science')
        else:check('R46 native Atlas invariant discovery and numeric use',native_contract)
    def http_contract():
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{http.server_port}/api/science/workshop?'
        try:
            with urllib.request.urlopen(base+urllib.parse.urlencode({'mode':'study','case':'dynamic_maintenance','actions':'[]'}),timeout=15) as f:r=json.load(f)
            require(r['dimensions']==44 and not r['certified'])
            for mode in ('catalog','tle'):
                try:urllib.request.urlopen(base+urllib.parse.urlencode({'mode':mode,'case':'dynamic_maintenance','actions':'[]'}),timeout=15)
                except urllib.error.HTTPError as e:require(e.code==422)
                else:raise AssertionError('non-study access')
        finally:http.shutdown();http.server_close()
    check('R46 shared workshop HTTP and SIM/REAL boundary',http_contract)

def r47_qualification():
    """One combined test of new state, native law, step refinement and durable resume."""
    def spatial():
        import tempfile,numpy as np,sympy as sp
        from scipy.integrate import solve_ivp
        target=list(core.ARM_INITIAL);target[0]+=.3
        cmd={'target_rad':[math.radians(a) for a in target],'normal':[0.,1.,0.],'plane_m':core.arm_fk(core.ARM_INITIAL)['tip_m'][1]+.025,'contact':True}
        faults={k:1. for k in core.EQUIPMENT_FACTORS};control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True}
        def run(step):return core.coupled_preview(core.EPOCH,duration=4,step=step,control=control,fault_plan=[(0.,faults)],sample_times=[i/4 for i in range(1,17)],spatial_path=lambda t:cmd)
        coarse=run(.025);fine=run(.0125);S=fine['samples'];require(fine['integrated_dimensions']==58 and fine['resource_envelope'] is None)
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'spatial':True});require(receipt['seal']['status']=='PASS_SIGNED_RELEASE')
        by={f['id']:f for f in receipt['results']};proofs=by['spatial_momentum_component']['arbitrary_input_invariants'];require(bool(proofs) and all(x['formal_check']['verified'] for x in proofs))
        def vals(z):
            y=z['state'];a=z['observations']['spatial_arm'];rot=lambda v:core.attitude_quaternion_rotate(y[10:14],v)
            return {'a':rot(a['body_arm_momentum_nms']),'b':rot(a['body_base_momentum_nms']),'h':rot(y[17:20]),'u':y[32:35]}
        def law_error(rows):
            out=[]
            for p in proofs:
                expr=sp.sympify(p['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='math');values=[vals(z) for z in rows]
                for j in range(3):
                    seq=[float(f(*(v[str(k)][j] for k in sym))) for v in values];out.append(max(abs(v-seq[0]) for v in seq))
            return max(out)
        e1=law_error(coarse['samples']);e2=law_error(S);require(e2<1e-5 and e2<e1)
        # Apply the independently re-discovered R46 energy law to the new trajectory.
        energy_receipt=atlas_engineering_receipt or core.atlas_execute(core.EPOCH,'engineering_research');require(energy_receipt['seal']['status']=='PASS_SIGNED_RELEASE')
        energy_proofs=next(f['arbitrary_input_invariants'] for f in energy_receipt['results'] if f['id']=='full_energy_exchange');require(bool(energy_proofs) and all(x['formal_check']['verified'] for x in energy_proofs))
        def energies(z):
            y=z['state'];rot=sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))
            return {'e':y[6],'t':y[7],'r':y[37],'rot':rot,'chem':y[30],'kin':y[40],'elas':y[41],'u':y[9]}
        energy=0.
        for p in energy_proofs:
            expr=sp.sympify(p['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='math');seq=[float(f(*(energies(z)[str(k)] for k in sym))) for z in S];energy=max(energy,max(abs(v-seq[0]) for v in seq))
        require(energy<1e-4)
        require(all(z['observations']['spatial_arm']['mass_min_eigenvalue']>0 and z['observations']['spatial_arm']['heat_w']>=-1e-8 for z in S))
        peak=max(z['observations']['spatial_arm']['contact_force_n'] for z in S);require(0<peak<100 and abs(S[-1]['observations']['pointing_deg'])>1e-5)
        # Independent numerical integrator (same declared model, not independent physics).
        def rhs(t,y):return core.coupled_rates(y.tolist(),fine['environment'],0.,100.,core.coupled_parameters(),control=fine['control'],resource_faults=faults,spatial_command=cmd)[0]
        ref=solve_ivp(rhs,(0.,4.),S[0]['state'],method='DOP853',rtol=1e-6,atol=[1e-6]*44+[1e-8]*14,max_step=.025);require(ref.success)
        qerr=max(abs(a-b) for a,b in zip(ref.y[44:51,-1],S[-1]['state'][44:51]));require(qerr<1e-5)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json';r=server.spatial_session({'mode':'study','op':'start','target':target},path);old=path.read_bytes();require(r['observed'][-1]['state']==S[-1]['state'])
            for bad in ({'mode':'tle','op':'load'},{'mode':'study','op':'advance','revision':'wrong','target':target},{'mode':'study','op':'advance','revision':r['revision'],'target':[999]*7}):
                try:server.spatial_session(bad,path)
                except ValueError:pass
                else:raise AssertionError('unsafe command accepted')
                require(path.read_bytes()==old,'rejected command changed state')
            r2=server.spatial_session({'mode':'study','op':'advance','revision':r['revision'],'target':list(core.ARM_INITIAL)},path);require(r2['elapsed']==8 and r2['observed'][0]['state']==r['observed'][-1]['state']);require(server.spatial_session({'mode':'study','op':'load'},path)['observed'][-1]['state']==r2['observed'][-1]['state'])
        print('R47 native momentum residual coarse/fine',e1,e2,'energy J',energy,'contact N sampled',peak,'DOP853 q error rad',qerr,'base degrees',S[-1]['observations']['pointing_deg'])
    check('R47 integrated 58-state dynamics, native momentum, independent integration and persistent checkpoint',spatial)

def catalog_screen_qualification(count=25000,horizon=3600.,step=60.):
    """Deterministic synthetic workload on the real protected-object SGP4 route."""
    import time,platform
    from sgp4.exporter import export_omm
    from sgp4.api import accelerated
    require(type(count) is int and 2<=count<=200000,'catalog allocation')
    original=core.load_gp();src=export_omm(original[25544][1],'TEST ONLY');tt=core.gp_epoch(original[25544][1])
    rows=[src]+[{**src,'NORAD_CAT_ID':100000+i,'OBJECT_NAME':f'TEST ONLY {i}','MEAN_ANOMALY':(src['MEAN_ANOMALY']+i*.017)%360,'RA_OF_ASC_NODE':(src['RA_OF_ASC_NODE']+i*.137)%360} for i in range(1,count)]
    digest=hashlib.sha256(json.dumps(rows,sort_keys=True,allow_nan=False).encode()).hexdigest()
    started=time.perf_counter();cat=core.parse_gp(rows);parse_s=time.perf_counter()-started
    z=core.traffic_screen(tt,horizon,cat,10.,step,require_full=True,use_atlas=True)
    require(z['checked']==z['full']==count-1 and not z['partial'] and not z['excluded'] and not z['coincident'],'full sampled coverage')
    require(z['atlas']['status']=='PASS_TRAFFIC_KINEMATIC_REPLAY' and not z['coverage']['continuous_no_miss_certified'],'native receipt and claim boundary')
    return {**{k:v for k,v in z.items() if k not in ('events','clusters','partial','excluded','coincident')},'event_count':len(z['events']),'cluster_count':len(z['clusters']),'status':'PASS_SCOPED_SYNTHETIC_SCREEN','input_sha256':digest,'parse_seconds':parse_s,'backend':'C++' if accelerated else 'Python','platform':platform.platform(),'data_scope':'SYNTHETIC LOAD ONLY; historical primary, no real catalog or safety clearance'}


def r48_qualification():
    """Independent full mass matrix, native momentum, convergence and resume.
    No competitor or flight validation implied by this independent numerical check.
    """
    def free_center():
        import numpy as np,tempfile,sympy as sp
        from scipy.spatial.transform import Rotation
        from scipy.integrate import solve_ivp
        # Independent 13-velocity mass metric from central differences of poses.
        def transforms(z):
            p=z[:3].copy();R=Rotation.from_rotvec(z[3:6]).as_matrix();out=[(p.copy(),R.copy())]
            for axis,length,a in zip(core.ARM_AXES,core.ARM_OFFSETS,z[6:]):
                R=R@Rotation.from_rotvec(np.asarray(axis)*a).as_matrix();d=R@np.array([length,0,0]);out.append((p+d/2,R.copy()));p=p+d
            return out+[(p,R)]
        def ref_matrix(q):
            z=np.r_[np.zeros(6),q];poses=transforms(z);h=1e-5;M=np.zeros((13,13));masses=[float(core.COUPLED_PARAMETERS['mass'])-sum(core.ARM_LINK_MASS)-core.ARM_PAYLOAD_KG,*core.ARM_LINK_MASS,core.ARM_PAYLOAD_KG];Is=[np.diag(np.asarray(core.COUPLED_INERTIA,float)),*[np.eye(3)*i for i in core.ARM_LINK_INERTIA],np.zeros((3,3))];Js=[];Ws=[]
            for j in range(13):
                d=np.zeros(13);d[j]=h;plus=transforms(z+d);minus=transforms(z-d);Js.append([(a[0]-b[0])/(2*h) for a,b in zip(plus,minus)]);Ws.append([Rotation.from_matrix(a[1]@b[1].T).as_rotvec()/(2*h) for a,b in zip(plus,minus)])
            for i,(mass,I,(_,R)) in enumerate(zip(masses,Is,poses)):
                J=np.array(Js)[:,i,:].T;W=np.array(Ws)[:,i,:].T;M+=mass*J.T@J+W.T@R@I@R.T@W
            return M[3:,3:]-M[3:,:3]@np.linalg.solve(M[:3,:3],M[:3,3:])
        target=list(core.ARM_INITIAL);target[0]+=.3
        cmd={'target_rad':list(np.radians(target)),'normal':[0.,1.,0.],'plane_m':core.arm_fk(core.ARM_INITIAL)['tip_m'][1]+.025,'contact':True,'free_cm':True};faults={k:1. for k in core.EQUIPMENT_FACTORS};control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True}
        def run(step):return core.coupled_preview(core.EPOCH,duration=4,step=step,control=control,fault_plan=[(0.,faults)],sample_times=[i/4 for i in range(1,17)],spatial_path=lambda t:cmd)
        fine=run(.0125);coarse=run(.025);S=fine['samples'];require(fine['integrated_dimensions']==58)
        matrix_errors=[]
        for z in [S[0],S[8],S[-1]]:
            a=z['observations']['spatial_arm'];r=ref_matrix(np.array(z['state'][44:51]));m=np.array(a['mass_matrix_si']);matrix_errors.append(np.max(np.abs(r-m))/np.max(np.abs(r)));require(a['mass_min_eigenvalue']>0)
        require(max(matrix_errors)<1e-8,'independent full inertia metric')
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'free_cm':True});require(receipt['seal']['status']=='PASS_SIGNED_RELEASE');proofs=receipt['results'][0]['arbitrary_input_invariants'];require(bool(proofs) and all(x['formal_check']['verified'] for x in proofs))
        def laws(z):
            y=z['state'];a=z['observations']['spatial_arm'];rotate=lambda p:np.asarray(core.attitude_quaternion_rotate(y[10:14],p));H=rotate(a['body_momentum_nms'])-np.array(y[32:35]);P={'a':rotate(a['arm_linear_momentum_kg_m_s']),'b':rotate(a['base_linear_momentum_kg_m_s'])};E=y[6]+200000*y[7]+25000*y[37]+y[30]+y[40]+y[41]+.5*np.dot(np.array(core.COUPLED_INERTIA,float)*y[14:17],y[14:17])+.5*np.dot(np.array(y[17:20])/np.array(core.COUPLED_WHEEL_INERTIA,float),y[17:20])-y[9];return H,P,E
        def errors(rows):
            h,p,e=zip(*map(laws,rows));res=[]
            for proof in proofs:
                expr=sp.sympify(proof['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='numpy');v=np.asarray([f(*(row[str(k)] for k in sym)) for row in p]);res.append(float(np.max(np.abs(v-v[0]))))
            return float(np.max(np.abs(np.array(h)-h[0]))),max(res),max(abs(v-e[0]) for v in e)
        h1,p1,e1=errors(coarse['samples']);h2,p2,e2=errors(S);require(h2<h1 and h2<1e-5 and p2<1e-10 and e2<1e-4)
        ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),fine['environment'],0.,100.,core.coupled_parameters(),control=fine['control'],resource_faults=faults,spatial_command=cmd)[0],(0.,4.),S[0]['state'],method='DOP853',rtol=1e-6,atol=[1e-6]*44+[1e-8]*14,max_step=.025);require(ref.success);qe=float(np.max(np.abs(ref.y[44:51,-1]-np.array(S[-1]['state'][44:51]))));require(qe<1e-5)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json';r=server.spatial_session({'mode':'study','op':'start','free_cm':True,'target':target},p);r2=server.spatial_session({'mode':'study','op':'advance','revision':r['revision'],'target':list(core.ARM_INITIAL)},p);require(r2['elapsed']==8 and r['observed'][-1]['state']==r2['observed'][0]['state'] and r2['free_cm']);old=p.read_bytes()
            try:server.spatial_session({'mode':'study','op':'advance','revision':r2['revision'],'target':target,'free_cm':False},p)
            except ValueError:pass
            else:raise AssertionError('mode switch accepted')
            require(p.read_bytes()==old)
        print('R48 relative inertia error',max(matrix_errors),'H coarse/fine',h1,h2,'native P error',p2,'energy J',e2,'DOP853 q error',qe)
    check('R48 free COM reduction, independent full inertia metric, native momentum and resume',free_center)

def r49_qualification():
    def capture():
        import numpy as np, sympy as sp, tempfile
        from scipy.linalg import solve
        r=core.atlas_execute(core.EPOCH,'engineering_research',{'capture':True})
        require(r['seal']['status']=='PASS_SIGNED_RELEASE')
        laws={z['id']:z['arbitrary_input_invariants'] for z in r['results']}
        require(all(v and all(w['formal_check']['verified'] for w in v) for v in laws.values()))
        def native_error(field,old,new):
            errors=[]
            for row in laws[field]:
                expr=sp.sympify(row['expression']);a=sorted(expr.free_symbols,key=str);f=sp.lambdify(a,expr,modules='numpy')
                errors.append(float(np.max(np.abs(f(*(new[str(k)] for k in a))-f(*(old[str(k)] for k in a))))))
            return max(errors)
        pe=he=ee=ne=ke=0.;count=0
        for q in (list(core.ARM_INITIAL),[3,-22,5,39,2,-23,4],[-15,25,-30,58,8,19,-11]):
            for mu,e,latch in ((0.,0.,False),(0.,.6,False),(0.,1.,False),(.3,0.,False),(.8,.5,False),(0.,0.,True)):
                z=core.arm_capture_event(q,[.01,-.02,.01,.001,.002,-.001]+[.001]*7,[-.12,.08,.04],[.03,-.01,.04],80,np.diag([8.,9.,10.]),[-.4,.1,.2],[1,0,0],friction=mu,restitution=e,latch=latch);count+=1
                D,G,J,v,vp,u,up=(np.asarray(z[k]) for k in ('mass_metric','contact_jacobian','impulse','pre_velocity','post_velocity','relative_pre','relative_post'))
                W=np.asarray(z['effective_inverse_mass']);n=np.asarray(z['normal']);require(np.linalg.eigvalsh(D)[0]>0 and np.linalg.eigvalsh(W)[0]>0)
                pe=max(pe,float(np.max(np.abs(np.asarray(z['linear_momentum_after'])-z['linear_momentum_before']))));he=max(he,float(np.max(np.abs(np.asarray(z['angular_momentum_after'])-z['angular_momentum_before']))));ee=max(ee,abs(z['kinetic_after_j']-z['kinetic_before_j']-z['impulse_work_j']));require(z['dissipated_j']>=-1e-10)
                # Independent saddle-point solve from constraint target, not the Schur-complement implementation.
                if latch:
                    L=np.block([[D,-G.T],[G,np.zeros((6,6))]]);x=solve(L,np.r_[D@v,np.zeros(6)],assume_a='gen');ke=max(ke,float(np.max(np.abs(x[:19]-vp))));require(np.linalg.norm(up)<1e-10)
                elif z['mode']!='separating':
                    require(abs(n@up+e*(n@u))<1e-10);jn=float(n@J);require(jn>=0 and np.linalg.norm(J-jn*n)<=mu*jn+1e-10)
                    if mu==0:
                        g=float(n@W@n);p=float(n@J);u0=float(n@u);u1=float(n@up)
                        ne=max(ne,native_error('capture_impulse_work',{'g':g,'j':0.,'u':u0,'k':0.,'w':0.},{'g':g,'j':p,'u':u1,'k':z['kinetic_after_j']-z['kinetic_before_j'],'w':z['impulse_work_j']}))
                # Native component laws evaluated on actual two-body momentum partitions.
                A=D[:13,:13];center=np.asarray(z['cargo_center_m']);I=D[16:,16:];mass=D[13,13]
                def parts(x):
                    p=A@x[:13];pc=mass*x[13:16];return {'P':{'a':p[:3],'b':pc},'H':{'a':p[3:6],'b':np.cross(center,pc)+I@x[16:]}}
                a,b=parts(v),parts(vp);ne=max(ne,native_error('capture_linear_exchange',a['P'],b['P']),native_error('capture_angular_exchange',a['H'],b['H']))
        require(pe<1e-9 and he<1e-8 and ee<1e-9 and ke<1e-9 and ne<1e-8)
        # Reject a separating impact impulse; an explicit ideal lock is a different branch.
        z=core.arm_capture_event(core.ARM_INITIAL,[0.]*13,[.2,0,0],[0,0,0],80,np.diag([8,9,10]),[-.4,.1,.2],[1,0,0],friction=.3);require(z['mode']=='separating' and z['pre_velocity']==z['post_velocity'])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';baseline=server.spatial_session({'mode':'study','op':'capture_preview'},path);require(not path.exists() and not baseline['state_mutated']);r=server.spatial_session({'mode':'study','op':'start','free_cm':True},path);old=path.read_bytes()
            z=server.spatial_session({'mode':'study','op':'capture_preview','revision':r['revision'],'latch':True},path);require(z['source_revision']==r['revision'] and not z['state_mutated'] and old==path.read_bytes())
            for invalid in ({'mode':'tle','op':'capture_preview'},{'mode':'study','op':'capture_preview','revision':'wrong'},{'mode':'study','op':'capture_preview','mass':-1}):
                try:server.spatial_session(invalid,path)
                except ValueError:pass
                else:raise AssertionError('invalid capture accepted')
                require(path.read_bytes()==old)
        net=core.atlas_execute(core.EPOCH,'engineering_research',{'capture_network':True,'monomial_budget':90});require(net['seal']['status']=='PASS_SIGNED_RELEASE');laws.update({z['id']:z['arbitrary_input_invariants'] for z in net['results']});require(all(laws[k] and all(w['formal_check']['verified'] for w in laws[k]) for k in ('capture_network_momentum','capture_network_work')))
        cargos=[{'mass':80,'inertia':np.diag([8,9,10]),'offset':[-.4,.1,.2],'tool_offset':[0,-.8,0],'velocity':[-.12,.08,.04],'spin':[.03,-.01,.04]},{'mass':60,'inertia':np.diag([6,7,8]),'offset':[-.3,.1,-.2],'tool_offset':[0,.8,0],'velocity':[-.08,-.05,.03],'spin':[-.01,.04,-.02]}]
        z=core.arm_capture_network(core.ARM_INITIAL,[0.]*13,cargos);rev=core.arm_capture_network(core.ARM_INITIAL,[0.]*13,list(reversed(cargos)))
        D,G,v,vp,W=(np.asarray(z[k]) for k in ('mass_metric','contact_jacobian','pre_velocity','post_velocity','effective_inverse_mass'))
        require(D.shape==(25,25) and G.shape==(12,25) and np.linalg.norm(z['relative_post'])<1e-10 and z['dissipated_j']>=0)
        kkt=solve(np.block([[D,-G.T],[G,np.zeros((12,12))]]),np.r_[D@v,np.zeros(12)],assume_a='gen');net_kkt=float(np.max(np.abs(kkt[:25]-vp)))
        rv=np.asarray(rev['post_velocity']);order=float(np.max(np.abs(vp-np.r_[rv[:13],rv[19:25],rv[13:19]])))
        nerr=0.
        for name in ('linear','angular'):
            a=np.asarray(z[name+'_parts_before']);b=np.asarray(z[name+'_parts_after']);nerr=max(nerr,native_error('capture_network_momentum',dict(zip('abc',a)),dict(zip('abc',b))))
        # Two coupled impulse channels isolated from the actual full contact metric.
        ids=[0,6];G2=G[ids];W2=W[np.ix_(ids,ids)];J2=np.array([1.2,-.4]);v2=v+np.linalg.solve(D,G2.T)@J2;u0=G2@v;u1=G2@v2;dk=float(.5*(v2@D@v2-v@D@v));work=float(J2@u0+.5*J2@W2@J2)
        old={'a':W2[0,0],'b':W2[0,1],'c':W2[1,1],'u':u0[0],'v':u0[1],'j':0.,'k':0.,'e':0.,'w':0.};new={**old,'u':u1[0],'v':u1[1],'j':J2[0],'k':J2[1],'e':dk,'w':work};nerr=max(nerr,native_error('capture_network_work',old,new));require(max(nerr,net_kkt,order)<1e-9)
        z2=server.spatial_capture_preview({'mode':'study','op':'capture_preview','mass2':60,'latch':True});require(z2['body_count']==3 and not z2['state_mutated']);print('R49 network',z['body_count'],'bodies',z['constraint_count'],'rows','dissipated J',z['dissipated_j'],'native max',nerr,'KKT',net_kkt,'permutation',order)
        print('R49 events',count,'P',pe,'H',he,'work',ee,'native',ne,'KKT velocity',ke,'separating and checkpoint PASS')
    check('R49 free cargo impulse, bounded friction, ideal latch, native invariants, KKT and read-only state',capture)

def r50_qualification():
    """Persistent ideal weld/release, native event laws and continuous balances."""
    def hybrid():
        import numpy as np, sympy as sp,tempfile
        from scipy.spatial.transform import Rotation
        from scipy.integrate import solve_ivp
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'hybrid_contact':True,'monomial_budget':90})
        require(receipt['seal']['status']=='PASS_SIGNED_RELEASE');laws={z['id']:z['arbitrary_input_invariants'] for z in receipt['results']};require(len(laws)==4 and all(v and all(w['formal_check']['verified'] for w in v) for v in laws.values()))
        def native(field,x,y):
            errors=[]
            for row in laws[field]:
                expr=sp.sympify(row['expression']);a=sorted(expr.free_symbols,key=str);f=sp.lambdify(a,expr,modules='numpy');errors.append(float(np.max(np.abs(f(*(x[str(k)] for k in a))-f(*(y[str(k)] for k in a))))))
            return max(errors)
        def ledgers(z):
            y=z['state'];a=z['arm'];H=np.asarray(core.attitude_quaternion_rotate(y[10:14],a['body_momentum_nms']))-np.array(y[32:35]);E=y[6]+200000*y[7]+25000*y[37]+y[30]+y[40]+y[41]+.5*np.dot(np.array(core.COUPLED_INERTIA,float)*y[14:17],y[14:17])+.5*np.dot(np.array(y[17:20])/np.array(core.COUPLED_WHEEL_INERTIA,float),y[17:20])-y[9];return H,E
        def independent_metric(q,attached):
            # Differentiate material points and orientations, independent of R50 Jacobians.
            def poses(z):
                R=Rotation.from_rotvec(z[3:6]).as_matrix();p=z[:3].copy();out=[(p.copy(),R.copy())]
                for axis,length,a in zip(core.ARM_AXES,core.ARM_OFFSETS,z[6:]):
                    R=R@Rotation.from_rotvec(np.asarray(axis)*a).as_matrix();d=R@np.array([length,0,0]);out.append((p+d/2,R.copy()));p=p+d
                return out+[(p,R)]+[(p+R@np.array(c['center_tool_m']),R) for c in attached]
            z=np.r_[np.zeros(6),q];base=poses(z);h=1e-5;M=np.zeros((13,13));ms=[float(core.COUPLED_PARAMETERS['mass'])-sum(core.ARM_LINK_MASS)-core.ARM_PAYLOAD_KG,*core.ARM_LINK_MASS,core.ARM_PAYLOAD_KG,*[c['mass'] for c in attached]];Is=[np.diag(np.asarray(core.COUPLED_INERTIA,float)),*[np.eye(3)*i for i in core.ARM_LINK_INERTIA],np.zeros((3,3)),*[np.array(c['inertia_tool']) for c in attached]];Js=[];Ws=[]
            for j in range(13):
                d=np.zeros(13);d[j]=h;plus=poses(z+d);minus=poses(z-d);Js.append([(a[0]-b[0])/(2*h) for a,b in zip(plus,minus)]);Ws.append([Rotation.from_matrix(a[1]@b[1].T).as_rotvec()/(2*h) for a,b in zip(plus,minus)])
            for i,(mass,I,(_,R)) in enumerate(zip(ms,Is,base)):
                J=np.array(Js)[:,i,:].T;W=np.array(Ws)[:,i,:].T;M+=mass*J.T@J+W.T@R@I@R.T@W
            return M
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';a=server.spatial_session({'mode':'study','op':'start','free_cm':True,'contact':False,'target':[.1,-20,0,40,0,-20,0]},path)
            before=path.read_bytes();preview=server.spatial_session({'mode':'study','op':'capture_preview','revision':a['revision'],'mass':80,'mass2':60,'latch':True},path);require(path.read_bytes()==before)
            b=server.spatial_session({'mode':'study','op':'capture_commit','revision':a['revision'],'mass':80,'mass2':60},path);require(b['elapsed']==a['elapsed'] and len(b['attached'])==2)
            orig=a['observed'][-1];lock=b['observed'][-1];require(all(orig['state'][k]==lock['state'][k] for k in [6,8,*range(10,14),*range(17,32),*range(35,40),*range(44,51)]))
            e=b['last_topology_event'];require(abs(preview['dissipated_j']-e['heat_j'])<1e-10);require(e['mass_after_kg']==10140 and e['heat_j']>0 and abs(e['energy_event_residual_j'])<1e-8)
            c=server.spatial_session({'mode':'study','op':'advance','revision':b['revision'],'target':[.2,-20,0,40,0,-20,0]},path);require(c['elapsed']==8 and c['observed'][0]['state']==lock['state'] and c['attached']==b['attached'])
            require(server.spatial_session({'mode':'study','op':'load'},path)['observed'][-1]['state']==c['observed'][-1]['state'])
            # Check stale revision and mode guard without mutating checkpoint.
            old=path.read_bytes()
            for invalid in ({'mode':'study','op':'release_cargos','revision':b['revision']},{'mode':'tle','op':'release_cargos','revision':c['revision']},{'mode':'study','op':'capture_commit','revision':c['revision'],'mass':-1}):
                try:server.spatial_session(invalid,path)
                except ValueError:pass
                else:raise AssertionError('invalid transition accepted')
                require(path.read_bytes()==old)
            matrix_error=0.;geom_error=0.
            for row in (lock,c['observed'][8],c['observed'][-1]):
                y=row['state'];model=core.arm_spatial_state(y,{'attached':b['attached']},{},impulse_metric=True);ref=independent_metric(np.array(y[44:51]),b['attached']);matrix_error=max(matrix_error,float(np.max(np.abs(model['mass']-ref))/np.max(np.abs(ref))))
                R=Rotation.from_quat(np.roll(np.asarray(row['arm']['quaternion']),-1)).as_matrix()
                for cargo,g in zip(b['attached'],model['attached_geometry']):geom_error=max(geom_error,float(np.linalg.norm(R.T@(np.asarray(g['center_m'])-model['tip'])-cargo['center_tool_m'])))
            # Independent adaptive integration for one continuous segment of the changed structure.
            snap=json.loads(path.read_text());tip=core.arm_fk(core.ARM_INITIAL)['tip_m'];cmd={'target_rad':list(np.radians(c['target'])),'normal':[0.,1.,0.],'plane_m':tip[1]+.025,'contact':False,'free_cm':True,'attached':c['attached']};ctrl=core.coupled_control({'target':[0.,0.,0.],'torque_limit':.25,'extended':True},4.)
            ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),snap['environment'],0.,100.,control=ctrl,resource_faults={k:1. for k in core.EQUIPMENT_FACTORS},spatial_command=cmd)[0],(0.,4.),lock['state'],method='DOP853',rtol=1e-6,atol=[1e-6]*44+[1e-8]*14,max_step=.025);require(ref.success);qe=float(np.max(np.abs(ref.y[44:51,-1]-np.array(c['observed'][-1]['state'][44:51]))))
            f=server.spatial_session({'mode':'study','op':'release_cargos','revision':c['revision']},path);require(f['elapsed']==8 and not f['attached'] and len(f['released'])==2 and f['last_topology_event']['mass_after_kg']==10000)
            g=server.spatial_session({'mode':'study','op':'advance','revision':f['revision'],'target':list(core.ARM_INITIAL)},path);require(g['elapsed']==12 and g['observed'][0]['state']==f['observed'][0]['state'] and not g['attached'])
            H0,E0=ledgers(orig);Herror=Eerror=0.
            for row in [lock,*c['observed'],*f['observed'],*g['observed']]:
                H,E=ledgers(row);Herror=max(Herror,float(np.max(np.abs(H-H0))));Eerror=max(Eerror,abs(E-E0))
            native_error=0.
            for ev in (e,f['last_topology_event']):
                M=ev['mass_after_kg'];P=np.asarray(ev['post_relative_momentum']);V=np.asarray(ev['com_velocity_change_m_s']);native_error=max(native_error,native('hybrid_center_transfer',{'m':ev['mass_before_kg'],'p':np.zeros(3),'v':np.zeros(3)},{'m':M,'p':P,'v':V}))
                native_error=max(native_error,native('hybrid_energy_transfer',{'k':ev['kinetic_before_j'],'t':0.,'w':0.},{'k':ev['kinetic_after_j'],'t':ev['heat_j'],'w':ev['boundary_energy_j']}))
                # A scalar channel from the full 3D COM split, evaluated along P.
                pn=float(np.linalg.norm(P));native_error=max(native_error,native('hybrid_com_energy',{'m':M,'p':0.,'e':0.,'k':0.},{'m':M,'p':pn,'e':ev['post_total_relative_kinetic_j'],'k':ev['post_com_kinetic_j']}))
            # Native momentum balance applied to the true H ledger before/after events.
            for a0,b0,ev in ((orig,lock,e),(c['observed'][-1],f['observed'][0],f['last_topology_event'])):
                Hpre=np.asarray(core.attitude_quaternion_rotate(a0['state'][10:14],a0['arm']['body_momentum_nms']));Hpost=np.asarray(core.attitude_quaternion_rotate(b0['state'][10:14],b0['arm']['body_momentum_nms']));native_error=max(native_error,native('hybrid_momentum_transfer',{'p':Hpre,'c':np.zeros(3),'w':np.zeros(3)},{'p':Hpost,'c':np.zeros(3),'w':np.asarray(ev['boundary_angular_momentum_local_nms'])}))
            print('R50 native residual',native_error,'independent matrix relative',matrix_error,'geometry m',geom_error,'H Nms',Herror,'E J',Eerror,'DOP853 q rad',qe,'capture heat J',e['heat_j'],'release energy J',f['last_topology_event']['boundary_energy_j'],flush=True)
            require(native_error<1e-6 and matrix_error<1e-8 and geom_error<1e-10 and Herror<1e-4 and Eerror<1e-4 and qe<1e-5)
    check('R50 native topology transition, persistent two-cargo weld/release, independent metric and continuous trajectory',hybrid)

def r57_qualification():
    def resource_contract():
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'resource.json';req={'mode':'study','op':'session_start','t':core.WORKSPACE_EPOCH,'fan':150,'target':[10,15,20],'torque_limit':.5}
            a=server.resource_session(req,path);b=server.resource_session({'mode':'study','op':'session_advance','revision':a['revision']},path);c=server.resource_session({'mode':'study','op':'session_advance','revision':b['revision']},path)
            require(a['elapsed']==10 and b['elapsed']==20 and c['elapsed']==30)
            require(a['observed'][-1]['state']==b['observed'][0]['state'] and b['observed'][-1]['state']==c['observed'][0]['state'],'checkpoint continuity')
            ref=core.coupled_preview(core.WORKSPACE_EPOCH,0.,150.,30.,step=1.,control={'extended':True,'target':[10,15,20],'torque_limit':.5},sample_times=list(range(1,30)),fault_plan=[(0.,{})])
            require(c['observed'][-1]['state']==ref['samples'][-1]['state'],'segmented vs uninterrupted RK4')
            cert=core.workspace_certificate();balances=core.workspace_residuals(cert['resource']['full'],c['observed'][-1]['observations']);require(balances and all(x['consistent'] for x in balances),'native resource relations')
            old=path.read_bytes()
            for req in ({'mode':'study','op':'session_advance','revision':a['revision']},{'mode':'catalog','op':'session_load'},{'mode':'study','op':'session_start'},{'mode':'study','op':'session_advance','revision':c['revision'],'faults':{'invalid':1}}):
                try:server.resource_session(req,path)
                except ValueError:pass
                else:raise AssertionError('invalid command accepted')
                require(path.read_bytes()==old,'rejected command altered checkpoint')
            z=server.resource_session({'mode':'study','op':'session_load'},path);require(z['revision']==c['revision'] and z['observed'][-1]['state']==c['observed'][-1]['state'])
            f=server.resource_session({**req,'op':'session_reset','revision':c['revision'],'faults':{'f_load':80}},path)
            repair=server.resource_session({'mode':'study','op':'session_advance','revision':f['revision'],'faults':{}},path)
            require(f['observed'][-1]['state']==repair['observed'][0]['state'],'repair must not reset resources')
            require(abs(repair['observed'][0]['observations']['edot']-f['observed'][-1]['observations']['edot']-80)<1e-8,'80 W fault removal')
            print('R57 35-state continuity, uninterrupted trajectory exact, native resource balances',len(balances),'max scaled residual',max(abs(x['residual'])/x['threshold'] for x in balances),'80 W intervention')
    check('R57 resource session continuity, native balances, revision and SIM boundary',resource_contract)


def r58_qualification():
    def integrated_contract():
        import tempfile,time,math,sympy as sp
        from scipy.integrate import solve_ivp
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            q,v=core.nominal_iss(core.EPOCH);r=core.unit(q);t=core.unit(core.sub(v,core.scale(r,core.dot(r,v))));n=core.cross(r,t)
            sun=core.solar_environment_at(core.EPOCH,q)['sun'];s=[core.dot(x,sun) for x in (r,t,n)]
            target=[0.,-math.degrees(math.asin(s[2])),math.degrees(math.atan2(s[1],s[0]))]
            req={'mode':'study','op':'session_start','live_equipment':True,'target':target,'angle':target[2],'torque_limit':.25}
            z=server.resource_session(req,path);rows=z['observed'][:];snapshot=None
            def advance(z,**kw):
                b=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],**kw},path)
                require(b['observed'][0]['state']==z['observed'][-1]['state'],'state continuity')
                return b
            for i in range(1,600):
                z=advance(z);rows.extend(z['observed'][1:])
                if z['elapsed']==1620:snapshot=json.loads(path.read_text())
            require(len(rows)==6001 and z['elapsed']==6000 and snapshot is not None)
            require(all(a['dt']==i and a['observations']['environment_epoch']==core.EPOCH+i for i,a in enumerate(rows)))
            fractions=[x['observations']['visible_fraction'] for x in rows];require(fractions[0]==fractions[-1]==0 and max(fractions)==1 and any(0<f<1 for f in fractions))
            require(all(x['observations']['gen']==0 for x in rows if x['observations']['visible_fraction']==0))
            require(any(x['observations']['edot']>0 for x in rows if x['observations']['visible_fraction']==1) and any(x['observations']['edot']<0 for x in rows if x['observations']['visible_fraction']==0))
            # Native R46 conservation certificate, not an external replacement for discovery.
            receipt=atlas_engineering_receipt or core.atlas_execute(core.EPOCH,'engineering_research');require(receipt['seal']['status']=='PASS_SIGNED_RELEASE');by={x['id']:x for x in receipt['results']}
            def balances(seq):
                def vals(row):
                    y=row['state'];rot=sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))
                    return {'e':y[6],'e1':y[35],'e2':y[36],'t':y[7],'r':y[37],'rot':rot,'chem':y[30],'kin':y[40],'elas':y[41],'u':y[9]}
                values=[vals(row) for row in seq];errors={}
                for name in ('branch_split','full_energy_exchange'):
                    proofs=by[name]['arbitrary_input_invariants'];require(bool(proofs))
                    for p in proofs:
                        require(p['formal_check']['verified']);expr=sp.sympify(p['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='math');a=[float(f(*(v[str(k)] for k in sym))) for v in values];errors[name]=max(errors.get(name,0.),max(abs(v-a[0]) for v in a))
                require(max(errors.values())<1e-4);return errors
            errors=balances(rows)
            env=snapshot['environment'];cfg=snapshot['config'];ctrl=core.coupled_control(cfg['control'],40.);idle=core.engineering_motion(core.ARM_INITIAL,core.ARM_INITIAL,0.)
            ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**env,**core.solar_environment_at(core.EPOCH+1620+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=snapshot['faults'],engineering=idle)[0],(0.,40.),snapshot['state'],method='DOP853',rtol=1e-10,atol=1e-9,max_step=.25);require(ref.success)
            energy_error=abs(ref.y[6,-1]-rows[1660]['state'][6]);position_error=core.norm(core.sub(ref.y[:3,-1].tolist(),rows[1660]['state'][:3]))*1000
            require(energy_error<20 and position_error<.01,'independent integration across penumbra')
            print('R58 6000 s, 600 checkpoints, samples',len(rows),'solar fraction range',min(fractions),max(fractions),'max gen W',max(a['observations']['gen'] for a in rows),'peak T K',max(a['state'][7] for a in rows),'native balance residuals',errors,'DOP853 energy J',energy_error,'position m',position_error,flush=True)
            # Four existing ORU procedures on the very same persistent physical object.
            z=server.resource_session({**req,'op':'session_reset','revision':z['revision'],'faults':{'eq_oga':.5,'eq_thermal':.5,'eq_battery':.5,'eq_filter':7.}},path)
            maintenance_rows=z['observed'][:];before=path.read_bytes()
            try:advance(z,maintenance={'device':'oga','op':'remove'})
            except ValueError:pass
            else:raise AssertionError('unsafe order accepted')
            require(path.read_bytes()==before)
            for k in server.LINKED_DEVICES:
                for op in server.WORKSHOP_MAINTENANCE:
                    z=advance(z,maintenance={'device':k,'op':op});maintenance_rows.extend(z['observed'])
            require(all(z['maintenance'][k]==7 for k in server.LINKED_DEVICES));require(all(z['faults'][k]==1 for k in core.EQUIPMENT_FACTORS+('eq_filter',)))
            print('R58 four ORU procedures, 28 transitions, native balances',balances(maintenance_rows),flush=True)
            # New target/fan does not restart the environment or the resource vector.
            old=z;z=advance(z,fan=110.,target=[0.,0.,0.],torque_limit=.25);require(z['observed'][0]['observations']['fan']==110. and old['observed'][-1]['state']==z['observed'][0]['state'])
            # Clock runs without further browser commands; pause drains the current accepted step.
            old=z;z=server.resource_session({'mode':'study','op':'session_run','revision':z['revision'],'speed':10},path)
            time.sleep(1.2);z=server.resource_session({'mode':'study','op':'session_pause'},path);require(z['elapsed']>=old['elapsed']+10 and not z['clock']['running']);revision=z['revision'];time.sleep(.1);require(server.resource_session({'mode':'study','op':'session_load'},path)['revision']==revision)
            # The full shared 58-coordinate state follows the same physical fluxes and environment.
            z=server.resource_session({**req,'op':'session_reset','revision':z['revision'],'live_arm':True},path);arm_rows=z['observed'][:]
            z=advance(z,arm_target=[.1,-20,0,40,0,-20,0]);arm_rows.extend(z['observed']);require(z['dimensions']==58 and z['elapsed']==8 and abs(z['observed'][-1]['state'][44])>1e-5)
            print('R58 58-coordinate integrated arm, native balances',balances(arm_rows),'clock PAUSE verified',flush=True)
    check('R58 persistent environment and 44/58-state equipment, native energy and independent eclipse integration, ORU and server clock',integrated_contract)


def r59_qualification():
    def thermal_contract():
        import tempfile,sympy as sp
        from scipy.integrate import solve_ivp
        q,v=core.nominal_iss(core.EPOCH);r=core.unit(q);t=core.unit(core.sub(v,core.scale(r,core.dot(r,v))));n=core.cross(r,t)
        sun=core.solar_environment_at(core.EPOCH,q)['sun'];s=[core.dot(x,sun) for x in (r,t,n)]
        target=[0.,-math.degrees(math.asin(s[2])),math.degrees(math.atan2(s[1],s[0]))]
        ctrl={'extended':True,'target':target,'torque_limit':.25};faults={k:1. for k in core.EQUIPMENT_FACTORS};idle=core.engineering_motion(core.ARM_INITIAL,core.ARM_INITIAL,0.)
        common=dict(angle=target[2],fan=150.,step=1.,control=ctrl,fault_plan=[(0.,faults)],engineering_path=lambda _:idle,live_environment=True,thermal_network=True,priority_load=True)
        # Native discovery, no target passed. Reuse earlier R46 branch certificate and all R59 fields.
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'thermal_network':True,'monomial_budget':90})
        full=core.atlas_execute(core.EPOCH,'engineering_research',{'thermal_full':True,'monomial_budget':90})
        require(receipt['seal']['status']==full['seal']['status']=='PASS_SIGNED_RELEASE')
        for field in receipt['results']+full['results']:
            require(field['arbitrary_input_invariants'] and all(z['formal_check']['verified'] for z in field['arbitrary_input_invariants']))
        proofs=full['results'][0]['arbitrary_input_invariants'];require(bool(proofs))
        def values(row):
            y=row['state'];rot=sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))
            return {'c':200000*y[7]+y[30]+y[40]+y[41]+rot,'e':y[6],'p':core.R59_PANEL_CAPACITY*y[-2],'r':core.R46_RADIATOR_CAPACITY*y[37],'s':core.R59_SHELL_CAPACITY*y[-1],'w':y[9]}
        evals=[]
        for p in proofs:
            expr=sp.sympify(p['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='math');evals.append((sym,f))
        def eval_balance(row):
            d=values(row);return [float(f(*(d[str(k)] for k in sym))) for sym,f in evals]
        # 288 adjacent 300 s intervals, existing RK4 h=1 s; no resource reinitialization.
        prev=None;rows=[];sun_checkpoint=None;penumbra_checkpoint=None
        for i in range(288):
            res=core.coupled_preview(core.EPOCH+300*i,duration=300.,sample_times=list(range(60,300,60)),resource_checkpoint=prev,**common)
            if prev is not None:require(prev['state']==res['samples'][0]['state'],'R59 checkpoint continuity')
            else:rows.append(res['samples'][0])
            for z in res['samples'][1:]:rows.append({**z,'dt':z['dt']+300*i})
            prev={'state':res['samples'][-1]['state'],'environment':res['environment']}
            if (i+1)*300==2400:sun_checkpoint=prev
            if (i+1)*300==1500:penumbra_checkpoint=prev
        require(len(rows)==1441 and rows[-1]['dt']==86400.)
        y0=eval_balance(rows[0]);err=max(abs(a-b) for row in rows for a,b in zip(eval_balance(row),y0));branch=max(abs(x['state'][6]-sum(x['state'][35:37])) for x in rows)
        require(err<1e-4 and branch<1e-5,'native energy and branch balances')
        require(all(core.R59_CABIN_CONTROL_LOW<=x['state'][7]<=core.R59_CABIN_CONTROL_HIGH for x in rows),'sampled educational temperature objective')
        require(any(x['observations']['shed_w']>0 for x in rows) and any(x['observations']['edot']>0 for x in rows) and any(x['observations']['edot']<0 for x in rows))
        print('R59 24h: samples',len(rows),'energy J range',min(x['state'][6] for x in rows),max(x['state'][6] for x in rows),'cabin K range',min(x['state'][7] for x in rows),max(x['state'][7] for x in rows),'energy residual J',err,'branch J',branch,flush=True)
        # Charge saturation under actual solar input. Explicit alternative initial condition, not a modification of an accepted operational state.
        cap=core.coupled_parameters()['battery_capacity'];p={**sun_checkpoint,'state':sun_checkpoint['state'][:]};p['state'][6]=cap;p['state'][35:37]=[cap/2,cap/2]
        sat=core.coupled_preview(core.EPOCH+2400,duration=60.,resource_checkpoint=p,**common)
        require(all(x['state'][6]==cap for x in sat['samples']) and all(x['observations']['curtailed_w']>0 for x in sat['samples']),'full batteries curtail actual available solar power')
        require(max(abs(a-b) for x in sat['samples'] for a,b in zip(eval_balance(x),eval_balance(sat['samples'][0])))<1e-4)
        rates,losses,currents,volts,curtail=core.r59_bus(1000.,[cap/2-100,cap/2-60],1,cap)
        require(rates[0]==0 and 0<rates[1]<=1 and curtail==999 and abs(sum(rates)+sum(losses)+curtail-1000)<1e-10)
        # Independent method for the identical equations across penumbra; 1500..1660 s.
        env=penumbra_checkpoint['environment'];c=core.coupled_control(ctrl,160.);y=penumbra_checkpoint['state'];a=core.coupled_preview(core.EPOCH+1500,duration=160.,resource_checkpoint=penumbra_checkpoint,**common)
        ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**env,**core.solar_environment_at(core.EPOCH+1500+t,y[:3])},target[2],150.,control=c,resource_faults=faults,engineering=idle)[0],(0.,160.),y,method='DOP853',rtol=1e-10,atol=1e-9,max_step=.25)
        require(ref.success);end=a['samples'][-1]['state'];de=abs(end[6]-ref.y[6,-1]);dt=max(abs(end[k]-ref.y[k,-1]) for k in [7,37,44,45]);require(de<20 and dt<.01);print('R59 independent penumbra: E J',de,'thermal K',dt,flush=True)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json';req={'mode':'study','op':'session_start','live_equipment':True,'thermal_network':True,'priority_load':True,'practical_exam':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25}
            z=server.resource_session(req,path);before=path.read_bytes()
            try:server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'faults':{}},path)
            except ValueError:pass
            else:raise AssertionError('exam shortcut accepted')
            require(path.read_bytes()==before)
            for k in server.LINKED_DEVICES:
                for op in server.WORKSHOP_MAINTENANCE:
                    old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'maintenance':{'device':k,'op':op}},path);require(z['observed'][0]['state']==old['observed'][-1]['state'])
            require(z['assessment']['status']=='PASS_SCOPED' and z['assessment']['completed_actions']==28 and z['elapsed']==290.)
            z=server.resource_session({**req,'op':'session_reset','revision':z['revision'],'practical_exam':False,'live_arm':True},path);old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'arm_target':[.1,-20,0,40,0,-20,0]},path)
            require(z['dimensions']==60 and old['observed'][-1]['state']==z['observed'][0]['state']);require(max(abs(a-b) for x in z['observed'] for a,b in zip(eval_balance(x),eval_balance(z['observed'][0])))<1e-4)
            print('R59 charge curtailment, practical exam 28/28, 60D continuity PASS',flush=True)
    check('R59 coupled four-node thermoregulation, 24h, native energy, battery saturation and practical exam',thermal_contract)


def r60_context():
    q,v=core.nominal_iss(core.EPOCH);r=core.unit(q);t=core.unit(core.sub(v,core.scale(r,core.dot(r,v))));n=core.cross(r,t)
    sun=core.solar_environment_at(core.EPOCH,q)['sun'];s=[core.dot(x,sun) for x in (r,t,n)]
    target=[0.,-math.degrees(math.asin(s[2])),math.degrees(math.atan2(s[1],s[0]))]
    ctrl={'extended':True,'target':target,'torque_limit':.25};faults={k:1. for k in core.EQUIPMENT_FACTORS};idle=core.engineering_motion(core.ARM_INITIAL,core.ARM_INITIAL,0.)
    common=dict(angle=target[2],fan=150.,step=1.,control=ctrl,fault_plan=[(0.,faults)],engineering_path=lambda _:idle,live_environment=True,thermal_network=True,priority_load=True,distributed_network=True)
    return common,ctrl,faults,idle


def r60_energy_values(row):
    y=row['state'];rot=sum(.5*float(I)*w*w for I,w in zip(core.COUPLED_INERTIA,y[14:17]))+sum(.5*h*h/float(I) for I,h in zip(core.COUPLED_WHEEL_INERTIA,y[17:20]))
    cz,cd,cw,ca=core.R60_CAPACITIES;tp,ts,tz,td,tw,ta=y[-6:]
    return {'c':200000*y[7]+y[30]+y[40]+y[41]+rot+row['observations'].get('water_drive',{}).get('stored_energy_j',0.),'e':y[6],'p':core.R59_PANEL_CAPACITY*tp,'s':core.R59_SHELL_CAPACITY*ts,'r':core.R46_RADIATOR_CAPACITY*y[37],'z':cz*tz,'d':cd*td,'h':cw*tw,'a':ca*ta,'w':y[9]}


def r60_validate_rows(rows,receipt):
    import sympy as sp
    require(receipt['seal']['status']=='PASS_SIGNED_RELEASE');proofs=receipt['results'][0]['arbitrary_input_invariants'];require(bool(proofs))
    # Use the discovered expression itself, not a separately asserted target law.
    errs=[]
    for pr in proofs:
        require(pr['formal_check']['verified']);expr=sp.sympify(pr['expression']);sym=sorted(expr.free_symbols,key=str);f=sp.lambdify(sym,expr,modules='math')
        def val(row):
            v=r60_energy_values(row);return f(*(v[str(k)] for k in sym))
        base=val(rows[0]);errs.append(max(abs(val(row)-base) for row in rows))
    branch=max(abs(x['state'][6]-sum(x['state'][35:37])) for x in rows)
    require(max(errs)<1e-4 and branch<1e-5,'native energy and branch balances')
    print('R60 native residual J',max(errs),'branch J',branch,flush=True)
    return max(errs),branch


def r60_local_contract(receipt=None):
    import tempfile
    from scipy.integrate import solve_ivp
    common,ctrl,faults,idle=r60_context();q,v=core.nominal_iss(core.EPOCH);r=core.unit(q);p=core.coupled_parameters()
    night=core.r60_earth_radiation(q,r,core.scale(r,-1.),1361.,p);day=core.r60_earth_radiation(q,r,r,1361.,p)
    require(abs(day['earth_panel_ir_w']-core.R59_PANEL_EMISSIVITY*p['panel_area']*core.R60_EARTH_IR*(core.R/core.norm(q))**2)<1e-8,'uniform disk radial irradiance')
    require(all(v==0 for k,v in night.items() if 'albedo' in k) and day['earth_panel_albedo_w']>0 and all(v>=0 for v in day.values()),'Earth night and day')
    a=core.coupled_preview(core.EPOCH,duration=40.,**common);env=a['environment'];y=a['samples'][0]['state'];c=core.coupled_control(ctrl,40.)
    ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**env,**core.solar_environment_at(core.EPOCH+t,y[:3])},common['angle'],150.,control=c,resource_faults=faults,engineering=idle)[0],(0.,40.),y,method='DOP853',rtol=1e-10,atol=1e-9,max_step=.25)
    require(ref.success);end=a['samples'][-1]['state'];de=abs(end[6]-ref.y[6,-1]);dt=max(abs(end[k]-ref.y[k,-1]) for k in [7,37]+list(range(44,50)));require(de<20 and dt<.01);print('R60 independent DOP853 40 s E J',de,'thermal K',dt,flush=True)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'state.json';req={'mode':'study','op':'session_start','live_equipment':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25}
        z=server.resource_session(req,path);require(z['dimensions']==50 and z['distributed_network']);old=z
        z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision']},path);require(z['observed'][0]['state']==old['observed'][-1]['state'])
        before=path.read_bytes()
        for invalid in ({'mode':'catalog','op':'session_advance','revision':z['revision']},{'mode':'study','op':'session_advance','revision':old['revision']}):
            try:server.resource_session(invalid,path)
            except ValueError:pass
            else:raise AssertionError('unsafe update accepted')
        require(path.read_bytes()==before)
        z=server.resource_session({**req,'op':'session_reset','revision':z['revision'],'live_arm':True},path);old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'arm_target':[.1,-20,0,40,0,-20,0]},path)
        require(z['dimensions']==64 and old['observed'][-1]['state']==z['observed'][0]['state']);
        if receipt is not None:r60_validate_rows(z['observed'],receipt)
        print('R60 50/64D continuation and rejected updates PASS',flush=True)


def r60_qualification():
    def distributed_contract():
        common,ctrl,faults,idle=r60_context();prev=None;rows=[]
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
        for i in range(576):
            res=core.coupled_preview(core.EPOCH+300*i,duration=300.,sample_times=list(range(60,300,60)),resource_checkpoint=prev,**common)
            if prev is not None:require(prev['state']==res['samples'][0]['state'],'R60 checkpoint continuity')
            else:rows.append(res['samples'][0])
            rows.extend({**r,'dt':r['dt']+300*i} for r in res['samples'][1:]);prev={'state':res['samples'][-1]['state'],'environment':res['environment']}
        require(len(rows)==2881 and rows[-1]['dt']==172800.)
        r60_validate_rows(rows,receipt)
        temp=[r['state'][7] for r in rows];viol=sum(not core.R59_CABIN_CONTROL_LOW<=v<=core.R59_CABIN_CONTROL_HIGH for v in temp)
        print('R60 48h sampled cabin min/max K',min(temp),max(temp),'out-of-criterion samples',viol,'final energy J',rows[-1]['state'][6],flush=True)
        r60_local_contract(receipt)
        require(not viol,'Sampled cabin objective not met; do not widen R59 limits')
    check('R60 distributed module/fluids/Earth radiation, native energy and 48h sampled thermal objective',distributed_contract)


def r61_local_contract(receipt=None):
    import tempfile
    from scipy.integrate import solve_ivp
    common,ctrl,faults,idle=r60_context();common['physical_network']=True
    p=core.coupled_parameters();h=core.r61_hydraulics(1.,1.)
    require(h['water_coolant_flow_kg_s']==core.R61_WATER_FLOW and h['ammonia_coolant_flow_kg_s']==core.R61_AMMONIA_FLOW)
    require(h['hydraulic_conductance_w_k'][1]<=min(h['water_capacity_rate_w_k'],h['ammonia_capacity_rate_w_k']))
    for duty in (0.,.25,.5,1.):
        hyd=core.r61_hydraulics(duty,1.)
        require(abs(hyd['water_coolant_head_pa']-40000*duty*duty)<1e-8)
        require(abs(hyd['water_coolant_pump_w']-hyd['water_coolant_head_pa']*hyd['water_coolant_flow_kg_s']/1000/.65)<1e-9)
        require(abs(hyd['ammonia_coolant_pump_w']-hyd['ammonia_coolant_head_pa']*hyd['ammonia_coolant_flow_kg_s']/650/.65)<1e-9)
    # R64 individual pump commands; stopped circuits have no hydraulic work or interloop conductance.
    for w,a in ((0.,1.),(1.,0.),(.25,.75),(1.,1.)):
        hyd=core.r61_hydraulics(1.,1.,w,a)
        require(abs(hyd['water_coolant_flow_kg_s']-w*core.R61_WATER_FLOW)<1e-14 and abs(hyd['ammonia_coolant_flow_kg_s']-a*core.R61_AMMONIA_FLOW)<1e-14)
        if not w or not a:require(hyd['hydraulic_conductance_w_k'][1]==0.)
        require(abs(hyd['water_coolant_head_pa']-40000*w*w)<1e-8 and abs(hyd['ammonia_coolant_head_pa']-40000*a*a)<1e-8)
    cap=p['battery_capacity'];loads=[400.,1500.]
    for remaining in (1,2):
        rates,loss,currents,volts,curtail,bus=core.r61_bus(1000.,loads,[cap/4,cap/4],1,cap,remaining=remaining)
        require(rates[2-remaining]==currents[2-remaining]==0. and bus['battery_'+str(remaining)+'_connected'] and abs(bus['bus_power_residual_w'])<1e-8)
    for gen in (0.,1200.,3500.):
        for e in ([cap/4,cap/4],[cap/2,cap/2],[cap/2,.01*cap]):
            for branches in (1,2):
                rates,loss,currents,volts,curtail,bus=core.r61_bus(gen,loads,e,branches,cap)
                require(abs(gen-sum(loads)-bus['converter_loss_w']-curtail-sum(loss)-sum(rates))<1e-8)
                require(abs(bus['bus_power_residual_w'])<1e-8 and abs(bus['bus_storage_transfer_w'])<=bus['bus_transfer_limit_w'])
                if branches==1:require(rates[0]==currents[0]==0.)
                if gen>sum(loads)/core.R61_CONVERTER_EFF and e==[cap/2,cap/2]:require(rates==[0.,0.])
    # Tangential and radial IR are exact analytic integrals for a uniform sphere.
    q=[core.R+400.,0.,0.];sun=[1.,0.,0.];theta=math.asin(core.R/(core.R+400.));factor=core.R59_PANEL_EMISSIVITY*p['panel_area']*core.R60_EARTH_IR
    ir=core.r61_earth_radiation(q,[0.,1.,0.],sun,1361.,p)['earth_panel_ir_w'];tangent=factor*2/math.pi*(theta-math.sin(theta)*math.cos(theta))
    radial=core.r61_earth_radiation(q,[1.,0.,0.],sun,1361.,p)['earth_panel_ir_w'];require(abs(ir-tangent)<1e-8 and abs(radial-factor*math.sin(theta)**2)<1e-8)
    a=core.coupled_preview(core.EPOCH,duration=40.,**common);env=a['environment'];y=a['samples'][0]['state'];c=core.coupled_control(ctrl,40.)
    ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**env,**core.solar_environment_at(core.EPOCH+t,y[:3])},common['angle'],150.,control=c,resource_faults=faults,engineering=idle)[0],(0.,40.),y,method='DOP853',rtol=1e-10,atol=1e-9,max_step=.25)
    require(ref.success);end=a['samples'][-1]['state'];de=abs(end[6]-ref.y[6,-1]);dt=max(abs(end[k]-ref.y[k,-1]) for k in [7,37]+list(range(44,50)));require(de<20 and dt<.01);print('R61 DOP853 40 s E J',de,'thermal K',dt,flush=True)
    if receipt is not None:r60_validate_rows(a['samples'],receipt)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'state.json';req={'mode':'study','op':'session_start','live_equipment':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25}
        z=server.resource_session(req,path);require(z['dimensions']==50 and z['physical_network']);old=z
        z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision']},path);require(z['observed'][0]['state']==old['observed'][-1]['state'])
        before=path.read_bytes()
        for invalid in ({'mode':'catalog','op':'session_advance','revision':z['revision']},{'mode':'study','op':'session_advance','revision':old['revision']},{'mode':'study','op':'session_advance','revision':z['revision'],'physical_network':False}):
            try:server.resource_session(invalid,path)
            except ValueError:pass
            else:raise AssertionError('unsafe update accepted')
        require(path.read_bytes()==before)
        # Two independent pumps and either branch; retain the exact shared checkpoint.
        for extra in ({'eq_loop_water':0.,'eq_loop_ammonia':1.},{'eq_loop_water':1.,'eq_loop_ammonia':0.},{'eq_loop_water':1.,'eq_loop_ammonia':1.,'eq_battery':.5,'eq_battery_remaining':1},{'eq_battery':.5,'eq_battery_remaining':2}):
            old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'faults':{**z['faults'],**extra}},path);require(z['observed'][0]['state']==old['observed'][-1]['state'])
            if receipt is not None:r60_validate_rows(z['observed'],receipt)
        before=path.read_bytes()
        for bad in ({'eq_loop_water':1.01},{'eq_battery_remaining':3}):
            try:server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'faults':{**z['faults'],**bad}},path)
            except ValueError:pass
            else:raise AssertionError('unsafe actuator command accepted')
        require(path.read_bytes()==before)
        z=server.resource_session({**req,'op':'session_reset','revision':z['revision'],'live_arm':True},path);old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'arm_target':[.1,-20,0,40,0,-20,0]},path)
        require(z['dimensions']==64 and old['observed'][-1]['state']==z['observed'][0]['state']);
        if receipt is not None:r60_validate_rows(z['observed'],receipt)
    print('R61 bus saturation/isolation, hydraulic limits, IR, 50/64D continuation PASS',flush=True)


def r61_qualification():
    receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
    check('R61 hydraulic and feeder contracts, native balance, independent DOP853 and session continuation',lambda:r61_local_contract(receipt))
    rows=[]
    def long_network():
        common,ctrl,faults,idle=r60_context();common['physical_network']=True;prev=None
        for i in range(576):
            res=core.coupled_preview(core.EPOCH+300*i,duration=300.,sample_times=list(range(60,300,60)),resource_checkpoint=prev,**common)
            if prev is not None:require(prev['state']==res['samples'][0]['state'],'R61 checkpoint continuity')
            else:rows.append(res['samples'][0])
            rows.extend({**r,'dt':r['dt']+300*i} for r in res['samples'][1:]);prev={'state':res['samples'][-1]['state'],'environment':res['environment']}
        require(len(rows)==2881 and rows[-1]['dt']==172800.)
        r60_validate_rows(rows,receipt)
        require(max(abs(x['observations']['bus_power_residual_w']) for x in rows)<1e-8)
    check('R61 48h continuous coupled network and native energy',long_network)
    def operating_domain():
        require(len(rows)==2881,'48h trajectory not completed')
        temp=[r['state'][7] for r in rows];viol=sum(not core.R59_CABIN_CONTROL_LOW<=v<=core.R59_CABIN_CONTROL_HIGH for v in temp)
        print('R61 48h sampled cabin min/max K',min(temp),max(temp),'out-of-criterion samples',viol,'final energy J',rows[-1]['state'][6],flush=True)
        require(not viol,'Sampled cabin objective not met; do not widen R59 limits')
    check('R61 48h sampled cabin acceptance',operating_domain)


def r65_local_contract(receipt):
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'state.json'
        req={'mode':'study','op':'session_start','live_equipment':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25}
        z=server.resource_session(req,path)
        def advance(**kw):
            nonlocal z
            old=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],**kw},path)
            require(z['observed'][0]['state']==old['observed'][-1]['state'],'checkpoint continuity')
            r60_validate_rows(z['observed'],receipt)
            return z['observed'][-1]['observations']
        def control(**kw):return advance(faults={**z['faults'],**kw})
        o=control(f_electro=-.001);require(o['electro_rate']==0 and z['alarms']['oga']['active'])
        t=z['elapsed'];z=server.resource_session({'mode':'study','op':'session_ack','revision':z['revision'],'alarm':'oga'},path)
        require(z['elapsed']==t and z['alarms']['oga']['acknowledged'] and z['alarms']['oga']['active'])
        require(server.resource_session({'mode':'study','op':'session_load'},path)['alarms']['oga']['acknowledged'])
        for op in server.WORKSHOP_MAINTENANCE[:-1]:advance(maintenance={'device':'oga','op':op})
        before=path.read_bytes()
        try:advance(maintenance={'device':'oga','op':'verify'})
        except ValueError:pass
        else:raise AssertionError('false repair accepted')
        require(path.read_bytes()==before and z['maintenance']['oga']==6)
        advance(cancel_maintenance='oga');control(f_electro=0.)
        for op in server.WORKSHOP_MAINTENANCE:advance(maintenance={'device':'oga','op':op})
        require(z['maintenance_evidence']['oga']['sample_count']==11 and z['maintenance']['oga']==7 and not z['alarms']['oga']['active'])
        control(f_electro=-.001);require(z['alarms']['oga']['active'] and not z['alarms']['oga']['acknowledged'] and 'oga' not in z['maintenance_evidence'])
        control(f_electro=0.)
        o=control(eq_power_isolated=1);require(o['bus_zvezda_voltage_v']==o['bus_destiny_voltage_v']==o['electro_rate']==o['fan']==0. and o['o2_rate']<0.)
        require(z['observed'][0]['state'][6]==z['observed'][-1]['state'][6]);require(z['alarms']['power_loss']['active'])
        o=control(eq_power_isolated=0);require(o['electro_rate']==.001 and not z['alarms']['power_loss']['active'])
        o=control(eq_zvezda_connected=0);require(o['bus_zvezda_voltage_v']==0 and o['bus_destiny_voltage_v']==120 and o['electro_rate']==.001)
        o=control(eq_zvezda_connected=1,eq_destiny_connected=0);require(o['bus_zvezda_voltage_v']==28 and o['bus_destiny_voltage_v']==o['electro_rate']==0.)
        o=control(eq_destiny_connected=1,eq_solar_connected=0);require(not o['solar_connected'])
        o=control(eq_solar_connected=1,eq_water_valve=0.,eq_water_bypass=1.);require(o['water_coolant_flow_kg_s']==0 and o['water_hydraulic_network']['bypass']>0 and o['hydraulic_conductance_w_k'][1]==0)
        o=control(eq_water_valve=1.,eq_water_bypass=0.,eq_loop_water=0.,eq_water_reserve=1.);require(o['water_hydraulic_network']['reserve']>0 and o['water_hydraulic_network']['primary']==0 and o['water_coolant_flow_kg_s']>0)
        o=control(eq_loop_water=1.,eq_water_reserve=0.,eq_thermal_priority=1);require(o['thermal_priority_enabled'])
    print('R65 maintenance/FDIR, blackout, independent feeders, bypass and reserve: PASS_SCOPED',flush=True)


def r65_qualification():
    receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
    check('R61 prior local contract on R65',lambda:r61_local_contract(receipt))
    check('R65 switched system and verified maintenance',lambda:r65_local_contract(receipt))
    def long_network():
        common,*_=r60_context();common['physical_network']=True;common['fault_plan']=[(0.,{**common['fault_plan'][0][1],'eq_thermal_priority':1})];prev=None;rows=[]
        for i in range(576):
            res=core.coupled_preview(core.EPOCH+300*i,duration=300.,sample_times=list(range(60,300,60)),resource_checkpoint=prev,**common)
            if prev is not None:require(prev['state']==res['samples'][0]['state'],'checkpoint continuity')
            else:rows.append(res['samples'][0])
            rows.extend({**r,'dt':r['dt']+300*i} for r in res['samples'][1:]);prev={'state':res['samples'][-1]['state'],'environment':res['environment']}
        require(len(rows)==2881 and rows[-1]['dt']==172800.)
        r60_validate_rows(rows,receipt);require(max(abs(x['observations']['bus_power_residual_w']) for x in rows)<1e-8)
        temp=[r['state'][7] for r in rows];viol=sum(not core.R59_CABIN_CONTROL_LOW<=v<=core.R59_CABIN_CONTROL_HIGH for v in temp)
        print('R65 reference 48h min/max K',min(temp),max(temp),'violations',viol,'final O2/water mol',rows[-1]['state'][22],rows[-1]['state'][25],flush=True)
        require(not viol,'Sampled reference temperature criterion; not universal invariance')
    check('R65 48h reference thermal policy with native energy (sampled)',long_network)


def r66_live_qualification():
    """One read-only observation integration contract; all samples synthetic."""
    import tempfile
    from datetime import datetime,timezone
    def contract():
        saved=(server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,dict(server.LIVE_RX),dict(server.LIVE_LINK))
        try:
            with tempfile.TemporaryDirectory() as td:
                server.LIVE_HISTORY_PATH=Path(td)/'history.sqlite3';server.LIVE_RX.clear();server.LIVE_HISTORY_LAST_PRUNE=0;server.LIVE_GENERATION=1;server.LIVE_LINK['status']='CONNECTED:WS-STREAMING'
                dt=datetime(2026,12,13,11,0,0,tzinfo=timezone.utc);t=dt.timestamp();base=datetime(2026,1,1,tzinfo=timezone.utc).timestamp()-86400
                def send(k,v,ts=t,snap=False,rx=t,**kw):
                    kw.setdefault('status','24');server.live_receive(k,v,str((ts-base)/3600),snap,received=rx,**kw)
                def row(k):return next(x for x in server.live_snapshot(t)['channels'] if x['id']==k)
                require(len(server.LIVE_PUIS)==102 and row('USLAB000059')['quality']=='NO_DATA')
                send('TIME_000002','2026',snap=True);send('TIME_000001','raw clock',status='24',calibrated='347/11:00:00')
                require(server.live_snapshot(t)['clock_aligned'])
                send('USLAB000059','22.4',calibrated='22.5');require(row('USLAB000059')['numeric']==22.5 and row('USLAB000059')['quality']=='SOURCE_CLOCK_ALIGNED')
                send('USLAB000058','760',ts=t-200);require(row('USLAB000058')['quality']=='STALE_SOURCE');send('USLAB000055','3',snap=True);require(row('USLAB000055')['quality']=='SNAPSHOT')
                for i,v in enumerate([1.,0.,0.,0.],18):send(f'USLAB0000{i}',str(v))
                require(server.live_snapshot(t)['attitude']['status']=='COHERENT_UNREGISTERED');send('USLAB000021','1');require(server.live_snapshot(t)['attitude']['status']=='UNAVAILABLE_OR_INVALID');send('USLAB000021','0',ts=t-2);require(server.live_snapshot(t)['attitude']['status']=='UNAVAILABLE_OR_INVALID')
                send('USLAB000059','22.4',calibrated='22.5');require(len(server.live_history('USLAB000059',t-1,t+1)['rows'])==1);send('USLAB000059','23');require(len(server.live_history('USLAB000059',t-1,t+1)['rows'])==2)
                require(server.live_orbit_comparison(server.live_snapshot(t))['status']=='OPEN_NO_COHERENT_VECTOR')
                for i,v in enumerate([6800,0,0],32):send(f'USLAB0000{i}',str(v))
                send('USLAB000102','347');require(server.live_orbit_comparison(server.live_snapshot(t))['status']=='OPEN_STATE_TIME_TAG')
                # Supplied SGP4 data; fixture vectors are not observations of ISS.
                try:
                    cat=core.load_gp();v,_=core.gp_propagate(cat[25544][1],t)
                except (ImportError,ValueError,OSError) as e:print('R66 positive SGP4 control BLOCKED:',str(e))
                else:
                    for i,x in enumerate(v,32):send(f'USLAB0000{i}',str(x))
                    send('USLAB000102',dt.isoformat());z=server.live_orbit_comparison(server.live_snapshot(t));require(z['status']=='ESTIMATE_COMPARISON_ONLY' and abs(z['radial_difference_km'])<1e-10)
                server.LIVE_LINK['status']='DISCONNECTED';require(row('USLAB000059')['quality']=='LINK_LOST' and not server.live_snapshot(t)['clock_aligned']);server.LIVE_LINK['status']='CONNECTED:WS-STREAMING';server.LIVE_GENERATION+=1;require(row('USLAB000059')['quality']=='LINK_LOST')
                server.LIVE_RX.clear();require(row('USLAB000059')['quality']=='NO_DATA' and len(server.live_history('USLAB000059',t-1,t+1)['rows'])==2)
                http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start()
                try:
                    for ep in ['/api/live/iss','/api/live/comparison',f'/api/live/history?id=USLAB000059&start={t-1}&stop={t+1}']:
                        with urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}'+ep,timeout=3) as r:require(r.status==200);json.load(r)
                finally:http.shutdown();http.server_close()
        finally:
            server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,rx,link=saved;server.LIVE_RX.clear();server.LIVE_RX.update(rx);server.LIVE_LINK.clear();server.LIVE_LINK.update(link)
    check('R66 observation clock, quality, coherence, archive, replay, comparison gates and HTTP',contract)
    def native():
        r=core.atlas_execute(core.EPOCH,'engineering_research',{'live_observation':True,'action_budget':8,'monomial_budget':150})
        require(r['seal']['signature_valid'] and r['seal']['controlled_contents_valid'])
        require(any(x['expression']=='x**2 + y**2 + z**2' and x['formal_check']['verified'] for x in r['results'][0]['arbitrary_input_invariants']),'native radius invariant not found')
    check('R66 native Atlas rotation-only mathematical qualification',native)

def live_upstream_probe(seconds):
    """Explicit, finite upstream acquisition. No synthetic data and no runtime archive pollution."""
    import tempfile,time
    if not 5<=seconds<=600:raise ValueError('Live probe duration 5..600 seconds')
    with tempfile.TemporaryDirectory() as td:
        server.LIVE_HISTORY_PATH=Path(td)/'probe.sqlite3'
        worker=threading.Thread(target=server.live_start,daemon=True);worker.start()
        stop=time.monotonic()+seconds
        while time.monotonic()<stop:
            time.sleep(.5)
            if server.LIVE_LINK['status'] in ('SDK_MISSING','ERROR'):break
        if server.LIVE_DIAGNOSTIC_THREAD:server.LIVE_DIAGNOSTIC_THREAD.join(timeout=3)
        report=server.live_channel_audit();report['qualification']='PARTIAL_UPSTREAM_ALIGNED' if report['payload_current_math_channels'] else 'RECEIVED_NUMERIC_UNQUALIFIED' if report['payload_non_snapshot_channels'] else 'SNAPSHOT_NUMERIC_ONLY' if report['payload_numeric_channels'] else 'BLOCKED_OR_NO_NUMERIC_VALUES';report['requested_seconds']=seconds
        report['orbit_comparison']=server.live_orbit_comparison();report['vector_comparison']=server.live_vector_comparison()
        if server.LIVE_CLIENT is not None:server.LIVE_CLIENT.disconnect()
        print(json.dumps(report,ensure_ascii=False,indent=2));return 0 if report['payload_current_math_channels'] else 3 if report['payload_non_snapshot_channels'] else 4 if report['payload_numeric_channels'] else 2

def r67_live_qualification(native=True):
    """Existing receiver/API/asset integration; synthetic controls, never upstream data."""
    import tempfile,time
    from datetime import datetime,timezone
    def contract():
        saved=(server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,dict(server.LIVE_RX),dict(server.LIVE_LINK),dict(server.LIVE_STATS))
        try:
            with tempfile.TemporaryDirectory() as td:
                server.LIVE_HISTORY_PATH=Path(td)/'history.sqlite3';server.LIVE_RX.clear();server.LIVE_STATS.clear();server.LIVE_HISTORY_LAST_PRUNE=0;server.LIVE_LINK['status']='NOT_STARTED'
                t=float(int(time.time())-600);dt=datetime.fromtimestamp(t,timezone.utc);base=datetime(dt.year,1,1,tzinfo=timezone.utc).timestamp()-86400
                server.live_set_link('CONNECTED:WS-STREAMING',t-1)
                def send(k,v,ts=t,rx=t,**kw):
                    kw.setdefault('status','24');server.live_receive(k,v,str((ts-base)/3600),received=rx,**kw)
                send('TIME_000002',str(dt.year),snapshot=True);send('TIME_000001',dt.strftime('%j/%H:%M:%S'),status='24')
                require(server.live_snapshot(t)['clock_aligned'])
                send('USLAB000059','22.5');send('USLAB000058','760');send('USLAB000059','23.5',ts=t+1,rx=t+1)
                def frame(at,key):return next(r for r in server.live_frame(at)['channels'] if r['id']==key)
                require(frame(t,'USLAB000059')['numeric']==22.5 and frame(t+1,'USLAB000059')['numeric']==23.5)
                require(frame(t-1,'USLAB000059')['quality']=='REPLAY_NO_DATA')
                # Preserve raw evidence but do not grant earlier connection data current validity.
                server.live_set_link('DISCONNECTED',t+2);require(frame(t+2,'USLAB000059')['quality']=='REPLAY_LINK_LOST')
                server.live_set_link('CONNECTED:WS-STREAMING',t+3);require(frame(t+3,'USLAB000059')['quality']=='REPLAY_OTHER_CONNECTION')
                # Reconnect with a new common epoch. Use a nonzero yaw to distinguish conventions.
                t+=4;dt=datetime.fromtimestamp(t,timezone.utc)
                send('TIME_000002',str(dt.year),ts=t,rx=t,snapshot=True);send('TIME_000001',dt.strftime('%j/%H:%M:%S'),ts=t,rx=t,status='24')
                def event(k,v):send(k,v,ts=t,rx=t)
                from math import sin,cos,radians
                # Independent matrix/quaternion fixture: simple 30 degree rotation about Z.
                for i,x in enumerate([cos(radians(15)),0.,0.,sin(radians(15))],18):event(f'USLAB0000{i}',str(x))
                for k,v in [('USLAB000YAW','30'),('USLAB000PIT','0'),('USLAB000ROL','0'),('USLAB000017','LVLH')]:event(k,v)
                a=server.live_snapshot(t)['geometry_attitude'];require(a['status']=='YPR_CROSSCHECK_PREVIEW' and a['minimum_error_deg']<1e-5 and 'scalar_first' in a['matching_conventions'],repr(a))
                event('USLAB000YAW','100');require(server.live_snapshot(t)['geometry_attitude']['status']=='OPEN_ATTITUDE_DISAGREEMENT');event('USLAB000YAW','30');event('USLAB000017','UNKNOWN');require(server.live_snapshot(t)['geometry_attitude']['status']=='OPEN_ATTITUDE_REFERENCE')
                g=server.live_geometry_registration();require(g['directions_ok'] and g['nodes']==132 and len(g['joints'])==19 and all(x['status'].startswith('OPEN') for x in g['joints']))
                cols=g['body_to_gltf_columns'];require(core.cross(cols[0],cols[1])==cols[2]);require(all(core.dot(x,y)==(1 if i==j else 0) for i,x in enumerate(cols) for j,y in enumerate(cols)))
                for i,x in enumerate([6800,0,0,0,7700,0],32):event(f'USLAB0000{i}',str(x))
                event('USLAB000102',dt.isoformat());z=server.live_snapshot(t)
                require(server.live_vector_comparison(z,raw=b'bad')['status']=='OPEN_OEM')
                iso=dt.strftime('%Y-%m-%dT%H:%M:%S');raw=('CCSDS_OEM_VERS = 2.0\nCREATION_DATE = '+iso+'\nORIGINATOR = NASA/JSC/TOPO\nMETA_START\nOBJECT_NAME = ISS\nOBJECT_ID = 1998-067A\nCENTER_NAME = EARTH\nREF_FRAME = EME2000\nTIME_SYSTEM = UTC\nSTART_TIME = '+iso+'\nSTOP_TIME = '+iso+'\nMETA_STOP\n'+iso+' 6799 2 0 0 7.699 0\n').encode()
                r=server.live_vector_comparison(z,raw);require(r['status']=='SAME_NOMINAL_FRAME_ESTIMATES' and r['delta_r_km']==[1,-2,0] and abs(r['velocity_norm_km_s']-.001)<1e-12,repr(r))
                event('USLAB000102',datetime.fromtimestamp(t+1,timezone.utc).isoformat());require(server.live_vector_comparison(server.live_snapshot(t),raw)['status']=='OPEN_NO_COMMON_OEM_EPOCH')
                require(len(server.live_channel_audit()['channels'])==102 and server.LIVE_STATS['USLAB000059']['updates']==2)
                http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start()
                try:
                    for ep in ['/api/live/iss','/api/live/geometry','/api/live/vector','/api/live/qualification',f'/api/live/frame?t={t}']:
                        with urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}'+ep,timeout=8) as response:require(response.status==200);json.load(response)
                finally:http.shutdown();http.server_close()
        finally:
            server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,rx,link,stats=saved;server.LIVE_RX.clear();server.LIVE_RX.update(rx);server.LIVE_LINK.clear();server.LIVE_LINK.update(link);server.LIVE_STATS.clear();server.LIVE_STATS.update(stats)
    check('R67 causal archive, reconnect, geometry landmarks, attitude crosscheck, six-vector and HTTP',contract)
    if native:
        def native_pair():
            r=core.atlas_execute(core.EPOCH,'engineering_research',{'live_pair_geometry':True,'action_budget':8,'monomial_budget':150})
            require(r['seal']['signature_valid'] and r['seal']['controlled_contents_valid']);require(any(x['expression']=='a*x + b*y + c*z' and x['formal_check']['verified'] for x in r['results'][0]['arbitrary_input_invariants']),'native paired inner product not found');print('R67 native paired invariants',json.dumps(r['results'][0].get('arbitrary_input_invariants'),ensure_ascii=False),flush=True)
        check('R67 native paired-vector research receipt (not universal law)',native_pair)

def r69_live_qualification():
    """One observation/transport/archive contract; fixtures are not actual ISS measurements."""
    import tempfile,time
    from datetime import datetime,timezone
    def contract():
        saved=(server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,dict(server.LIVE_RX),dict(server.LIVE_LINK),dict(server.LIVE_STATS))
        try:
            with tempfile.TemporaryDirectory() as td:
                server.LIVE_HISTORY_PATH=Path(td)/'history.sqlite3';server.LIVE_RX.clear();server.LIVE_STATS.clear();server.LIVE_HISTORY_LAST_PRUNE=0;server.LIVE_LINK['status']='NOT_STARTED';server.LIVE_STOP.clear();server.live_archive_start()
                t=float(int(time.time()));dt=datetime.fromtimestamp(t,timezone.utc);base=datetime(dt.year,1,1,tzinfo=timezone.utc).timestamp()-86400
                def send(k,v,**kw):server.live_receive(k,v,str((t-base)/3600),received=t,**kw)
                def row(k):return next(r for r in server.live_snapshot(t)['channels'] if r['id']==k)
                k='USLAB000059';server.live_set_link('CONNECTED:HTTP-STREAMING',t)
                send(k,None,calibrated='22.5',status='24');require(row(k)['numeric']==22.5 and row(k)['quality']=='RECEIVED_UNVERIFIED_TIME' and not row(k)['usable_for_math'])
                send('TIME_000002',str(dt.year),snapshot=True,status='24');send('TIME_000001',dt.strftime('%j/%H:%M:%S'),status='24');require(server.live_snapshot(t)['clock_aligned'])
                send(k,'22.5',status='0');require(row(k)['timing_quality']=='SOURCE_CLOCK_ALIGNED' and row(k)['quality']=='STATUS_UNQUALIFIED' and not row(k)['usable_for_math'])
                send(k,'22.5');require(row(k)['quality']=='STATUS_UNKNOWN' and not row(k)['usable_for_math'])
                send(k,'22.5',status='24');require(row(k)['usable_for_math'])
                proof=server.live_channel_audit();require(proof['numeric_channels']==2 and proof['non_snapshot_numeric_channels']==1 and proof['current_math_channels']==1,repr(proof))
                require(proof['payload_numeric_channels']==proof['payload_non_snapshot_channels']==proof['payload_current_math_channels']==1)
                require(next(x for x in proof['instrument_coverage'] if x['id']==k)['current_math'])
                require(proof['group_coverage']['СЖО']['current_math']==1)
                send(k,None,status='24');require(row(k)['numeric'] is None and row(k)['display_numeric']==22.5 and row(k)['quality']=='LAST_KNOWN_NO_VALUE' and not row(k)['usable_for_math'])
                send(k,'NOT_NUMERIC',status='24');require(row(k)['numeric'] is None and row(k)['display_numeric']==22.5 and not row(k)['usable_for_math'])
                send(k,None,calibrated='23.5',status='24');server.live_set_link('DISCONNECTED',t);require(row(k)['numeric']==23.5 and row(k)['quality']=='LINK_LOST' and not row(k)['usable_for_math'])
                server.live_set_link('CONNECTED:WS-STREAMING',t);require(row(k)['quality']=='LINK_LOST')
                server.LIVE_ARCHIVE_QUEUE.join();require(server.LIVE_ARCHIVE_DROPPED==0 and len(server.live_history(k,t-1,t+1)['rows'])==7)
                server.LIVE_RX.clear();server.live_restore_last();require(row(k)['quality']=='LINK_LOST' and row(k)['numeric']==23.5)
                server._live_invalidate_channel(k,'qualification reset');server.LIVE_ARCHIVE_QUEUE.join();require(next(x for x in server.live_frame(time.time())['channels'] if x['id']==k)['quality']=='REPLAY_SUBSCRIPTION_RESET')
                http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start()
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}/api/live/iss',timeout=5) as r:
                        j=json.load(r);require(next(x for x in j['channels'] if x['id']==k)['numeric']==23.5 and 'diagnostics' in j and 'archive_queue' in j)
                finally:http.shutdown();http.server_close()
                server.LIVE_STOP.set();server.LIVE_ARCHIVE_THREAD.join(timeout=5);require(not server.LIVE_ARCHIVE_THREAD.is_alive())
        finally:
            server.LIVE_STOP.set()
            if server.LIVE_ARCHIVE_THREAD:server.LIVE_ARCHIVE_THREAD.join(timeout=5)
            server.LIVE_ARCHIVE_ASYNC=False;server.LIVE_STOP.clear();server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,rx,link,stats=saved;server.LIVE_RX.clear();server.LIVE_RX.update(rx);server.LIVE_LINK.clear();server.LIVE_LINK.update(link);server.LIVE_STATS.clear();server.LIVE_STATS.update(stats)
    check('R70/R69 calibrated-only, numeric evidence, last known, queue, restart and HTTP',contract)
    def transport_contract():
        import types,os
        from unittest.mock import patch
        saved=(server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,server.LIVE_CLIENT,server.LIVE_DIAGNOSTIC_THREAD,dict(server.LIVE_RX),dict(server.LIVE_LINK),dict(server.LIVE_STATS),dict(server.LIVE_SUBSCRIPTIONS),dict(server.LIVE_DIAGNOSTICS))
        # Fixture implements only the documented SDK callback surface. No network, no substitute receiver.
        class Subscription:
            def __init__(self,mode,items,fields):self.key=items[0];self.fields=fields
            def setRequestedSnapshot(self,v):pass
            def setRequestedMaxFrequency(self,v):pass
            def addListener(self,v):self.listener=v
        class Client:
            def __init__(self,url,adapter):
                require((url,adapter)==('https://push.lightstreamer.com','ISSLIVE'));self.subs={};self.connectionOptions=types.SimpleNamespace(setForcedTransport=lambda _:None)
            def addListener(self,v):self.listener=v
            def subscribe(self,s):self.subs[s.key]=s
            def unsubscribe(self,s):self.subs.pop(s.key,None)
            def connect(self):self.listener.onStatusChange('CONNECTED:HTTP-STREAMING')
            def disconnect(self):self.listener.onStatusChange('DISCONNECTED')
        class Update:
            def __init__(self,k,value,snap):self.k=k;self.value=value;self.snap=snap
            def getItemName(self):return self.k
            def getValue(self,k):return {'Value':self.value,'TimeStamp':'0'}.get(k)
            def isSnapshot(self):return self.snap
        module=types.ModuleType('lightstreamer.client');module.LightstreamerClient=Client;module.Subscription=Subscription;module.ClientListener=object;module.SubscriptionListener=object
        try:
            with tempfile.TemporaryDirectory() as td,patch.dict(sys.modules,{'lightstreamer':types.ModuleType('lightstreamer'),'lightstreamer.client':module}),patch.object(server,'live_network_diagnostics',lambda:None),patch.dict(os.environ,{'RSO_LIVE_TRANSPORT':'AUTO'}):
                server.LIVE_HISTORY_PATH=Path(td)/'transport.sqlite3';server.LIVE_HISTORY_LAST_PRUNE=0;server.LIVE_RX.clear();server.LIVE_STATS.clear();server.LIVE_SUBSCRIPTIONS.clear();server.LIVE_DIAGNOSTICS.clear();server.LIVE_LINK['status']='NOT_STARTED';server.live_start()
                c=server.LIVE_CLIENT;require(len(c.subs)==len(server.LIVE_PUIS)==102)
                k='USLAB000059';old=c.subs[k].listener;old.onSubscriptionError(23,'fixture schema');middle=c.subs[k].listener;require(len(middle.fields)==4)
                middle.onSubscriptionError(22,'fixture schema');new=c.subs[k].listener;require(new.fields==['TimeStamp','Value'] and len(server.LIVE_SUBSCRIPTIONS[k]['attempts'])==3)
                old.onItemUpdate(Update(k,'99',False));require(k not in server.LIVE_RX)
                new.onSubscription();new.onItemUpdate(Update(k,'22.5',True));a=server.live_channel_audit();require(a['payload_numeric_channels']==1 and a['payload_non_snapshot_channels']==a['payload_current_math_channels']==0)
                new.onItemUpdate(Update(k,'22.6',False));a=server.live_channel_audit();require(a['payload_non_snapshot_channels']==1 and a['payload_current_math_channels']==0)
                new.onItemUpdate(Update('USLAB000058','760',False));require('USLAB000058' not in server.LIVE_RX and server.LIVE_SUBSCRIPTIONS[k]['callback_errors']==1)
                new.onItemUpdate(Update(k,'22.7',False));require(server.LIVE_RX[k]['value']=='22.7')
                new.onSubscriptionError(23,'fixture minimum rejected');require(c.subs[k].listener is new and server.LIVE_SUBSCRIPTIONS[k]['status']=='REJECTED')
                require(len(server.LIVE_SUBSCRIPTIONS[k]['attempts'])==3)
                c.disconnect()
        finally:
            server.LIVE_HISTORY_PATH,server.LIVE_HISTORY_LAST_PRUNE,server.LIVE_HISTORY_ERROR,server.LIVE_GENERATION,server.LIVE_CLIENT,server.LIVE_DIAGNOSTIC_THREAD,rx,link,stats,subs,diag=saved
            for dest,src in ((server.LIVE_RX,rx),(server.LIVE_LINK,link),(server.LIVE_STATS,stats),(server.LIVE_SUBSCRIPTIONS,subs),(server.LIVE_DIAGNOSTICS,diag)):dest.clear();dest.update(src)
    check('R70 SDK callback contract: schema descent, identity, snapshots and bounded rejection (fixture)',transport_contract)
    r67_live_qualification(native=False)

def r53_interior_geometry():
    def source_contract():
        import numpy as np
        from PIL import Image
        import io
        from prepare_geometry import glb_read,glb_view,glb_accessor,glb_triangle_count,interior_registration,equipment_part_bindings,R53_SOURCE_SHA
        source=ROOT/'sources/ISS_INTERIOR_SOURCE.glb';display=ROOT/'web/assets/iss_interior_r53.glb'
        require(hashlib.sha256(source.read_bytes()).hexdigest()==R53_SOURCE_SHA,'original source changed')
        a,b=glb_read(source);c,d=glb_read(display);info=c['asset']['extras']['rsoInterior'];meta=json.loads((ROOT/'web/assets/iss.json').read_text())['interiorScan'];require(meta['display_sha256']==hashlib.sha256(display.read_bytes()).hexdigest());require(info['mode'] in ('RAW_SUBSET','FULL_DECODED'))
        require(len(a['meshes'])==len(c['meshes'])==8);raw=0;verts=0;compressed=0;tri=0
        for tex in c['textures']:
            idx=tex.get('extensions',{}).get('EXT_texture_webp',{}).get('source')
            if idx is not None:
                require('source' not in tex and c['images'][idx]['mimeType']=='image/webp','WebP-only texture extension')
                require('EXT_texture_webp' in c.get('extensionsUsed',[]) and 'EXT_texture_webp' in c.get('extensionsRequired',[]))
            else:require(c['images'][tex['source']]['mimeType'] in ('image/png','image/jpeg'),'core glTF texture')
        manifest=json.loads((ROOT/'docs/ASSET_MANIFEST.json').read_text());entry=next(x for x in manifest if x.get('id')=='iss_interior_r53_display');require(entry['sha256']==meta['display_sha256'] and entry['bytes']==display.stat().st_size,'asset manifest')
        for m,n in zip(a['meshes'],c['meshes']):
            orig=[q for q in m['primitives'] if not q.get('extensions',{}).get('KHR_draco_mesh_compression')];comp=[q for q in m['primitives'] if q.get('extensions',{}).get('KHR_draco_mesh_compression')];compressed+=sum(a['accessors'][q['indices']]['count']//3 for q in comp)
            restored=[n['primitives'][i] for i,q in enumerate(m['primitives']) if q in orig] if info['mode']=='FULL_DECODED' else n['primitives'];require(len(orig)==len(restored)==1)
            for x,y in zip(orig,restored):
                require(x.get('mode',4)==y.get('mode',4) and x.get('material')==y.get('material'));require(set(x['attributes'])==set(y['attributes']))
                for k,v in x['attributes'].items():require(np.array_equal(glb_accessor(a,b,v),glb_accessor(c,d,y['attributes'][k])),k)
                ix=glb_accessor(a,b,x['indices']);require(np.array_equal(ix,glb_accessor(c,d,y['indices'])));raw+=glb_triangle_count(ix,x.get('mode',4));verts+=a['accessors'][x['attributes']['POSITION']]['count']
            for q in n['primitives']:
                ix=glb_accessor(c,d,q['indices']);pos=glb_accessor(c,d,q['attributes']['POSITION']);require(ix.min()>=0 and ix.max()<len(pos) and np.isfinite(pos).all());tri+=glb_triangle_count(ix,q.get('mode',4))
        require((raw,verts,compressed)==(225068,233330,35004));require(tri==info['raw_triangles']+info['decoded_triangles']);require(a['nodes']==c['nodes'] and a['materials']==c['materials'])
        for x,y,z in zip(a['images'],c['images'],info['images']):
            p=glb_view(a,b,x['bufferView']);q=glb_view(c,d,y['bufferView']);require(hashlib.sha256(p).hexdigest()==z['source_sha256']);require(hashlib.sha256(q).hexdigest()==z['display_sha256']);require(Image.open(io.BytesIO(p)).size==(8192,8192));require(list(Image.open(io.BytesIO(q)).size)==z['display_px'])
        r=interior_registration(a,b);require(r['status']=='HYPOTHESIS_ONLY_NOT_METROLOGY');R=np.array(r['rotation_row_major']);require(np.allclose(R@R.T,np.eye(3)) and np.linalg.det(R)>0);require(abs(r['rms_m']-info['registration']['rms_m'])<1e-10 and abs(r['heldout_max_m']-info['registration']['heldout_max_m'])<1e-10)
        saved=json.loads((ROOT/'web/assets/iss.json').read_text())['equipmentBindings'];require(saved==equipment_part_bindings(),'R62 geometry anchors source replay');require(saved['status']=='MODEL_PART_ANCHOR_ONLY');print('R62 geometry part anchors',list(saved['bindings']))
        print('R53 source raw',raw,'vertices',verts,'declared Draco',compressed,'mode',info['mode'],'candidate RMS m',r['rms_m'],'heldout max m',r['heldout_max_m'])
    check('R53 source provenance, exact raw attributes/UV, original textures, topology and candidate registration',source_contract)

def r71_architecture():
    """One ownership/dispatch qualification; reuse all live contracts, no synthetic laws."""
    import os,subprocess,tempfile
    from unittest.mock import patch
    def ownership_contract():
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);code="import core,sys;\nwith core.runtime_lease(sys.argv[1],'test'): pass"
            with core.runtime_lease(path,'test'):
                x=subprocess.run([sys.executable,'-c',code,td],capture_output=True,text=True,timeout=10)
                require(x.returncode!=0 and 'владелец уже активен' in x.stderr)
                env={**os.environ,'PHI_STATE_DIR':td}
                x=subprocess.run([sys.executable,'-I','-B',str(ROOT/'core.py'),'--atlas-worker',str(ROOT.parent/'atlas')],input='{}',capture_output=True,text=True,env=env,timeout=10)
                require(x.returncode!=0 and 'владелец уже активен' in x.stderr)
            x=subprocess.run([sys.executable,'-c',code,td],capture_output=True,text=True,timeout=10);require(x.returncode==0,x.stderr)
            with patch.object(server,'RESOURCE_STATE',path/'resource.json'),patch.object(server,'SPATIAL_STATE',path/'spatial.json'):
                http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=http.serve_forever,daemon=True).start()
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}/api/runtime/ownership',timeout=5) as r:z=json.load(r)
                    require(z['domains']['resource']['status']==z['domains']['spatial']['status']=='EMPTY' and z['domains']['docking']['owner']=='server.resource_session → core.coupled_preview')
                    require(not (path/'resource.json').exists() and not (path/'spatial.json').exists())
                finally:http.shutdown();http.server_close()
        with patch.dict(server.LIVE_SUBSCRIPTIONS,{'USLAB000059':{'attempts':[{'schema':['Value']}]}}):
            snapshot=server.live_snapshot();snapshot['subscriptions']['USLAB000059']['attempts'][0]['schema'].append('mutated')
            require(server.LIVE_SUBSCRIPTIONS['USLAB000059']['attempts'][0]['schema']==['Value'])
    check('R71 process ownership, child Atlas gate, read-only API and detached snapshot',ownership_contract)
    r69_live_qualification();r67_live_qualification()
    def replay_contract():
        require(core.traffic_certificate()['status']=='PASS_TRAFFIC_KINEMATIC_REPLAY')
        require(core.traffic_continuous_certificate()['status']=='PASS_NATIVE_CUBIC_CONTROLS')
        require(core.traffic_rank(['1','2'])['status']=='PASS_FINITE_GEOMETRY_RANK')
        require(core.workspace_certificate()['status']=='PASS_WORKSPACE_REPLAY')
    check('R71 all four retained native replay/ranking routes through shared dispatcher',replay_contract)
    def physical_contract():
        receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
        r61_local_contract(receipt);r65_local_contract(receipt)
    check('R71 retained R61/R65 local physical contracts',physical_contract)

def r72_coupling():
    """One persistent 64D plant, zero-duration events, native balances, independent integrator.
    No browser docking acquisition or external flight telemetry implied."""
    def contract():
        import tempfile,numpy as np,sympy as sp
        from scipy.integrate import solve_ivp
        energy=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
        hybrid=core.atlas_execute(core.EPOCH,'engineering_research',{'hybrid_contact':True,'action_budget':3,'monomial_budget':90})
        material=core.atlas_execute(core.EPOCH,'engineering_research',{'material_switching':True,'action_budget':3,'monomial_budget':90})
        laws={z['id']:z['arbitrary_input_invariants'] for z in hybrid['results']+material['results']};require(all(laws.values()))
        def native(field,x,y):
            errors=[]
            for pr in laws[field]:
                require(pr['formal_check']['verified']);expr=sp.sympify(pr['expression']);a=sorted(expr.free_symbols,key=str);f=sp.lambdify(a,expr,modules='numpy')
                errors.append(float(np.max(np.abs(f(*(x[str(k)] for k in a))-f(*(y[str(k)] for k in a))))))
            return max(errors)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            req={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1}}
            z=server.resource_session(req,path);require(z['dimensions']==64);rows=list(z['observed']);events=[]
            def op(name,**kw):
                nonlocal z
                prev=z;z=server.resource_session({'mode':'study','op':'session_'+name,'revision':z['revision'],**kw},path)
                require(z['state_epoch']==z['epoch']+z['elapsed']);rows.extend(z['observed']);return prev,z
            a,b=op('capture_cargos',mass=80,mass2=40);require(a['elapsed']==b['elapsed'] and a['state_epoch']==b['state_epoch'] and len(b['attached'])==2 and b['last_topology_event']['mass_after_kg']==10120.)
            events.append((a,b));before=path.read_bytes()
            for bad in ({'mode':'catalog','op':'session_release_cargos','revision':b['revision']},{'mode':'study','op':'session_release_cargos','revision':a['revision']},{'mode':'study','op':'session_capture_cargos','revision':b['revision']}):
                try:server.resource_session(bad,path)
                except ValueError:pass
                else:raise AssertionError('unsafe event accepted')
                require(path.read_bytes()==before)
            snap=json.loads(path.read_text());target=[.1,-20,0,40,0,-20,0];cfg=snap['config'];ctrl=core.coupled_control(cfg['control'],4.)
            cmd={'target_rad':list(np.radians(target)),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':snap['attached']}
            at=snap['epoch']+snap['elapsed'];ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**snap['environment'],**core.solar_environment_at(at+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=snap['faults'],spatial_command=cmd)[0],(0.,4.),snap['state'],method='DOP853',rtol=1e-8,atol=1e-9,max_step=.025)
            require(ref.success);a,b=op('advance',arm_target=target);require(a['observed'][-1]['state']==b['observed'][0]['state'] and len(b['attached'])==2)
            yy=np.array(b['observed'][-1]['state']);dq=float(np.max(np.abs(yy[44:51]-ref.y[44:51,-1])));de=abs(yy[6]-ref.y[6,-1]);dt=float(np.max(np.abs(yy[[7,37,58,59,60,61,62,63]]-ref.y[[7,37,58,59,60,61,62,63],-1])));require(dq<1e-5 and de<1. and dt<1e-3)
            # Switch a feeder-independent pump while loaded, without resetting geometry.
            a,b=op('advance',faults={**z['faults'],'eq_loop_water':0.,'eq_water_reserve':1.});require(a['observed'][-1]['state']==b['observed'][0]['state'] and b['observed'][-1]['observations']['water_hydraulic_network']['reserve']>0 and len(b['attached'])==2)
            a,b=op('release_cargos');events.append((a,b));require(a['elapsed']==b['elapsed'] and not b['attached'] and len(b['released'])==2 and all(c['epoch']==b['state_epoch'] for c in b['released']))
            a,b=op('advance');require(a['observed'][-1]['state']==b['observed'][0]['state'] and not b['attached'] and len(b['released'])==2)
            require(server.resource_session({'mode':'study','op':'session_load'},path)['last_topology_event']==b['last_topology_event'])
            er,br=r60_validate_rows(rows,energy);h0=None;he=0.;ne=0.;me=0.
            for row in rows:
                y=row['state'];o=row['observations'];H=np.array(core.attitude_quaternion_rotate(y[10:14],o['spatial_arm']['body_momentum_nms']))-np.array(y[32:35]);h0=H if h0 is None else h0;he=max(he,float(np.max(np.abs(H-h0))))
                a=rows[0]['state'];me=max(me,native('material_atmosphere',dict(o=a[22],c=a[24],r=a[29],s=a[28],h=a[27]),dict(o=y[22],c=y[24],r=y[29],s=y[28],h=y[27])),native('material_water',dict(w=a[25],v=a[26],h=a[27]),dict(w=y[25],v=y[26],h=y[27])))
            for a,b in events:
                e=b['last_topology_event'];ne=max(ne,native('hybrid_energy_transfer',{'k':e['kinetic_before_j'],'t':0.,'w':0.},{'k':e['kinetic_after_j'],'t':e['heat_j'],'w':e['boundary_energy_j']}),native('hybrid_center_transfer',{'m':e['mass_before_kg'],'p':np.zeros(3),'v':np.zeros(3)},{'m':e['mass_after_kg'],'p':np.array(e['post_relative_momentum']),'v':np.array(e['com_velocity_change_m_s'])}))
            require(ne<1e-6 and he<1e-3 and me<1e-7)
            o=rows[-1]['observations'];print('R72 energy J',er,'branch J',br,'angular Nms',he,'native event residual',ne,'native material residual mol',me,'DOP853 q rad',dq,'E J',de,'thermal K',dt,'nominal O2/water rates mol/s',o['o2_rate'],o['water_rate'],flush=True)
            print('R72 native material candidates',[(k,[(v['expression'],v['candidate_digest']) for v in laws[k]]) for k in ('material_atmosphere','material_water')],flush=True)
        # Reuse preceding production contracts, not parallel acceptance harnesses.
        r61_local_contract(energy);r65_local_contract(energy)
    check('R72 64D topology, switched physical resources, native and independent numerical replay',contract)

def r73_ship_coupling():
    """Existing resource state and mass-metric projection; ideal prealigned event only."""
    def contract():
        import tempfile,numpy as np,sympy as sp
        from scipy.integrate import solve_ivp
        energy=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90})
        hybrid=core.atlas_execute(core.EPOCH,'engineering_research',{'hybrid_contact':True,'action_budget':3,'monomial_budget':90})
        proofs={z['id']:z['arbitrary_input_invariants'] for z in hybrid['results']};require(all(proofs.values()))
        def native_energy(e):
            v0={'k':e['kinetic_before_j'],'t':0.,'w':0.};v1={'k':e['kinetic_after_j'],'t':e['heat_j'],'w':e['boundary_energy_j']};errors=[]
            for pr in proofs['hybrid_energy_transfer']:
                require(pr['formal_check']['verified']);expr=sp.sympify(pr['expression']);a=sorted(expr.free_symbols,key=str);f=sp.lambdify(a,expr,modules='numpy');errors.append(abs(float(f(*(v1[str(k)] for k in a))-f(*(v0[str(k)] for k in a)))))
            return max(errors)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            z=server.resource_session({'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1}},path)
            rows=list(z['observed']);events=[]
            params={'ship':'soyuz','port':[-5.,0.,0.],'offset':[3.,0.,0.],'relative_velocity':[.04,0.,0.],'relative_spin':[.001,0.,0.]}
            old=json.loads(path.read_text());before=path.read_bytes()
            # Independently solve the full saddle system, rather than the Schur projection.
            kkt=[]
            for ship in core.R73_SHIPS:
                cp=core.station_ship_transition(old['state'],old['environment'],old['attached'],**{**params,'ship':ship});ev=cp['event']['impulse'];D=np.asarray(ev['mass_metric']);G=np.asarray(ev['contact_jacobian']);v=np.asarray(ev['pre_velocity']);n=G.shape[0]
                exact=np.linalg.solve(np.block([[D,-G.T],[G,np.zeros((n,n))]]),np.r_[D@v,np.zeros(n)])
                kerr=float(np.max(np.abs(exact[:len(v)]-ev['post_velocity'])));jerr=float(np.max(np.abs(exact[len(v):]-ev['impulse'])));require(kerr<1e-10 and jerr<1e-7 and cp['event']['constraint_residual']<1e-10 and cp['event']['linear_balance_residual_ns']<1e-8 and cp['event']['angular_balance_residual_nms']<1e-7 and cp['event']['heat_j']>=0.)
                kkt.append((ship,kerr,jerr))
            def op(name,**kw):
                nonlocal z
                prev=z;z=server.resource_session({'mode':'study','op':'session_'+name,'revision':z['revision'],**kw},path,_qualification_fixture=True);rows.extend(z['observed']);return prev,z
            for invalid in ({'mode':'catalog','op':'session_dock_ship','revision':z['revision'],**params},{'mode':'study','op':'session_dock_ship','revision':'wrong',**params},{'mode':'study','op':'session_dock_ship','revision':z['revision'],**{**params,'relative_velocity':[1.,0.,0.]}}):
                try:server.resource_session(invalid,path,_qualification_fixture=True)
                except ValueError:pass
                else:raise AssertionError('unsafe docking transition accepted')
                require(path.read_bytes()==before)
            a,b=op('dock_ship',**params);e=b['last_topology_event'];events.append(e);require(a['state_epoch']==b['state_epoch'] and e['mass_after_kg']==17200. and b['attached'][0]['frame']=='base')
            require(np.max(np.abs(np.asarray(e['station_contact_impulse_ns'])+e['ship_contact_impulse_ns']))<1e-12)
            snap=json.loads(path.read_text());cfg=snap['config'];ctrl=core.coupled_control(cfg['control'],4.);target=[.1,-20,0,40,0,-20,0]
            cmd={'target_rad':list(np.radians(target)),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':snap['attached']};at=snap['epoch']+snap['elapsed']
            ref=solve_ivp(lambda t,y:core.coupled_rates(y.tolist(),{**snap['environment'],**core.solar_environment_at(at+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=snap['faults'],spatial_command=cmd)[0],(0.,4.),snap['state'],method='DOP853',rtol=1e-8,atol=1e-9,max_step=.025);require(ref.success)
            a,b=op('advance',arm_target=target);require(a['observed'][-1]['state']==b['observed'][0]['state']);yy=np.array(b['observed'][-1]['state']);dq=float(np.max(np.abs(yy[44:51]-ref.y[44:51,-1])));de=abs(yy[6]-ref.y[6,-1]);dt=float(np.max(np.abs(yy[[7,37,58,59,60,61,62,63]]-ref.y[[7,37,58,59,60,61,62,63],-1])));require(dq<1e-5 and de<1. and dt<1e-3)
            o=b['observed'][-1]['observations']['spatial_arm'];require(o['docked_mass_kg']==7200. and o['composite_mass_kg']==17200. and o['mass_min_eigenvalue']>0.)
            require(np.linalg.norm(np.asarray(o['base_linear_momentum_kg_m_s'])+o['arm_linear_momentum_kg_m_s'])<1e-7)
            a,b=op('capture_cargos',mass=80,mass2=40);events.append(b['last_topology_event']);require(b['last_topology_event']['mass_after_kg']==17320. and len(b['attached'])==3)
            a,b=op('release_cargos');events.append(b['last_topology_event']);require(len(b['attached'])==1 and b['attached'][0]['frame']=='base' and len(b['released'])==2)
            a,b=op('undock_ship');events.append(b['last_topology_event']);require(not b['attached'] and len(b['released'])==3 and b['released'][-1]['frame']=='base' and b['released'][-1]['epoch']==b['state_epoch'] and b['last_topology_event']['mass_after_kg']==10000.)
            a,b=op('advance');require(a['observed'][-1]['state']==b['observed'][0]['state'] and not b['attached']);require(server.resource_session({'mode':'study','op':'session_load'},path)['last_topology_event']==b['last_topology_event'])
            er,br=r60_validate_rows(rows,energy);ne=max(native_energy(e) for e in events);require(ne<1e-6)
            h0=None;he=0.
            for row in rows:
                y=row['state'];o=row['observations'];H=np.array(core.attitude_quaternion_rotate(y[10:14],o['spatial_arm']['body_momentum_nms']))-np.array(y[32:35]);h0=H if h0 is None else h0;he=max(he,float(np.max(np.abs(H-h0))))
            require(he<1e-3)
            print('R73 KKT errors',kkt,'constraint',events[0]['constraint_residual'],'linear',events[0]['linear_balance_residual_ns'],'angular',events[0]['angular_balance_residual_nms'],'station impulse',events[0]['station_contact_impulse_ns'],'heat J',events[0]['heat_j'],'energy J',er,'branch J',br,'angular Nms',he,'native event residual J',ne,'DOP853 q rad',dq,'E J',de,'thermal K',dt,flush=True)
            print('R73 native energy candidates',[(p['expression'],p['candidate_digest']) for p in proofs['hybrid_energy_transfer']],flush=True)
    check('R73 ideal ship/base constraint, continued coupled dynamics, release and native replay',contract)

def r74_continuous_contact():
    """Existing RK4 and resource owner, finite force at each shared stage."""
    def contract():
        import tempfile,numpy as np
        from scipy.integrate import solve_ivp
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            request={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1}}
            z=server.resource_session(request,path)
            def op(name,**kw):
                nonlocal z
                z=server.resource_session({'mode':'study','op':'session_'+name,'revision':z['revision'],**kw},path);return z
            params={'ship':'soyuz','port':[-5.,0.,0.],'offset':[3.,0.,0.],'relative_velocity':[.008,0.,0.],'relative_spin':[0.,0.,0.],'gap':.005}
            original=path.read_bytes()
            try:server.resource_session({'mode':'study','op':'session_dock_ship','revision':z['revision'],**{k:v for k,v in params.items() if k!='gap'}},path)
            except ValueError:pass
            else:raise AssertionError('Old fixture exposed')
            require(path.read_bytes()==original)
            z=op('stage_ship',**params);snap=json.loads(path.read_text());require(z['dimensions']==78 and len(z['free_ship']['state'])==14)
            old=path.read_bytes()
            try:op('lock_ship')
            except ValueError:pass
            else:raise AssertionError('Lock before contact')
            require(path.read_bytes()==old)
            rows=[z['observed'][-1]]
            z=op('advance');rows+=z['observed'][1:];require(z['elapsed']==8. and z['free_ship']['state']==z['observed'][-1]['free_ship_state'])
            o=[r['observations']['free_ship'] for r in rows];require(any(a['force_n']>0 for a in o) and o[-1]['gap_m']>0 and o[-1]['dissipated_j']>0.)
            require(max(abs(a['contact_power_residual_w']) for a in o)<1e-10)
            require(max(np.linalg.norm(np.array(a['station_force_inertial_n'])+a['ship_force_inertial_n']) for a in o)<1e-10)
            require(server.resource_session({'mode':'study','op':'session_load'},path)['free_ship']==z['free_ship'])
            # Independently integrate the identical right-hand side with DOP853.
            cfg=snap['config'];ctrl=core.coupled_control(cfg['control'],4.);env=snap['environment'];ship=snap['free_ship'];cmd={'target_rad':list(np.radians(snap['arm_target'])),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':snap['attached']};epoch=snap['epoch']+snap['elapsed']
            def rhs(t,x):
                y=x[:64].tolist();k=x[64:];e={**env,**core.solar_environment_at(epoch+t,y[:3])};sk,c,_=core.ship_contact_rates(y,k,e,cmd,ship)
                r,_=core.coupled_rates(y,e,cfg['angle'],cfg['fan'],control=ctrl,resource_faults=snap['faults'],spatial_command={**cmd,'external_contact':c});return r+sk
            ref=solve_ivp(rhs,(0.,4.),snap['state']+ship['state'],method='DOP853',rtol=1e-9,atol=1e-10,max_step=.025);require(ref.success)
            yy=np.asarray(z['observed'][-1]['state']+z['free_ship']['state']);diff=abs(yy-ref.y[:,-1]);require(max(diff[64:67])*1000<.001 and max(diff[67:70])*1000<.001)
            # Prepared near-coincident test is not a continuous acquisition trajectory.
            # Test the actual geometry gate and the subsequent release at its own epoch.
            z=server.resource_session({**request,'op':'session_reset','revision':z['revision']},path)
            z=op('stage_ship',**{**params,'gap':.00005,'relative_velocity':[0.,0.,0.]});z=server.resource_session({'mode':'study','op':'session_lock_ship','revision':z['revision']},path,_qualification_fixture=True);require(z['dimensions']==64 and not z['free_ship'] and z['attached'][0]['frame']=='base')
            z=op('undock_ship');require(z['dimensions']==78 and z['free_ship'] and not z['attached']);require(server.resource_session({'mode':'study','op':'session_load'},path)['free_ship']==z['free_ship'])
            print('R74 contact samples',[(r['dt'],a['gap_m'],a['force_n'],a['dissipated_j']) for r,a in zip(rows,o)],'DOP853 ship position m',max(diff[64:67])*1000,'velocity m/s',max(diff[67:70])*1000,'gate/release PASS',flush=True)
            receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90});er,br=r60_validate_rows(rows,receipt)
            print('R74 station ledger J',er,br,flush=True)
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'continuous_contact':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE');require(all(a['arbitrary_input_invariants'] for a in native['results']))
        print('R74 native candidates',[(a['id'],[(p['expression'],p['candidate_digest']) for p in a['arbitrary_input_invariants']]) for a in native['results']],flush=True)
    check('Continuous common spacecraft RK4/contact, native energy and geometry gate',contract)

def r75_ship_propulsion():
    def contract():
        import tempfile,numpy as np
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            request={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1}}
            z=server.resource_session(request,path)
            def op(name,**kw):
                nonlocal z
                z=server.resource_session({'mode':'study','op':'session_'+name,'revision':z['revision'],**kw},path);return z
            z=op('stage_ship',ship='soyuz',port=[-5.,0.,0.],offset=[3.,0.,0.],relative_velocity=[0.,0.,0.],relative_spin=[0.,0.,0.],gap=.5)
            require(z['dimensions']==78);old=z;raw=path.read_bytes()
            for patch in ({'mode':'catalog'},{'revision':'stale'},{'axes':[2,0,0,0,0,0]},{'failed':['unknown']},{'duration':0}):
                invalid={'mode':'study','op':'session_ship_pulse','revision':z['revision'],'axes':[1,0,0,0,0,0],'failed':[],'duration':.25,**patch}
                try:server.resource_session(invalid,path)
                except ValueError:pass
                else:raise AssertionError('Invalid pulse admitted')
                require(path.read_bytes()==raw)
            z=op('ship_pulse',axes=[1,0,0,0,0,0],failed=[],duration=.25);v=z['observed'][-1]['observations']['free_ship'];a=v['last_pulse']
            require(z['elapsed']==old['elapsed']+.25 and z['dimensions']==79 and len(a['jets'])==24 and len({j['id'] for j in a['jets']})==24)
            require(a['force_body_n']==[180.,0.,0.] and max(map(abs,a['moment_body_nm']))<1e-12 and abs(v['propellant_used_kg']-a['flow_kg_s']*.25)<1e-12)
            require(sum(j['thrust_n'] for j in v['dpo']['jets'])==0 and 'pulse' not in z['free_ship'] and v['gap_m']<.5)
            print('R75 axial',z['elapsed'],z['dimensions'],v['propellant_used_kg'],v['gap_m'],a['force_body_n'],flush=True)
            old=z;z=op('ship_pulse',axes=[1,0,0,0,0,0],failed=['F3PA'],duration=.25);v=z['observed'][-1]['observations']['free_ship'];a=v['last_pulse'];require(a['flow_kg_s']==0 and z['free_ship']['state'][14]==old['free_ship']['state'][14] and sum(j['pair_off'] for j in a['jets'])==2)
            old=z;z=op('ship_pulse',axes=[0,0,0,1,0,0],failed=[],duration=.25);v=z['observed'][-1]['observations']['free_ship'];a=v['last_pulse'];require(a['moment_body_nm'][2]>0 and max(map(abs,a['force_body_n']))<1e-12 and z['free_ship']['state'][14]>old['free_ship']['state'][14])
            require(server.resource_session({'mode':'study','op':'session_load'},path)['free_ship']==z['free_ship'])
            print('R75 rotational',z['elapsed'],v['propellant_used_kg'],a['moment_body_nm'],flush=True)
            # All six axes, both signs and each failed virtual bank.
            ship=z['free_ship'];catalog=core.ship_dpo_catalog();require(len(catalog)==24)
            for i in range(6):
                for sign in (-1,1):
                    axes=[0]*6;axes[i]=sign;a=core.ship_dpo_allocate(ship,axes,[],.25);require(a['flow_kg_s']>0)
                    q=a['force_body_n'] if i<3 else a['moment_body_nm'];require(q[([0,1,2,2,1,0][i])]*sign>0 and sum(abs(x)>1e-9 for x in q)==1)
                    for j in a['jets']:
                        if j['thrust_n']>0:require(core.ship_dpo_allocate(ship,axes,[j['id']],.25)['flow_kg_s']==0)
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'ship_propulsion':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE');require(all(a['arbitrary_input_invariants'] for a in native['results']))
        print('R75 native candidates',[(a['id'],[(p['expression'],p['candidate_digest']) for p in a['arbitrary_input_invariants']]) for a in native['results']],flush=True)
    check('Common spacecraft DPO, exact epoch, fuel, paired failures and native ledger',contract)

def r76_docking_sequence(*,gas_fixture=False,water_drive=False):
    """One common trajectory, no prealigned fixture bypass in operational path."""
    def contract():
        import tempfile,numpy as np
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            request={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1}}
            if water_drive:request['water_drive']=water_drive
            extra=14 if water_drive=='distributed' else 7 if water_drive else 0
            z=server.resource_session(request,path)
            def op(name,**kw):
                nonlocal z
                prev=z;z=server.resource_session({'mode':'study','op':'session_'+name,'revision':z['revision'],**kw},path)
                if water_drive:
                    require(z['observed'][0]['water_drive_state']==prev['water_drive'] and z['observed'][-1]['water_drive_state']==z['water_drive'])
                    require(z['observed'][-1]['observations']['water_drive']['carrier_force_n'] is None)
                return z
            def reject(name,**kw):
                old=path.read_bytes()
                try:op(name,**kw)
                except ValueError:pass
                else:raise AssertionError('Disallowed command: '+name)
                require(path.read_bytes()==old)
            def observation():return z['observed'][-1]['observations']['free_ship']
            op('stage_ship',ship='soyuz',port=[-5.,0.,0.],offset=[3.,0.,0.],relative_velocity=[.008,0.,0.],relative_spin=[0.,0.,0.],gap=.005)
            reject('soft_capture');reject('lock_ship');reject('ship_coast',duration=0)
            op('ship_coast',duration=1.);before=observation();require(before['capture_ready'] and not before['latched']);state=z['free_ship']['state'];station=z['observed'][-1]['state'];at=z['elapsed']
            op('soft_capture');after=observation();require(z['free_ship']['state']==state and z['observed'][-1]['state']==station and z['elapsed']==at and after['latched'] and abs(after['elastic_j']-before['elastic_j'])<1e-14)
            reject('soft_capture');reject('lock_ship');reject('ship_pulse',axes=[1,0,0,0,0,0],failed=[],duration=.25)
            require(server.resource_session({'mode':'study','op':'session_load'},path)['free_ship']==z['free_ship'])
            print('R76 captured',at,before['gap_m'],before['closing_m_s'],after['force_n'],after['elastic_j'],z['free_ship']['latch']['damping_ns_m'],flush=True)
            op('ship_coast',duration=4.);o=observation();require(o['lock_ready'] and o['latched'] and o['dissipated_j']>after['dissipated_j'])
            rows=[r['observations']['free_ship'] for r in z['observed']];require(max(abs(a['contact_power_residual_w']) for a in rows)<1e-12);require(max(np.linalg.norm(np.array(a['ship_force_inertial_n'])+a['station_force_inertial_n']) for a in rows)<1e-12)
            require(any(a['force_n']<0 for a in rows));print('R76 retained samples',[(r['dt'],a['gap_m'],a['lateral_m'],a['relative_speed_m_s'],a['force_n'],a['dissipated_j']) for r,a in zip(z['observed'],rows)],flush=True)
            op('lock_ship');e=z['last_topology_event'];require(z['dimensions']==64+extra and not z['free_ship'] and len(z['attached'])==1 and e['kind']=='ship_retained_lock');require(abs(e['energy_event_residual_j'])<1e-12 and e['mass_after_kg']==17200. and e['locked_elastic_j']==o['elastic_j']);require(z['ship_fixture']['locked_elastic_j']==o['elastic_j'])
            print('R76 lock',z['elapsed'],e['mass_after_kg'],e['locked_elastic_j'],e['heat_j'],e['energy_event_residual_j'],flush=True)
            # Declared previously unmodeled inventories: no material is added.
            params={'capacity_j':3600000.,'energy_j':1800000.,'thermal_capacity_j_k':100000.,'temperature_k':305.,'conductance_w_k':10.,'charge_limit_w':100.}
            op('ship_services',enabled=True,parameters=params);require(z['dimensions']==66+extra and z['ship_services']['state']==[1800000.,305.]);reject('ship_services',enabled=True,parameters=params);reject('undock_ship')
            op('advance');require(z['elapsed']==13. and z['dimensions']==66+extra and z['observed'][-1]['observations']['spatial_arm']['composite_mass_kg']==17200.)
            rows=z['observed'];ss=z['ship_services']['state'];pr=rows[-1]['observations']['ship_services'];require(ss[0]>params['energy_j'] and ss[1]<params['temperature_k']);exact=params['capacity_j']-(params['capacity_j']-params['energy_j'])*math.exp(-params['charge_limit_w']*4/params['capacity_j']);require(abs(ss[0]-exact)<1e-5)
            receipt=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_full':True,'action_budget':1,'monomial_budget':90});er,br=r60_validate_rows(rows,receipt)
            print('R76 service',ss,pr['power_export_w'],pr['heat_to_station_w'],'analytic charge error',abs(ss[0]-exact),'station native ledger',er,br,flush=True)
            op('ship_services',enabled=False);require(z['ship_services']['state']==ss and not z['ship_services']['enabled'])
            if gas_fixture:
                from scipy.integrate import solve_ivp
                gp={'volumes_m3':[8.,.2,.1],'pressures_pa':[101000.,96000.,76000.],'temperatures_k':[295.,295.,295.],'fractions':[.21,.7896,.0004],'valve_mol_s_pa':1e-5,'leak_mol_s_pa':1e-9,'limit_mol_s':1e-4,'test_duration_s':4.}
                def gasobs():return z['observed'][-1]['observations']['ship_services']['gas_fixture']
                def totals(a):return [*a['total_species_mol'],a['total_internal_energy_j'],a['total_mass_kg']]
                reject('ship_gas',action='equalize');station=z['observed'][-1]['state']
                op('ship_gas',action='register',parameters=gp);require(z['dimensions']==78+extra and z['observed'][-1]['state']==station and z['ship_services']['state'][:2]==ss);reject('ship_gas',action='register',parameters=gp);reject('ship_gas',action='equalize')
                initial=gasobs();initial_totals=totals(initial);require(initial['station_observation']['station_valve']=='BLOCKED_VARIABLE_MASS')
                op('ship_gas',action='test_start');reject('ship_gas',action='test_finish');reject('undock_ship');op('advance');op('ship_gas',action='test_finish');g=gasobs();require(g['test']['status']=='PASS_SCOPED' and 0<g['test']['mean_leak_mol_s']<gp['limit_mol_s']);print('R77 fixture test',g['test'],'mass',g['total_mass_kg'],flush=True)
                op('ship_gas',action='equalize');reject('undock_ship');before=gasobs();gas=z['ship_services']['gas'];start=z['ship_services']['state'][2:];sol=solve_ivp(lambda t,x:core.ship_gas_rates(list(x),gas)[0],(0.,4.),start,method='DOP853',rtol=1e-11,atol=1e-10);require(sol.success)
                op('advance');g=gasobs();diff=np.abs(np.array(z['ship_services']['state'][2:])-sol.y[:,-1]);require(max(diff)<1e-7);require(abs(g['volumes'][0]['pressure_pa']-g['volumes'][1]['pressure_pa'])<abs(before['volumes'][0]['pressure_pa']-before['volumes'][1]['pressure_pa']));require(max(abs(a-b) for a,b in zip(totals(g),initial_totals))<1e-7)
                print('R77 equalization',[(a['pressure_pa'],a['temperature_k']) for a in before['volumes']],[(a['pressure_pa'],a['temperature_k']) for a in g['volumes']], 'RK4/DOP853',diff.tolist(),'ledger',[a-b for a,b in zip(totals(g),initial_totals)],flush=True)
                op('ship_gas',action='isolate');state=z['ship_services']['state'];require(server.resource_session({'mode':'study','op':'session_load'},path)['ship_services']['state']==state);reject('ship_gas',action='equalize')
                # Explicit negative fixture, same RHS and RK4, no synthetic PASS.
                bad=core.ship_gas_command(core.ship_service_initial(params),'register',{**gp,'leak_mol_s_pa':1e-7},0.,7200.);bad=core.ship_gas_command(bad,'test_start',None,0.,7200.);x=bad['state'][2:]
                for j in range(320):x=core.rk4_step(lambda v,t:core.ship_gas_rates(v,bad['gas'])[0],x,j*.0125,.0125)
                bad={**bad,'state':bad['state'][:2]+x};bad=core.ship_gas_command(bad,'test_finish',None,4.,7200.);require(bad['gas']['test']['status']=='FAIL_SCOPED');print('R77 negative leak',bad['gas']['test'],flush=True)
                try:core.ship_gas_command(bad,'equalize',None,4.,7200.)
                except ValueError:pass
                else:raise AssertionError('Failed seal witness admitted equalization')
                # Different mixtures, reverse internal flow; full species and
                # enthalpy flux must use upstream composition rather than a fixed air ratio.
                mix,xx=core.ship_gas_initial({**gp,'pressures_pa':[92000.,100000.,76000.],'temperatures_k':[290.,305.,280.],'fractions':[[.25,.749,.001],[.19,.80,.01],[.21,.7896,.0004]]},7200.);mix['mode']='equalize';d,report=core.ship_gas_rates(xx,mix);flux=report['valve']['species_rate_mol_s'];require(report['valve']['molar_rate_mol_s']<0 and abs(flux[0]/sum(flux)-.19)<1e-14 and abs(flux[2]/sum(flux)-.01)<1e-14);require(max(abs(sum(d[4*i+j] for i in range(3))) for j in range(4))<1e-12)
                base=totals(report)
                for j in range(320):xx=core.rk4_step(lambda v,t:core.ship_gas_rates(v,mix)[0],xx,j*.0125,.0125)
                _,report2=core.ship_gas_rates(xx,mix);require(max(abs(a-b) for a,b in zip(totals(report2),base))<1e-7);require(report2['volumes'][0]['moles'][0]>report['volumes'][0]['moles'][0]);print('R77 mixed reverse-flow',flux,'ledger',[a-b for a,b in zip(totals(report2),base)],flush=True)
                op('undock_ship');require(z['dimensions']==92+extra and z['ship_services']['state']==state);op('ship_coast',duration=.25);require(z['dimensions']==92+extra and z['ship_services']['state'][:2]==ss and max(abs(a-b) for a,b in zip(totals(gasobs()),initial_totals))<1e-7)
            else:
                op('undock_ship');require(z['dimensions']==80+extra and not z['attached'] and not observation()['latched']);require(abs(observation()['elastic_j']-o['elastic_j'])<1e-7 and observation()['dissipated_j']>=o['dissipated_j']);require(z['ship_services']['state']==ss)
                op('ship_coast',duration=.25);require(z['ship_services']['state']==ss and z['dimensions']==80+extra and z['elapsed']==13.25)
            print('R76 release',z['elapsed'],observation()['elastic_j'],observation()['dissipated_j'],'ship service isolated',ss,flush=True)
        service=core.atlas_execute(core.EPOCH,'engineering_research',{'ship_services':True,'action_budget':3,'monomial_budget':90});require(service['seal']['status']=='PASS_SIGNED_RELEASE' and service['results'][0]['arbitrary_input_invariants'])
        print('R76 service native',[(p['expression'],p['candidate_digest']) for p in service['results'][0]['arbitrary_input_invariants']],flush=True)
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'continuous_contact':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE');ret=[a for a in native['results'] if a['id']=='retained_contact_work'];require(len(ret)==1 and ret[0]['arbitrary_input_invariants'])
        print('R76 native candidates',[(a['id'],[(p['expression'],p['candidate_digest']) for p in a['arbitrary_input_invariants']]) for a in native['results']],flush=True)
        if gas_fixture:
            native=core.atlas_execute(core.EPOCH,'engineering_research',{'ship_gas':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==2 and all(a['arbitrary_input_invariants'] for a in native['results']))
            print('R77 native candidates',[(a['id'],[(p['expression'],p['candidate_digest']) for p in a['arbitrary_input_invariants']]) for a in native['results']],flush=True)
    check('Common trajectory gas fixture, leak positive/negative, native balances' if gas_fixture else 'Common trajectory soft capture, lock, stored energy, release, native contact',contract)

def material_transport_qualification():
    """One combined local operator contract; no operational valve admission."""
    def contract():
        import numpy as np
        # Actual existing spatial metric with a retained base-fixed ship and nonzero joints.
        y=[0.]*64;y[44:51]=np.radians(core.ARM_INITIAL).tolist()
        ship_mass,ship_inertia=core.R73_SHIPS['soyuz'];attached=[{'frame':'base','ship':'soyuz','mass':ship_mass,'center_base_m':[-8.,0.,0.],'inertia_base':np.diag(ship_inertia).tolist()}]
        ref=[10.,5.];cur=[8.,7.];rate=[-.2,.2];pos=[[-3.,0.,0.],[-8.,2.,1.]]
        a=core.material_frozen_metric(y,attached,pos,ref,cur,rate);b=core.arm_spatial_state(y,{'attached':attached},{},impulse_metric=True)
        A=np.array(a['mass_matrix_si']);D=np.array(a['mass_matrix_rate_si']);d=np.array(cur)-ref;rr=np.array(pos)
        expected=sum((mass*((r@r)*np.eye(3)-np.outer(r,r)) for r,mass in zip(rr,d)),np.zeros((3,3)))
        require(np.max(np.abs(A[3:6,3:6]-b['mass'][3:6,3:6]-expected))<1e-8)
        require(np.max(np.abs(np.array(a['center_of_mass_m'])-b['center_of_mass_m']-d@rr/b['mass_total']))<1e-12)
        h=.01
        plus=core.material_frozen_metric(y,attached,pos,ref,(np.array(cur)+h*np.array(rate)).tolist(),rate)
        minus=core.material_frozen_metric(y,attached,pos,ref,(np.array(cur)-h*np.array(rate)).tolist(),rate)
        dm=(np.array(plus['mass_matrix_si'])-np.array(minus['mass_matrix_si']))/(2*h)-D
        ds=(np.array(plus['frozen_reduced_metric_si'])-np.array(minus['frozen_reduced_metric_si']))/(2*h)-a['frozen_reduced_metric_rate_si']
        require(np.max(np.abs(dm))<1e-7 and np.max(np.abs(ds))<1e-7)
        # An independently assembled point velocity field gives the metric's change of kinetic energy.
        vel=np.array([.2,-.4,.1,.01,-.02,.03]+[.001]*7);base=vel[:3];spin=vel[3:6]
        ke=.5*sum(mass*np.dot(base+np.cross(spin,r),base+np.cross(spin,r)) for r,mass in zip(rr,d))
        require(abs(.5*vel@(A-b['mass'])@vel-ke)<1e-10)
        wheel=[.4,-.3,.1];rel=[[.03,.01,0.],[-.04,.02,.03]];pr=np.array(cur)[:,None]*np.array(rel)
        target=(A[:6]@vel+np.r_[pr.sum(axis=0),np.cross(rr,pr).sum(axis=0)]+np.r_[np.zeros(3),wheel]).tolist()
        momentum=core.material_frozen_momentum(a,pos,cur,rel,vel[6:].tolist(),wheel,target)
        verr=max(abs(np.r_[momentum['base_velocity_m_s'],momentum['base_angular_velocity_rad_s']]-vel[:6]));pres=max(map(abs,momentum['momentum_residual']))
        require(verr<1e-12 and pres<1e-8)
        # One shared face through an arbitrary finite graph, signed reversal.
        f=core.material_face_flux([.1,.2],[.032,.028],5.,face_m=[1.,2.,3.],velocity_m_s=[.5,-.4,.2]);rev=core.material_face_flux([-.1,-.2],[.032,.028],-5.,face_m=[1.,2.,3.],velocity_m_s=[.5,-.4,.2]);require(f['mechanical_flux_resolved'])
        flux=[f['mass_rate_kg_s'],*f['momentum_rate_n'],*f['angular_momentum_rate_nm'],f['total_energy_flux_w']];reverse=[rev['mass_rate_kg_s'],*rev['momentum_rate_n'],*rev['angular_momentum_rate_nm'],rev['total_energy_flux_w']];require(max(abs(x+y) for x,y in zip(flux,reverse))<1e-14)
        rates=[[0.]*8 for _ in range(3)];core.material_face_incidence(rates,0,1,flux);core.material_face_incidence(rates,1,2,reverse);require(max(abs(x) for x in np.sum(rates,axis=0))<1e-14)
        # Existing gas field uses the same face ledger. No geometry is guessed.
        gas,x=core.ship_gas_initial({'volumes_m3':[8.,.2,.1],'pressures_pa':[101000.,96000.,76000.],'temperatures_k':[295.]*3,'fractions':[.21,.7896,.0004],'valve_mol_s_pa':1e-5,'leak_mol_s_pa':1e-9,'limit_mol_s':1e-4,'test_duration_s':4.},ship_mass);gas['mode']='equalize';dgas,o=core.ship_gas_rates(x,gas)
        require(not o['valve']['mechanical_flux_resolved'] and o['valve']['momentum_rate_n'] is None and abs(sum(o['volume_mass_rates_kg_s']))<1e-14)
        masses=[v['mass_kg'] for v in o['volumes']];locations=[[-8.,0.,0.],[-5.5,0.,0.],[-5.5,.1,0.]];g=core.material_frozen_metric(y,attached,locations,masses,masses,o['volume_mass_rates_kg_s']);require(g['mass_total_kg']==b['mass_total'])
        print('Material metric COM rate',a['center_of_mass_rate_body_m_s'],'inertia rate',a['inertia_rate_about_mount_kg_m2_s'],'min eigen',a['minimum_eigenvalue'],'FD',float(np.max(np.abs(dm))),float(np.max(np.abs(ds))),'velocity residual',float(verr),'momentum residual',pres,flush=True)
        print('Material face',f,'gas volume mass rates',o['volume_mass_rates_kg_s'],'declared fixture COM rate',g['center_of_mass_rate_body_m_s'],flush=True)
        for bad in ([8.,8.],[-1.,16.]):
            try:core.material_frozen_metric(y,attached,pos,ref,bad,rate)
            except ValueError:pass
            else:raise AssertionError('Invalid redistribution admitted')
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'material_transport':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==5 and all(a['arbitrary_input_invariants'] for a in native['results']))
        # Require a nontrivial moment relation involving both mass/position and moment, not merely constants.
        import sympy as sp
        rels=[sp.sympify(v['expression']) for v in native['results'][-1]['arbitrary_input_invariants']]
        require(any('s' in {str(x) for x in v.free_symbols} and 'm' in {str(x) for x in v.free_symbols} for v in rels) and any('j' in {str(x) for x in v.free_symbols} and 's' in {str(x) for x in v.free_symbols} for v in rels))
        print('Material native',[(a['id'],[(p['expression'],p['candidate_digest']) for p in a['arbitrary_input_invariants']]) for a in native['results']],flush=True)
    check('Shared material face, frozen 13-speed metric and momentum, native moment relations',contract)

def material_moving_qualification():
    """One combined extension of the existing transport contract. Not valve admission."""
    def contract():
        import numpy as np
        from scipy.integrate import solve_ivp
        y=[0.]*64;y[44:51]=np.radians(core.ARM_INITIAL).tolist()
        sm,I=core.R73_SHIPS['soyuz'];attached=[{'frame':'base','ship':'soyuz','mass':sm,'center_base_m':[-8.,0.,0.],'inertia_base':np.diag(I).tolist()}]
        parcels=[{'mass_kg':10.,'origin_m':[-3.,0.,0.],'axis':[1.,0.,0.],'bounds_m':[-2.,2.],'drive_n':.2,'damping_ns_m':1.},{'mass_kg':5.,'origin_m':[-8.,2.,1.],'axis':[0.,1.,0.],'bounds_m':[-2.,2.],'drive_n':-.1,'damping_ns_m':.5}]
        model=core.material_moving_prepare(y,attached,parcels,mobile_arm=True);x=[0.]*33;x[3]=1.;x[7:13]=[.2,-.4,.1,.01,-.02,.03];x[15:17]=[.01,-.02];x[17:24]=y[44:51];x[24:31]=[.01,-.02,.015,.02,-.01,.003,-.004];initial=x[:]
        rhs=lambda z,t:core.material_moving_rates(z,model)[0]
        d,o=core.material_moving_rates(x,model);D=np.asarray(o['mass_matrix_rate_si']);h=.0001
        plus=core.material_moving_rates(np.asarray(x)+h*np.asarray(d),model)[1]['mass_matrix_si'];minus=core.material_moving_rates(np.asarray(x)-h*np.asarray(d),model)[1]['mass_matrix_si'];fd=float(np.max(abs((np.array(plus)-minus)/(2*h)-D)));require(fd<1e-5,'metric derivative incl joint and material motion')
        # Reuse R78 momentum reconstruction on the actual moving trajectory.
        points=model['origins']+np.asarray(x[13:15])[:,None]*model['axes'];rel=model['axes']*np.asarray(x[15:17])[:,None]
        r=core.material_frozen_momentum({'mass_matrix_si':np.asarray(o['mass_matrix_si'])[:13,:13]},points,model['masses'],rel,x[24:31],[0.]*3,o['total_momentum_body_at_mount']);reconstruction=float(max(abs(np.r_[r['base_velocity_m_s'],r['base_angular_velocity_rad_s']]-x[7:13])));require(reconstruction<1e-12)
        stats=dict.fromkeys(('linear','angular','energy','com','power','carrier','guide','quaternion'),0.);steps=200;dt=.02
        for i in range(steps):
            x=core.rk4_step(rhs,x,i*dt,dt);_,b=core.material_moving_rates(x,model)
            row={'linear':max(abs(np.asarray(b['linear_momentum_inertial'])-o['linear_momentum_inertial'])),'angular':max(abs(np.asarray(b['angular_momentum_origin_inertial'])-o['angular_momentum_origin_inertial'])),'energy':abs(b['kinetic_j']+b['heat_j']-b['work_j']-o['kinetic_j']),'com':max(abs(np.asarray(b['center_of_mass_inertial_m'])-o['center_of_mass_inertial_m']-(i+1)*dt*np.asarray(o['linear_momentum_inertial'])/model['wet_mass'])),'power':abs(b['power_residual_w']),'carrier':max(map(abs,b['carrier_balance_residual'])),'guide':max(map(abs,b['guide_drive_residual_n'])),'quaternion':abs(np.linalg.norm(x[3:7])-1)}
            stats={k:max(stats[k],float(row[k])) for k in stats};require(b['min_eigenvalue']>0)
        require(stats['linear']<1e-6 and stats['angular']<2e-6 and stats['energy']<1e-6 and stats['com']<1e-9 and stats['power']<1e-9 and stats['carrier']<1e-8 and stats['guide']<1e-10 and stats['quaternion']<1e-9,'moving trajectory balance')
        ref=solve_ivp(lambda t,z:rhs(z,t),(0,4),initial,method='DOP853',rtol=1e-12,atol=1e-13);require(ref.success);diff=np.abs(np.array(x)-ref.y[:,-1]);comparison={'mount_position_m':float(max(diff[:3])),'mount_velocity_m_s':float(max(diff[7:10])),'spin_rad_s':float(max(diff[10:13])),'parcel_position_m':float(max(diff[13:15])),'parcel_velocity_m_s':float(max(diff[15:17])),'joint_angle_rad':float(max(diff[17:24])),'joint_rate_rad_s':float(max(diff[24:31])),'energy_ledger_j':float(max(diff[-2:]))};require(max(comparison.values())<1e-6)
        # Independent exact scalar reduction: one guide through the wet COM,
        # no rotation; use reduced mass and constant driving + damping.
        wet=core.arm_spatial_state(y,{'attached':attached},{},impulse_metric=True);p={'mass_kg':10.,'origin_m':wet['center_of_mass_m'].tolist(),'axis':[1.,0.,0.],'bounds_m':[-2.,2.],'drive_n':.2,'damping_ns_m':1.};lock=core.material_moving_prepare(y,attached,[p]);z=[0.]*17;z[3]=1.;lrhs=lambda z,t:core.material_moving_rates(z,lock)[0]
        for i in range(100):z=core.rk4_step(lrhs,z,i*.02,.02)
        mu=p['mass_kg']*lock['dry_mass']/lock['wet_mass'];exact_u=p['drive_n']/p['damping_ns_m']*(1-math.exp(-p['damping_ns_m']*2/mu));exact_s=p['drive_n']/p['damping_ns_m']*(2-mu/p['damping_ns_m']*(1-math.exp(-p['damping_ns_m']*2/mu)));analytic=[abs(z[13]-exact_s),abs(z[14]-exact_u),abs(z[0]+p['mass_kg']/lock['wet_mass']*exact_s),max(map(abs,z[10:13]))];require(max(analytic)<1e-9,'independent reduced-mass analytic trajectory')
        # Finite family is not hardwired to two: verify a third oblique guide.
        third={'mass_kg':3.,'origin_m':[1.,1.,1.],'axis':[1/np.sqrt(2),0.,1/np.sqrt(2)],'bounds_m':[-2.,2.],'drive_n':.05,'damping_ns_m':.2};m3=core.material_moving_prepare(y,attached,parcels+[third]);z3=[0.]*21;z3[3]=1.;z3[7:13]=initial[7:13];z3[16:19]=[.01,-.02,.03];_,b3=core.material_moving_rates(z3,m3);require(len(b3['parcel_force_body_n'])==3 and abs(b3['power_residual_w'])<1e-9)
        for bad in (dict(p,damping_ns_m=-1.),dict(p,mass_kg=1e6)):
            try:core.material_moving_prepare(y,attached,[bad])
            except ValueError:pass
            else:raise AssertionError('Invalid material fixture admitted')
        bad=z[:];bad[13]=3.
        try:core.material_moving_rates(bad,lock)
        except ValueError:pass
        else:raise AssertionError('Unqualified endpoint impact admitted')
        print('Moving material balance',json.dumps(stats),'comparison',json.dumps(comparison),'analytic',analytic,'metric derivative FD',fd,'reconstruction',reconstruction,'initial',initial,'final',x,'body COM displacement',(np.array(b['center_of_mass_body_m'])-o['center_of_mass_body_m']).tolist(),'metric change',float(np.max(abs(np.asarray(b['mass_matrix_si'])-o['mass_matrix_si']))),'heat',b['heat_j'],'work',b['work_j'],'initial reaction',o['carrier_reaction_body'],flush=True)
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'moving_material':True,'action_budget':4,'monomial_budget':180});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==6 and all(a['arbitrary_input_invariants'] for a in native['results']))
        # Require discovered multi-coordinate, nonconstant mixed moments; no target expression is passed to Atlas.
        import sympy as sp
        for item,axes in zip(native['results'][:3],[{'m','x','s'},{'m','j','s'},{'m','j','s','t'}]):
            require(any(axes.issubset({str(k) for k in sp.sympify(v['expression']).free_symbols}) for v in item['arbitrary_input_invariants']),'Missing native moment relation')
        print('Moving material native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
    check('Continuous material motion, full passive 7R spatial metric, wall reaction, analytic reference and native moments',contract)

def material_distributed_qualification():
    """Existing contract extended: exact distributed metric, pressure work, public trial route."""
    def contract():
        import numpy as np
        from scipy.integrate import solve_ivp
        y=[0.]*64;y[44:51]=np.radians(core.ARM_INITIAL).tolist()
        sm,I=core.R73_SHIPS['soyuz'];attached=[{'frame':'base','ship':'soyuz','mass':sm,'center_base_m':[-8.,0.,0.],'inertia_base':np.diag(I).tolist()}]
        # Arbitrary non-axis-aligned extended line, nonzero spin and passive joint rates.
        e=np.array([1.,2.,3.]);e/=np.linalg.norm(e)
        hp={'area_m2':.001,'pressure_a_pa':101000.,'pressure_b_pa':96000.,'compliance_a_m3_pa':1e-7,'compliance_b_m3_pa':1e-7}
        p={'mass_kg':10.,'origin_m':[-3.,0.,0.],'axis':e.tolist(),'bounds_m':[-2.,2.],'drive_n':0.,'damping_ns_m':4.,'half_length_m':.5,'hydraulic':hp}
        model=core.material_moving_prepare(y,attached,[p],mobile_arm=True)
        x=[0.]*31;x[3]=1.;x[7:13]=[.2,-.4,.1,.01,-.02,.03];x[13:15]=[.03,.01];x[15:22]=y[44:51];x[22:29]=[.01,-.02,.015,.02,-.01,.003,-.004]
        d,o=core.material_moving_rates(x,model);D=np.asarray(o['mass_matrix_rate_si']);h=.0001
        plus=core.material_moving_rates(np.asarray(x)+h*np.asarray(d),model)[1]['mass_matrix_si'];minus=core.material_moving_rates(np.asarray(x)-h*np.asarray(d),model)[1]['mass_matrix_si'];fd=float(np.max(abs((np.array(plus)-minus)/(2*h)-D)));require(fd<1e-5)
        # Independently integrate the uniform density analytic inertia about its own centre.
        point=core.material_moving_prepare(y,attached,[dict(p,half_length_m=0.)],mobile_arm=True)
        inertia=p['mass_kg']*p['half_length_m']**2/3*(np.eye(3)-np.outer(e,e));delta=point['dry_metric'][3:6,3:6]-model['dry_metric'][3:6,3:6]
        inertia_error=float(np.max(abs(delta-inertia)));require(inertia_error<1e-9 and abs(o['power_residual_w'])<1e-9)
        # At zero displacement, full reference metric (including distributed inertia) is recovered.
        x0=x[:];x0[13]=0.;_,oo=core.material_moving_rates(x0,model);wet=core.arm_spatial_state(y,{'attached':attached},{},impulse_metric=True)
        require(np.max(abs(np.asarray(oo['mass_matrix_si'])[:13,:13]-wet['mass']))<1e-8)
        E0=o['kinetic_j']+o['pressure_energy_j'];rhs=lambda z,t:core.material_moving_rates(z,model)[0];initial=x[:];err=0.;momentum=0.;angular=0.
        for i in range(100):
            x=core.rk4_step(rhs,x,i*.02,.02);_,z=core.material_moving_rates(x,model)
            err=max(err,abs(z['kinetic_j']+z['heat_j']+z['pressure_energy_j']-z['work_j']-E0));momentum=max(momentum,max(abs(np.array(z['linear_momentum_inertial'])-o['linear_momentum_inertial'])));angular=max(angular,max(abs(np.array(z['angular_momentum_origin_inertial'])-o['angular_momentum_origin_inertial'])))
            require(abs(z['power_residual_w'])<1e-9 and max(map(abs,z['carrier_balance_residual']))<1e-8 and max(map(abs,z['guide_drive_residual_n']))<1e-9)
        ref=solve_ivp(lambda t,z:rhs(z,t),(0,2),initial,method='DOP853',rtol=1e-12,atol=1e-13);require(ref.success);diff=float(max(abs(np.array(x)-ref.y[:,-1])));require(err<1e-6 and momentum<1e-6 and angular<2e-6 and diff<1e-6)
        # Independent damped-oscillator solution: guide through COM, no spin.
        q=dict(p,origin_m=wet['center_of_mass_m'].tolist(),axis=[1.,0.,0.]);locked=core.material_moving_prepare(y,attached,[q]);v=[0.]*17;v[3]=1.;lrhs=lambda z,t:core.material_moving_rates(z,locked)[0]
        for i in range(100):v=core.rk4_step(lrhs,v,i*.02,.02)
        mu=q['mass_kg']*locked['dry_mass']/locked['wet_mass'];k=hp['area_m2']**2*(1/hp['compliance_a_m3_pa']+1/hp['compliance_b_m3_pa']);equil=hp['area_m2']*(hp['pressure_a_pa']-hp['pressure_b_pa'])/k;gamma=q['damping_ns_m']/(2*mu);omega=math.sqrt(k/mu-gamma**2);t=2.
        exact_s=equil*(1-math.exp(-gamma*t)*(math.cos(omega*t)+gamma/omega*math.sin(omega*t)));exact_u=equil*math.exp(-gamma*t)*(k/mu)/omega*math.sin(omega*t)
        analytic=[abs(v[13]-exact_s),abs(v[14]-exact_u),abs(v[0]+q['mass_kg']/locked['wet_mass']*exact_s),max(map(abs,v[10:13]))];require(max(analytic)<1e-7)
        req={'mode':'study','op':'material_pressure','mass_kg':10.,'half_length_m':.5,**hp,'damping_ns_m':4.,'duration_s':2.,'mobile_arm':True}
        trial=core.workspace_run(req);require(len(trial['samples'])==101 and trial['max_energy_residual_j']<1e-6 and trial['max_linear_momentum_residual']<1e-6 and trial['max_angular_momentum_residual']<1e-6)
        json.dumps(trial,allow_nan=False)
        for bad in (dict(req,mode='real'),dict(req,compliance_a_m3_pa=0.),dict(req,area_m2=.01,compliance_a_m3_pa=1e-9,mass_kg=.1),dict(req,unqualified_valve=True)):
            try:core.workspace_run(bad)
            except ValueError:pass
            else:raise AssertionError('Unqualified material operation admitted')
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'distributed_material':True,'action_budget':4,'monomial_budget':180});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==3 and all(a['arbitrary_input_invariants'] for a in native['results']))
        import sympy as sp
        for item,axes in zip(native['results'],[{'m','s','j'},{'a','b','p','q'},{'e','h','k'}]):require(any(axes.issubset({str(k) for k in sp.sympify(v['expression']).free_symbols}) for v in item['arbitrary_input_invariants']),'Missing native coupled relation')
        print('Distributed pressure mechanics',json.dumps({'inertia_error':inertia_error,'metric_derivative_fd':fd,'energy_error':err,'linear_error':momentum,'angular_error':angular,'DOP853_max_mixed_state_difference':diff,'analytic':analytic,'trial_initial':trial['samples'][0],'trial_final':trial['samples'][-1],'trial_energy_residual':trial['max_energy_residual_j'],'trial_linear_residual':trial['max_linear_momentum_residual'],'trial_angular_residual':trial['max_angular_momentum_residual']},ensure_ascii=False),flush=True)
        print('Distributed material native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
    check('Distributed uniform line, compliant pressure reaction, work, analytic reference and research operator',contract)

def hydraulic_transient_qualification():
    def contract():
        import numpy as np
        from scipy.integrate import solve_ivp
        req={'mode':'study','op':'hydraulic_network','volume_a_l':10.,'volume_b_l':8.,'volume_c_l':3.,'pressure_a_kpa':100.,'pressure_b_kpa':95.,'pressure_c_kpa':80.,'temperature_a_k':300.,'temperature_b_k':290.,'temperature_c_k':295.,'compliance_l_kpa':.2,'inertance_pa_s2_m3':2e7,'resistance_pa_s_m3':5e7,'pump_head_kpa':40.,'pump_speed':.8,'valve_opening':.8,'return_opening':1.,'leak_opening':.35,'leak_alarm_kg_s':.03,'duration_s':4.}
        r=core.workspace_run(req);a,b=r['samples'][0],r['samples'][-1];require(r['max_mass_residual_kg']<1e-10 and r['max_energy_residual_j']<1e-5 and r['max_power_residual_w']<1e-7);require(a['leak_diagnostic']['status']=='BELOW_THRESHOLD' and b['leak_diagnostic']['status']=='ABOVE_THRESHOLD');require(b['nodes'][2]['mass_kg']>a['nodes'][2]['mass_kg'] and b['pump_work_j']>0 and b['friction_heat_w']>0 and all(e['momentum_rate_n'] is None for e in b['edges']))
        model=r['model'];ref=solve_ivp(lambda t,z:core.hydraulic_network_rates(z.tolist(),model)[0],(0,4),r['initial_state'],method='DOP853',rtol=1e-12,atol=1e-13);require(ref.success);diff=np.abs(np.array(r['final_state'])-ref.y[:,-1]);require(max(diff[:3])<1e-9 and max(diff[3:6])<.002 and max(diff[6:-1])<1e-9 and diff[-1]<1e-5)
        isolated=core.workspace_run(dict(req,leak_opening=0.));require(len(isolated['model']['edges'])==2 and isolated['samples'][-1]['leak_diagnostic']['status']=='NO_PATH' and isolated['samples'][-1]['nodes'][2]==isolated['samples'][0]['nodes'][2])
        passive=core.workspace_run(dict(req,pump_speed=0.,leak_opening=0.));energies=[s['pressure_energy_j']+s['flow_energy_j'] for s in passive['samples']];require(max(b-a for a,b in zip(energies,energies[1:]))<1e-8 and energies[-1]<energies[0]);require(passive['samples'][-1]['edges'][1]['flow_l_s']<0) # reverse-oriented return line
        eq=core.workspace_run(dict(req,pump_speed=0.,pressure_a_kpa=100.,pressure_b_kpa=100.,pressure_c_kpa=100.));require(eq['initial_state']==eq['final_state'])
        for bad in (dict(req,mode='real'),dict(req,valve_opening=0.),dict(req,leak_opening=.0001),dict(req,volume_a_l=0),dict(req,station_valve=True)):
            try:core.workspace_run(bad)
            except ValueError:pass
            else:raise AssertionError('Invalid hydraulic control admitted')
        # True HTTP route; no saved resource changes.
        import tempfile
        before=server.RESOURCE_STATE.read_bytes() if server.RESOURCE_STATE.exists() else None
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
        def post(data):
            q=urllib.request.Request(origin+'/api/science/workspace',data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(q,timeout=30) as p:return p.status,json.load(p)
            except urllib.error.HTTPError as e:return e.code,json.load(e)
        try:
            code,receipt=post(req);require(code==200 and receipt['samples'][-1]==b);require(post(dict(req,mode='real'))[0]==422);require(post(dict(req,valve_opening=0.))[0]==422);require(before==(server.RESOURCE_STATE.read_bytes() if server.RESOURCE_STATE.exists() else None))
        finally:http.shutdown();http.server_close();thread.join()
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'hydraulic_transient':True,'action_budget':4,'monomial_budget':180});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==3)
        import sympy as sp
        for item,axes in zip(native['results'],[{'a','b','c'},{'e','k','h','w'},{'a','v','p'}]):require(any(axes.issubset({str(k) for k in sp.sympify(v['expression']).free_symbols}) and v['formal_check']['verified'] for v in item['arbitrary_input_invariants']),'Missing native coupled hydraulic relation')
        print('Hydraulic transient',json.dumps({'initial':a,'final':b,'mass_residual':r['max_mass_residual_kg'],'energy_residual':r['max_energy_residual_j'],'power_residual':r['max_power_residual_w'],'DOP853_volume_m3':max(diff[:3]),'DOP853_sensible_energy_j':max(diff[3:6]),'DOP853_flow_m3_s':max(diff[6:-1]),'DOP853_work_j':diff[-1],'passive_energy_start':energies[0],'passive_energy_end':energies[-1],'steps':r['steps']},ensure_ascii=False),flush=True)
        print('Hydraulic native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
    check('Dynamic hydraulic graph: inventory, pressure, inertance, energy, isolated and reverse flow, HTTP and native relations',contract)

def water_drive_qualification():
    """One operating resource owner; numerical, power, restart and HTTP tests.
    Finite qualification only; no spatial coolant momentum claim.
    """
    def contract():
        import numpy as np, tempfile
        from scipy.integrate import solve_ivp
        import sympy as sp
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            initial={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1,'eq_loop_water':0.,'eq_water_reserve':0.}}
            z=server.resource_session(initial,path);require(z['dimensions']==64 and z['observed'][-1]['observations']['water_coolant_flow_kg_s']==0.)
            prev=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'water_drive':True,'faults':{**z['faults'],'eq_loop_water':1.}},path)
            require(z['dimensions']==71 and z['observed'][0]['state']==prev['observed'][-1]['state'] and z['observed'][0]['water_drive_state']==[0.,0.,0.,1.,0.,0.,0.]);rows=list(z['observed']);first=z['observed'][-1];snapshot=json.loads(path.read_text());cfg=snapshot['config'];ctrl=core.coupled_control(cfg['control'],4.)
            require(first['observations']['water_drive']['primary_speed_rad_s']>90 and first['observations']['water_coolant_flow_kg_s']>.25)
            # Compare entire station + water plant, using actual current checkpoint
            # and switched branch geometry, with an independent adaptive solver.
            faults={**z['faults'],'eq_water_valve':.2,'eq_water_bypass':1.}
            cmd={'target_rad':list(map(math.radians,snapshot['arm_target'])),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':snapshot['attached']}
            at=snapshot['epoch']+snapshot['elapsed'];env=snapshot['environment']
            def rhs(t,x):
                y=x[:64].tolist();wd,obs=core.water_drive_rates(x[64:].tolist(),y,faults)
                r,_=core.coupled_rates(y,{**env,**core.solar_environment_at(at+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd,water_dynamic=obs)
                return r+wd
            ref=solve_ivp(rhs,(0.,4.),snapshot['state']+snapshot['water_drive'],method='DOP853',rtol=1e-10,atol=1e-11,max_step=.1);require(ref.success)
            prev=z;z=server.resource_session({'mode':'study','op':'session_advance','revision':z['revision'],'faults':faults},path);require(z['observed'][0]['state']==prev['observed'][-1]['state'] and z['observed'][0]['water_drive_state']==prev['water_drive']);rows.extend(z['observed']);valve=z['observed'][-1]
            v=valve['observations']['water_drive'];require(.2<v['valve']<.201 and .999<v['bypass_open']<1 and v['bypass_kg_s']>v['main_kg_s'])
            diff=np.abs(np.array(valve['state']+z['water_drive'])-ref.y[:,-1]);require(diff[64]<1e-8 and max(diff[65:69])<1e-4 and max(diff[69:])<1e-3 and diff[6]<.1 and max(diff[[7,37,58,59,60,61,62,63]])<1e-4)
            # At the same state, the actual electric feeder consumes the
            # dynamic motor power instead of the former algebraic water pump.
            y=valve['state'];water=core.water_drive_rates(z['water_drive'],y,faults)[1];e={**env,**core.solar_environment_at(at+4,y[:3])}
            _,dyn=core.coupled_rates(y,e,cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd,water_dynamic=water)
            _,steady=core.coupled_rates(y,e,cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd)
            feeder_error=abs((dyn['bus_destiny_load_w']-steady['bus_destiny_load_w'])-(water['electric_power_w']-steady['water_coolant_pump_w']));require(feeder_error<1e-8 and dyn['water_coolant_pump_w']==water['electric_power_w'] and dyn['hydraulic_conductance_w_k']!=steady['hydraulic_conductance_w_k'])
            # Existing HTTP route with temp checkpoint, no real data or state.
            original=server.RESOURCE_STATE;server.RESOURCE_STATE=path
            http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
            def post(data):
                q=urllib.request.Request(origin+'/api/science/workspace',data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(q,timeout=120) as p:return p.status,json.load(p)
                except urllib.error.HTTPError as er:return er.code,json.load(er)
            try:
                before=path.read_bytes();base={'mode':'study','op':'session_advance','revision':z['revision']}
                for bad in (dict(base,mode='real'),dict(base,revision='stale'),dict(base,water_drive=True),dict(base,faults={**z['faults'],'eq_water_valve':0.,'eq_water_bypass':0.})):
                    require(post(bad)[0]==422 and path.read_bytes()==before,'rejected command must not mutate checkpoint')
                prev=z;code,z=post(dict(base,faults={**z['faults'],'eq_loop_water':0.,'eq_water_reserve':1.}));require(code==200 and z['observed'][0]['water_drive_state']==prev['water_drive']);rows.extend(z['observed']);reserve=z['observed'][-1]
                require(reserve['observations']['water_drive']['selected_pump']=='reserve' and reserve['observations']['water_drive']['reserve_speed_rad_s']>90 and 'water_reserve_active' in z['alarms'] and z['alarms']['water_reserve_active']['active'])
                # Restore by actual load (no time evolution); then command stop.
                code,loaded=post({'mode':'study','op':'session_load'});require(code==200 and loaded['water_drive']==z['water_drive'] and loaded['state_epoch']==z['state_epoch']);prev=z
                code,z=post({'mode':'study','op':'session_advance','revision':z['revision'],'faults':{**z['faults'],'eq_water_reserve':0.}});require(code==200 and z['observed'][0]['water_drive_state']==prev['water_drive']);rows.extend(z['observed']);off=z['observed'][-1]
                h=off['observations']['water_drive'];require(h['electric_power_w']==0 and h['work_j']==reserve['observations']['water_drive']['work_j'] and h['stored_energy_j']<reserve['observations']['water_drive']['stored_energy_j'] and h['total_kg_s']>0 and z['alarms']['water_drive_off']['active'])
                # Disconnected reserve rotor has independent analytic decay.
                rotor_error=abs(h['reserve_speed_rad_s']-reserve['observations']['water_drive']['reserve_speed_rad_s']*math.exp(-core.WATER_DRIVE['bearing_ns_m']/core.WATER_DRIVE['rotor_inertia_kg_m2']*4));require(rotor_error<1e-8)
                # Verify actual topology snapshot uses same water state and next
                # shared integrator includes free ship without dropping it.
                code,staged=post({'mode':'study','op':'session_stage_ship','revision':z['revision'],'ship':'soyuz','port':[-5.,0.,0.],'offset':[3.,0.,0.],'relative_velocity':[.008,0.,0.],'relative_spin':[0.,0.,0.],'gap':.005})
                require(code==200 and staged['dimensions']==85 and staged['water_drive']==z['water_drive'] and staged['observed'][-1]['observations']['water_drive']['stored_energy_j']==h['stored_energy_j'])
                code,coast=post({'mode':'study','op':'session_ship_coast','revision':staged['revision'],'duration':.25});require(code==200 and coast['dimensions']==85 and coast['observed'][0]['water_drive_state']==z['water_drive'] and coast['state_epoch']==coast['epoch']+coast['elapsed'])
            finally:http.shutdown();http.server_close();thread.join();server.RESOURCE_STATE=original
            # The old distributed station energy ledger includes actual new
            # rotor/flow energy once, never the pump heat integral a second time.
            def station_energy(row):
                v=r60_energy_values(row);return sum(n for k,n in v.items() if k!='w')-v['w']
            energy=max(abs(station_energy(row)-station_energy(rows[0])) for row in rows);branch=max(abs(row['state'][6]-sum(row['state'][35:37])) for row in rows);power=max(abs(row['observations']['water_drive']['power_residual_w']) for row in rows);mass=max(abs(row['observations']['water_drive']['mass_flow_residual_kg_s']) for row in rows)
            require(energy<1e-4 and branch<1e-5 and power<1e-9 and mass<1e-12)
            native=core.atlas_execute(core.EPOCH,'engineering_research',{'water_drive':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==2)
            native_error=[]
            for item,keys in zip(native['results'],[{'b','h','k','r'},{'h','k','r','w'}]):
                proof=next((x for x in item['arbitrary_input_invariants'] if x['formal_check']['verified'] and {str(k) for k in sp.sympify(x['expression']).free_symbols}==keys),None);require(proof is not None,'Missing native rotor/flow/heat relation');expr=sp.sympify(proof['expression']);sym=sorted(expr.free_symbols,key=str);fn=sp.lambdify(sym,expr,modules='math')
                def value(row):
                    q,w1,w2,a,b,work,heat=row['water_drive_state'];d=core.WATER_DRIVE;vals={'b':-work,'w':work,'r':.5*d['rotor_inertia_kg_m2']*(w1*w1+w2*w2),'k':.5*d['inertance_pa_s2_m3']*q*q,'h':heat};return fn(*(vals[str(k)] for k in sym))
                er=max(abs(value(row)-value(rows[0])) for row in rows);require(er<1e-5);native_error.append(er)
            print('Water drive native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
            print('Water drive contract',json.dumps({'phases':[{k:r[k] for k in ('dt','water_drive_state')}|{'water_drive':r['observations']['water_drive'],'bus_destiny_load_w':r['observations']['bus_destiny_load_w'],'water_loop_k':r['observations']['water_loop_k']} for r in (first,valve,reserve,off)],'station_energy_residual_j':energy,'branch_residual_j':branch,'power_residual_w':power,'flow_residual_kg_s':mass,'feeder_error_w':feeder_error,'analytical_rotor_error_rad_s':rotor_error,'DOP853':{'flow_m3_s':diff[64],'rotor_valve_max':max(diff[65:69]),'work_heat_j':max(diff[69:]),'battery_j':diff[6],'thermal_k':max(diff[[7,37,58,59,60,61,62,63]])},'native_residual_j':native_error,'coast_dimensions':coast['dimensions'],'coast_elapsed':coast['elapsed']},ensure_ascii=False),flush=True)
    check('Shared water drive: rotor/inertance, valve travel, actual bus and heat, native energy, reserve, restart, free ship composition, HTTP',contract)

def hydraulic_mobile_qualification():
    def contract():
        import numpy as np
        from scipy.integrate import solve_ivp
        from scipy.linalg import expm
        req={'mode':'study','op':'hydraulic_network','volume_a_l':10.,'volume_b_l':8.,'volume_c_l':3.,'pressure_a_kpa':100.,'pressure_b_kpa':95.,'pressure_c_kpa':80.,'temperature_a_k':300.,'temperature_b_k':290.,'temperature_c_k':295.,'compliance_l_kpa':.2,'inertance_pa_s2_m3':2e7,'resistance_pa_s_m3':5e7,'pump_head_kpa':40.,'pump_speed':.8,'valve_opening':.8,'return_opening':1.,'leak_opening':.35,'leak_alarm_kg_s':.03,'duration_s':2.,'carrier_geometry':{'nodes_m':[[-3,0,0],[1,1,0],[2,-1,.5]],'edge_bends_m':{'supply':[[-1,0,1]],'return':[[0,2,-1]],'leak':[]},'mobile_arm':True}}
        r=core.workspace_run(req);a,b=r['samples'][0],r['samples'][-1];m=r['model'];c=b['carrier'];require(len(r['final_state'])==38 and b['nodes'][2]['mass_kg']>a['nodes'][2]['mass_kg'] and max(abs(x) for x in c['joint_rates_rad_s'])>1e-8 and max(abs(x) for x in c['reaction_torque_body_nm'])>.001)
        require(r['max_mass_residual_kg']<1e-9 and r['max_energy_residual_j']<1e-5 and r['max_power_residual_w']<1e-7 and max(r['carrier_residuals'].values())<1e-8)
        # Independent RK method on same closed rotating-graph equations.
        # Temperatures do not feed back into this constant-density/constant
        # property mechanical field. Independently integrate the thermal ODE
        # along its DOP853 dense solution, split at each observed sign reversal.
        # Unsplit full-state reference failed 0.01 J thermal tolerance on this
        # case (0.0193 J); do not loosen it or change the plant coefficients.
        from scipy.optimize import brentq
        nn=len(m['nodes']);ne=len(m['edges']);T=2.;y0=np.array(r['initial_state'])
        def mechanical(t,z):
            dz=core.hydraulic_network_rates(z.tolist(),m)[0];dz[nn:2*nn]=[0.]*nn;return dz
        ref=solve_ivp(mechanical,(0,T),y0,method='DOP853',rtol=1e-10,atol=1e-12,max_step=.025,dense_output=True);require(ref.success)
        roots=[];ts=np.linspace(0,T,501)
        for i in range(ne):
            j=2*nn+i
            for ta,tb in zip(ts,ts[1:]):
                if ref.sol(ta)[j]*ref.sol(tb)[j]<0:roots.append(brentq(lambda t:ref.sol(t)[j],ta,tb,xtol=1e-13))
        require(len(roots)==1 and 1.8<roots[0]<2.,'Unexpected sign reversal pattern in frozen fixture')
        def thermal(t,U):
            z=ref.sol(t);V=z[:nn];Q=z[2*nn:2*nn+ne];d=np.zeros(nn)
            for e,q in zip(m['edges'],Q):
                i,j=e['i'],e['j'];source=i if q>=0 else j;dest=j if q>=0 else i;adv=q*U[source]/V[source];d[i]-=adv;d[j]+=adv;d[dest]+=e['resistance']/e['opening']**2*q*q
            return d
        U=y0[nn:2*nn];roots=sorted(set(roots))
        for ta,tb in zip([0.]+roots,roots+[T]):
            tr=solve_ivp(thermal,(ta,tb),U,method='DOP853',rtol=1e-13,atol=1e-8,max_step=.005);require(tr.success);U=tr.y[:,-1]
        refy=ref.y[:,-1].copy();refy[nn:2*nn]=U;diff=np.abs(np.array(r['final_state'])-refy);require(max(diff[:3])<1e-8 and max(diff[3:6])<.01 and max(diff[6:])<1e-5)
        # Independent exact translating limit: one edge aligned through wet COM,
        # scalar Schur inertance L-(rho*d)^2/M and a linear pressure storage.
        st=m['carrier']['reference_state'];attached=m['carrier']['attached'];wet=core.arm_spatial_state(st,{'attached':attached},{},impulse_metric=True);center=wet['center_of_mass_m'];M=wet['mass_total'];rho=1000.;cp=4180.;L=2e7;C=2e-7;R=5e7;H=10000.;p0=100000.;p1=95000.;d=1.;V=.01
        model={'nodes':[{'id':'A','v0':V,'p0':p0,'compliance':C},{'id':'B','v0':V,'p0':p1,'compliance':C}],'edges':[{'id':'pipe','i':0,'j':1,'opening':1.,'head':H,'inertance':L,'resistance':R}],'rho':rho,'cp':cp}
        pos=np.array(center);model['carrier']=core.hydraulic_mobile_prepare(model,{'nodes_m':[(pos-[.5,0,0]).tolist(),(pos+[.5,0,0]).tolist()],'edge_bends_m':{'pipe':[]},'mobile_arm':False});y=[V,V,rho*cp*V*300,rho*cp*V*300,0.,0.]+[0.]*14;y[9]=1.;T=1.;h=.0025
        for i in range(round(T/h)):y=core.rk4_step(lambda z,t:core.hydraulic_network_rates(z,model)[0],y,i*h,h)
        Le=L-rho*rho*d*d/M;lin=np.array([[0,1,0],[-2/(C*Le),-R/Le,(p0-p1+H)/Le],[0,0,0]]);vol,q,_=expm(T*lin)@np.array([0.,0.,1.]);exact=[abs(y[1]-V-vol),abs(y[4]-q),abs(y[6]+rho*d*vol/M),max(abs(x) for x in y[16:19])];require(max(exact)<1e-8)
        # Nonzero body/arm velocities, full SE(3) momentum and COM drift.
        z=r['initial_state'][:];nh=10;z[nh+7:nh+10]=[.1,-.05,.02];z[nh+10:nh+13]=[.01,.02,-.015];z[nh+20:nh+27]=[.001,-.002,.003,-.004,.002,.001,-.003];_,start=core.hydraulic_network_rates(z,m);dt=.001;T2=.05
        for i in range(round(T2/dt)):z=core.rk4_step(lambda x,t:core.hydraulic_network_rates(x,m)[0],z,i*dt,dt)
        _,end=core.hydraulic_network_rates(z,m);c0=start['carrier'];c1=end['carrier'];mov={k:float(max(abs(np.array(c1[k])-c0[k]))) for k in ('linear_momentum_inertial','angular_momentum_origin_inertial')};mov['center_of_mass']=float(max(abs(np.array(c1['center_of_mass_inertial_m'])-c0['center_of_mass_inertial_m']-T2*np.array(c0['linear_momentum_inertial'])/c0['total_mass_kg'])));require(max(mov.values())<1e-6)
        # Existing HTTP route; no saved state, invalid geometry and REAL reject.
        before=server.RESOURCE_STATE.read_bytes() if server.RESOURCE_STATE.exists() else None;http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
        def post(data):
            q=urllib.request.Request(origin+'/api/science/workspace',data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(q,timeout=60) as p:return p.status,json.load(p)
            except urllib.error.HTTPError as e:return e.code,json.load(e)
        short=dict(req,duration_s=.1,carrier_geometry={**req['carrier_geometry'],'mobile_arm':False})
        try:
            code,receipt=post(short);require(code==200 and receipt['samples'][-1]['carrier']['reaction_force_body_n']!=[0.,0.,0.]);require(post(dict(short,mode='real'))[0]==422);require(post(dict(short,carrier_geometry={**short['carrier_geometry'],'nodes_m':[[0,0,0]]*3,'edge_bends_m':{'supply':[],'return':[],'leak':[]}}))[0]==422);require(before==(server.RESOURCE_STATE.read_bytes() if server.RESOURCE_STATE.exists() else None))
        finally:http.shutdown();http.server_close();thread.join()
        print('Mobile hydraulic numeric',json.dumps({'initial':a,'final':b,'carrier_residuals':r['carrier_residuals'],'mass_residual_kg':r['max_mass_residual_kg'],'energy_residual_j':r['max_energy_residual_j'],'power_residual_w':r['max_power_residual_w'],'DOP853_max_differences':diff.tolist(),'thermal_reversal_times_s':roots,'analytic_limit_errors':[float(x) for x in exact],'nonzero_twist_residuals':mov,'model':m,'step_s':r['step_s']},ensure_ascii=False),flush=True)
        native=core.atlas_execute(core.EPOCH,'engineering_research',{'mobile_hydraulics':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==4)
        import sympy as sp
        for item,axes in zip(native['results'],[{'a','s','x','y'},{'r','s'},{'p','q'},{'e','h','k','w'}]):require(any(axes.issubset({str(k) for k in sp.sympify(v['expression']).free_symbols}) and v['formal_check']['verified'] for v in item['arbitrary_input_invariants']),'Missing native mobile relation')
        print('Mobile hydraulic native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
    check('Mobile hydraulic graph: spatial momentum, wet metric, variable reservoirs, passive 7R, energy, analytic limit, HTTP and native relations',contract)

def water_pressure_qualification():
    """Finite pressure ring in the existing session; closed graph, shared bus,
    pressure energy and exact checkpoint refinement. No carrier closure."""
    def contract():
        import numpy as np,tempfile,sympy as sp
        from scipy.linalg import expm
        from scipy.integrate import solve_ivp
        # Independent assembled incidence matrix and exact linear evolution.
        errors=[]
        for n in (2,4,8):
            L=core.WATER_DRIVE['inertance_pa_s2_m3']/n;C=core.WATER_PRESSURE['total_compliance_m3_pa']/n
            B=np.zeros((n,n))
            for i in range(n):B[i,i]+=1;B[(i-1)%n,i]-=1
            A=np.block([[np.zeros((n,n)),-B.T/L],[B/C,np.zeros((n,n))]])
            p=1000*np.cos(2*np.pi*np.arange(n)/n);x=np.r_[np.zeros(n),p].tolist()
            def rhs(z,t):
                a,b,o=core.hydraulic_pressure_ring(z[:n],z[n:],0.,[0.]*n,L,C)
                require(abs(o['fluid_power_residual_w'])<1e-9 and abs(o['volume_rate_residual_m3_s'])<1e-12)
                return a+b
            def run(dt):
                y=x[:]
                for j in range(round(1/dt)):y=core.rk4_step(rhs,y,j*dt,dt)
                return np.array(y)
            exact=expm(A)@np.array(x);e1=max(abs(run(.0125)[n:]-exact[n:]));e2=max(abs(run(.00625)[n:]-exact[n:]));require(e1<.1 and e2<e1/8,'Ring linear convergence');errors.append((n,float(e1),float(e2)))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json'
            initial={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[0.,0.,0.],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1},'water_drive':True}
            prev=server.resource_session(initial,path);require(prev['dimensions']==71)
            original=server.RESOURCE_STATE;server.RESOURCE_STATE=path
            http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
            def post(data):
                q=urllib.request.Request(origin+'/api/science/workspace',data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(q,timeout=120) as p:return p.status,json.load(p)
                except urllib.error.HTTPError as er:return er.code,json.load(er)
            def advance(z,**kw):
                code,v=post({'mode':'study','op':'session_advance','revision':z['revision'],**kw});require(code==200,str(v.get('error')));return v
            try:
                before=path.read_bytes();base={'mode':'study','op':'session_advance','revision':prev['revision'],'water_drive':'distributed'}
                for bad in (dict(base,mode='real'),dict(base,revision='stale')):require(post(bad)[0]==422 and before==path.read_bytes())
                z=advance(prev,water_drive='distributed');first=z['observed'][0];require(z['dimensions']==78 and first['state']==prev['observed'][-1]['state'] and first['water_drive_state']==core.water_pressure_refine(prev['water_drive']))
                require(abs(first['observations']['water_drive']['stored_energy_j']-prev['observed'][-1]['observations']['water_drive']['stored_energy_j'])<1e-12)
                rows=list(z['observed']);snapshot=json.loads(path.read_text());cfg=snapshot['config'];ctrl=core.coupled_control(cfg['control'],4.)
                faults={**z['faults'],'eq_water_valve':.2,'eq_water_bypass':1.};cmd={'target_rad':list(map(math.radians,snapshot['arm_target'])),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':snapshot['attached']};at=snapshot['epoch']+snapshot['elapsed'];env=snapshot['environment']
                def rhs(t,x):
                    y=x[:64].tolist();wd,obs=core.water_drive_rates(x[64:].tolist(),y,faults)
                    r,_=core.coupled_rates(y,{**env,**core.solar_environment_at(at+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd,water_dynamic=obs)
                    return r+wd
                ref=solve_ivp(rhs,(0.,4.),snapshot['state']+snapshot['water_drive'],method='DOP853',rtol=1e-10,atol=1e-11,max_step=.05);require(ref.success)
                prev=z;z=advance(z,faults=faults);require(z['observed'][0]['water_drive_state']==prev['water_drive']);rows.extend(z['observed']);valve=z['observed'][-1];diff=np.abs(np.array(valve['state']+z['water_drive'])-ref.y[:,-1]);require(max(diff[71:75])<.1 and max(diff[[64,75,76,77]])<1e-8 and max(diff[69:71])<1e-3 and diff[6]<.1 and max(diff[[7,37,58,59,60,61,62,63]])<1e-4)
                before=path.read_bytes();base={'mode':'study','op':'session_advance','revision':z['revision']}
                for bad in (dict(base,water_drive='distributed'),dict(base,faults={**z['faults'],'eq_water_valve':0.,'eq_water_bypass':0.})):require(post(bad)[0]==422 and before==path.read_bytes())
                z=advance(z,faults={**z['faults'],'eq_loop_water':0.,'eq_water_reserve':1.});rows.extend(z['observed']);reserve=z['observed'][-1];require(reserve['observations']['water_drive']['reserve_speed_rad_s']>90)
                z=advance(z,faults={**z['faults'],'eq_water_reserve':0.});rows.extend(z['observed']);off=z['observed'][-1];require(off['observations']['water_drive']['electric_power_w']==0 and off['observations']['water_drive']['stored_energy_j']<reserve['observations']['water_drive']['stored_energy_j'])
                code,loaded=post({'mode':'study','op':'session_load'});require(code==200 and loaded['water_drive']==z['water_drive'])
                code,staged=post({'mode':'study','op':'session_stage_ship','revision':z['revision'],'ship':'soyuz','port':[-5.,0.,0.],'offset':[3.,0.,0.],'relative_velocity':[.008,0.,0.],'relative_spin':[0.,0.,0.],'gap':.005});require(code==200 and staged['dimensions']==92 and staged['water_drive']==z['water_drive'])
                code,coast=post({'mode':'study','op':'session_ship_coast','revision':staged['revision'],'duration':.25});require(code==200 and coast['dimensions']==92 and coast['observed'][0]['water_drive_state']==z['water_drive'])
            finally:http.shutdown();http.server_close();thread.join();server.RESOURCE_STATE=original
            def stat(row):
                v=r60_energy_values(row);return sum(n for k,n in v.items() if k!='w')-v['w']
            rr=[r['observations']['water_drive'] for r in rows];rings=[a['pressure_ring'] for a in rr];energy=max(abs(stat(r)-stat(rows[0])) for r in rows);power=max(abs(a['power_residual_w']) for a in rr);fluid=max(abs(a['fluid_power_residual_w']) for a in rings);vol=max(abs(a['total_volume_delta_m3']) for a in rings);balance=max(abs(r['observations']['water_hydraulic_network']['balance']) for r in rows)
            require(energy<1e-4 and power<1e-9 and fluid<1e-9 and vol<1e-12 and balance<1e-12 and max(a['pressure_span_pa'] for a in rings)>10000 and max(abs(a['inventory_rate_kg_s']) for a in rings)>1e-5)
            # Diagnostic operates on actual pressure reading, not simulated telemetry.
            from copy import deepcopy
            alarm=deepcopy(rows[0]);alarm['observations']['water_drive']['pressure_ring']['node_pressure_pa'][1]=151000.;require('water_pressure_node_2' in server.resource_fdir(alarm,True,True))
            native=core.atlas_execute(core.EPOCH,'engineering_research',{'water_pressure':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==2)
            residuals=[]
            for item,keys in zip(native['results'],[{'a','b','c','d'},{'e','h','k','w'}]):
                proof=next((x for x in item['arbitrary_input_invariants'] if x['formal_check']['verified'] and {str(k) for k in sp.sympify(x['expression']).free_symbols}==keys),None);require(proof is not None,'Missing native pressure relation');expr=sp.sympify(proof['expression']);sym=sorted(expr.free_symbols,key=str);fn=sp.lambdify(sym,expr,modules='math')
                def value(o,g):
                    vals=dict(zip('abcd',g['node_volume_delta_m3']));vals.update(e=g['pressure_energy_j'],k=o['stored_energy_j']-g['pressure_energy_j'],h=o['heat_j'],w=o['work_j']);return fn(*(vals[str(k)] for k in sym))
                e=max(abs(value(o,g)-value(rr[0],rings[0])) for o,g in zip(rr,rings));require(e<1e-5);residuals.append(e)
            print('Water pressure native',json.dumps({'input':native['input'],'results':[{k:a[k] for k in ('id','arbitrary_input_invariants')} for a in native['results']]},ensure_ascii=False),flush=True)
            print('Water pressure contract',json.dumps({'linear_exact_errors_pa':errors,'station_energy_residual_j':energy,'power_residual_w':power,'fluid_power_residual_w':fluid,'total_volume_delta_m3':vol,'station_flow_residual_kg_s':balance,'DOP853_pressure_pa':max(diff[71:75]),'DOP853_flow_m3_s':max(diff[[64,75,76,77]]),'DOP853_work_heat_j':max(diff[69:71]),'native_residuals':residuals,'samples':[{'t_s':r['dt'],'pressure_pa':g['node_pressure_pa'],'flow_m3_s':g['edge_flow_m3_s'],'pressure_energy_j':g['pressure_energy_j'],'power_w':o['electric_power_w'],'stored_j':o['stored_energy_j']} for r,o,g in zip(rows,rr,rings)],'max_sample_pressure_pa':max(max(g['node_pressure_pa']) for g in rings),'min_sample_pressure_pa':min(min(g['node_pressure_pa']) for g in rings),'coast_dimensions':coast['dimensions']},ensure_ascii=False),flush=True)
    check('Shared finite pressure ring: analytic graph, energy, refinement, HTTP, DOP853, native balances, ship',contract)

def spatial_water_qualification(receipt=None):
    """One active 78D trajectory, signed projected balances, HTTP and restart."""
    def contract():
        import numpy as np,tempfile
        from scipy.integrate import solve_ivp
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'state.json';original=server.RESOURCE_STATE;server.RESOURCE_STATE=path
            http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
            def post(data):
                q=urllib.request.Request(origin+'/api/science/workspace',data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(q,timeout=180) as p:return p.status,json.load(p)
                except urllib.error.HTTPError as er:return er.code,json.load(er)
            def ok(data):
                code,z=post(data);require(code==200,str(z.get('error')));return z
            try:
                initial={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[.2,-.3,.4],'arm_target':[a+.1 if i==1 else a for i,a in enumerate(core.ARM_INITIAL)],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1},'water_drive':'spatial'}
                z=ok(initial);require(z['dimensions']==78 and z['water_spatial'] and z['water_spatial_model']==core.water_spatial_descriptor());rows=list(z['observed']);first=rows[0];a=rows[-1];snap=json.loads(path.read_text());before=path.read_bytes();base={'mode':'study','op':'session_advance','revision':z['revision']}
                for bad in (dict(base,mode='real'),dict(base,revision='stale'),dict(base,water_drive='distributed'),dict(base,water_drive='spatial'),dict(base,faults={**z['faults'],'eq_water_valve':0.,'eq_water_bypass':0.}),{'mode':'study','op':'session_stage_ship','revision':z['revision'],'ship':'soyuz','port':[-5.,0.,0.],'offset':[3.,0.,0.],'relative_velocity':[.008,0.,0.],'relative_spin':[0.,0.,0.],'gap':.005}):require(post(bad)[0]==422 and path.read_bytes()==before,'rejected command altered state')
                faults={**z['faults'],'eq_loop_water':0.,'eq_water_reserve':1.,'eq_water_valve':.2,'eq_water_bypass':1.};prev=z;z=ok(dict(base,faults=faults));rows.extend(z['observed']);b=z['observed'][-1];require(z['observed'][0]['state']==a['state'] and z['observed'][0]['water_drive_state']==prev['water_drive'] and b['observations']['water_drive']['reserve_speed_rad_s']>90)
                cfg=snap['config'];ctrl=core.coupled_control(cfg['control'],4.);env=snap['environment'];cmd={'target_rad':list(map(math.radians,snap['arm_target'])),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':[]};at=snap['epoch']+snap['elapsed'];model=core.water_spatial_prepare(snap['state'])
                def rhs(t,x):
                    y=x[:64].tolist();r,o=core.coupled_rates(y,{**env,**core.solar_environment_at(at+t,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd,water_spatial=model,water_state=x[64:].tolist());return r+o['water_drive']['spatial_state_rates']
                ref=solve_ivp(rhs,(0.,1.),snap['state']+snap['water_drive'],method='DOP853',rtol=2e-10,atol=2e-11,max_step=.05);require(ref.success);target=z['observed'][1];diff=np.abs(np.array(target['state']+target['water_drive_state'])-ref.y[:,-1]);require(max(diff[71:75])<.1 and max(diff[[64,75,76,77]])<1e-8 and max(diff[14:20])<1e-7 and max(diff[44:58])<1e-7 and max(diff[69:71])<1e-3,'DOP853 mismatch')
                y=snap['state'];wd,oldreport=core.water_drive_rates(snap['water_drive'],y,faults);old,_=core.coupled_rates(y,{**env,**core.solar_environment_at(at,y[:3])},cfg['angle'],cfg['fan'],control=ctrl,resource_faults=faults,spatial_command=cmd,water_dynamic=oldreport);new=rhs(0,np.array(y+snap['water_drive']));delta=max(abs(x-v) for x,v in zip(old[14:17],new[14:17]));require(delta>1e-10,'spatial carrier did not affect angular acceleration')
                prev=z;z=ok({'mode':'study','op':'session_advance','revision':z['revision'],'faults':{**z['faults'],'eq_water_reserve':0.}});rows.extend(z['observed']);off=z['observed'][-1];h=off['observations']['water_drive'];require(h['electric_power_w']==0 and h['work_j']==b['observations']['water_drive']['work_j'] and h['stored_energy_j']<b['observations']['water_drive']['stored_energy_j'] and h['reserve_speed_rad_s']>0)
                loaded=ok({'mode':'study','op':'session_load'});require(loaded['water_drive']==z['water_drive'] and loaded['observed'][-1]['state']==off['state'] and loaded['water_spatial_model']==z['water_spatial_model'] and loaded['revision']==z['revision'])
            finally:http.shutdown();http.server_close();thread.join();server.RESOURCE_STATE=original
            def energy(row):
                d=r60_energy_values(row);return sum(v for k,v in d.items() if k!='w')-d['w']
            e=max(abs(energy(r)-energy(first)) for r in rows);bs=max(abs(r['state'][6]-sum(r['state'][35:37])) for r in rows);h=[r['observations']['water_drive'] for r in rows];c=[a['carrier'] for a in h];mom=max(np.max(np.abs(np.array(b['angular_momentum_origin_inertial'])-np.array(r['state'][32:35]))) for r,b in zip(rows,c));p=max(max(map(abs,b['linear_momentum_inertial'])) for b in c);bal=max(max(map(abs,b['reaction_balance_residual'])) for b in c);mat=max(abs(b['fluid_mass_kg']-c[0]['fluid_mass_kg']) for b in c);kin=max(abs(r['state'][40]-b['carrier_kinetic_correction_j']) for r,b in zip(rows,c));pow=max(abs(a['spatial_mechanical_power_residual_w']) for a in h);pump=max(abs(a['power_residual_w']) for a in h);vol=max(abs(a['pressure_ring']['total_volume_delta_m3']) for a in h)
            report={'energy_residual_j':e,'battery_branch_residual_j':bs,'angular_impulse_residual_nms':float(mom),'internal_linear_momentum_residual_kg_m_s':p,'reaction_residual':bal,'fluid_mass_residual_kg':mat,'kinetic_integral_error_j':kin,'mechanical_power_residual_w':pow,'pump_power_residual_w':pump,'volume_residual_m3':vol,'mechanical_rhs_delta_rad_s2':delta,'DOP853':{'pressure_pa':max(diff[71:75]),'flow_m3_s':max(diff[[64,75,76,77]]),'body_wheel':max(diff[14:20]),'arm':max(diff[44:58]),'work_heat_j':max(diff[69:71])}}
            print('Spatial water residuals',json.dumps(report),flush=True)
            require(e<1e-4 and bs<1e-5 and mom<1e-7 and p<1e-10 and bal<1e-8 and mat<1e-9 and kin<1e-6 and pow<1e-8 and pump<1e-8 and vol<1e-12,'global mechanics/energy balance')
            require(max(abs(a['carrier_power_w']) for a in h)>1e-9 and max(abs(r['state'][17]) for r in rows)>1e-5 and max(abs(r['state'][51+i]) for i in range(7) for r in rows)>1e-6 and max(abs(b['reaction_torque_body_nm'][2]) for b in c)>.01)
            native=receipt if receipt is not None else core.atlas_execute(core.EPOCH,'engineering_research',{'spatial_water':True,'action_budget':3,'monomial_budget':90});require(native['seal']['status']=='PASS_SIGNED_RELEASE' and len(native['results'])==2)
            inv=[(r['id'],p['expression'],p['candidate_digest'],p['formal_check']['verified']) for r in native['results'] for p in r['arbitrary_input_invariants']];require(len(inv)>=2 and all(x[-1] for x in inv))
            report.update(native=inv,samples=[{'t_s':r['dt'],'pressure_pa':a['pressure_ring']['node_pressure_pa'],'flow_m3_s':a['pressure_ring']['edge_flow_m3_s'],'mass_kg':a['node_mass_kg'],'force_n':a['carrier_force_n'],'torque_nm':a['carrier_torque_nm'],'power_to_carrier_w':a['carrier_power_w'],'pump_power_w':a['electric_power_w'],'rotor_speeds_rad_s':[a['primary_speed_rad_s'],a['reserve_speed_rad_s']],'wheel_nms':r['state'][17:20],'joint_rad_s':r['state'][51:58],'total_momentum_local_nms':a['carrier']['angular_momentum_origin_inertial'],'carrier_kinetic_correction_j':a['carrier']['carrier_kinetic_correction_j']} for r,a in zip(rows,h)])
            print('Spatial water contract',json.dumps(report,ensure_ascii=False),flush=True)
    check('Shared spatial water: active wheels/7R, COM, energy, DOP853, HTTP, restart, native',contract)


def scientific_campaign_protocol():
    """Frozen numerical challenge; no measured or reference outputs supplied."""
    f={**{k:1. for k in core.EQUIPMENT_FACTORS},'eq_filter':1.,'eq_thermal_priority':1.,'eq_loop_water':.7,'eq_water_reserve':0.,'eq_water_valve':.65,'eq_water_bypass':.35}
    return {'campaign':'R85-SCI-02','core_sha256':hashlib.sha256(Path(core.__file__).read_bytes()).hexdigest(),'epoch':core.EPOCH+417.,'angle_deg':0.,'fan_w':105.,'duration_s':12.,'step_s':.0125,
      'control':{'target':[.31,-.23,.17],'torque_limit':.25,'extended':True},'arm_target_deg':[v+(.15 if i==1 else -.12 if i==3 else 0.) for i,v in enumerate(core.ARM_INITIAL)],
      'fault_plan':[(0.,f),(3.75,{**f,'eq_loop_water':0.,'eq_water_reserve':.8,'eq_water_valve':.35,'eq_water_bypass':.65}),(7.25,{**f,'eq_loop_water':0.,'eq_water_reserve':0.,'eq_water_valve':.8,'eq_water_bypass':.2}),(10.,{**f,'eq_loop_water':.5,'eq_water_valve':.9,'eq_water_bypass':.1})],
      'sample_times_s':[1.,2.,3.,3.75,4.,5.,6.,7.,7.25,8.,9.,10.,11.,12.],
      'tolerances':{'pressure_pa':.1,'flow_m3_s':1e-8,'omega_rad_s':1e-7,'arm_rad':1e-7,'energy_j':1e-4},
      'reference':{'method':'DOP853','rtol':2e-10,'atol':2e-11,'max_step':.05,'same_rhs':True,'split_at_commands':True},'baseline':'R83 distributed water, no carrier reaction; identical other inputs','claim_boundary':'Numerical holdout with ordered freeze, not independently blinded experiment or physical measurements; no actual ISS prediction.'}


def scientific_canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def scientific_campaign():
    import numpy as np,tempfile,time
    from scipy.integrate import solve_ivp
    protocol=scientific_campaign_protocol();pd=hashlib.sha256(scientific_canonical(protocol)).hexdigest()
    print('SCIENCE_PROTOCOL',pd,scientific_canonical(protocol).decode(),flush=True)
    t0=protocol['epoch'];T=protocol['duration_s'];step=protocol['step_s'];angle=protocol['angle_deg'];fan=protocol['fan_w'];ctrl=core.coupled_control(protocol['control'],T)
    cmd={'target_rad':list(map(math.radians,protocol['arm_target_deg'])),'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':[]}
    plan=protocol['fault_plan'];water=core.water_pressure_refine(core.water_drive_initial(plan[0][1]));settings=dict(step=step,control=ctrl,sample_times=protocol['sample_times_s'],fault_plan=plan,spatial_path=lambda t:cmd,live_environment=True,thermal_network=True,priority_load=True,distributed_network=True,physical_network=True,water_drive=water)
    start=time.perf_counter();forecast=core.coupled_preview(t0,angle,fan,T,water_spatial=True,**settings);runtime=time.perf_counter()-start
    def series(out):return [{'t':r['dt'],'x':r['state']+r['water_drive_state']} for r in out['samples']]
    frozen=series(forecast);fd=hashlib.sha256(scientific_canonical(frozen)).hexdigest()
    # Persist only within a temporary directory: reference evaluation starts AFTER this write.
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'frozen_prediction.json';f.write_bytes(scientific_canonical(frozen));require(hashlib.sha256(f.read_bytes()).hexdigest()==fd)
        print('SCIENCE_PREDICTION',fd,'samples',len(frozen),'seconds',runtime,flush=True)
        times=np.array([v['t'] for v in frozen]);y=np.array(frozen[0]['x']);env=forecast['environment'];model=core.water_spatial_prepare(y[:64].tolist());reference=[y.copy()];evals=0
        for i,(lo,faults) in enumerate(plan):
            hi=plan[i+1][0] if i+1<len(plan) else T;ts=times[(times>lo)&(times<=hi)]
            def rhs(offset,x):
                s=x[:64].tolist();r,o=core.coupled_rates(s,{**env,**core.solar_environment_at(t0+offset,s[:3])},angle,fan,control=ctrl,resource_faults=faults,spatial_command=cmd,water_spatial=model,water_state=x[64:].tolist());return r+o['water_drive']['spatial_state_rates']
            sol=solve_ivp(rhs,(lo,hi),y,t_eval=ts,method='DOP853',rtol=protocol['reference']['rtol'],atol=protocol['reference']['atol'],max_step=protocol['reference']['max_step'])
            require(sol.success,str(sol.message));reference.extend(sol.y.T);y=sol.y[:,-1];evals+=sol.nfev
        ref=np.asarray(reference);pred=np.asarray([v['x'] for v in frozen]);require(ref.shape==pred.shape and hashlib.sha256(f.read_bytes()).hexdigest()==fd)
        baseline=core.coupled_preview(t0,angle,fan,T,water_spatial=False,**settings);base=np.array([v['x'] for v in series(baseline)])
        def errors(a):
            d=np.abs(a-ref);return {'pressure_pa':float(np.max(d[:,71:75])),'flow_m3_s':float(np.max(d[:,[64,75,76,77]])),'omega_rad_s':float(np.max(d[:,14:17])),'arm_rad':float(np.max(d[:,44:51]))}
        err=errors(pred);baseerr=errors(base)
        energy=[sum(v for k,v in r60_energy_values(r).items() if k!='w')-r['state'][9] for r in forecast['samples']];err['energy_j']=max(abs(v-energy[0]) for v in energy)
        passed=all(v<=protocol['tolerances'][k] for k,v in err.items());baseline_met=all(v<=protocol['tolerances'][k] for k,v in baseerr.items())
        result={'protocol_digest':pd,'prediction_digest':fd,'reference_digest':hashlib.sha256(scientific_canonical(ref.tolist())).hexdigest(),'status':'PASS_SCOPED' if passed else 'FAIL_SCOPED','errors':err,'baseline_errors':baseerr,'baseline_meets_numeric_criteria':baseline_met,'reference_rhs_evaluations':evals,'forecast_runtime_s':runtime,'frozen_prediction':frozen,'reference':ref.tolist(),'scope':protocol['claim_boundary']}
        print('SCIENCE_RESULT',json.dumps(result,ensure_ascii=False),flush=True)
        require(passed,'predeclared numerical criteria not met')


def scientific_rigid_benchmark(*,basilisk=False):
    """Optional independent BSK runner; never silently substitutes DOP853."""
    import numpy as np, importlib.metadata as md
    from scipy.spatial.transform import Rotation
    from scipy.integrate import solve_ivp
    I=np.array(core.COUPLED_INERTIA,float);T=20.;h=.0125;cases=[[0.,0.,.03],[.011,-.017,.023]]
    protocol={'cases':cases,'inertia_kg_m2':I.tolist(),'mass_kg':10000.,'initial_quaternion_wxyz':[1.,0.,0.,0.],'duration_s':T,'step_s':h,'external_torque':0,'gravity':False,'wheel_momentum':[0.,0.,0.],'omega_tolerance_rad_s':1e-8,'orientation_tolerance_rad':1e-7}
    print('RIGID_PROTOCOL',hashlib.sha256(scientific_canonical(protocol)).hexdigest(),json.dumps(protocol),flush=True)
    out=[];env={'target_quaternion':[1.,0.,0.,0.],'attitude_basis':np.eye(3).tolist()};params=core.coupled_parameters();ctrl=core.coupled_control({'target':[0.,0.,0.],'torque_limit':.25},T)
    for w0 in cases:
        y=[0.]*10+[1.,0.,0.,0.]+w0+[0.]*3
        def rhs(x,t):return [0.]*10+core.coupled_wheel3(x,env,params,ctrl,powered=False)[3]
        for k in range(round(T/h)):y=core.rk4_step(rhs,y,k*h,h)
        out.append({'q':y[10:14],'omega':y[14:17]})
    print('RIGID_PREDICTION',hashlib.sha256(scientific_canonical(out)).hexdigest(),json.dumps(out),flush=True)
    def rso_rotation(q):return Rotation.from_quat([*q[1:],q[0]])
    def compare(pr,rot,w):return {'omega_rad_s':float(np.max(np.abs(np.asarray(pr['omega'])-w))),'orientation_rad':float((rso_rotation(pr['q']).inv()*rot).magnitude())}
    rows=[]
    if basilisk:
        try:
            from Basilisk.simulation import spacecraft
            from Basilisk.utilities import SimulationBaseClass,macros,RigidBodyKinematics
        except ImportError as e:
            print('BASILISK_BLOCKED',repr(e),flush=True);raise
        for w0,pr in zip(cases,out):
            sim=SimulationBaseClass.SimBaseClass();proc=sim.CreateNewProcess('benchmarkProcess');proc.addTask(sim.CreateNewTask('benchmarkTask',macros.sec2nano(h)))
            sc=spacecraft.Spacecraft();sc.ModelTag='rigidBenchmark';sc.hub.mHub=protocol['mass_kg'];sc.hub.r_BcB_B=[[0.],[0.],[0.]];sc.hub.IHubPntBc_B=np.diag(I).tolist();sc.hub.sigma_BNInit=[[0.],[0.],[0.]];sc.hub.omega_BN_BInit=[[v] for v in w0];sc.hub.r_CN_NInit=[[0.],[0.],[0.]];sc.hub.v_CN_NInit=[[0.],[0.],[0.]];sim.AddModelToTask('benchmarkTask',sc);rec=sc.scStateOutMsg.recorder(macros.sec2nano(h));sim.AddModelToTask('benchmarkTask',rec);sim.InitializeSimulation();sim.ConfigureStopTime(macros.sec2nano(T));sim.ExecuteSimulation();require(int(rec.times()[-1])==macros.sec2nano(T),'BSK endpoint clock');rot=Rotation.from_matrix(np.asarray(RigidBodyKinematics.MRP2C(rec.sigma_BN[-1])).T);rows.append(compare(pr,rot,rec.omega_BN_B[-1]))
        kind='Basilisk '+md.version('bsk')
    else:
        # Independent analytic principal-axis control and DOP853 on Euler's equations,
        # integrated in rotation-matrix coordinates instead of RSO quaternions.
        rows.append(compare(out[0],Rotation.from_rotvec(np.array(cases[0])*T),cases[0]))
        def ref(t,x):
            R=x[:9].reshape(3,3);w=x[9:];a,b,c=w;S=np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]]);return np.r_[(R@S).ravel(),-np.cross(w,I*w)/I]
        s=solve_ivp(ref,(0.,T),np.r_[np.eye(3).ravel(),cases[1]],method='DOP853',rtol=1e-12,atol=1e-13);require(s.success);z=s.y[:,-1];rows.append(compare(out[1],Rotation.from_matrix(z[:9].reshape(3,3)),z[9:]));kind='analytic principal axis + DOP853 independent Euler/DCM equations; NOT Basilisk'
    print('RIGID_RESULT',json.dumps({'reference':kind,'errors':rows,'status':'PASS_SCOPED' if all(r['omega_rad_s']<=protocol['omega_tolerance_rad_s'] and r['orientation_rad']<=protocol['orientation_tolerance_rad'] for r in rows) else 'FAIL_SCOPED'}),flush=True)
    require(all(r['omega_rad_s']<=protocol['omega_tolerance_rad_s'] and r['orientation_rad']<=protocol['orientation_tolerance_rad'] for r in rows))



def scientific_passive_requests():
    """Frozen exact premises from the R85 ring, not candidate functions."""
    return {'task': 'engineering_research', 'action_budget': 3, 'monomial_budget': 150, 'fields': [{'id': 'R85_four_node_passive_arbitrary_pressure_losses', 'coordinates': ['p0', 'p1', 'p2', 'p3', 'q0', 'q1', 'q2', 'q3', 'h', 'd0', 'd1', 'd2', 'd3'], 'evolution': {'p0': '(1/5)*(q0-q1)', 'p1': '(1/5)*(q1-q2)', 'p2': '(1/5)*(q2-q3)', 'p3': '(1/5)*(q3-q0)', 'q0': '(20)*(p3-p0-d0)', 'q1': '(20)*(p0-p1-d1)', 'q2': '(20)*(p1-p2-d2)', 'q3': '(20)*(p2-p3-d3)', 'h': '(10)*(q0*d0+q1*d1+q2*d2+q3*d3)', 'd0': '0', 'd1': '0', 'd2': '0', 'd3': '0'}, 'inputs': ['d0', 'd1', 'd2', 'd3']}], 'scope': 'R85 actual ring with head zero and spatial coupling disabled (fixed carrier); pressure and flow SI scales 100000 Pa, 0.0001 m3/s. Dissipation pressure channels arbitrary; no candidate supplied. Study any history with q_i*d_i>=0. Not full 78D or topology.'}, [{'task': 'engineering_research', 'action_budget': 3, 'monomial_budget': 40, 'fields': [{'id': 'R85_passive_alternating_ring_mode', 'coordinates': ['p', 'q', 'h', 'd'], 'evolution': {'p': '2*q/5', 'q': '-20*d - 40*p', 'h': '40*d*q', 'd': '0'}, 'inputs': ['d']}], 'scope': 'Exact invariant alternating subspace of frozen four-node ring; pressure-drop input alternating with q*d>=0. Fixed carrier, head zero. No supplied target. Full graph and hybrid topology remain open.'}, {'task': 'engineering_research', 'action_budget': 3, 'monomial_budget': 90, 'fields': [{'id': 'R85_passive_mean_ring_mode', 'coordinates': ['p', 'q', 'h', 'd'], 'evolution': {'p': '0', 'q': '-20*d', 'h': '40*d*q', 'd': '0'}, 'inputs': ['d']}, {'id': 'R85_passive_pair_ring_mode', 'coordinates': ['pc', 'ps', 'qc', 'qs', 'h', 'dc', 'ds'], 'evolution': {'pc': 'qc/5 - qs/5', 'ps': 'qc/5 + qs/5', 'qc': '-20*dc - 20*pc - 20*ps', 'qs': '-20*ds + 20*pc - 20*ps', 'h': '20*dc*qc + 20*ds*qs', 'dc': '0', 'ds': '0'}, 'inputs': ['dc', 'ds']}], 'scope': 'Exact real cyclic mode restrictions of the frozen equal-C/L ring. Linear decomposition of pressure and flow derivatives, orthogonal decomposition of pressure-drop power. No candidate function supplied; modes may exchange signed modal dissipation; only total dissipativity is assumed.'}, {'task': 'engineering_research', 'action_budget': 3, 'monomial_budget': 40, 'fields': [{'id': 'R85_passive_pair_real_submode_0', 'coordinates': ['p', 'q', 'h', 'd'], 'evolution': {'p': '2*q/5', 'q': '-20*d - 20*p', 'h': '20*d*q', 'd': '0'}, 'inputs': ['d']}], 'scope': 'Both exact isomorphic submodes of pair representation, p=pc+ps or ps-pc, q=qc or qs, h integral of the respective pressure-drop work; verify equality of pulled-back dynamics. No candidate supplied.'}]


def scientific_passive_composition(receipts=None):
    """Compose native modal results; independent exact verification on the source ring.
    No candidate generator outside Atlas. Scope: fixed carrier, zero head, equal C/L.
    """
    import sympy as sp
    full, requests=scientific_passive_requests()
    require(core.WATER_PRESSURE['nodes']==4 and core.WATER_PRESSURE['reference_pa']==100000. and core.WATER_PRESSURE['total_compliance_m3_pa']==2e-8 and core.WATER_DRIVE['inertance_pa_s2_m3']==2e8,'source parameters changed')
    field=full['fields'][0]; sy={x:sp.Symbol(x) for x in field['coordinates']}; F={sy[k]:sp.sympify(v,locals=sy) for k,v in field['evolution'].items()}; P=[sy['p'+str(i)] for i in range(4)]; Q=[sy['q'+str(i)] for i in range(4)]; D=[sy['d'+str(i)] for i in range(4)]; H=sy['h']
    def lie(e):return sp.expand(sum(sp.diff(e,x)*v for x,v in F.items()))
    require(all(F[P[i]]==sp.expand((Q[i]-Q[(i+1)%4])/5) and F[Q[i]]==sp.expand(20*(P[i-1]-P[i]-D[i])) for i in range(4)))
    require(sp.expand(F[H]-10*sum(q*d for q,d in zip(Q,D)))==0)
    def modes(a):return sum(a)/4,(a[0]-a[1]+a[2]-a[3])/4,(a[0]-a[2])/2,(a[1]-a[3])/2
    pm,pa,pc,ps=modes(P);qm,qa,qc,qs=modes(Q);dm,da,dc,ds=modes(D)
    maps=[(requests[0]['fields'][0],{'p':pa,'q':qa,'d':da}),(requests[1]['fields'][0],{'p':pm,'q':qm,'d':dm}),(requests[2]['fields'][0],{'p':pc+ps,'q':qc,'d':dc}),(requests[2]['fields'][0],{'p':ps-pc,'q':qs,'d':ds})]
    heat=0
    for f,mp in maps:
        sub={sp.Symbol(k):v for k,v in mp.items()}
        for k,v in mp.items():require(sp.expand(lie(v)-sp.sympify(f['evolution'][k]).subs(sub,simultaneous=True))==0,'exact modal pullback')
        heat+=sp.sympify(f['evolution']['h']).subs(sub,simultaneous=True)
    require(sp.expand(heat-F[H])==0,'heat channel composition')
    if receipts is None:receipts=[core.atlas_worker_call(r,180) for r in requests]
    require(len(receipts)==len(requests)); found={}
    for r,rec in zip(requests,receipts):
        require(rec['input']==r and rec['seal']['signature_valid'] and rec['seal']['controlled_contents_valid'] and not rec['memory_commit_requested'],'native receipt binding')
        for result in rec['results']:found[result['id']]=result
    V=0; proofs=[]
    for f,mp in maps:
        h=sp.Symbol('h'); p,q=sp.symbols('p q'); candidates=[]
        for row in found[f['id']]['arbitrary_input_invariants']:
            if not row['formal_check']['verified']:continue
            e=sp.sympify(row['expression']);a=sp.diff(e,h)
            if not a.is_Rational or a==0:continue
            v=sp.expand(e/a-h)
            if not v.free_symbols<={p,q} or not v or not all(sum(mon)==2 for mon,coef in sp.Poly(v,p,q).terms()):continue
            require(sp.expand(sum(sp.diff(e,sp.Symbol(k))*sp.sympify(w) for k,w in f['evolution'].items()))==0)
            candidates.append((v,row))
        require(bool(candidates),'native storage representative absent')
        v,row=candidates[0];V+=v.subs({p:mp['p'],q:mp['q']},simultaneous=True);proofs.append({'id':f['id'],'expression':row['expression'],'candidate_digest':row['candidate_digest'],'formal_check':row['formal_check']})
    V=sp.expand(V);require(lie(V+H)==0 and lie(pm)==0,'full ring independent identity')
    xs=P[:3]+Q; Vr=V.subs(P[3],-sum(P[:3]));K=sp.hessian(Vr,xs)/2
    require(K.is_positive_definite is True,'storage not positive on mean-free space')
    inv=K.inv(); coords=P[:3]+[-sum(P[:3])]+Q
    constants=[sp.expand((sp.Matrix([sp.diff(c,x) for x in xs]).T*inv*sp.Matrix([sp.diff(c,x) for x in xs]))[0]) for c in coords]
    pmax=max(constants[:4]);qmax=max(constants[4:]);lo=sp.Rational(str(core.WATER_PRESSURE['warn_low_pa']));hi=sp.Rational(str(core.WATER_PRESSURE['warn_high_pa']));ref=sp.Rational(str(core.WATER_PRESSURE['reference_pa']));threshold=min(ref-lo,hi-ref)/100000
    pressure_bound=threshold**2/pmax
    qnom=sp.Rational(str(core.R61_WATER_FLOW)).limit_denominator(10**6)/sp.Rational(str(core.WATER_DRIVE['rho']))
    require(abs(float(qnom)-core.R61_WATER_FLOW/core.WATER_DRIVE['rho'])<1e-15)
    flow_bound=(3*qnom*10000)**2/qmax
    safe=min(pressure_bound,flow_bound)
    # Hold the law fixed, then check an independent switched passive scenario
    # on the actual ring RHS. Each discontinuity is an exact segment boundary.
    storage=sp.lambdify(P+Q,V,'math');x=[20000.,-10000.,5000.,-15000.,2e-5,-3e-5,1e-5,0.,0.]
    def evaluate(x):return float(storage(*[v/1e5 for v in x[:4]],*[v/1e-4 for v in x[4:8]]))
    v0=evaluate(x);vmax=v0;maxrise=0.;balance=0.;prev=v0
    for duration,multipliers in [(0.9,[1,2,1,3]),(0.8,[3,1,4,1]),(1.3,[2,4,1,2])]:
        def rhs(z,t):
            flow=z[4:8];loss=[1e8*a*b for a,b in zip(multipliers,flow)];dq,dp,o=core.hydraulic_pressure_ring(flow,z[:4],0.,loss,5e7,5e-9);return dp+dq+[o['friction_heat_w']]
        for k in range(round(duration/.001)):
            x=core.rk4_step(rhs,x,k*.001,.001);v=evaluate(x);vmax=max(vmax,v);maxrise=max(maxrise,v-prev);balance=max(balance,abs(v+x[-1]-v0));prev=v
    require(v0<float(safe) and maxrise<1e-10 and balance<1e-8,'switched passive numeric check')
    report={'status':'PASS_SCOPED_PASSIVE_FIXED_RING','storage':str(V),'mean_free_storage':str(sp.expand(Vr)),'derivative':str(lie(V)),'coordinate_bounds':list(map(str,constants)),'pressure_warning_storage_j':str(pressure_bound),'flow_domain_storage_j':str(flow_bound),'joint_storage_j':str(safe),'switched_test':{'duration_s':3.,'step_s':.001,'initial_storage_j':v0,'final_storage_j':prev,'max_step_increase_j':maxrise,'max_energy_residual_j':balance},'scope':'Zero head; fixed carrier and equal C/L; continuous states; mean pressure exactly reference; arbitrary total dissipative pressure losses. No active pump, changing topology, or full spacecraft stability.','native_proofs':proofs}
    print('SCIENTIFIC_PASSIVE_COMPOSITION',json.dumps(report,ensure_ascii=False),flush=True);return report

def scientific_math_control():
    """One R86 acceptance route. No production memory writes; temporary state only."""
    import os,tempfile,shutil
    def run(op,args=None,**extra):return core.math_control({'mode':'study','op':op,'args':args or {},**extra})
    cat=run('catalog');require(cat['seal']['status']=='PASS_SIGNED_RELEASE');require(cat['result']['method_count']==len(cat['result']['methods']))
    axes=run('axes')['result'];require(len(axes['entries'])==axes['registry_status']['canonical_axis_count'])
    frontier=run('formal_frontier',{'limit':1})['result'];require(frontier['summary']['open_proof_obligation_count']>=0)
    physical=run('physical_research',{'task':'engineering_research','allocation':{'spatial_water':True,'action_budget':1,'monomial_budget':40}});require(physical['status']=='PASS_SCOPED_ENGINEERING_RESEARCH' and len(physical['results'])==2)
    circ=run('physical_research',{'task':'circular_regression','t':core.EPOCH});require(run('replay_exact',{'receipt':circ['certificate']})['result']['verified'] is True)
    applied=core.workspace_run({'mode':'study','op':'relative','initial':[10,20,5,0,1,2],'duration':1,'sigma':1});require(applied['provenance']['status']=='PASS_WORKSPACE_REPLAY')
    for invalid in ({'mode':'catalog','op':'catalog'},{'mode':'study','op':'exact_cycle','persist':True},{'mode':'study','op':'not_a_route'}):
        try:core.math_control(invalid)
        except ValueError:pass
        else:raise AssertionError('Forbidden request accepted')
    previous=os.environ.get('PHI_STATE_DIR');source=Path(previous).expanduser() if previous else ROOT.parent/'research_state'
    try:
        with tempfile.TemporaryDirectory(prefix='r86-control-test-') as d:
            state=Path(d)/'state';shutil.copytree(source,state);os.environ['PHI_STATE_DIR']=str(state)
            # Use a unique question so this test always starts on a new cursor in the temporary copy.
            q='R86 acceptance rotation '+Path(d).name
            args={'question':q,'coordinates':['x','y'],'evolution':{'x':'y','y':'-x'},'action_budget':1,'monomial_budget':8}
            one=run('exact_cycle',args,persist=True,confirm='COMMIT_NATIVE_RESEARCH')['result'];two=run('exact_cycle',args,persist=True,confirm='COMMIT_NATIVE_RESEARCH')['result']
            require(one['status']==two['status']=='EXACT_LAW_CYCLE_COMMITTED' and one['start_step']==0 and one['next_step']==two['start_step']==1 and two['next_step']==2)
            require(run('exact_progress',{'question':q})['result']['exists'] is True)
    finally:
        if previous is None:os.environ.pop('PHI_STATE_DIR',None)
        else:os.environ['PHI_STATE_DIR']=previous
    print('R86 signed catalogue, axes, scoped physical replay, denied requests and native resume 0→1→2 PASS')

def scientific_physical_binding():
    """One end-to-end R87 qualification through the original HTTP state owner."""
    import tempfile,copy
    with tempfile.TemporaryDirectory(prefix='r87-binding-') as td:
        path=Path(td)/'state.json';original=server.RESOURCE_STATE;server.RESOURCE_STATE=path
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{http.server_port}'
        def post(data,route='/api/science/workspace'):
            q=urllib.request.Request(origin+route,data=json.dumps(data).encode(),headers={'Origin':origin,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(q,timeout=180) as p:return p.status,json.load(p)
            except urllib.error.HTTPError as er:return er.code,json.load(er)
        def ok(data):
            code,z=post(data);require(code==200,str(z.get('error')));return z
        preview=core.coupled_preview;captured=[]
        try:
            code,b=post({'mode':'study','op':'physical_binding'},'/api/science/math-control');require(code==200 and b['status']=='PASS_SCOPED_NATIVE_BINDING' and len(b['valve_boundary'])==5)
            require(all(x['replay']['verified'] for x in b['valve_boundary']))
            from fractions import Fraction as Q
            v=b['resource_viability'];require(v['status']=='PASS_SCOPED_NOMINAL_RESOURCE_BOUNDS' and v['material_laws'])
            require(not v['infinite_horizon_nonnegative_oxygen_possible'] and not v['infinite_horizon_nonnegative_water_possible'])
            require(all(ext['replay']['verified'] for bound in v['bounds'].values() for side,ext in bound.items() if side in ('lower','upper')))
            print('R88 bounds', {k:[v['bounds'][k][side]['rate_mol_s'] for side in ('lower','upper')] for k in v['bounds']},'laws',[(l['field'],l['expression']) for l in v['material_laws']],flush=True)
            initial={'mode':'study','op':'session_start','live_equipment':True,'live_arm':True,'thermal_network':True,'priority_load':True,'distributed_network':True,'physical_network':True,'target':[.2,-.3,.4],'arm_target':[a+.1 if i==1 else a for i,a in enumerate(core.ARM_INITIAL)],'angle':0.,'torque_limit':.25,'t':core.EPOCH+123.,'faults':{'eq_thermal_priority':1,'eq_loop_water':.7,'eq_water_valve':.65,'eq_water_bypass':.35},'water_drive':'spatial','math_guard':True}
            z=ok(initial);require(z['dimensions']==78 and z['math_guard']['status']=='PASS_SCOPED_SAMPLES');reports=[z['math_guard']];require(z['math_guard']['resource_viability']['resource_envelope_status']=='PASS_SCOPED_EXACT_REAL_COMPARISON')
            for i,reserve in enumerate((.8,0.)):
                prior=z;before=path.read_bytes();req={'mode':'study','op':'session_advance','revision':z['revision'],'faults':{**z['faults'],'eq_loop_water':0.,'eq_water_reserve':reserve,'eq_water_valve':.35 if i==0 else .8,'eq_water_bypass':.65 if i==0 else .2}}
                if i==0:
                    def record(*a,**kw):
                        v=preview(*a,**kw);captured.append(copy.deepcopy(v));return v
                    core.coupled_preview=record
                z=ok(req);core.coupled_preview=preview;reports.append(z['math_guard']);require(z['math_guard']['identity_reset_checked'] and z['math_guard']['baseline_j']==reports[0]['baseline_j'])
                require(z['observed'][0]['state']==prior['observed'][-1]['state'] and z['observed'][0]['water_drive_state']==prior['water_drive'])
                if i==0:
                    # Inject a deliberately corrupted copy of a real computed segment;
                    # replay the original revision on a temporary checkpoint only.
                    accepted=path.read_bytes();path.write_bytes(before)
                    def corrupt(*a,**kw):
                        v=copy.deepcopy(captured[0]);v['samples'][-1]['state'][6]+=1.;return v
                    core.coupled_preview=corrupt
                    code,denied=post(req);core.coupled_preview=preview
                    require(code==422 and 'R87 sampled native energy residual' in denied['error'] and path.read_bytes()==before,'guard must reject corruption atomically')
                    def corrupt_material(*a,**kw):
                        v=copy.deepcopy(captured[0]);v['samples'][-1]['state'][22]+=1.;return v
                    core.coupled_preview=corrupt_material
                    code,denied=post(req);core.coupled_preview=preview
                    require(code==422 and 'R88' in denied['error'] and path.read_bytes()==before,'material guard must reject corruption atomically')
                    def omit_sample(*a,**kw):
                        v=copy.deepcopy(captured[0]);v['samples'].pop(1);return v
                    core.coupled_preview=omit_sample
                    code,denied=post(req);core.coupled_preview=preview
                    require(code==422 and 'R88 incomplete' in denied['error'] and path.read_bytes()==before,'missing sample must be rejected')
                    path.write_bytes(accepted)
                require(z['math_guard']['resource_viability']['resource_envelope_status']=='PASS_SCOPED_EXACT_REAL_COMPARISON')
                print('R88 stocks',z['math_guard']['resource_viability'],flush=True)
                print('R87 segment',i+1,z['math_guard']['max_sample_residual_j'],flush=True)
            before=path.read_bytes()
            for req in ({'mode':'study','op':'session_advance','revision':'stale'},{'mode':'study','op':'session_advance','revision':z['revision'],'math_guard':False},{'mode':'study','op':'session_stage_ship','revision':z['revision'],'ship':'soyuz'}):
                require(post(req)[0]==422 and path.read_bytes()==before)
            loaded=ok({'mode':'study','op':'session_load'});require(loaded['math_guard']==z['math_guard'])
            print('R87 qualification',json.dumps({'native_laws':b['laws'],'valve_faces':[{k:x[k] for k in ('face','minimum_per_s','range','inward_coordinate')}|{'receipt_digest':x['receipt']['digest'],'replayed':x['replay']['verified']} for x in b['valve_boundary']],'segment_residuals_j':[x['max_sample_residual_j'] for x in reports],'sample_count':sum(x['sample_count'] for x in reports),'negative_control':'1 J injected, HTTP 422, unchanged checkpoint','identity_switches':2,'reload':'PASS','topology':'BLOCKED_UNQUALIFIED','physical_source_sha256':b['physical_source_sha256']},ensure_ascii=False),flush=True)
        finally:
            core.coupled_preview=preview;http.shutdown();http.server_close();thread.join();server.RESOURCE_STATE=original

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scientific-physical-binding',action='store_true');ap.add_argument('--scientific-math-control',action='store_true');ap.add_argument('--scientific-atlas',action='store_true');ap.add_argument('--scientific-atlas-full',action='store_true');ap.add_argument('--scientific-campaign',action='store_true');ap.add_argument('--scientific-rigid',action='store_true');ap.add_argument('--scientific-basilisk',action='store_true');ap.add_argument('--spatial-water-qualification',action='store_true');ap.add_argument('--hydraulic-transient-qualification',action='store_true');ap.add_argument('--material-transport-qualification',action='store_true');ap.add_argument('--gas-fixture-qualification',action='store_true');ap.add_argument('--docking-sequence-qualification',action='store_true');ap.add_argument('--ship-propulsion-qualification',action='store_true');ap.add_argument('--continuous-contact-qualification',action='store_true');ap.add_argument('--r73-ship-coupling',action='store_true');ap.add_argument('--r72-coupling',action='store_true');ap.add_argument('--r71-architecture',action='store_true');ap.add_argument('--live-upstream-probe',type=int,default=0);ap.add_argument('--r69-live-qualification',action='store_true');ap.add_argument('--r67-live-qualification',action='store_true');ap.add_argument('--r66-live-qualification',action='store_true');ap.add_argument('--geometry-qualification',action='store_true');ap.add_argument('--r50-qualification',action='store_true');ap.add_argument('--r59-qualification',action='store_true');ap.add_argument('--r60-qualification',action='store_true');ap.add_argument('--r61-qualification',action='store_true');ap.add_argument('--r65-qualification',action='store_true');ap.add_argument('--r50-hybrid-only',action='store_true');ap.add_argument('--r49-qualification',action='store_true');ap.add_argument('--r49-contact-only',action='store_true');ap.add_argument('--r48-qualification',action='store_true');ap.add_argument('--screen-load',type=int,default=0);ap.add_argument('--screen-horizon',type=float,default=3600.);ap.add_argument('--screen-step',type=float,default=60.);ap.add_argument('--r47-qualification',action='store_true');ap.add_argument('--r46-qualification',action='store_true');ap.add_argument('--r45-qualification',action='store_true');ap.add_argument('--r44-qualification',action='store_true');ap.add_argument('--r43-qualification',action='store_true');ap.add_argument('--catalog-qualification',action='store_true');ap.add_argument('--catalog-epoch',type=float);ap.add_argument('--catalog-load',type=int,default=0);ap.add_argument('--sgp4-cpp-bridge-study',action='store_true',help='Direct C++ source reference bridge; not operational clearance');ap.add_argument('--sgp4-interval-study',action='store_true',help='Source-bound real/reference SGP4 study, not operational clearance');ap.add_argument('--interval-pieces',type=int,default=16);ap.add_argument('--point-diagnostics',action='store_true');ap.add_argument('--machine-composition',action='store_true');ap.add_argument('--composition-commit',action='store_true',help='Persist the verified conditional Z relation through the native knowledge transaction');ap.add_argument('--libm-error-power',type=int,default=-40);ap.add_argument('--interval-iss-only',action='store_true');ap.add_argument('--interval-current',action='store_true');ap.add_argument('--interval-station',type=int,help='Select an existing TLE station for source bridge research');ap.add_argument('--program-graph-study',action='store_true',help='Source-bound Atlas graph qualification; no operational certificate');ap.add_argument('--sgp4-study',action='store_true',help='Finite SGP4/Hermite diagnostic only, never a certified error bound');ap.add_argument('--browser',action='store_true');ap.add_argument('--browser-only',action='store_true',help='Run the existing browser qualification without repeating the numerical groups');ap.add_argument('--headed',action='store_true',help='Use visible browser and default graphics backend for local visual acceptance');ap.add_argument('--horizons',action='store_true');ap.add_argument('--render-geometry',action='store_true');args=ap.parse_args();
    if args.scientific_physical_binding:
        check('R88 source-bound native energy/material/stock guard',scientific_physical_binding);print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.scientific_math_control:
        check("R86 unified math-control qualification",scientific_math_control);print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.scientific_atlas_full:
        full,_=scientific_passive_requests();print(json.dumps(core.atlas_worker_call(full,180),ensure_ascii=False));sys.exit(0)
    if args.scientific_atlas:
        check("Native modal laws and independent passive ring composition",scientific_passive_composition);print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.scientific_campaign or args.scientific_rigid or args.scientific_basilisk:
        if args.scientific_campaign:check("Frozen R85 78D computational forecast",scientific_campaign)
        if args.scientific_rigid:check("Independent rigid mechanics reference",scientific_rigid_benchmark)
        if args.scientific_basilisk:
            import importlib.util
            if importlib.util.find_spec('Basilisk') is None:results.append(('Basilisk rigid benchmark','BLOCKED','Official Basilisk package not installed; no substitute result.'))
            else:check("Basilisk rigid benchmark",lambda:scientific_rigid_benchmark(basilisk=True))
        print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.spatial_water_qualification:
        spatial_water_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.hydraulic_transient_qualification:
        hydraulic_transient_qualification();water_drive_qualification();water_pressure_qualification();hydraulic_mobile_qualification();spatial_water_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.material_transport_qualification:
        material_transport_qualification();material_moving_qualification();material_distributed_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.gas_fixture_qualification:
        r76_docking_sequence(gas_fixture=True,water_drive='distributed');print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.docking_sequence_qualification:
        r76_docking_sequence();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.ship_propulsion_qualification:
        r75_ship_propulsion();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.continuous_contact_qualification:
        r74_continuous_contact();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r73_ship_coupling:
        r73_ship_coupling();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r72_coupling:
        r72_coupling();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r71_architecture:
        r71_architecture();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.live_upstream_probe:sys.exit(live_upstream_probe(args.live_upstream_probe))
    if args.browser_only:
        try:browser(args.headed)
        except (ImportError,FileNotFoundError) as e:results.append(('DOM fallback integration','BLOCKED',repr(e)))
        except Exception as e:results.append(('DOM fallback integration','FAIL',repr(e)))
        print(json.dumps({'counts':{k:sum(r[1]==k for r in results) for k in ['PASS','FAIL','BLOCKED']},'results':results},ensure_ascii=False,indent=2));sys.exit(any(r[1]!='PASS' for r in results))
    if args.geometry_qualification:
        spatial_geometry(args.render_geometry);r53_interior_geometry();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r50_hybrid_only:
        r50_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r69_live_qualification:
        r69_live_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r67_live_qualification:
        r67_live_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r66_live_qualification:
        r66_live_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r65_qualification:
        r65_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r61_qualification:
        r61_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r60_qualification:
        r60_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r59_qualification:
        r59_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r50_qualification:
        r43_qualification();r44_qualification();r45_qualification();r46_qualification();r47_qualification();r48_qualification();r49_qualification();r50_qualification();r57_qualification();r58_qualification();r59_qualification();r60_qualification();r61_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r49_contact_only:
        r49_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r49_qualification:
        r43_qualification();r44_qualification();r45_qualification();r46_qualification();r47_qualification();r48_qualification();r49_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r48_qualification:
        r43_qualification();r44_qualification();r45_qualification();r46_qualification();r47_qualification();r48_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.screen_load:
        print(json.dumps(catalog_screen_qualification(args.screen_load,args.screen_horizon,args.screen_step),ensure_ascii=False,indent=2,allow_nan=False));sys.exit(0)
    if args.r47_qualification:
        r43_qualification();r44_qualification();r45_qualification();r46_qualification();r47_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r46_qualification:
        r43_qualification();r44_qualification();r45_qualification();r46_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r45_qualification:
        r43_qualification();r44_qualification();r45_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r44_qualification:
        r43_qualification();r44_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.r43_qualification:
        r43_qualification();print(json.dumps(results,ensure_ascii=False));sys.exit(any(r[1]!='PASS' for r in results))
    if args.catalog_qualification:
        print(json.dumps(catalog_qualification(args.catalog_epoch,args.catalog_load),ensure_ascii=False,indent=2,allow_nan=False));sys.exit(0)
    if args.sgp4_cpp_bridge_study:
        receipt=sgp4_cpp_bridge_study(pieces=args.interval_pieces,reference_cases=not args.interval_iss_only or args.interval_station is not None,only_station=args.interval_station,current=args.interval_current,point_diagnostics=args.point_diagnostics,machine_composition=args.machine_composition,libm_error_power=args.libm_error_power,composition_commit=args.composition_commit)
        print(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False));sys.exit(2 if args.machine_composition and receipt['machine_composition']['status']!='PASS_SCOPED_CONDITIONAL_COMPOSITION' else 0)
    if args.sgp4_interval_study:
        print(json.dumps(sgp4_interval_study(pieces=args.interval_pieces,reference_cases=not args.interval_iss_only),ensure_ascii=False,indent=2,allow_nan=False));sys.exit(0)
    if args.program_graph_study:
        print(json.dumps(program_graph_study(),ensure_ascii=False,indent=2,allow_nan=False));sys.exit(0)
    if args.sgp4_study:
        sgp4_reference();print(json.dumps(sgp4_interpolation_study(),ensure_ascii=False,indent=2,allow_nan=False));sys.exit(0)
    r43_qualification();r44_qualification();r45_qualification();r46_qualification();r47_qualification();r48_qualification();r49_qualification();r50_qualification();r57_qualification();r58_qualification();r59_qualification();r60_qualification();r61_qualification();tests();science_sources();atlas_native_circular();atlas_program_graph();atlas_native_twin();coupled_model();integrated_workspace();traffic_operations();traffic_continuous_operations();cup_multilayer_operations();cup_map_environment_contract();spatial_geometry(args.render_geometry);r53_interior_geometry()
    if args.browser:
        try:browser(args.headed)
        except (ImportError,FileNotFoundError) as e:results.append(('DOM fallback integration','BLOCKED',repr(e)));print('DOM blocked',repr(e))
        except Exception as e:results.append(('DOM fallback integration','FAIL',repr(e)));print('DOM execution failed',repr(e))
    print(json.dumps({'counts':{k:sum(r[1]==k for r in results) for k in ['PASS','FAIL','BLOCKED']},'results':results},ensure_ascii=False,indent=2));sys.exit(any(r[1]!='PASS' for r in results))
