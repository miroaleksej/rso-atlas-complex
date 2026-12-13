"""One state owner. km, s, degrees, UTC input. Educational dynamics are not flight products."""
from datetime import datetime, timezone
import math as m
from functools import lru_cache
from pathlib import Path
from threading import RLock
ROOT=Path(__file__).resolve().parent
RELEASE="R85"
MATH_CONTROL_RELEASE="R88"
VERSION="0.34.1"
SPICE_LOCK=RLock()
# Shared Satrec instances are cached; protect mutable native/Python propagation state.
GP_PROPAGATION_LOCK=RLock()
AU=149597870.7; MU=398600.4418; R=6378.137; B=6356.752314245; C=299792.458
EPOCH=datetime(2026,12,3,18,tzinfo=timezone.utc).timestamp()
# JPL Table 1, 1800–2050; a,e,I,L,varpi,Omega and rates per Julian century.
ELEMENTS={
'mercury':([.38709927,.20563593,7.00497902,252.25032350,77.45779628,48.33076593],[.00000037,.00001906,-.00594749,149472.67411175,.16047689,-.12534081]),
'venus':([.72333566,.00677672,3.39467605,181.97909950,131.60246718,76.67984255],[.00000390,-.00004107,-.00078890,58517.81538729,.00268329,-.27769418]),
'earth':([1.00000261,.01671123,-.00001531,100.46457166,102.93768193,0],[.00000562,-.00004392,-.01294668,35999.37244981,.32327364,0]),
'mars':([1.52371034,.09339410,1.84969142,-4.55343205,-23.94362959,49.55953891],[.00001847,.00007882,-.00813131,19140.30268499,.44441088,-.29257343]),
'jupiter':([5.20288700,.04838624,1.30439695,34.39644051,14.72847983,100.47390909],[-.00011607,-.00013253,-.00183714,3034.74612775,.21252668,.20469106]),
'saturn':([9.53667594,.05386179,2.48599187,49.95424423,92.59887831,113.66242448],[-.00125060,-.00050991,.00193609,1222.49362201,-.41897216,-.28867794]),
'uranus':([19.18916464,.04725744,.77263783,313.23810451,170.95427630,74.01692503],[-.00196176,-.00004397,-.00242939,428.48202785,.40805281,.04240589]),
'neptune':([30.06992276,.00859048,1.77004347,-55.12002969,44.96476227,131.78422574],[.00026291,.00005105,.00035372,218.45945325,-.32241464,-.00508664])}
BODIES={k:{'name':n,'radius_km':r,'color':c,'mu':mu} for k,n,r,c,mu in [
('sun','Солнце',695700,'#ffc460',132712440041.939),('mercury','Меркурий',2439.7,'#a4a39c',22031.87),('venus','Венера',6051.8,'#dbbb82',324858.59),('earth','Земля',6378.137,'#4289ba',MU),('moon','Луна',1737.4,'#aaa9a1',4902.8),('mars','Марс',3396.19,'#c57551',42828.375),('jupiter','Юпитер',71492,'#bfaa89',126686534),('saturn','Сатурн',60268,'#dbcb9e',37931187),('uranus','Уран',25559,'#85c5d3',5793939),('neptune','Нептун',24764,'#527fd1',6836529)]}
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def scale(a,s):return [x*s for x in a]
def norm(a):return m.sqrt(sum(x*x for x in a))
def unit(a):return scale(a,1/norm(a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def rz(p,a): x,y,z=p; return [x*m.cos(a)-y*m.sin(a),x*m.sin(a)+y*m.cos(a),z]
def rx(p,a): x,y,z=p; return [x,y*m.cos(a)-z*m.sin(a),y*m.sin(a)+z*m.cos(a)]
def jd(t):return t/86400+2440587.5
def orbit(a,e,i,L,w,O):
    i,L,w,O=map(m.radians,(i,L,w,O)); M=(L-w+m.pi)%(2*m.pi)-m.pi; E=M
    for _ in range(20):
        d=(E-e*m.sin(E)-M)/(1-e*m.cos(E)); E-=d
        if abs(d)<1e-13:break
    return rz(rx(rz([a*(m.cos(E)-e),a*m.sqrt(1-e*e)*m.sin(E),0],w-O),i),O)
def el(k,t):
    # UTC to approximate TT/TDB using 69.184s for the supported current epoch, not precision time conversion.
    T=(jd(t+69.184)-2451545)/36525
    return [v+T*d for v,d in zip(*ELEMENTS[k])]
def planet(k,t):
    if k=='sun':return [0,0,0]
    a,*q=el(k,t); return orbit(a*AU,*q)
def moon_rel(t):
    # Explicit teaching Keplerian lunar orbit; approximate mean elements, no perturbations.
    d=jd(t)-2451545.; O=125.04452-.0529538083*d; w=83.3532465+.11140353*d; L=218.3164477+13.17639648*d
    return orbit(384400,.0549,5.145,L,w,O)
def gmst(t):
    T=(jd(t)-2451545)/36525
    return m.radians((280.46061837+360.98564736629*(jd(t)-2451545)+.000387933*T*T-T*T*T/38710000)%360)
def to_fixed(p,t):return rz(p,-gmst(t))
def geodetic(p):
    x,y,z=p; rho=m.hypot(x,y); e2=1-B*B/(R*R); lat=m.atan2(z,rho*(1-e2))
    for _ in range(10):
        N=R/m.sqrt(1-e2*m.sin(lat)**2);lat=m.atan2(z+e2*N*m.sin(lat),rho)
    N=R/m.sqrt(1-e2*m.sin(lat)**2);h=rho*m.cos(lat)+z*m.sin(lat)-N*(1-e2*m.sin(lat)**2)
    return [m.degrees(m.atan2(y,x)),m.degrees(lat),h]
def nominal_iss(t):
    a=R+410; n=m.sqrt(MU/a**3); u=n*(t-EPOCH); i=m.radians(51.64); O=m.radians(40)
    return rz(rx([a*m.cos(u),a*m.sin(u),0],i),O),rz(rx([-a*n*m.sin(u),a*n*m.cos(u),0],i),O)
@lru_cache(maxsize=8)
def satrec(lines):
    from sgp4.api import Satrec
    return Satrec.twoline2rv(*lines)
def iss(t,tle=None):
    if tle:
        sat=tle if hasattr(tle,"sgp4") else satrec(tuple(tle)); p,v=gp_propagate(sat,t,check_age=False)
        age=(t-gp_epoch(sat))/86400
        return list(p),list(v),f'SGP4 / TLE (TEME; GMST approx.; возраст элементов {age:+.2f} сут)' 
    p,v=nominal_iss(t);return p,v,'Учебная круговая орбита — не фактическая МКС'
def split_track(points):
    out=[[]]
    for pt in points:
        if out[-1] and abs(pt[0]-out[-1][-1][0])>180:
            a=out[-1][-1]; edge=180 if a[0]>0 else -180; unwrapped=pt[0]+(360 if edge==180 else -360); f=(edge-a[0])/(unwrapped-a[0]); lat=a[1]+f*(pt[1]-a[1]);out[-1].append([edge,lat]);out.append([[-edge,lat]])
        out[-1].append(pt)
    return out

@lru_cache(maxsize=32)
def planetary_paths(day_index):
    t=day_index*86400; paths={'planetary':{},'lunar':[]}
    for key in ELEMENTS:
        a,e,inc,L,w,O=el(key,t);paths['planetary'][key]=[orbit(a*AU,e,inc,w+j*360/180,w,O) for j in range(181)]
    day=jd(t)-2451545.;O=125.04452-.0529538083*day;w=83.3532465+.11140353*day
    paths['lunar']=[orbit(384400,.0549,5.145,w+j*360/180,w,O) for j in range(181)]
    return paths

# SPICE is optional, strict source: no fallback on failure. DE440s provides planetary barycenters,
# Earth and Moon centers; outer planet center offsets require additional satellite kernels.
SPICE_TARGETS={'sun':'SUN','mercury':'MERCURY BARYCENTER','venus':'VENUS BARYCENTER','earth':'EARTH','moon':'MOON','mars':'MARS BARYCENTER','jupiter':'JUPITER BARYCENTER','saturn':'SATURN BARYCENTER','uranus':'URANUS BARYCENTER','neptune':'NEPTUNE BARYCENTER'}
@lru_cache(maxsize=1)
def spice_backend():
    paths=[ROOT/'data'/name for name in ('naif0012.tls','de440s.bsp','pck00011.tpc')]
    missing=[p.name for p in paths if not p.is_file()]
    if missing:raise ValueError('SPICE: отсутствуют '+', '.join(missing))
    try:import spiceypy as sp
    except ImportError as e:raise ValueError('SPICE: установите spiceypy в Python сервера') from e
    # Kernel pool is process-global. Calls are serialized by SPICE_LOCK.
    try:
        for p in paths:sp.furnsh(str(p))
    except Exception:
        sp.kclear();raise
    return sp

def spice_snapshot(t):
    with SPICE_LOCK:
        sp=spice_backend()
        utc=datetime.fromtimestamp(t,timezone.utc).strftime('%Y %b %d %H:%M:%S.%f UTC')
        et=sp.str2et(utc)
        pp={k:([0.,0.,0.] if k=='sun' else sp.spkpos(target,et,'ECLIPJ2000','NONE','SUN')[0].tolist()) for k,target in SPICE_TARGETS.items()}
        orientation=sp.pxform('IAU_MOON','J2000',et).tolist()
        # Sample actual ephemeris arcs, not fabricated closed ellipses.
        paths=spice_paths(int(t//86400))
        return pp,orientation,paths

def bounded_arc(et,period,lo,hi):
    if not lo<=et<=hi:raise ValueError('Epoch outside ephemeris arc interval')
    start=max(lo,et-period/2);end=min(hi,et+period/2)
    return [start+(end-start)*j/180 for j in range(181)]

@lru_cache(maxsize=8)
def spice_paths(day_index):
    with SPICE_LOCK:
        sp=spice_backend();utc=datetime.fromtimestamp(day_index*86400,timezone.utc).strftime('%Y %b %d %H:%M:%S UTC');et=sp.str2et(utc)
        lo=sp.str2et('1850 JAN 01 00:00:00 UTC');hi=sp.str2et('2149 DEC 31 23:59:59 UTC')
        planetary={}
        for k in ELEMENTS:
            period=365.256363004*ELEMENTS[k][0][0]**1.5*86400
            planetary[k]=[sp.spkpos(SPICE_TARGETS[k],epoch,'ECLIPJ2000','NONE','SUN')[0].tolist() for epoch in bounded_arc(et,period,lo,hi)]
        lunar=[sp.spkpos('MOON',epoch,'ECLIPJ2000','NONE','EARTH')[0].tolist() for epoch in bounded_arc(et,27.321661*86400,lo,hi)]
        return {'planetary':planetary,'lunar':lunar}

def cylindrical_shadow(p,sun):
    axial=dot(p,sun)
    return axial<0 and norm(sub(p,scale(sun,axial)))<R

def map_environment(t,ephemeris="approx"):
    """Independent geometric Sun/Moon context; no orbit, GP dependency or telemetry.

    Geocentric geometric vectors in approximate Earth-fixed axes (GMST, UT1≈UTC).
    The lunar teaching model does not predict actual solar eclipse circumstances.
    """
    first,last=(1850,2150) if ephemeris=='spice' else (1800,2051)
    if not m.isfinite(t) or not datetime(first,1,1,tzinfo=timezone.utc).timestamp()<=t<datetime(last,1,1,tzinfo=timezone.utc).timestamp():raise ValueError(f'Допустимые годы источника: {first}–{last-1}')
    if ephemeris not in ('approx','spice'):raise ValueError('Неизвестный источник эфемерид')
    if ephemeris=='spice':
        with SPICE_LOCK:
            sp=spice_backend();et=sp.str2et(datetime.fromtimestamp(t,timezone.utc).strftime('%Y %b %d %H:%M:%S.%f UTC'))
            sun=sp.spkpos('SUN',et,'J2000','NONE','EARTH')[0].tolist();moon=sp.spkpos('MOON',et,'J2000','NONE','EARTH')[0].tolist()
        source='DE440s / SPICE · геометрические положения, GMST approx.'
    else:
        rel=moon_rel(t);earth=sub(planet('earth',t),scale(rel,1/82.30056));ob=m.radians(23.439291111)
        sun=rx(scale(earth,-1),ob);moon=rx(rel,ob);source='JPL Table 1 / учебная Луна · не прогноз затмений'
    sf,mf=to_fixed(sun,t),to_fixed(moon,t)
    return {'epoch':t,'ephemeris':ephemeris,'ephemeris_source':source,'sun_fixed':unit(sf),'sun_vector_fixed':sf,'moon_vector_fixed':mf,'quality':'GEOMETRIC_CONTEXT_NOT_TELEMETRY'}

def state(t,tle=None,ephemeris="approx"):
    first,last=(1850,2150) if ephemeris=='spice' else (1800,2051)
    if not datetime(first,1,1,tzinfo=timezone.utc).timestamp()<=t<datetime(last,1,1,tzinfo=timezone.utc).timestamp():raise ValueError(f'Допустимые годы источника: {first}–{last-1}')
    if ephemeris not in ('approx','spice'):raise ValueError('Неизвестный источник эфемерид')
    orientation=None
    if ephemeris=='spice':
        pp,orientation,planet_paths=spice_snapshot(t);rel=sub(pp['moon'],pp['earth']);eph_source='JPL DE440s / SPICE (центры Земли и Луны; барицентры остальных планет; геометрические положения)'
    else:
        pp={k:planet(k,t) for k in BODIES if k!='moon'}; rel=moon_rel(t); pp['earth']=sub(pp['earth'],scale(rel,1/82.30056));pp['moon']=add(pp['earth'],rel);planet_paths=planetary_paths(int(t//86400));eph_source='JPL Table 1 / учебная Луна'

    if orientation is None:
        ob=m.radians(23.439291111);orientation=lunar_orientation(rx(rel,ob),rx(sub(moon_rel(t+60),moon_rel(t-60)),ob))
    sun=unit(rx(scale(pp['earth'],-1),m.radians(23.439291111)));sf=to_fixed(sun,t)
    if tle:gp_propagate(tle if hasattr(tle,'sgp4') else satrec(tuple(tle)),t)
    p,v,source=iss(t,tle);fixed=to_fixed(p,t); lon,lat,h=geodetic(fixed)
    a=R+410; period=2*m.pi*m.sqrt(a**3/MU)
    if tle:
        # Osculating two-body period is an estimate, not the TLE mean period.
        energy=dot(v,v)/2-MU/norm(p); period=2*m.pi*m.sqrt((-MU/(2*energy))**3/MU) if energy<0 else 5400
    track={}; forecast=[]; future_path=[]
    for key,sign in [('past',-1),('future',1)]:
        pts=[]
        for j in range(181):
            dt=sign*period*j/180
            if tle:
                try:pos=gp_propagate(tle if hasattr(tle,'sgp4') else satrec(tuple(tle)),t+dt)[0]
                except ValueError:break
            else:pos=iss(t+dt,tle)[0]
            theta=gmst(t+dt); fixed_j=rz(pos,-theta); pts.append(geodetic(fixed_j)[:2])
            if sign==1:
                shadow_j=cylindrical_shadow(pos,sun)
                forecast.append({'dt':dt,'ecef':fixed_j,'theta':theta,'shadow':shadow_j}); future_path.append(pos)
        track[key]=split_track(pts)
    # Geometric cylindrical shadow: teaching only, approximate reference axes.
    eclipse=cylindrical_shadow(p,sun)
    paths={**planet_paths, 'iss':future_path}
    return {'paths':paths,'epoch':t,'utc':datetime.fromtimestamp(t,timezone.utc).isoformat(),'frame':'J2000 ecliptic (planetary approx.); nominal equatorial or TEME (ISS)','quality':'GP_SGP4_PREDICTED_NOT_MEASURED' if tle else 'EDUCATIONAL_APPROXIMATE','ephemeris_source':eph_source,'moon_fixed_to_j2000':orientation,'moon_orientation_source':'IAU_MOON / SPICE' if ephemeris=='spice' else 'Учебное синхронное вращение без либраций','iss':{'r':p,'v':v,'ecef':fixed,'lat':lat,'lon':lon,'alt':h,'speed':norm(v),'period':period,'source':source,'shadow':eclipse},'bodies':{k:{**BODIES[k],'r':pp[k]} for k in BODIES},'sun_fixed':sf,'sun_inertial':sun,'earth_rotation':gmst(t),'track':track,'forecast':forecast,'moon_distance':norm(rel),'light_delay':norm(rel)/C,'telemetry':None}

def descent_preview(t, perigee_km):
    """Hypothetical ellipse starting at nominal orbit apogee, spherical 120-km boundary.
    No command, no atmosphere, no landing/impact prediction. Only nominal training orbit.
    """
    if not m.isfinite(t) or not datetime(1800,1,1,tzinfo=timezone.utc).timestamp()<=t<datetime(2051,1,1,tzinfo=timezone.utc).timestamp():raise ValueError('Недопустимая учебная эпоха')
    if not m.isfinite(perigee_km) or not 0<=perigee_km<=410:raise ValueError('Перигей: 0–410 км над сферой')
    p,v=nominal_iss(t); ra=norm(p); rp=R+perigee_km; a=(ra+rp)/2; e=(ra-rp)/(ra+rp); n=m.sqrt(MU/a**3); boundary=R+120
    radial=unit(p); along=unit(v); reaches=rp<=boundary+1e-8
    # E=pi at apogee, advances to 2pi at perigee. Resolve analytic spherical intersection.
    end=2*m.pi-m.acos(max(-1,min(1,(1-boundary/a)/e))) if reaches and e>1e-12 else 2*m.pi
    def sample(E):
        dt=(E-e*m.sin(E)-m.pi)/n
        pos=add(scale(radial,-a*(m.cos(E)-e)),scale(along,-a*m.sqrt(1-e*e)*m.sin(E)))
        lon,lat,h=geodetic(to_fixed(pos,t+dt));return {'dt':dt,'lon':lon,'lat':lat,'radius_height':norm(pos)-R}
    samples=[sample(m.pi+(end-m.pi)*j/180) for j in range(181)]; last=samples[-1]
    return {'epoch':t,'perigee_km':perigee_km,'boundary_km':120,'reaches_boundary':reaches,'duration':last['dt'],'samples':samples,'track':split_track([[x['lon'],x['lat']] for x in samples]),'scope':'Учебная двухтельная эллиптическая дуга; высота над сферой; без атмосферы и прогноза падения'}


def transfer(target,parking=410,isp=320,mass=20000):
    # Ideal circular coplanar Hohmann from Earth's heliocentric orbit or geocentric parking orbit to lunar mean radius.
    if target=='moon':r1=R+parking;r2=384400;mu=MU;frame='Геоцентрический'; scope='Без лунного захвата, коррекций и фазирования.'
    elif target in ELEMENTS and target!='earth':r1=AU;r2=ELEMENTS[target][0][0]*AU;mu=BODIES['sun']['mu'];frame='Гелиоцентрический';scope='Без выхода из сферы Земли, захвата, коррекций и фазирования.'
    else:raise ValueError('Выберите Луну или другую планету')
    if not 100<=parking<=100000 or not 1<=isp<=100000 or not 0<mass<=1e9:raise ValueError('Недопустимые параметры')
    a=(r1+r2)/2; v1=m.sqrt(mu/r1);v2=m.sqrt(mu/r2);d1=m.sqrt(mu*(2/r1-1/a))-v1;d2=v2-m.sqrt(mu*(2/r2-1/a));dv=abs(d1)+abs(d2)
    return dict(target=target,frame=frame,scope=scope,days=m.pi*m.sqrt(a**3/mu)/86400,dv1=d1,dv2=d2,dv=dv,fuel=mass*(1-m.exp(-dv*1000/(isp*9.80665))),r1=r1,r2=r2,model='Идеальный двухтельный перенос; не полётное решение')

# Zero-revolution, short-way Lambert solution in a single inertial frame.
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def stumpff(z):
    if abs(z)<1e-4:
        return sum((-z)**k/m.factorial(2*k+2) for k in range(7)),sum((-z)**k/m.factorial(2*k+3) for k in range(7))
    if z>0:
        q=m.sqrt(z);return (1-m.cos(q))/z,(q-m.sin(q))/q**3
    q=m.sqrt(-z);return (m.cosh(q)-1)/(-z),(m.sinh(q)-q)/q**3

def lambert(r1,r2,seconds,mu):
    a,b=norm(r1),norm(r2); c=max(-1.,min(1.,dot(r1,r2)/(a*b)))
    if not seconds>0 or not mu>0 or abs(c)>1-1e-10:raise ValueError('Lambert: вырожденная геометрия или время')
    A=m.sqrt(a*b*(1+c))
    def evaluate(z):
        C,S=stumpff(z)
        if C<=0:return None
        y=a+b+A*(z*S-1)/m.sqrt(C)
        if y<=0:return None
        return ((y/C)**1.5*S+A*m.sqrt(y))/m.sqrt(mu),y
    lo,hi=-1.,(2*m.pi)**2-1e-5
    while lo>-400 and evaluate(lo) is not None and evaluate(lo)[0]>seconds:lo*=2
    if evaluate(lo) is not None and evaluate(lo)[0]>seconds:raise ValueError('Lambert: время вне поддержанного диапазона')
    if evaluate(hi) is None or evaluate(hi)[0]<seconds:raise ValueError('Lambert: время вне диапазона нулевого витка')
    for _ in range(100):
        z=(lo+hi)/2; v=evaluate(z)
        if v is None or v[0]<seconds:lo=z
        else:hi=z
    z=(lo+hi)/2; v=evaluate(z)
    if v is None or abs(v[0]-seconds)>max(1e-5,seconds*1e-9):raise ValueError('Lambert: невязка времени')
    y=v[1];f=1-y/a;g=A*m.sqrt(y/mu);gd=1-y/b
    return scale(sub(r2,scale(r1,f)),1/g),scale(sub(scale(r2,gd),r1),1/g),v[0]-seconds

def mission_transfer(target,departure,days,ephemeris='approx'):
    if target not in ELEMENTS or target=='earth':raise ValueError('Гелиоцентрический Lambert: выберите планету, кроме Земли. Лунный перелёт требует отдельной постановки начального состояния.')
    if ephemeris not in ('approx','spice') or not all(m.isfinite(x) for x in (departure,days)) or not 1<=days<=12000:raise ValueError('Некорректные параметры миссии')
    arrival=departure+days*86400
    lo,hi=(1850,2150) if ephemeris=='spice' else (1800,2051)
    if departure<datetime(lo,1,1,tzinfo=timezone.utc).timestamp() or arrival>=datetime(hi,1,1,tzinfo=timezone.utc).timestamp():raise ValueError('Миссия выходит за интервал эфемерид')
    def pos(k,t):
        if ephemeris=='approx':
            p=planet(k,t);return sub(p,scale(moon_rel(t),1/82.30056)) if k=='earth' else p
        with SPICE_LOCK:
            sp=spice_backend();et=sp.str2et(datetime.fromtimestamp(t,timezone.utc).strftime('%Y %b %d %H:%M:%S.%f UTC'))
            return sp.spkpos(SPICE_TARGETS[k],et,'ECLIPJ2000','NONE','SUN')[0].tolist()
    r1,r2=pos('earth',departure),pos(target,arrival);mu=BODIES['sun']['mu'];v1,v2,res=lambert(r1,r2,days*86400,mu)
    def vel(k,t):return scale(sub(pos(k,t+60),pos(k,t-60)),1/120)
    vinf1=norm(sub(v1,vel('earth',departure)));vinf2=norm(sub(v2,vel(target,arrival)))
    h=cross(r1,v1);ecc=norm(sub(scale(cross(v1,h),1/mu),unit(r1)));peri=norm(h)**2/(mu*(1+ecc))
    if peri<=BODIES['sun']['radius_km']:raise ValueError('Траектория имеет перигелий внутри Солнца')
    return {'target':target,'departure':departure,'arrival':arrival,'days':days,'r1':r1,'r2':r2,'v1':v1,'v2':v2,'c3':vinf1**2,'vinf_departure':vinf1,'vinf_arrival':vinf2,'perihelion_km':peri,'time_residual_s':res,'ephemeris':ephemeris,'scope':'Двухтельный гелиоцентрический Lambert, короткая дуга, 0 витков; без парковочной орбиты, захвата, коррекций и проверки окон/ограничений.'}

def lunar_orientation(rel,vel):
    # Approximate synchronous rotation: prime meridian points toward Earth,
    # north along orbital angular momentum. No physical librations.
    x=unit(scale(rel,-1));z=unit(cross(rel,vel));y=unit(cross(z,x));z=unit(cross(x,y))
    return [[x[i],y[i],z[i]] for i in range(3)]

def propagate_two_body(r,v,t,mu):
    """Universal Kepler propagation, used only to sample Lambert preview arcs."""
    if t==0:return list(r),list(v)
    rn=norm(r);sqrtmu=m.sqrt(mu);alpha=2/rn-dot(v,v)/mu;rv=dot(r,v)/sqrtmu
    def fn(x):
        c,s=stumpff(alpha*x*x)
        return rv*x*x*c+(1-alpha*rn)*x**3*s+rn*x-sqrtmu*t
    lo=0.;hi=max(1.,sqrtmu*t/rn)
    try:
        while fn(hi)<0:hi*=2
    except OverflowError as e:raise ValueError('Универсальная аномалия вне численного диапазона') from e
    for _ in range(90):
        x=(lo+hi)/2
        if fn(x)<0:lo=x
        else:hi=x
    x=(lo+hi)/2;c,s=stumpff(alpha*x*x);f=1-x*x*c/rn;g=t-x**3*s/sqrtmu;p=add(scale(r,f),scale(v,g));pn=norm(p)
    fd=sqrtmu/(pn*rn)*(alpha*x**3*s-x);gd=1-x*x*c/pn
    return p,add(scale(r,fd),scale(v,gd))

def mission_preview(target,departure,days,ephemeris='approx'):
    d=mission_transfer(target,departure,days,ephemeris);mu=BODIES['sun']['mu'];p=[]
    for i in range(181):p.append(propagate_two_body(d['r1'],d['v1'],days*86400*i/180,mu)[0])
    err=norm(sub(p[-1],d['r2']))
    if err>max(.1,1e-8*norm(d['r2'])):raise ValueError('Lambert: невязка пространственного предварительного просмотра')
    return {**d,'path':p,'endpoint_residual_km':err}

# Catalog of published GP elements. No substitution by teaching orbits.
GP_MAX_AGE_DAYS=3.0  # conservative display policy, not an accuracy guarantee
GP_URL='https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=json'

def gp_epoch(sat):
    return ((sat.jdsatepoch-2440587.5)+sat.jdsatepochF)*86400

def gp_propagate(sat,t,check_age=True):
    age=(t-gp_epoch(sat))/86400
    if check_age and abs(age)>GP_MAX_AGE_DAYS:raise ValueError('Эпоха вне допуска GP ±3 сут; обновите элементы')
    day=2440587.5+m.floor(t/86400); frac=(t%86400)/86400
    with GP_PROPAGATION_LOCK:err,p,v=sat.sgp4(day,frac)
    if err or not all(m.isfinite(x) for x in (*p,*v)):raise ValueError('SGP4 error '+str(err))
    return list(p),list(v)

def parse_gp(rows, require_iss=True):
    from sgp4.api import Satrec,WGS72
    from sgp4 import omm
    if not isinstance(rows,list) or not rows or len(rows)>200000:raise ValueError('Ожидается непустой массив GP JSON')
    out={}
    for r in rows:
        if not isinstance(r,dict):raise ValueError('Неверная запись GP')
        for k,v in [('CENTER_NAME','EARTH'),('REF_FRAME','TEME'),('TIME_SYSTEM','UTC'),('MEAN_ELEMENT_THEORY','SGP4')]:
            if r.get(k,v)!=v:raise ValueError('Неподдерживаемая система '+k)
        n=int(r['NORAD_CAT_ID']);name=str(r['OBJECT_NAME']).strip()
        if n<=0 or n in out or not name:raise ValueError('Пустой/повторный NORAD ID')
        for k in ('MEAN_MOTION','ECCENTRICITY','INCLINATION','RA_OF_ASC_NODE','ARG_OF_PERICENTER','MEAN_ANOMALY','BSTAR','MEAN_MOTION_DOT','MEAN_MOTION_DDOT'):
            if not m.isfinite(float(r[k])):raise ValueError('Неконечный элемент '+k)
        if not 0<=float(r['ECCENTRICITY'])<1 or float(r['MEAN_MOTION'])<=0 or not 0<=float(r['INCLINATION'])<=180:raise ValueError('Некорректная орбита GP')
        fields={k:str(v) for k,v in r.items()}; fields.setdefault('CLASSIFICATION_TYPE','U');fields.setdefault('OBJECT_ID','');fields.setdefault('EPHEMERIS_TYPE','0');fields.setdefault('ELEMENT_SET_NO','0');fields.setdefault('REV_AT_EPOCH','0')
        epoch=datetime.fromisoformat(fields['EPOCH'].replace('Z','+00:00'))
        if epoch.tzinfo is not None:
            if epoch.utcoffset().total_seconds()!=0:raise ValueError('Эпоха GP не UTC')
            epoch=epoch.replace(tzinfo=None)
        fields['EPOCH']=epoch.isoformat(timespec='microseconds')
        sat=Satrec();omm.initialize(sat,fields,WGS72)
        gp_propagate(sat,gp_epoch(sat));out[n]=(name,sat)
    if require_iss and 25544 not in out:raise ValueError('В каталоге отсутствует МКС NORAD 25544')
    return out

def validate_tle_catalog(raw):
    rows=[x.strip() for x in raw.decode('ascii').splitlines() if x.strip()]
    if not rows or len(rows)%3:raise ValueError('Ожидается каталог 3LE: название и две строки')
    out={}
    for i in range(0,len(rows),3):
        name,l1,l2=rows[i:i+3]
        if len(l1)!=69 or len(l2)!=69 or l1[:2]!='1 ' or l2[:2]!='2 ' or l1[2:7]!=l2[2:7] or not l1[2:7].isdigit():raise ValueError('TLE format')
        for line in (l1,l2):
            if not line[-1].isdigit() or sum(int(c) if c.isdigit() else 1 if c=='-' else 0 for c in line[:-1])%10!=int(line[-1]):raise ValueError('TLE checksum')
        n=int(l1[2:7]);
        if n in out:raise ValueError('Дублирующий NORAD ID')
        out[n]=(name,l1,l2)
    if 25544 not in out:raise ValueError('Нет NORAD 25544')
    return out

@lru_cache(maxsize=4)
def _gp_cached(raw,fmt='json'):
    import json
    if fmt=='json':return parse_gp(json.loads(raw))
    return {n:(name,satrec((a,b))) for n,(name,a,b) in validate_tle_catalog(raw).items()}

def gp_data_file():
    # Prefer OMM, which supports the post-2026 six-digit IDs. Do not mask an invalid OMM file with TLE.
    p=ROOT/'data'/'stations.json'
    if p.exists():return p
    latest=ROOT/'data'/'stations_latest.tle'
    if latest.exists():return latest
    current=ROOT/'data'/'stations_current.tle'
    return current if current.exists() else ROOT/'data'/'stations.tle'

def load_gp(path=None):
    path=Path(path or gp_data_file())
    if not path.is_file():raise ValueError('Нет каталога GP. Загрузите GP в ЦУП или fetch_assets.py stations')
    try:return _gp_cached(path.read_bytes(), 'json' if path.suffix=='.json' else 'tle')
    except ImportError as e:raise ValueError('Установите SGP4: python3 -m pip install sgp4==2.25') from e

def gp_object(n,name,sat,t,tracks=True):
    p,v=gp_propagate(sat,t); lon,lat,h=geodetic(to_fixed(p,t)); period=2*m.pi/sat.no_kozai*60
    obj={'id':n,'name':name,'epoch':gp_epoch(sat),'age_days':(t-gp_epoch(sat))/86400,'lon':lon,'lat':lat,'alt':h,'speed':norm(v),'period':period,'r':p,'v':v,'quality':'SGP4_PREDICTED_NOT_MEASURED'}
    if tracks:
        pts=[]
        for j in range(181):
            tj=t+period*j/180
            try:q,_=gp_propagate(sat,tj)
            except ValueError:break
            pts.append(geodetic(to_fixed(q,tj))[:2])
        obj['track']=split_track(pts) if pts else []
    return obj

def catalog_state(t,ephemeris='approx',catalog=None,selected=25544):
    catalog=load_gp() if catalog is None else catalog
    name,sat=catalog[25544];gp_propagate(sat,t)
    d=state(t,sat,ephemeris)
    d['quality']='GP_SGP4_PREDICTED_NOT_MEASURED';d['catalog']={'objects':[],'unavailable':[],'count':len(catalog),'max_age_days':GP_MAX_AGE_DAYS,'frame':'TEME → PEF (GMST, UT1≈UTC), WGS84; polar motion omitted','source':'Local GP (OMM or validated TLE; see download manifest; imported provenance not authenticated)'}
    for n in sorted(catalog,key=lambda k:(k!=25544,k)):
        name,sat=catalog[n]
        try:d['catalog']['objects'].append(gp_object(n,name,sat,t,tracks=n==selected and n!=25544))
        except ValueError as e:d['catalog']['unavailable'].append({'id':n,'name':name,'reason':str(e)})
    # Exact shared input elements, not a threshold on relative position. Never suppress a close approach.
    owners={}
    for o in d['catalog']['objects']:
        k=gp_signature(catalog[o['id']][1])
        if k is None:continue
        if k in owners:o['coincident_with']=owners[k]
        else:owners[k]=o['id']

    return d

def screen_pair(t,other,horizon=5400,catalog=None):
    """Legacy selected-pair interface to the shared nominal screening operator."""
    if not m.isfinite(t) or not 60<=horizon<=21600 or other==25544:raise ValueError('Недопустимый интервал/пара')
    cat=load_gp() if catalog is None else catalog
    if other not in cat:raise ValueError('NORAD отсутствует в каталоге')
    result=traffic_screen(t,horizon,catalog={25544:cat[25544],other:cat[other]},gate_km=1000000,step=30,require_full=True,use_atlas=False)
    if not result['events']:raise ValueError('Независимая геометрия пары недоступна')
    e=min(result['events'],key=lambda x:x['distance_km'])
    return {**e,'epoch':t,'other':other,'horizon_s':horizon,'dt_s':e['tca']-t,'sample_step_s':30,'probability':None,'scope':result['scope']}

def atmosphere_relative(q,u):
    """km, km/s; rigidly rotating atmosphere, no winds."""
    omega=7.292115e-5
    return sub(u,[-omega*q[1],omega*q[0],0])

def atmosphere_density(q,rho120,scale_height):
    return rho120*m.exp(max(-80,min(20,-(norm(q)-R-120)/scale_height)))

def orbital_force(q,u,rho,ballistic):
    """Central gravity, J2 and rotating-atmosphere drag; km/s²."""
    r=norm(q);z=q[2]/r;g=scale(q,-MU/r**3);j=1.5*1.08262668e-3*MU*R**2/r**5
    g=add(g,[j*q[0]*(5*z*z-1),j*q[1]*(5*z*z-1),j*q[2]*(5*z*z-3)])
    rel=atmosphere_relative(q,u)
    return add(g,scale(rel,-500*rho*norm(rel)/ballistic))

def rk4_step(rhs,y,t,h):
    k1=rhs(y,t);k2=rhs(add(y,scale(k1,h/2)),t+h/2);k3=rhs(add(y,scale(k2,h/2)),t+h/2);k4=rhs(add(y,scale(k3,h)),t+h)
    return add(y,scale(add(add(k1,scale(k2,2)),add(scale(k3,2),k4)),h/6))

def drag_preview(t,perigee_km,ballistic=100.,rho120=2e-8,scale_height=30.,step=2.,weather_raw=None):
    """Educational fixed-density-scale J2+drag trajectory. Explicit parameters,
    rotating atmosphere, no weather/ablation/lift. Stop at 80 km or one revolution."""
    if not all(m.isfinite(x) for x in (t,perigee_km,ballistic,rho120,scale_height,step)) or not (0<=perigee_km<=410 and 10<=ballistic<=10000 and 0<=rho120<=1e-6 and 10<=scale_height<=100 and .25<=step<=4):raise ValueError('Недопустимые параметры учебной атмосферы')
    descent_preview(t,perigee_km) # same validated epoch and underlying nominal orbit
    p,v=nominal_iss(t);ra=norm(p);a=(ra+R+perigee_km)/2;vb=m.sqrt(MU*(2/ra-1/a));v0=scale(unit(v),vb);x=p+v0
    def rhs(y,offset):
        q,u=y[:3],y[3:];rho=atmosphere_density(q,rho120,scale_height)
        if weather_raw is not None:
            lon,lat,alt=geodetic(to_fixed(q,t+offset));rho=msis_density(t+offset,lon,lat,alt,weather_raw)["rho_kg_m3"]
        return u+orbital_force(q,u,rho,ballistic)
    def rk(y,h):return rk4_step(rhs,y,dt,h)
    end=2*m.pi*m.sqrt(a**3/MU);dt=0.;samples=[];peak=0.;boundary=False;limit=100 if weather_raw is not None else 80
    def sample():
        lon,lat,h=geodetic(to_fixed(x[:3],t+dt));return {'dt':dt,'lon':lon,'lat':lat,'radius_height':norm(x[:3])-R,'speed':norm(x[3:])}
    samples.append(sample());
    while dt<end:
        h=min(step,end-dt);y=rk(x,h)
        if norm(y[:3])-R<=limit:
            lo,hi=0.,h
            for _ in range(28):
                mid=(lo+hi)/2
                if norm(rk(x,mid)[:3])-R>limit:lo=mid
                else:hi=mid
            x=rk(x,hi);dt+=hi;boundary=True;samples.append(sample());break
        x=y;dt+=h
        if len(samples)==1 or dt-samples[-1]['dt']>=30:samples.append(sample())
    if samples[-1]['dt']!=dt:samples.append(sample())
    return {'epoch':t,'duration':dt,'reaches_boundary':boundary,'boundary_km':limit,'perigee_km':perigee_km,'ballistic_kg_m2':ballistic,'rho120_kg_m3':rho120 if weather_raw is None else None,'scale_height_km':scale_height if weather_raw is None else None,'atmosphere':'exponential' if weather_raw is None else 'NRLMSIS 2.0','weather_sha256':weather_digest(weather_raw) if weather_raw is not None else None,'step_s':step,'delta_v_m_s':(vb-norm(v))*1000,'initial_energy_km2_s2':vb*vb/2-MU/ra,'final_energy_km2_s2':dot(x[3:],x[3:])/2-MU/norm(x[:3]),'samples':samples,'track':split_track([[s['lon'],s['lat']] for s in samples]),'scope':('Educational J2 + NRLMSIS 2.0, dated weather inputs; no real entry prediction' if weather_raw is not None else 'Educational J2 + prescribed exponential atmosphere; no real atmospheric entry/impact prediction')}


def gp_signature(sat):
    attrs=('no_kozai','ecco','inclo','nodeo','argpo','mo','bstar','ndot','nddot','jdsatepoch','jdsatepochF')
    return tuple(getattr(sat,k) for k in attrs) if all(hasattr(sat,k) for k in attrs) else None

def gp_snapshot():
    import hashlib
    f=gp_data_file()
    if not f.is_file():raise ValueError('Нет каталога GP')
    raw=f.read_bytes();fmt='json' if f.suffix=='.json' else 'tle'
    try:cat=_gp_cached(raw,fmt)
    except ImportError as e:raise ValueError('Установите SGP4: python3 -m pip install sgp4==2.25') from e
    return cat,hashlib.sha256(raw).hexdigest(),f

def gp_previous_file(current):
    """Preserve the proof input; previous is a source comparison, not measurement."""
    names=('stations_previous.json','stations_latest.tle','stations_current.tle','stations.tle') if current.suffix=='.json' else ('stations_current.tle','stations.tle') if current.name=='stations_latest.tle' else ('stations.tle',) if current.name=='stations_current.tle' else ()
    return next((ROOT/'data'/name for name in names if (ROOT/'data'/name).is_file() and ROOT/'data'/name!=current),None)


def compare_gp(t,n,old,new):
    """Difference of two orbit solutions at identical epoch; not a detected burn."""
    if n not in old or n not in new:raise ValueError('Нет обеих версий элементов данного NORAD')
    a,b=old[n][1],new[n][1];p,v=gp_propagate(a,t);q,w=gp_propagate(b,t);R0=unit(p);N0=unit(cross(p,v));T0=cross(N0,R0);dr=sub(q,p);dv=sub(w,v)
    return {'id':n,'epoch':t,'old_epoch':gp_epoch(a),'new_epoch':gp_epoch(b),'delta_r_km':norm(dr),'delta_v_m_s':norm(dv)*1000,'rtn_km':[dot(dr,e) for e in (R0,T0,N0)],'rtn_v_m_s':[1000*dot(dv,e) for e in (R0,T0,N0)],'scope':'Difference of published GP estimates at same UTC; not an observed maneuver, no covariance'}

# Scientific qualification: separate provenance, weather and CDM routes.
SONIKS_URL='https://sonik.space/satellites/25544/'
WEATHER_URL='https://celestrak.org/spacedata/SW-Last5Years.csv'

def soniks_tle(raw):
    """Strictly recover a unique ISS 3LE from the published page, never a new orbit."""
    import re,html
    text=html.unescape(re.sub(r'<[^>]*>','\n',raw.decode('utf-8')))
    a=set(re.findall(r'(?m)^\s*(1 25544[^\r\n]{62})\s*$',text)); b=set(re.findall(r'(?m)^\s*(2 25544[^\r\n]{62})\s*$',text))
    if len(a)!=1 or len(b)!=1:raise ValueError('СОНИКС: не найден единственный набор ISS TLE')
    out=('ISS (SONIKS)\n'+next(iter(a))+'\n'+next(iter(b))+'\n').encode('ascii')
    validate_tle_catalog(out);return out

def source_provenance(key,raw,url):
    import hashlib,json
    digest=hashlib.sha256(raw).hexdigest()
    try:record=json.loads((ROOT/'data'/'download_manifest.json').read_text()).get(key,{})
    except (OSError,ValueError):record={}
    matches=record.get('sha256')==digest and record.get('source')==url
    return {'sha256':digest,'manifest_matches':matches,'source':url if matches else 'Local file; source not authenticated','retrieved_utc':(record.get('retrieved_utc') or record.get('retrieved_utc_date')) if matches else None}

def tle_epoch_line(line):
    import calendar
    yy=int(line[18:20]);year=1900+yy if yy>=57 else 2000+yy;day=float(line[20:32]);
    if not 1<=day<(367 if calendar.isleap(year) else 366):raise ValueError('Invalid TLE epoch')
    return datetime(year,1,1,tzinfo=timezone.utc).timestamp()+(day-1)*86400

def soniks_compare(t=None):
    import hashlib,json
    f=ROOT/'data'/'soniks_iss.tle';raw=f.read_bytes();other=validate_tle_catalog(raw);eb=tle_epoch_line(other[25544][1]);p=gp_data_file();primary=p.read_bytes()
    if p.suffix=='.json':
        rows=[r for r in json.loads(primary) if int(r['NORAD_CAT_ID'])==25544]
        if len(rows)!=1:raise ValueError('Primary catalog ISS record missing or duplicate')
        e=datetime.fromisoformat(rows[0]['EPOCH'].replace('Z','+00:00'))
        if e.tzinfo is None:e=e.replace(tzinfo=timezone.utc)
        if e.utcoffset().total_seconds()!=0:raise ValueError('Primary epoch not UTC')
        ea=e.timestamp()
    else:ea=tle_epoch_line(validate_tle_catalog(primary)[25544][1])
    gap=GP_MAX_AGE_DAYS*86400;lo=max(ea,eb)-gap;hi=min(ea,eb)+gap
    t=min(max(ea,eb),hi) if t is None and lo<=hi else max(ea,eb) if t is None else t
    if not m.isfinite(t):raise ValueError('Invalid comparison epoch')
    provenance=source_provenance('soniks',raw,SONIKS_URL)
    result={'epoch':t,'primary_epoch':ea,'soniks_epoch':eb,'primary_sha256':hashlib.sha256(primary).hexdigest(),'soniks_sha256':provenance['sha256'],'source':provenance['source'],'retrieved_utc':provenance['retrieved_utc'],'scope':'Comparison of published elements, not independent tracking','identical_elements':None,'delta_r_km':None,'delta_v_m_s':None}
    if lo>hi or not lo<=t<=hi:
        result['unavailable']='Нет общей допустимой эпохи ±3 сут для выбранных элементов';return result
    try:
        a=_gp_cached(primary,'json' if p.suffix=='.json' else 'tle')[25544][1];b=_gp_cached(raw,'tle')[25544][1]
        result['identical_elements']=gp_signature(a)==gp_signature(b);p,v=gp_propagate(a,t);q,w=gp_propagate(b,t);result.update(delta_r_km=norm(sub(p,q)),delta_v_m_s=1000*norm(sub(v,w)))
    except ImportError:result['unavailable']='SGP4 недоступна'
    except ValueError as e:result['unavailable']=str(e)
    return result

@lru_cache(maxsize=3)
def weather_rows(raw):
    import csv,io
    rows={}
    for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        d=r['DATE'];
        if d in rows:raise ValueError('Duplicate weather date')
        rows[d]=r
    return rows

def weather_inputs(raw,t):
    from datetime import timedelta
    day=datetime.fromtimestamp(t,timezone.utc).date();rows=weather_rows(raw)
    prev=(day-timedelta(days=1)).isoformat();now=day.isoformat()
    if prev not in rows or now not in rows:raise ValueError('Нет данных космической погоды для UTC и предыдущего дня')
    def val(r,k,lo,hi):
        x=float(r[k]);
        if not m.isfinite(x) or not lo<=x<=hi:raise ValueError('Некорректный индекс '+k)
        return x
    a,b=rows[prev],rows[now];qa=a['F10.7_DATA_TYPE'];qb=b['F10.7_DATA_TYPE']
    if qa not in ('OBS','INT','PRD','PRM') or qb not in ('OBS','INT','PRD','PRM'):raise ValueError('Неизвестный тип F10.7')
    # Storm-time AP convention of MSIS: daily Ap plus 3-hour histories.
    def ap_lag(hours):
        tm=datetime.fromtimestamp(t-hours*3600,timezone.utc);key=tm.date().isoformat()
        if key not in rows:raise ValueError('Missing geomagnetic history '+key)
        return val(rows[key],'AP'+str(tm.hour//3+1),0,400)
    ap=val(b,'AP_AVG',0,400);hist=[ap]+[ap_lag(h) for h in (0,3,6,9)]+[sum(ap_lag(h) for h in range(lo,hi+1,3))/8 for lo,hi in ((12,33),(36,57))]
    return {'date':now,'previous_date':prev,'f107':val(a,'F10.7_OBS',0.01,1000),'f107a':val(b,'F10.7_OBS_CENTER81',0.01,1000),'ap':ap,'ap_history':hist,'flux_type_previous':qa,'flux_type_today':qb,'scope':'Storm-time Ap history; centered 81-day mean and Ap may include forecasts; empirical density, not measured density'}

@lru_cache(maxsize=3)
def weather_digest(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()

MSIS_LOCK=RLock()
def msis_density(t,lon,lat,h,raw=None):
    import hashlib
    if not all(m.isfinite(x) for x in (t,lon,lat,h)) or not (-180<=lon<=180 and -90<=lat<=90 and 80<=h<=1000):raise ValueError('NRLMSIS: domain 80–1000 km, WGS84')
    if raw is None:raw=(ROOT/'data'/'space_weather.csv').read_bytes()
    a=weather_inputs(raw,t)
    try:import pymsis,numpy as np
    except ImportError as e:raise ValueError('Установите pymsis / numpy (--setup-science)') from e
    with MSIS_LOCK:
        data=pymsis.calculate([np.datetime64(datetime.fromtimestamp(t,timezone.utc).replace(tzinfo=None),'s')],[lon],[lat],[h],f107s=[a['f107']],f107as=[a['f107a']],aps=[a['ap_history']],version=2.0,geomagnetic_activity=-1)
    rho=float(np.asarray(data).reshape(-1,11)[0,0]);
    if not m.isfinite(rho) or rho<=0:raise ValueError('NRLMSIS returned invalid density')
    return {**a,'epoch':t,'lon':lon,'lat':lat,'alt_km':h,'rho_kg_m3':rho,'sha256':weather_digest(raw),'format_source':WEATHER_URL,'model':'NRLMSIS 2.0 / storm-time Ap (7 inputs)'}

def cdm_parse(text):
    """Restricted CCSDS KVN: inertial common GCRF/EME2000, two objects at TCA.
    Position covariance RTN in m². Other formats/frames fail closed."""
    import re
    if len(text)>524288:raise ValueError('CDM too large')
    head={};objs=[];target=head
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('COMMENT'):continue
        match=re.fullmatch(r'([A-Z][A-Z0-9_]*)\s*=\s*(.*?)\s*',line)
        if not match:raise ValueError('Требуется CDM KVN, не XML/JSON')
        k,v=match.groups()
        if k=='OBJECT':
            if v!=f'OBJECT{len(objs)+1}' or len(objs)>=2:raise ValueError('CDM object order')
            target={};objs.append(target)
        if k in target:raise ValueError('Duplicate CDM field '+k)
        target[k]=v
    if head.get('CCSDS_CDM_VERS')!='1.0' or len(objs)!=2:raise ValueError('Поддерживается CCSDS CDM 1.0 KVN с двумя объектами')
    def time(k):
        s=head[k];
        if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z?',s):raise ValueError('CDM UTC calendar format required')
        return datetime.fromisoformat(s.rstrip('Z')).replace(tzinfo=timezone.utc).timestamp()
    def number(o,k,unit):
        s=o[k];a=re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(?:\s*\[([^]]+)\])?',s)
        if not a or (a[2] is not None and a[2]!=unit):raise ValueError('CDM units '+k)
        x=float(a[1]);
        if not m.isfinite(x):raise ValueError('CDM nonfinite '+k)
        return x
    tca=time('TCA');created=time('CREATION_DATE')
    ids=[int(o['OBJECT_DESIGNATOR']) for o in objs]
    if created>tca or len(set(ids))!=2 or min(ids)<=0:raise ValueError('CDM epoch or IDs')
    if objs[0].get('REF_FRAME') not in ('GCRF','EME2000') or objs[1].get('REF_FRAME')!=objs[0]['REF_FRAME']:raise ValueError('CDM: требуется одинаковая инерциальная GCRF/EME2000')
    states=[]
    for o in objs:
        if o.get('COVARIANCE_METHOD') not in ('CALCULATED','DEFAULT'):raise ValueError('CDM covariance method unavailable')
        r=[number(o,k,'km') for k in ('X','Y','Z')];v=[number(o,k,'km/s') for k in ('X_DOT','Y_DOT','Z_DOT')]
        if norm(r)<R or norm(cross(r,v))==0:raise ValueError('CDM invalid orbit state')
        rr,tr,tt,nr,nt,nn=[number(o,k,'m**2') for k in ('CR_R','CT_R','CT_T','CN_R','CN_T','CN_N')]
        states.append((r,v,[[rr,tr,nr],[tr,tt,nt],[nr,nt,nn]]))
    return {'tca':tca,'created':created,'ids':ids,'states':states,'frame':objs[0]['REF_FRAME'],'originator':head.get('ORIGINATOR','UNKNOWN'),'message_id':head.get('MESSAGE_ID','UNKNOWN'),'covariance_methods':[o['COVARIANCE_METHOD'] for o in objs]}

def cdm_probability(text,hbr):
    """2D short-encounter Gaussian integral. No covariance remediation or safety clearance."""
    import hashlib,numpy as np
    if not m.isfinite(hbr) or not 0<hbr<=1000:raise ValueError('Combined HBR must be 0–1000 m, explicit input')
    d=cdm_parse(text);(r1,v1,c1),(r2,v2,c2)=d.pop('states');dr=np.asarray(sub(r2,r1))*1000;dv=np.asarray(sub(v2,v1))*1000;speed=float(np.linalg.norm(dv))
    if speed<100:raise ValueError('Slow encounter: 2D short-encounter approximation not supported')
    axis=dv/speed;along=float(dr@axis)
    if abs(along)>max(1.,.001*float(np.linalg.norm(dr))):raise ValueError('CDM states not consistent with TCA')
    def cov(r,v,c):
        C=np.asarray(c);w=np.linalg.eigvalsh(C)
        if w[0]<=0 or w[-1]/w[0]>1e10:raise ValueError('Nonpositive or ill-conditioned RTN covariance')
        a=np.asarray(unit(r));n=np.asarray(unit(cross(r,v)));b=np.cross(n,a);U=np.column_stack([a,b,n]);return U@C@U.T
    C=cov(r1,v1,c1)+cov(r2,v2,c2)
    a=np.eye(3)[np.argmin(np.abs(axis))];a=a-axis*(a@axis);a/=np.linalg.norm(a);b=np.cross(axis,a);P=np.vstack([a,b]);z=P@dr;V=P@C@P.T;w,U=np.linalg.eigh(V)
    # Rotate to diagonal axes. Integrate analytically in y using stable Gaussian tails;
    # adaptive quadrature in x resolves narrow peaks, compare independent tolerances.
    from scipy.integrate import quad
    from scipy.special import ndtr
    z=U.T@z;s=np.sqrt(w)
    if hbr/s.min()>1e5 or hbr/s.max()<1e-10:raise ValueError('Unsupported numerical scale')
    def f(theta):
        x=hbr*m.sin(theta);y=hbr*m.cos(theta);lo=(-y-z[1])/s[1];hi=(y-z[1])/s[1];p=ndtr(-lo)-ndtr(-hi) if lo>0 else ndtr(hi)-ndtr(lo)
        return m.exp(-.5*((x-z[0])/s[0])**2)/(m.sqrt(2*m.pi)*s[0])*max(0.,p)*y
    pts=[]
    for k in (-8,-4,-1,0,1,4,8):
        x=z[0]+k*s[0]
        if -hbr<x<hbr:pts.append(m.asin(x/hbr))
    p,e=quad(f,-m.pi/2,m.pi/2,epsabs=1e-13,epsrel=1e-8,points=pts,limit=300);q,ferr=quad(f,-m.pi/2,m.pi/2,epsabs=1e-15,epsrel=1e-10,points=pts,limit=500)
    if not 0<=q<=1+1e-10 or abs(p-q)>max(1e-13,1e-6*q) or ferr>max(1e-13,1e-6*q):raise ValueError('Pc quadrature not converged')
    return {**d,'sha256':hashlib.sha256(text.encode()).hexdigest(),'hbr_m':hbr,'miss_m':float(np.linalg.norm(dr)),'relative_speed_m_s':speed,'pc_2d':float(min(1,q)) if q>1e-13 else None,'below_resolution':bool(q<=1e-13),'quadrature_error_estimate':float(ferr),'sigma_plane_m':s.tolist(),'plane_m':z.tolist(),'cov_plane_m2':np.diag(w).tolist(),'scope':'Conditional independent Gaussian position errors, straight-line short encounter, circular HBR; no operational risk clearance; imported provenance unverified'}

IERS_LOCK=RLock()
def gp_coordinate_check(t,n,cat):
    """Independent frame transformation using offline IERS data; do not silently extrapolate."""
    import warnings
    try:
        from astropy import units as u
        from astropy.time import Time
        from astropy.coordinates import TEME,ITRS,CartesianRepresentation
        from astropy.utils import iers
    except ImportError as e:raise ValueError('Установите astropy (--setup-science)') from e
    p,_=gp_propagate(cat[n][1],t)
    with IERS_LOCK,iers.conf.set_temp('auto_download',False),iers.conf.set_temp('iers_degraded_accuracy','error'),warnings.catch_warnings():
        warnings.simplefilter('error',iers.IERSWarning)
        tt=Time(t,format='unix',scale='utc');delta,status=tt.get_delta_ut1_utc(return_status=True)
        if int(status)<0:raise ValueError('IERS EOP outside coverage')
        ref=TEME(CartesianRepresentation(p*u.km),obstime=tt).transform_to(ITRS(obstime=tt));dut=float(tt.delta_ut1_utc)
    actual=ref.cartesian.xyz.to_value(u.km).tolist();local=to_fixed(p,t)
    return {'id':n,'epoch':t,'delta_m':1000*norm(sub(actual,local)),'dut1_s':dut,'iers_status':int(status),'reference_wgs84':[float(ref.earth_location.lon.degree),float(ref.earth_location.lat.degree),float(ref.earth_location.height.to_value(u.km))],'local_wgs84':geodetic(local),'scope':'Independent frame conversion, same SGP4 TEME input; offline IERS, not true measured orbit'}


def equipment_evidence():
    """Published reference points are not identification of the simulated hardware."""
    return {'status':'OPEN','detail':'Паспортные ориентиры доступны; идентификация установленных агрегатов не выполнена',
        'reference_points':[
            {'id':'ddcu','value':{'rated_w':6250,'efficiency':.95},'source':'https://ntrs.nasa.gov/citations/20020083039','scope':'Specific US DDCU design; not all converters and not a Russian 28 V feeder efficiency.'},
            {'id':'eps','value':{'primary_v':160,'us_secondary_v':120,'rs_v':28},'source':'https://ntrs.nasa.gov/citations/20000063506','scope':'ISS EPS architecture; not the topology of installed switchgear at a particular epoch.'},
            {'id':'itcs','value':{'medium':'water'},'source':'https://ntrs.nasa.gov/citations/20260005333','scope':'Internal thermal control architecture, not a component UA or pump calibration.'},
            {'id':'eatcs','value':{'medium':'ammonia'},'source':'https://ntrs.nasa.gov/citations/20110023292','scope':'External thermal-control pump module; no inferred curve coefficients.'},
            {'id':'oga','value':{'nominal_kg_day':5.4,'range_kg_day':[2.3,9]},'source':'https://www.jpl.nasa.gov/edu/resources/lesson-plan/water-filtration-challenge/','scope':'Published teaching reference; not identification of the simulated OGA.'},
            {'id':'canadarm2','value':{'joint_range_deg':[-270,270]},'source':'https://www.asc-csa.gc.ca/eng/iss/canadarm2/canadarm-canadarm2-canadarm3-comparative-table.asp','scope':'Published joint range; not collision-free workspace or permission to expand qualified dynamics.'}],
        'model_parameters':{'water_nominal_kg_s':R61_WATER_FLOW,'ammonia_nominal_kg_s':R61_AMMONIA_FLOW,'exchanger_ua_w_k':list(R61_EXCHANGER_UA),'converter_efficiency_both':R61_CONVERTER_EFF,'pump_nominal_head_pa':40000.,'pump_shutoff_head_pa_assumed':80000.,'pump_efficiency_assumed':.65,'status':'DESIGN_ASSUMPTIONS_NOT_IDENTIFIED'},
        'required_measurements':['Independent pump curve datum plus operating flow/head/speed; bench or archived data only','Inlet/outlet temperatures and mass flow on both heat-exchanger sides','Converter voltage/current at input and output, switching topology, temperature','Battery branch charge/current/voltage and capacity over known cycles','Module heat inputs and identified sensor positions'],
        'identification_command':"bash START_RSO.command --atlas-engineering '{\"physical_identification\":true,\"action_budget\":3}'"}

# Source readiness, no numerical surrogate or external model invocation.
def science_readiness(t):
    import importlib.util, hashlib, json
    if not m.isfinite(t):raise ValueError('Некорректная эпоха')
    deps={k:importlib.util.find_spec(k) is not None for k in ('sgp4','astropy','pymsis','numpy','scipy','spiceypy')}
    def result(status,detail,**kw):return dict(status=status,detail=detail,**kw)
    sources={}
    for key,path in [('gp',gp_data_file()),('soniks',ROOT/'data'/'soniks_iss.tle'),('weather',ROOT/'data'/'space_weather.csv')]:
        try:
            raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();meta={'sha256':digest,'file':path.name}
            if key=='weather':
                w=weather_inputs(raw,t);meta.update(date=w['date'],flux_type=w['flux_type_today']);sources[key]=result('INPUT_READY' if deps['pymsis'] and deps['numpy'] else 'BLOCKED','Индексы доступны; численная квалификация отдельно' if deps['pymsis'] and deps['numpy'] else 'Индексы доступны; нет PyMSIS / NumPy',**meta);continue
            if path.suffix=='.json':
                rows=[r for r in json.loads(raw) if int(r['NORAD_CAT_ID'])==25544]
                if len(rows)!=1:raise ValueError('Нет единственной записи МКС')
                e=datetime.fromisoformat(rows[0]['EPOCH'].replace('Z','+00:00'));e=e.replace(tzinfo=timezone.utc) if e.tzinfo is None else e
                if e.utcoffset().total_seconds()!=0:raise ValueError('Эпоха не UTC')
                epoch=e.timestamp()
            else:epoch=tle_epoch_line(validate_tle_catalog(raw)[25544][1])
            age=(t-epoch)/86400;meta.update(epoch=epoch,age_days=age)
            if abs(age)>GP_MAX_AGE_DAYS:sources[key]=result('STALE','Эпоха вне допуска GP ±3 сут',**meta)
            elif not deps['sgp4']:sources[key]=result('BLOCKED','Нет библиотеки SGP4',**meta)
            else:sources[key]=result('INPUT_READY','Эпоха допустима; проверка траектории отдельно',**meta)
        except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError) as e:sources[key]=result('BLOCKED',str(e) if not isinstance(e,FileNotFoundError) else 'Файл отсутствует')
    try:
        o=nasa_oem_parse((ROOT/'data/iss_nasa.oem').read_bytes());sources['nasa_oem']=result('INPUT_READY' if o['start']<=t<=o['stop'] and deps['sgp4'] and deps['astropy'] else 'BLOCKED','Эфемериды TOPO; не первичное измерение',sha256=o['sha256'],start=o['start'],stop=o['stop'])
    except (OSError,ValueError,KeyError,TypeError) as e:sources['nasa_oem']=result('BLOCKED','OEM отсутствует' if isinstance(e,FileNotFoundError) else str(e))
    # Keep readiness separate from qualification: file and dependency presence
    # cannot prove validity, coverage or an actual GPU context.
    kernels={name:(ROOT/'data'/name).is_file() for name in ('naif0012.tls','pck00011.tpc','de440s.bsp')}
    deps.update({k:importlib.util.find_spec(k) is not None for k in ('DracoPy','PIL','playwright')})
    scan={}
    try:
        scan=json.loads((ROOT/'web/assets/iss.json').read_text()).get('interiorScan',{})
    except (OSError,ValueError,TypeError,AttributeError):pass
    if not isinstance(scan,dict):scan={}
    scan_files={name:(ROOT/name).is_file() for name in ('sources/ISS_INTERIOR_SOURCE.glb','web/assets/iss_interior_r53.glb')}
    registration=scan.get('registration') or {}
    if not isinstance(registration,dict):registration={}
    inputs={'spice':result('INPUT_READY' if deps['spiceypy'] and all(kernels.values()) else 'BLOCKED','Проверка наличия, не эфемеридная квалификация',kernels=kernels,dependency=deps['spiceypy'],command='bash START_RSO.command --refresh-ephemerides'),
            'interior':result('INPUT_READY' if scan.get('mode')=='FULL_DECODED' and scan.get('source_primitives')==scan.get('display_primitives') and all(scan_files.values()) else 'OPEN','Статус метаданных и наличие файлов; проверка геометрии отдельно',mode=scan.get('mode'),source_primitives=scan.get('source_primitives'),display_primitives=scan.get('display_primitives'),decoder_available=deps['DracoPy'],files=scan_files,command='bash START_RSO.command --decode-interior --texture-size 2048'),
            'registration':result('OPEN','Нужны идентифицированные контрольные точки ISSACS и измеренные соответствия; гипотеза не является метрологией',model_status=registration.get('status'),candidate_rms_m=registration.get('rms_m'),heldout_max_m=registration.get('heldout_max_m')),
            'equipment':equipment_evidence(),
            'browser':result('OPEN','Наличие Playwright не подтверждает GPU и локальную аппаратную приёмку',playwright_available=deps['playwright'],command='bash START_RSO.command --audit-visual')}
    return {'epoch':t,'dependencies':deps,'sources':sources,'qualification_inputs':inputs,'cdm':result('BLOCKED','Автоматический CDM не подключён; импорт оператора доступен'),'observations':result('BLOCKED','Нет независимых измерений'),'pc3d':result('BLOCKED','Нужен квалифицированный метод и полная 6×6 ковариация состояния'),'atlas':atlas_readiness(),'scope':'Готовность входов, не научная квалификация и не полётный допуск'}

# Independent TOPO trajectory product. Strict subset of OEM KVN;
# no interpolation, covariance inference, or substitution for an operational measurement.
NASA_OEM_URL='https://nasa-public-data.s3.amazonaws.com/iss-coords/current/ISS_OEM/ISS.OEM_J2K_EPH.txt'
def nasa_oem_parse(raw):
    import re,hashlib
    if not 0<len(raw)<=32*1024*1024:raise ValueError('OEM size')
    def utc(s):
        if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z?',s):raise ValueError('OEM requires UTC calendar dates')
        return datetime.fromisoformat(s.rstrip('Z')).replace(tzinfo=timezone.utc).timestamp()
    head={};meta={};rows=[];segments=[];phase='header'
    def finish():
        if not rows:raise ValueError('OEM empty segment')
        start,stop=utc(meta['START_TIME']),utc(meta['STOP_TIME']);lo=utc(meta.get('USEABLE_START_TIME',meta['START_TIME']));hi=utc(meta.get('USEABLE_STOP_TIME',meta['STOP_TIME']))
        if not start<=lo<=hi<=stop or any(not start<=x[0]<=stop for x in rows):raise ValueError('OEM segment time interval')
        if any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError('OEM nonmonotone samples')
        segments.append([x for x in rows if lo<=x[0]<=hi])
    for line in raw.decode('utf-8-sig').splitlines():
        s=line.strip()
        if not s or s.startswith('COMMENT'):continue
        if s=='META_START':
            if phase=='data':finish()
            elif phase!='header':raise ValueError('OEM metadata sequence')
            meta={};rows=[];phase='meta';continue
        if s=='META_STOP':
            if phase!='meta':raise ValueError('OEM metadata sequence')
            if meta.get('OBJECT_ID') not in ('1998-067-A','1998-067A') or meta.get('OBJECT_NAME','').upper() not in ('ISS','ISS (ZARYA)') or meta.get('CENTER_NAME','').upper()!='EARTH' or meta.get('REF_FRAME')!='EME2000' or meta.get('TIME_SYSTEM')!='UTC':raise ValueError('OEM only ISS / Earth / EME2000 / UTC')
            phase='data';continue
        if phase in ('header','meta'):
            if '=' not in s:raise ValueError('OEM malformed metadata')
            k,v=map(str.strip,s.split('=',1));d=head if phase=='header' else meta
            if k in d:raise ValueError('OEM duplicate metadata '+k)
            d[k]=v;continue
        if s in ('DATA_START','DATA_STOP'):continue
        if phase!='data':raise ValueError('OEM unsupported content')
        a=s.split()
        if len(a)!=7:raise ValueError('OEM state requires epoch + six fields; covariance not supported')
        v=list(map(float,a[1:]));t=utc(a[0])
        if not all(m.isfinite(x) for x in v) or not 6300<norm(v[:3])<10000 or not 0<norm(v[3:])<15:raise ValueError('OEM invalid ISS state')
        rows.append((t,v[:3],v[3:]))
    if head.get('CCSDS_OEM_VERS')!='2.0' or not head.get('ORIGINATOR','').startswith('NASA/JSC/') or phase!='data':raise ValueError('OEM expected NASA TOPO 2.0 KVN')
    finish();samples=sorted(x for seg in segments for x in seg)
    if not samples or any(b[0]==a[0] and a!=b for a,b in zip(samples,samples[1:])):raise ValueError('OEM conflicting samples')
    return {'created':utc(head['CREATION_DATE']),'originator':head['ORIGINATOR'],'sha256':hashlib.sha256(raw).hexdigest(),'start':samples[0][0],'stop':samples[-1][0],'samples':samples,'frame':'EME2000','source':NASA_OEM_URL}

def nasa_oem_compare(t,cat,raw):
    d=nasa_oem_parse(raw)
    if not m.isfinite(t) or not d['start']<=t<=d['stop']:raise ValueError('Запрошенная эпоха вне покрытия OEM')
    sample=min(d['samples'],key=lambda x:abs(x[0]-t));epoch,p,_=sample
    if abs(epoch-t)>120:raise ValueError('Нет табличного OEM-вектора в пределах 120 с; интерполяция отключена')
    # Same UTC for both trajectories, standard Astropy frame transforms only.
    import warnings
    try:
        from astropy import units as u
        from astropy.time import Time
        from astropy.coordinates import TEME,ITRS,PrecessedGeocentric,CartesianRepresentation
        from astropy.utils import iers
    except ImportError as e:raise ValueError('Установите astropy (--setup-science)') from e
    g,_=gp_propagate(cat[25544][1],epoch)
    with IERS_LOCK,iers.conf.set_temp('auto_download',False),iers.conf.set_temp('iers_degraded_accuracy','error'),warnings.catch_warnings():
        warnings.simplefilter('error',iers.IERSWarning);tt=Time(epoch,format='unix',scale='utc');_,status=tt.get_delta_ut1_utc(return_status=True)
        if int(status)<0:raise ValueError('IERS EOP outside coverage')
        a=TEME(CartesianRepresentation(g*u.km),obstime=tt).transform_to(ITRS(obstime=tt)).cartesian.xyz.to_value(u.km).tolist()
        b=PrecessedGeocentric(CartesianRepresentation(p*u.km),obstime=tt,equinox=Time('J2000')).transform_to(ITRS(obstime=tt)).cartesian.xyz.to_value(u.km).tolist()
    return {k:v for k,v in d.items() if k!='samples'}|{'id':25544,'epoch':epoch,'requested_epoch':t,'delta_r_km':norm(sub(a,b)),'iers_status':int(status),'scope':'Two orbit estimates at same OEM sample epoch, no independent raw observation; transformation route not yet numerically qualified'}

# RSO is the physical-state owner; Atlas is the exact mathematical
# certificate owner. No Atlas source, solver, or scientific memory is copied.
ATLAS_R92_MANIFEST='718af5118daec97eede133b229c1de6452978b8632e0d6d633b466ef55e4f001'
ATLAS_R92_VERIFIER='2573edd5de7dbf59c3a70125d261b980054015ae0bc391dacb594d9745bc9f97'
ATLAS_R92_DISTRIBUTION='8c3c1d5ad2ac926061c42f5599ad6981fe1da00009dbe2ba1473ff63a83dd5fd'
ATLAS_R92_AUTHORITY='3f28281d2f093eb897e23b3a21209dd1182a2069317b0391d46c835546c12f81'

# Authorized extension of the same R92R owner; the historical pair remains pinned.
ATLAS_R92_GRAPH_MANIFEST='3160985b837e44f27c752372217fbbb88f97fa110d684737c3aec9c6a07b3a3d'
ATLAS_R92_GRAPH_DISTRIBUTION='b8e149c4f734437fd85ca119ce7ad8fc1e480efb769d9920d33b0076224b455c'

# Authorized record/interval extension. Keep both historical releases pinned.
ATLAS_R92_RECORD_MANIFEST='2cbeb565f79a9fa34b2bde7f9d65cca57d5368b54ed43a356b314f1ed1066c4b'
ATLAS_R92_RECORD_DISTRIBUTION='b3f395beff16ab9ceb9cecc3e780b08658d5780a50b3a541dc4a544dd14d968b'

def atlas_fingerprints(root=None):
    import hashlib
    manifest,distribution=ATLAS_R92_RECORD_MANIFEST,ATLAS_R92_RECORD_DISTRIBUTION
    if root is not None:
        found=hashlib.sha256((Path(root)/'RELEASE_MANIFEST.json').read_bytes()).hexdigest()
        if found==ATLAS_R92_MANIFEST:manifest,distribution=ATLAS_R92_MANIFEST,ATLAS_R92_DISTRIBUTION
        elif found==ATLAS_R92_GRAPH_MANIFEST:manifest,distribution=ATLAS_R92_GRAPH_MANIFEST,ATLAS_R92_GRAPH_DISTRIBUTION
    return {'RELEASE_MANIFEST.json':manifest,'DISTRIBUTION_MANIFEST.json':distribution,'CHANGE_AUTHORITY.json':ATLAS_R92_AUTHORITY,'evaluation/change_authority.py':ATLAS_R92_VERIFIER}
ATLAS_LOCK=RLock()

# R71: shared process boundary for RSO owners; no lockfiles or signed files changed.
from contextlib import contextmanager
@contextmanager
def runtime_lease(directory, purpose):
    import os,fcntl
    path=Path(directory).expanduser().resolve()
    fd=os.open(path,os.O_RDONLY | getattr(os,'O_DIRECTORY',0))
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:raise ValueError(f'{purpose}: владелец уже активен для {path.name}') from e
        yield
    finally:os.close(fd)


def atlas_worker_call(req, timeout, *, wait=True):
    """All existing RSO research/replay owners use the same process boundary."""
    import os,json,subprocess
    ready=atlas_readiness()
    if ready['status']!='INPUT_READY':raise ValueError(ready['detail'])
    root,python=atlas_location()
    if not ATLAS_LOCK.acquire(blocking=wait):raise ValueError('Atlas занят; повторите после окончания расчёта')
    try:
        env=dict(os.environ);env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
        if not env.get('PHI_STATE_DIR'):
            packaged=root.parent/'research_state'
            env['PHI_STATE_DIR']=str(packaged if packaged.is_dir() else (Path(env.get('XDG_STATE_HOME') or Path.home()/'.local/state')/'phi-compiler'))
        env['PHI_STATE_DIR']=str(Path(env['PHI_STATE_DIR']).expanduser().resolve())
        result=subprocess.run([python,'-I','-B',str(Path(__file__).resolve()),'--atlas-worker',str(root)],input=json.dumps(req),text=True,capture_output=True,timeout=timeout,cwd=str(root),env=env)
        if result.returncode:raise ValueError('Atlas: '+(result.stderr.strip().splitlines()[-1] if result.stderr.strip() else 'ошибка исполнения')[:500])
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired as e:raise ValueError('Atlas: OPEN — исчерпан ресурс времени запуска; математического опровержения нет, предыдущий сертификат не изменён') from e
    finally:ATLAS_LOCK.release()


def atlas_location():
    import os,sys,shutil
    root=Path(os.environ.get('RSO_ATLAS_ROOT') or ROOT.parent/'atlas').expanduser().resolve()
    configured=os.environ.get('RSO_ATLAS_PYTHON')
    python=shutil.which(configured) if configured else str(root/'.venv/bin/python') if (root/'.venv/bin/python').is_file() else sys.executable
    return root,os.path.abspath(python) if python else None

def atlas_readiness():
    import hashlib
    root,python=atlas_location()
    try:
        if not python:raise ValueError('Интерпретатор Atlas не найден')
        for name,digest in atlas_fingerprints(root).items():
            if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:raise ValueError('Atlas R92R: несовпадение отпечатка '+name)
    except (OSError,ValueError) as e:return {'status':'BLOCKED','detail':str(e) if not isinstance(e,FileNotFoundError) else 'Atlas R92R не подключён: задайте RSO_ATLAS_ROOT'}
    return {'status':'INPUT_READY','detail':'Atlas R92R найден; подпись, API и сертификат проверяются при явном запуске'}

def atlas_circular_input(t):
    from fractions import Fraction
    # The source values are from the existing RSO state, not from Atlas's law.
    # The declared boxes are engineering regression tolerances, NOT uncertainty
    # intervals from an instrument. The negative control is deliberately corrupt.
    if not m.isfinite(t):raise ValueError('Некорректная эпоха')
    snap=state(t);i=snap['iss']; values={'r':norm(i['r']),'v':norm(i['v']),'T':i['period'],'mu':MU,'tau':m.tau}
    def box(v):
        x=Fraction(str(v));e=max(abs(x),Fraction(1))*Fraction(1,10**9)
        return [str(x-e),str(x+e)]
    bad=dict(values);bad['v']*=1.01
    return {'task':'circular_regression','epoch':t,'source':'RSO core.state(t), educational circular model; km, s','values':values,
            'premises':{'equations':['a*r**2-mu','a*r-v**2','v*T-tau*r'],'hidden_variables':['a'],'observable_variables':['r','v','T','mu','tau'],'nonzero_assumptions':['r','T']},
            'boxes':[{'row_id':name,'coordinates':{k:box(v) for k,v in vals.items()}} for name,vals in [('rso_model',values),('negative_velocity_plus_1pct',bad)]]}

def atlas_execute(t,task="circular_regression",allocation=None,previous=None,*,commit=False):
    import os,sys,json,subprocess
    ready=atlas_readiness()
    if ready['status']!='INPUT_READY':raise ValueError(ready['detail'])
    root,python=atlas_location(); req=atlas_circular_input(t) if task=="circular_regression" else atlas_relative_input(t) if task=="relative_research" else atlas_deep_input(t,allocation,previous) if task=="deep_research" else atlas_twin_input(t,allocation) if task=="twin_research" else atlas_coupled_input(t,allocation) if task=="coupled_research" else atlas_diagnosis_input(t,allocation) if task=="diagnosis_research" else atlas_engineering_input(allocation) if task=="engineering_research" else None
    if req is None:raise ValueError("Unknown Atlas task")
    if commit:
        if task not in ('twin_research','coupled_research','diagnosis_research','engineering_research'):raise ValueError('Commit is scoped to native twin/coupled/diagnosis research')
        path=os.environ.get('PHI_STATE_DIR')
        if not path or not (Path(path).expanduser()/'scientific-memory.sqlite3').is_file():raise ValueError('Explicit existing PHI_STATE_DIR with scientific memory is required for commit')
        req['commit_resident_state']=True
    if (task not in ('deep_research','twin_research','coupled_research','diagnosis_research','engineering_research') and allocation is not None) or (task!='deep_research' and previous is not None):raise ValueError('Unsupported allocation/continuation')
    out=atlas_worker_call(req,float(os.environ.get("RSO_ATLAS_TIMEOUT","300" if task in ("deep_research","twin_research","coupled_research","diagnosis_research","engineering_research") else "180" if task=="relative_research" else "90")),wait=False)
    if out.get('status')!={'circular_regression':'PASS_CONDITIONAL_REGRESSION','relative_research':'PASS_SCOPED_RELATIVE_RESEARCH','deep_research':'EXACT_SCOPED_DEEP_RESEARCH_WITH_OPEN_FRONTIER','twin_research':'PASS_SCOPED_TWIN_RESEARCH','coupled_research':'PASS_SCOPED_COUPLED_RESEARCH','diagnosis_research':'PASS_SCOPED_INVERSE_DIAGNOSIS','engineering_research':'PASS_SCOPED_ENGINEERING_RESEARCH'}[task]:raise ValueError('Atlas не подтвердил контрольный контракт')
    return out

# R86 control surface: no new mathematical owner; all execution crosses the signed worker.
MATH_READ_ROUTES = {
    'entities':'search_entities','passport':'get_passport','symbols':'resolve_symbol',
    'candidates':'search_candidates','candidate':'get_candidate','quantity':'get_quantity',
    'connectors':'find_composition_path','methods':'get_internal_research_method_inventory',
    'axis_registry':'get_dynamic_axis_registry_state','axis_contract':'get_scientific_axis_space_contract',
    'operator_contract':'get_phi_mathematical_invention_contract','theory_contract':'get_phi_theory_compiler_contract',
    'formal_frontier':'get_persistent_formal_mathematical_frontier','formal_candidate':'get_persistent_formal_mathematical_candidate',
    'experiences':'get_shared_research_organ_experiences','frontier_progress':'get_autonomous_open_frontier_progress',
    'exact_progress':'get_autonomous_exact_law_progress','unknowns':'get_research_local_unknown_variable_portfolio',
    'proof_contract':'get_phi_formal_mathematical_verification_contract','engineering_ledger':'get_engineering_model_ledger_state',
    'law_transaction_contract':'get_canonical_law_transaction_contract','domains':'list_domain_plugins',
    'domain_contract':'get_domain_plugin_contract','junctions':'get_theory_junction_frontier',
    'dovetail_progress':'get_atlas_dovetail_traversal_state','model_selection_contract':'get_physical_model_selection_contract',
}
MATH_NATIVE_ROUTES = {'exact_cycle':'run_autonomous_exact_law_cycle','frontier_cycle':'run_autonomous_open_frontier_cycle',
                      'continue_experience':'run_autonomous_research'}
MATH_PHYSICAL_TASKS = ('circular_regression','relative_research','deep_research','twin_research','coupled_research','diagnosis_research','engineering_research')

def math_control(req):
    import os
    if not isinstance(req,dict) or set(req)-{'mode','op','args','persist','confirm'} or req.get('mode')!='study':
        raise ValueError('Математическое управление: только учебный режим и типизированный запрос')
    op=req.get('op');args=req.get('args',{});persist=req.get('persist',False)
    if not isinstance(args,dict) or type(persist) is not bool:raise ValueError('args: object; persist: boolean')
    if persist:
        if op not in set(MATH_NATIVE_ROUTES)|{'resource_viability'} or req.get('confirm')!='COMMIT_NATIVE_RESEARCH':raise ValueError('Требуется явное подтверждение нативной транзакции')
        path=os.environ.get('PHI_STATE_DIR')
        if not path or not (Path(path).expanduser()/'scientific-memory.sqlite3').is_file():raise ValueError('Укажите существующий PHI_STATE_DIR при запуске сервера; запись в неявную память запрещена')
    elif 'confirm' in req:raise ValueError('Подтверждение допустимо только при записи')
    if op=='physical_research':
        if set(args)-{'task','t','allocation','previous'} or args.get('task') not in MATH_PHYSICAL_TASKS:raise ValueError('Неизвестный физический контракт')
        return atlas_execute(float(args.get('t',EPOCH)),args['task'],args.get('allocation'),args.get('previous'))
    if op=='resource_viability':
        if args:raise ValueError('Source-owned resource premises; no supplied result')
        return atlas_worker_call({'task':'resource_viability','persist':persist},300,wait=False) if persist else physical_binding()['resource_viability']
    if op=='physical_binding':
        if args or persist:raise ValueError('Physical binding qualification accepts no supplied laws or evidence')
        return physical_binding()
    if op not in {'catalog','axes','replay_exact','qualify_engineering','qualify_law'}|set(MATH_READ_ROUTES)|set(MATH_NATIVE_ROUTES):raise ValueError('Маршрут не открыт в математическом пульте')
    return atlas_worker_call({'task':'math_control','op':op,'args':args,'persist':persist},float(os.environ.get('RSO_ATLAS_TIMEOUT','300')),wait=False)

def _math_control_worker(api,req,seal):
    import inspect,ast,hashlib
    op=req['op'];args=req['args'];persist=req['persist']
    if op=='catalog':
        if args or persist:raise ValueError('Каталог без параметров')
        cls=type(api);declared={k:set(getattr(cls,k,())) for k in ('READ_TOOLS','MUTATION_TOOLS','REGRESSION_TOOLS')}
        bound={v:k for k,v in {**MATH_READ_ROUTES,**MATH_NATIVE_ROUTES,'replay_exact':'verify_exact_symbolic_laws','qualify_engineering':'accept_engineering_model_for_regime','qualify_law':'qualify_scientific_law_transaction'}.items()}
        methods=[{'method':name,'signature':str(inspect.signature(fn)), 'native_declarations':[k for k,v in declared.items() if name in v], 'operator_route':bound.get(name),'description':(inspect.getdoc(fn) or '').split('\n')[0]} for name,fn in inspect.getmembers(cls,inspect.isfunction) if not name.startswith('_')]
        entries,_=workspace_catalog()
        result={'methods':methods,'method_count':len(methods),'native_read_routes':MATH_READ_ROUTES,'native_research_routes':MATH_NATIVE_ROUTES,'physical_tasks':MATH_PHYSICAL_TASKS,'physical_certificates':entries,'control_release':MATH_CONTROL_RELEASE,'physical_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':'Inventory, not proof of executability of every method; unexposed methods retain original CLI/API.'}
    elif op=='axes':
        # Read the signed owner's existing canonical registry (no copied axis catalogue).
        from dataclasses import asdict
        from source.organs.foundation.domains import DOMAIN_REGISTRIES
        if set(args)-{'domain'}:raise ValueError('Only domain filter is supported')
        regs={k:v for k,v in DOMAIN_REGISTRIES.items() if not args.get('domain') or k==args['domain']}
        if not regs:raise ValueError('Unknown canonical domain')
        result={'registry_status':api.get_dynamic_axis_registry_state(),'domain_digests':{k:v.digest for k,v in regs.items()},'entries':[asdict(a) for reg in regs.values() for a in reg.axes.values()]}
    elif op in MATH_READ_ROUTES:
        fn=getattr(api,MATH_READ_ROUTES[op]);inspect.signature(fn).bind(**args);result=fn(**args)
    elif op=='exact_cycle':
        allowed={'question','coordinates','evolution','action_budget','monomial_budget','minor_budget'}
        if set(args)-allowed:raise ValueError('Только исходные предпосылки и вычислительный транш')
        if 'coordinates' in args or 'evolution' in args:
            names=args.get('coordinates');evo=args.get('evolution')
            if not isinstance(names,list) or not names or not isinstance(evo,dict) or not all(isinstance(n,str) and n.isascii() and n.isidentifier() and not n.startswith('_') for n in names) or set(names)!=set(evo):raise ValueError('Требуются координаты и точное поле')
            # Restricted arithmetic input syntax for the browser, not a mathematical degree ceiling.
            for expression in evo.values():
                if not isinstance(expression,str):raise ValueError('Точная формула должна быть строкой')
                for node in ast.walk(ast.parse(expression,mode='eval')):
                    if isinstance(node,ast.Name) and node.id in names:continue
                    if isinstance(node,ast.Constant) and type(node.value) is int:continue
                    if isinstance(node,(ast.Expression,ast.BinOp,ast.UnaryOp,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.Pow,ast.UAdd,ast.USub,ast.Load)):continue
                    raise ValueError('Пульт допускает точные рациональные арифметические поля; другие представления через штатный API')
        result=api.run_autonomous_exact_law_cycle(**args,persist=persist)
    elif op=='frontier_cycle':
        allowed={'action_budget','generation_budget','generation_offset','generation_domains','focus_candidate_id','axis_space_budget','axis_expression_budget','axis_traversal_budget','axis_multi_pi_coverage'}
        if set(args)-allowed:raise ValueError('Неподдерживаемые параметры открытого фронтира')
        result=api.run_autonomous_open_frontier_cycle(**args,persist=persist)
    elif op=='continue_experience':
        if set(args)-{'experience_address','research_budget'} or not args.get('experience_address'):raise ValueError('Необходим нативный адрес опыта')
        result=api.run_autonomous_research({**args,'commit_resident_state':persist})
    elif op=='replay_exact':
        if set(args)!={'receipt'}:raise ValueError('Необходим исходный нативный сертификат')
        result=api.verify_exact_symbolic_laws(args['receipt'])
    elif op=='qualify_engineering':
        if set(args)!={'candidate','regime_spec','evidence'}:raise ValueError('Необходимы кандидат, область и свидетельства')
        result=api.accept_engineering_model_for_regime(**args)
    elif op=='qualify_law':
        if set(args)!={'promotion_request','authorization','passport'}:raise ValueError('Необходимы нативные запрос, разрешение и паспорт')
        result=api.qualify_scientific_law_transaction(**args)
    else:raise ValueError('Unsupported mathematical route')
    return {'schema':'rso-math-control/v1','status':'NATIVE_RESPONSE','op':op,'seal':seal,'persist_requested':persist,'result':result,'physical_model_changed':False,'operational_authorization':False,
            'qualification_boundary':'DECLARED_EVIDENCE_PREFLIGHT_ONLY' if op=='qualify_engineering' else 'NO_PHYSICAL_ADMISSION'}

def _atlas_worker(root):
    import sys,json,hashlib,importlib.metadata as md
    if sys.version_info<(3,11):raise ValueError('Atlas требует Python 3.11+')
    root=Path(root).resolve()
    for name,digest in atlas_fingerprints(root).items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:raise ValueError('Atlas R92R fingerprint mismatch')
    sys.path.insert(0,str(root))
    from evaluation.change_authority import verify_release
    seal=verify_release(root)
    if seal.get('status')!='PASS_SIGNED_RELEASE':raise ValueError('Atlas signed release verification failed')
    from source.organs.orchestration.api import LawSpaceAPI
    req=json.load(sys.stdin);api=LawSpaceAPI(root)
    if req.get('task')=='math_control':return _math_control_worker(api,req,seal)
    if req.get('task')=='physical_binding':return _physical_binding_worker(api,seal)
    if req.get('task')=='resource_viability':return _resource_viability_worker(api,seal,persist=req.get('persist',False))
    if req.get('task')=='program_graph_study':
        # Internal read-only audit route; not an HTTP operator command.
        from collections import Counter
        from evaluation.theory_compiler_qualification import run_program_graph_qualification
        qualification=run_program_graph_qualification(root); rows=[]
        record_qualification=None
        if atlas_fingerprints(root)['RELEASE_MANIFEST.json']==ATLAS_R92_RECORD_MANIFEST:
            from evaluation.theory_compiler_qualification import run_record_program_qualification
            record_qualification=run_record_program_qualification(root)
        for item in req['research_requests']:
            if item.get('commit_resident_state',False) is not False:raise ValueError('graph audit is read-only')
            out=api.run_autonomous_research(item); artifact=out['representation']; g=artifact['program']
            rows.append({'entry':g['entry'],'arithmetic':g['arithmetic'],'source_sha256':g['source_sha256'],
                         'function_names':sorted(g['functions']),'reachable_functions':g['reachable_functions'],
                         'syntax_nodes':len(g['nodes']),'syntax_occurrences':g['syntax_occurrences'],
                         'control_nodes':len(g['normal_control_flow']),'control_edges':sum(len(n['edges']) for n in g['normal_control_flow']),
                         'call_sites':len(g['call_sites']),'open_control':g['open_control'],
                         'open_semantics_count':len(g['open_semantics']),
                         'open_semantics_by_reason':dict(sorted(Counter(n['reason'] for n in g['open_semantics']).items())),
                         'open_semantics':g['open_semantics'],'native_status':out['status'],
                         'representation_digest':artifact['digest'],'research_digest':out['digest'],
                         'compilation_status':out['compilation']['status'],'compilation_digest':out['compilation']['digest'],
                         'execution':out['execution']})
        return {'status':qualification['status'],'seal':seal,'qualification':qualification,'record_qualification':record_qualification,'rows':rows,
                'continuous_SGP4_certified':False,'operational_exclusion_authorized':False}
    if req.get('task')=='workspace_replay':return _workspace_replay(api,seal)
    if req.get('task')=='traffic_replay':return _traffic_replay(api,seal)
    if req.get('task')=='traffic_continuous_replay':return _traffic_continuous_replay(api,seal)
    if req.get('task')=='traffic_rank':return _traffic_rank(api,seal,req)
    if req.get('task')=='relative_research':return _atlas_relative_worker(root,api,req,seal)
    if req.get('task')=='deep_research':return _atlas_deep_worker(root,api,req,seal)
    if req.get('task')=='twin_research':return _atlas_twin_worker(root,api,req,seal)
    if req.get('task')=='coupled_research':return _atlas_coupled_worker(root,api,req,seal)
    if req.get('task')=='diagnosis_research':return _atlas_diagnosis_worker(root,api,req,seal)
    if req.get('task')=='engineering_research':return _atlas_engineering_worker(api,req,seal)
    research=api.run_universal_dynamics_research(question='Find exact observable relations in the specified RSO circular educational model',specification={'kind':'exact_symbolic_algebraic','algebraic_model':req['premises']},research_budget=16,persist=False)
    receipt=api.derive_exact_symbolic_laws(req['premises'])
    replay=api.verify_exact_symbolic_laws(receipt)
    boxes=api.verify_exact_symbolic_laws(receipt,observation_boxes=req['boxes'])
    rows=boxes['rows'];ok=(research['status']=='CONDITIONAL_ALGEBRAIC_THEOREM_REPLAYED' and research['exact_replay']['verified'] is True and research['exact_derivation']['derived_relations']==receipt['derived_relations'] and receipt['status']=='EXACT_CONDITIONAL_LAWS_DERIVED' and replay['verified'] is True and bool(receipt['derived_relations']) and len(rows)==2 and all(c['status']=='NOT_REFUTED_BY_BOX' for c in rows[0]['checks']) and rows[1]['excluded'] is True)
    return {'status':'PASS_CONDITIONAL_REGRESSION' if ok else 'FAIL_CONDITIONAL_REGRESSION','release':'Atlas R92R','release_manifest_sha256':atlas_fingerprints(root)['RELEASE_MANIFEST.json'],'seal':seal,'api':['run_universal_dynamics_research','derive_exact_symbolic_laws','verify_exact_symbolic_laws'],'research':research,'input':req,'certificate':receipt,'replay':replay,'box_check':boxes,'dependencies':{n:md.version(n) for n in ('numpy','scipy','sympy','cryptography')},'scope':'Exact conditional circular model only. Numerical regression boxes are not measurement uncertainty. No physical attestation; no memory commit.'}

def atlas_engineering_input(allocation=None):
    allocation={} if allocation is None else allocation
    if not isinstance(allocation,dict) or set(allocation)-{'action_budget','monomial_budget','spatial','free_cm','capture','capture_network','hybrid_contact','thermal_network','thermal_full','distributed_network','distributed_full','physical_network','physical_stability','physical_capacity','physical_identification','physical_passive_graph','switching_viability','material_switching','live_observation','live_pair_geometry','continuous_contact','ship_propulsion','ship_services','ship_gas','material_transport','moving_material','distributed_material','hydraulic_transient','water_drive','water_pressure','mobile_hydraulics','spatial_water'}:raise ValueError('Конечный транш Atlas: action_budget, monomial_budget, spatial')
    actions=allocation.get('action_budget',3);basis=allocation.get('monomial_budget',40)
    if type(allocation.get('spatial',False)) is not bool or type(allocation.get('free_cm',False)) is not bool or type(allocation.get('capture',False)) is not bool or type(allocation.get('capture_network',False)) is not bool or type(allocation.get('hybrid_contact',False)) is not bool:raise ValueError('spatial must be boolean')
    if type(actions) is not int or actions<1 or type(basis) is not int or basis<1:raise ValueError('Положительный ресурс транша')
    if 'spatial_water' in allocation:
        if allocation['spatial_water'] is not True or set(allocation)-{'action_budget','monomial_budget','spatial_water'}:raise ValueError('Separate spatial water tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'spatial_water_reciprocal_power','coordinates':['c','k','h','w','a','b','f'],'evolution':{'c':'f','k':'a-b-f','h':'b','w':'a','a':'0','b':'0','f':'0'},'inputs':['a','b','f']},
            {'id':'spatial_water_angular_exchange','coordinates':['l','r','w','a','b'],'evolution':{'l':'a+b','r':'-b','w':'a','a':'0','b':'0'},'inputs':['a','b']}], 'scope':'Projected reciprocal power and angular impulse incidence; full active carrier trajectory remains numerical, not universal stability.'}
    if 'mobile_hydraulics' in allocation:
        if allocation['mobile_hydraulics'] is not True or set(allocation)-{'action_budget','monomial_budget','mobile_hydraulics'}:raise ValueError('Separate finite mobile hydraulic tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'mobile_hydraulic_first_moment','coordinates':['a','b','s','x','y','f'],'evolution':{'a':'-f','b':'f','s':'(y-x)*f','x':'0','y':'0','f':'0'},'inputs':['f']},
            {'id':'mobile_hydraulic_transport_moment','coordinates':['s','r','p'],'evolution':{'s':'p','r':'-p','p':'0'},'inputs':['p']},
            {'id':'mobile_hydraulic_body_reaction','coordinates':['p','q','f'],'evolution':{'p':'f','q':'-f','f':'0'},'inputs':['f']},
            {'id':'mobile_hydraulic_energy','coordinates':['k','e','h','w','p','d','u'],'evolution':{'k':'p-d+u','e':'-p','h':'d','w':'u','p':'0','d':'0','u':'0'},'inputs':['p','d','u']}
        ],'scope':'Component projections of closed moving hydraulic graph; Fixed geometry scalar mass moment and zero-total-momentum translational projection (r is mass-weighted mount coordinate). Full rotating-body trajectory verified numerically only.'}
    if 'water_pressure' in allocation:
        if allocation['water_pressure'] is not True or set(allocation)-{'action_budget','monomial_budget','water_pressure'}:raise ValueError('Separate finite pressure ring tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'water_pressure_four_node_incidence','coordinates':['a','b','c','d','p','q','r','s'],'evolution':{'a':'p-q','b':'q-r','c':'r-s','d':'s-p','p':'0','q':'0','r':'0','s':'0'},'inputs':['p','q','r','s']},
            {'id':'water_pressure_energy_incidence','coordinates':['e','k','h','w','p','d','u'],'evolution':{'e':'p','k':'u-p-d','h':'d','w':'u','p':'0','d':'0','u':'0'},'inputs':['p','d','u']}
        ],'scope':'Actual four equal-compliance closed pressure ring and pressure/flow energy incidence. Exact finite field only; no continuum, global stability or carrier momentum claim.'}
    if 'water_drive' in allocation:
        if allocation['water_drive'] is not True or set(allocation)-{'action_budget','monomial_budget','water_drive'}:raise ValueError('Separate finite water drive tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'water_drive_power_incidence','coordinates':['b','r','k','h','e','s','f','d','g'],'evolution':{'b':'-e','r':'s-f-d','k':'f-g','h':'e-s+d+g','e':'0','s':'0','f':'0','d':'0','g':'0'},'inputs':['e','s','f','d','g']},
            {'id':'water_drive_integrated_power','coordinates':['r','k','h','w','s','f','d','g','e'],'evolution':{'r':'s-f-d','k':'f-g','h':'e-s+d+g','w':'e','s':'0','f':'0','d':'0','g':'0','e':'0'},'inputs':['s','f','d','g','e']}
        ],'scope':'Actual power incidence of electrical motor, rotor, fluid inertance and dissipation; b is isolated electrical-port ledger, not whole station battery. No universal stability or carrier momentum claim.'}
    if 'hydraulic_transient' in allocation:
        if allocation['hydraulic_transient'] is not True or set(allocation)-{'action_budget','monomial_budget','hydraulic_transient'}:raise ValueError('Separate finite hydraulic tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'hydraulic_inventory_incidence','coordinates':['a','b','c','f','g','r'],'evolution':{'a':'r-f','b':'f-r-g','c':'g','f':'0','g':'0','r':'0'},'inputs':['f','g','r']},
            {'id':'hydraulic_pressure_kinetic_thermal_work','coordinates':['e','k','h','w','p','d','u'],'evolution':{'e':'-p','k':'p+u-d','h':'d','w':'u','p':'0','d':'0','u':'0'},'inputs':['p','d','u']},
            {'id':'hydraulic_compliance','coordinates':['p','v','a','q'],'evolution':{'p':'a*q','v':'q','a':'0','q':'0'},'inputs':['q']}
        ],'scope':'Actual fixed-fixture lumped hydraulic graph. Incompressible fluid, compliant reservoirs, fixed pipe inertance, signed ideal pump work, advected sensible enthalpy and frictional heating. No mobile-carrier or universal stability claim.'}
    if 'distributed_material' in allocation:
        if allocation['distributed_material'] is not True or set(allocation)-{'action_budget','monomial_budget','distributed_material'}:raise ValueError('Separate finite distributed material tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'distributed_line_moments','coordinates':['m','s','j','v'],'evolution':{'m':'0','s':'m*v','j':'2*s*v','v':'0'},'inputs':['v']},
            {'id':'compliant_pressure_displacement','coordinates':['p','q','x','a','b','u'],'evolution':{'p':'-a*u','q':'b*u','x':'u','a':'0','b':'0','u':'0'},'inputs':['u']},
            {'id':'compliant_pressure_work','coordinates':['e','k','h','f','d'],'evolution':{'e':'-f','k':'f-d','h':'d','f':'0','d':'0'},'inputs':['f','d']}
        ],'scope':'Uniform translating line moments (nonzero central second moment), linear compliant chambers with fixed coefficients, pressure work and dissipation. No mass exchange, continuum limit or stability claim.'}
    if 'moving_material' in allocation:
        if allocation['moving_material'] is not True or set(allocation)-{'action_budget','monomial_budget','moving_material'}:raise ValueError('Separate finite moving material tranche required')
        # Scalar projections of the actual closed moving-parcel fixture. Inputs
        # are instantaneous arbitrary rates; no target invariant is supplied.
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'moving_material_moments','coordinates':['m','x','s','j','v'],'evolution':{'m':'0','x':'v','s':'m*v','j':'2*m*x*v','v':'0'},'inputs':['v']},
            {'id':'moving_material_second_moment','coordinates':['m','s','j','v'],'evolution':{'m':'0','s':'m*v','j':'2*s*v','v':'0'},'inputs':['v']},
            {'id':'moving_material_mixed_moment','coordinates':['m','s','t','j','u','v'],'evolution':{'m':'0','s':'m*u','t':'m*v','j':'s*v+t*u','u':'0','v':'0'},'inputs':['u','v']},
            {'id':'moving_material_linear','coordinates':['p','q','f'],'evolution':{'p':'-f','q':'f','f':'0'},'inputs':['f']},
            {'id':'moving_material_angular','coordinates':['l','r','g'],'evolution':{'l':'-g','r':'g','g':'0'},'inputs':['g']},
            {'id':'moving_material_work','coordinates':['k','h','w','u','a','d'],'evolution':{'k':'a*u-d*u**2','h':'d*u**2','w':'a*u','u':'0','a':'0','d':'0'},'inputs':['u','a','d']}
        ],'scope':'Closed carrier with locked or passive mobile joints and finite moving point parcels in declared straight body-frame guides. No external force/torque, explicit actuator work and guide damping. Component projections only; no continuum pipe or operational valve claim.'}
    if 'material_transport' in allocation:
        if allocation['material_transport'] is not True or set(allocation)-{'action_budget','monomial_budget','material_transport'}:raise ValueError('Separate finite material transport tranche required')
        # Shared-face incidence, independent scalar projections of fluxes.
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'material_face_mass','coordinates':['m','n','f'],'evolution':{'m':'-f','n':'f','f':'0'},'inputs':['f']},
            {'id':'material_face_momentum','coordinates':['p','q','g'],'evolution':{'p':'-g','q':'g','g':'0'},'inputs':['g']},
            {'id':'material_face_angular','coordinates':['l','r','h'],'evolution':{'l':'-h','r':'h','h':'0'},'inputs':['h']},
            {'id':'material_face_energy','coordinates':['e','u','w'],'evolution':{'e':'-w','u':'w','w':'0'},'inputs':['w']},
            {'id':'material_frozen_moments','coordinates':['m','n','s','j','a','b','f'],'evolution':{'m':'-f','n':'f','s':'(b-a)*f','j':'(b**2-a**2)*f','a':'0','b':'0','f':'0'},'inputs':['f']}
        ],'scope':'Shared control-volume face with declared flux velocity, position and energy; frozen spatial mass-metric variation for point inventories. No constitutive pipe law, moving-COM dynamics, actual station valve or universal stability claim.'}
    if 'ship_gas' in allocation:
        if allocation['ship_gas'] is not True or set(allocation)-{'action_budget','monomial_budget','ship_gas'}:raise ValueError('Separate finite closed gas fixture tranche required')
        # Same directed incidence for each species and the enthalpy ledger;
        # fluxes are independent inputs, not fitted or target invariants.
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'ship_closed_volume_species','coordinates':['c','v','w','f','l'],'evolution':{'c':'-f','v':'f-l','w':'l','f':'0','l':'0'},'inputs':['f','l']},
            {'id':'ship_closed_volume_enthalpy','coordinates':['a','b','c','p','q'],'evolution':{'a':'-p','b':'p-q','c':'q','p':'0','q':'0'},'inputs':['p','q']}
        ],'scope':'Actual closed three-volume teaching fixture: cabin, test vestibule, witness chamber. No external leakage, real SSVP, station gas transfer or variable-inertia claim.'}
    if 'ship_services' in allocation:
        if allocation['ship_services'] is not True or set(allocation)-{'action_budget','monomial_budget','ship_services'}:raise ValueError('Separate finite ship service tranche required')
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'ship_service_exchange','coordinates':['e','b','h','w','p','q','a'],'evolution':{'e':'a-p+q','b':'p','h':'-q','w':'a','p':'0','q':'0','a':'0'},'inputs':['p','q','a']}
        ],'scope':'Actual power and conductive heat ports. e=station stored energy, b=ship battery, h=ship thermal energy, w=outside work and heat, p=exported electrical power, q=heat from ship, a=other net external power. No material transfer, seal or universal stability claim.'}
    if 'ship_propulsion' in allocation:
        if allocation['ship_propulsion'] is not True or set(allocation)-{'action_budget','monomial_budget','ship_propulsion'}:raise ValueError('Separate finite DPO tranche required')
        from fractions import Fraction
        c=str(Fraction(str(SHIP_DPO_ISP))*Fraction('9.80665'))
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'ship_propellant_ledger','coordinates':['m','u','j','f'],'evolution':{'m':f'-f/({c})','u':f'f/({c})','j':'f','f':'0'},'inputs':['f']}
        ],'scope':'Actual DPO mass subfield, m=remaining spacecraft mass, u=consumed propellant, j=integral of total scalar thrust, f=total scalar thrust. Fixed teaching Isp and g0. No complete spacecraft energy/stability theorem.'}
    if 'continuous_contact' in allocation:
        if allocation['continuous_contact'] is not True or set(allocation)-{'action_budget','monomial_budget','continuous_contact'}:raise ValueError('Separate finite continuous contact tranche required')
        # Work rates for the actual compression branch: depth derivative u,
        # elastic force e and dissipative force d. External power channels a,b.
        # No target expression supplied. Input-independent exact relations only.
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'continuous_contact_exchange','coordinates':['p','q','f'],'evolution':{'p':'-f','q':'f','f':'0'},'inputs':['f']},
            {'id':'continuous_contact_work','coordinates':['k','s','h','w','u','e','d','a'],'evolution':{'k':'a-(e+d)*u','s':'e*u','h':'d*u','w':'a','u':'0','e':'0','d':'0','a':'0'},'inputs':['u','e','d','a']},
            {'id':'retained_contact_work','coordinates':['x','k','s','h','w','u','d','a'],'evolution':{'x':'u','k':f'a-{int(R74_CONTACT_K)}*x*u-d*u**2','s':f'{int(R74_CONTACT_K)}*x*u','h':'d*u**2','w':'a','u':'0','d':'0','a':'0'},'inputs':['u','d','a']}
        ],'scope':'Unilateral contact and retained axial spring branches. Retained: x signed gap, u gap rate, d damping, a external power. k pair kinetic work, s spring energy, h heat, w external work. No full hybrid stability theorem.'}
    if 'material_switching' in allocation:
        if allocation['material_switching'] is not True or set(allocation)-{'action_budget','monomial_budget','material_switching'}:raise ValueError('Separate finite material-flow tranche required')
        # Executable typed subfields of coupled_rates; rate coordinates are inputs.
        # No target law or measured/fitted coefficient is supplied.
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
            {'id':'material_atmosphere','coordinates':['o','c','r','s','h','a','b','d'],'evolution':{'o':'a-b','c':'b-d','r':'b','s':'d','h':'2*a','a':'0','b':'0','d':'0'},'inputs':['a','b','d']},
            {'id':'material_water','coordinates':['w','v','h','a','b','d'],'evolution':{'w':'-2*a-b+d','v':'b-d','h':'2*a','a':'0','b':'0','d':'0'},'inputs':['a','b','d']}
        ],'scope':'R72 exact molar subfields of coupled_rates; o=O2, c=CO2, r=respired, s=captured CO2, h=vented H2, w=water, v=waste; inputs a=electrolysis, b=respiration or water draw, d=capture or recovery. Independent input histories including switching; no positivity/viability theorem, no full nonlinear dynamics.'}
    if allocation.get('live_pair_geometry',False):
        if allocation['live_pair_geometry'] is not True or set(allocation)-{'action_budget','monomial_budget','live_pair_geometry'}:raise ValueError('Separate finite paired-vector tranche required')
        axes=['x','y','z','a','b','c','wx','wy','wz']
        evolution={'x':'wy*z-wz*y','y':'wz*x-wx*z','z':'wx*y-wy*x','a':'wy*c-wz*b','b':'wz*a-wx*c','c':'wx*b-wy*a','wx':'0','wy':'0','wz':'0'}
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[{'id':'live_paired_vector_rotation','coordinates':axes,'evolution':evolution,'inputs':['wx','wy','wz']}],'scope':'R67 paired vectors under common rotation; no target invariant or observed values supplied; not a dynamical ISS law.'}
    if allocation.get('live_observation',False):
        if allocation['live_observation'] is not True or set(allocation)-{'action_budget','monomial_budget','live_observation'}:raise ValueError('Separate finite observation-geometry tranche required')
        # Premises only: continuous rotational change of geocentric Cartesian coordinates.
        # Source measurements are not used to fit laws. Native Atlas owns discovery.
        axes=['x','y','z','wx','wy','wz'];evolution={'x':'wy*z-wz*y','y':'wz*x-wx*z','z':'wx*y-wy*x','wx':'0','wy':'0','wz':'0'}
        return {'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[{'id':'live_geocentric_rotation','coordinates':axes,'evolution':evolution,'inputs':['wx','wy','wz']}],'scope':'R66 observation geometry, rotation-only coordinate changes. Real data and time-tag validation remain external obligations.'}
    from fractions import Fraction
    k=str(Fraction(str(R46_TOOL_K)));d=str(Fraction(str(R46_TOOL_D)));ct=COUPLED_PARAMETERS['heat_capacity'];cr=str(Fraction(str(R46_RADIATOR_CAPACITY)))
    # Local polynomial flows only. Rate coordinates are independent instantaneous
    # inputs, held constant by the formal lift; input-dependent invariants do not
    # certify arbitrary time varying rates. No target invariant is supplied.
    request={'task':'engineering_research','action_budget':actions,'monomial_budget':basis,'fields':[
        {'id':'branch_split','coordinates':['e','e1','e2','p1','p2'],'evolution':{'e':'p1+p2','e1':'p1','e2':'p2','p1':'0','p2':'0'},'inputs':['p1','p2']},
        {'id':'tool_compression','coordinates':['x','v','h','w'],'evolution':{'x':'v','v':'0','h':f'{d}*v**2','w':f'({k}*x+{d}*v)*v'},'inputs':['v']},
        {'id':'tool_withdrawal','coordinates':['x','v','h','w'],'evolution':{'x':'v','v':'0','h':'0','w':f'{k}*x*v'},'inputs':['v']},
        {'id':'thermal_energy','coordinates':['e','t','r','u','o','a','b','c'],'evolution':{'e':'a-b','t':f'(b-c)/{ct}','r':f'(c-o)/{cr}','u':'a-o','o':'0','a':'0','b':'0','c':'0'},'inputs':['o','a','b','c']},
        {'id':'full_energy_exchange','coordinates':['e','t','r','rot','chem','kin','elas','u','pe','pr','pj','pz','pk','px','ps','po'],'evolution':{'e':'pe','t':f'(ps-pe-pj-pz-pk-px-pr)/{ct}','r':f'(pr-po)/{cr}','rot':'pj','chem':'pz','kin':'pk','elas':'px','u':'ps-po','pe':'0','pr':'0','pj':'0','pz':'0','pk':'0','px':'0','ps':'0','po':'0'},'inputs':['pe','pr','pj','pz','pk','px','ps','po']}
    ],'scope':'Local energy-flow submodels; formal SI rates. Thermal submodel isolates electrical input, inter-component heat transfer and radiation, not full 44-dimensional dynamics.'}
    if allocation.get('spatial'):
        request['fields']=[]
        request['scope']='R47: inertial component balance field; not a full nonlinear 58-state proof. Energy law is replayed via the original engineering research route.'
        # Inertial-frame balance inputs. No target invariant is supplied.
        for axis in ('component',):
            request['fields'].append({'id':'spatial_momentum_'+axis,'coordinates':['b','a','h','u','p','j','r'],'evolution':{'b':'p-j-r','a':'j','h':'r','u':'p','p':'0','j':'0','r':'0'},'inputs':['p','j','r']})
    if allocation.get('free_cm'):
        request['fields']=[{'id':'free_cm_momentum','coordinates':['b','a','j'],'evolution':{'b':'-j','a':'j','j':'0'},'inputs':['j']}]
        request['scope']='R48 constant-mass, inertial linear component exchange in COM frame; not a full nonlinear proof.'
    if allocation.get('capture'):
        request['fields']=[
            {'id':'capture_linear_exchange','coordinates':['a','b','f'],'evolution':{'a':'-f','b':'f','f':'0'},'inputs':['f']},
            {'id':'capture_angular_exchange','coordinates':['a','b','l','c'],'evolution':{'a':'-l-c','b':'l+c','l':'0','c':'0'},'inputs':['l','c']},
            {'id':'capture_impulse_work','coordinates':['u','j','k','w','g','f'],'evolution':{'u':'g*f','j':'f','k':'u*f','w':'u*f','g':'0','f':'0'},'inputs':['f']},
        ]
        request['scope']='R49 local instantaneous impulse exchange in a common inertial basis, frozen mass metric and coincident contact point; scalar impulse channel. No global trajectory or latch theorem.'
    if allocation.get('capture_network'):
        request['fields']=[
            {'id':'capture_network_momentum','coordinates':['a','b','c','f','g','h'],'evolution':{'a':'-f-g','b':'f-h','c':'g+h','f':'0','g':'0','h':'0'},'inputs':['f','g','h']},
            {'id':'capture_network_work','coordinates':['u','v','j','k','e','w','a','b','c','f','g'],'evolution':{'u':'a*f+b*g','v':'b*f+c*g','j':'f','k':'g','e':'u*f+v*g','w':'u*f+v*g','a':'0','b':'0','c':'0','f':'0','g':'0'},'inputs':['f','g']}
        ]
        request['scope']='R49 multiple-body momentum exchange and two coupled scalar impulse channels, frozen symmetric inverse contact mass; arbitrary input histories only for input-independent invariants.'
    if allocation.get('hybrid_contact'):
        request['fields']=[
            {'id':'hybrid_energy_transfer','coordinates':['k','t','w','a','b'],'evolution':{'k':'a-b','t':'b','w':'a','a':'0','b':'0'},'inputs':['a','b']},
            {'id':'hybrid_momentum_transfer','coordinates':['p','c','w','a','b'],'evolution':{'p':'a-b','c':'b','w':'a','a':'0','b':'0'},'inputs':['a','b']},
            {'id':'hybrid_center_transfer','coordinates':['m','p','v','a','b'],'evolution':{'m':'a','p':'a*v+m*b','v':'b','a':'0','b':'0'},'inputs':['a','b']},
            {'id':'hybrid_com_energy','coordinates':['m','p','e','k','a','b'],'evolution':{'m':'0','p':'m*b','e':'m*a','k':'m*a-p*b','a':'0','b':'0'},'inputs':['a','b']},
        ]
        # Independent event work/momentum channels; no candidate observable supplied.
        request['scope']='R50 topology-event accounting: incoming kinetic/impulse channel and transfer to thermal or departing subsystem; auxiliary event parameter, not physical elapsed time. Input-independent exact relations only.'
    if allocation.get('thermal_network'):
        if type(allocation['thermal_network']) is not bool:raise ValueError('thermal_network must be boolean')
        request['fields']=[
            {'id':'thermal_network_exchange','coordinates':['p','s','c','r','w','a','b','d','f','g','h','j'],'evolution':{'p':'a-b-f','s':'b-d-g','c':'d-h','r':'h-j','w':'a-f-g-j','a':'0','b':'0','d':'0','f':'0','g':'0','h':'0','j':'0'},'inputs':['a','b','d','f','g','h','j']},
            {'id':'thermal_network_bus','coordinates':['e','p','c','w','g','l','q','k','a'],'evolution':{'e':'g-l-q-k','p':'a-g+q','c':'l+k','w':'a','g':'0','l':'0','q':'0','k':'0','a':'0'},'inputs':['g','l','q','k','a']}
        ]
        request['scope']='R59 instantaneous energy flows in joules; arbitrary input channels, separate panel, shell, cabin, radiator and electrical curtailment. Not a complete nonlinear trajectory theorem.'
    if allocation.get('thermal_full'):
        if type(allocation['thermal_full']) is not bool:raise ValueError('thermal_full must be boolean')
        request['fields']=[{'id':'thermal_network_full','coordinates':['p','s','c','r','e','w','a','g','q','b','f','d','h','l','k','j','o','x'],'evolution':{'p':'a-g+q-b-f','s':'b-d-h','c':'l+k+d-j+x','r':'j-o','e':'g-l-q-k','w':'a-f-h-o+x',**{v:'0' for v in ['a','g','q','b','f','d','h','l','k','j','o','x']}},'inputs':['a','g','q','b','f','d','h','l','k','j','o','x']}]
        request['scope']='R59 full energy-flow graph with arbitrary exchange channels and boundary work; c aggregates internal thermal, rotational, chemical, and tool energy. No target relation supplied.'
    if allocation.get('distributed_network'):
        if type(allocation['distributed_network']) is not bool:raise ValueError('distributed_network must be boolean')
        request['fields']=[
            {'id':'distributed_module_exchange','coordinates':['c','z','d','w','a','b','f','g'],'evolution':{'c':'f+g','z':'a-f','d':'b-g','w':'a+b','a':'0','b':'0','f':'0','g':'0'},'inputs':['a','b','f','g']},
            {'id':'distributed_coolant_exchange','coordinates':['c','h','a','r','w','j','k','l','e','f'],'evolution':{'c':'-j','h':'j-k','a':'k-l','r':'l+e-f','w':'e-f','j':'0','k':'0','l':'0','e':'0','f':'0'},'inputs':['j','k','l','e','f']},
            {'id':'distributed_earth_boundary','coordinates':['p','s','r','w','a','b','c','d','e','f'],'evolution':{'p':'a-d','s':'b-e','r':'c-f','w':'a+b+c-d-e-f','a':'0','b':'0','c':'0','d':'0','e':'0','f':'0'},'inputs':['a','b','c','d','e','f']}
        ]
        request['scope']='R60 module heat allocation, two fluid storage nodes and Earth radiation boundary; independent instantaneous energy channels. No full trajectory theorem.'
    if allocation.get('distributed_full'):
        if type(allocation['distributed_full']) is not bool:raise ValueError('distributed_full must be boolean')
        inputs=['u','v','x','j','k','m','n','l1','l2','f1','f2','q1','q2','q3','y']
        request['fields']=[{'id':'distributed_full_exchange','coordinates':['p','s','c','e','z','d','h','a','r','w']+inputs,'evolution':{'p':'u-n-j','s':'v+j-k','c':'m+k-l1-l2+f1+f2-q1+y','e':'n-m','z':'l1-f1','d':'l2-f2','h':'q1-q2','a':'q2-q3','r':'q3+x','w':'u+v+x+y',**{v:'0' for v in inputs}},'inputs':inputs}]
        request['scope']='R60 full energy flow graph; net boundary fluxes of panel/shell/radiator, net electrical transfers, aggregate internal mechanical and chemical energies. Input-independent exact relations only.'
    if allocation.get('physical_network'):
        if type(allocation['physical_network']) is not bool:raise ValueError('physical_network must be boolean')
        request['fields']=[
            {'id':'physical_bus_exchange','coordinates':['a','b','c','w','g','h','l','k','f','j'],'evolution':{'a':'g-l-f','b':'h-k-j','c':'l+k+f+j','w':'g+h',**{v:'0' for v in ['g','h','l','k','f','j']}},'inputs':['g','h','l','k','f','j']},
            {'id':'physical_pump_exchange','coordinates':['e','h','w','p','q'],'evolution':{'e':'-p','h':'p-q','w':'q','p':'0','q':'0'},'inputs':['p','q']},
        ]
        request['scope']='R61 two feeder conversion/thermal accounting and hydraulic power exchange; arbitrary input channels. No universal stability theorem.'
    if allocation.get('physical_stability'):
        if type(allocation['physical_stability']) is not bool:raise ValueError('physical_stability must be boolean')
        # Only the isolated water-ammonia interface: temperature difference and
        # heat-capacity-weighted mean temperature deviation, exposure clock
        # d tau/dt = G_wa >= 0. No forcing, no other interfaces in this field.
        from fractions import Fraction
        cw,ca=map(lambda x:Fraction(str(x)),R60_CAPACITIES[-2:]);rate=1/cw+1/ca
        request['fields']=[]
        request['functional_spec']={'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH','evolution':[{'terms':[{'coefficient':str(-rate),'powers':[1,0]}]},{'terms':[]}]}
        request['scope']='R61 isolated passive water-ammonia exchange in conductance exposure time; difference and heat-capacity-weighted mean deviation, no external forcing or coupled circuit stability.'
    if 'physical_capacity' in allocation:
        from fractions import Fraction
        a=allocation['physical_capacity']
        if not isinstance(a,dict) or set(a)!={'load_w','limit_w'}:raise ValueError('R61 frozen boundary capacity premises')
        load,limit=(Fraction(str(a[k])) for k in ('load_w','limit_w'))
        if min(load,limit)<0:raise ValueError('R61 nonnegative capacity premises')
        request['fields']=[]
        request['capacity_spec']={'kind':'rational_linear_program','variables':['q','gap'],'objective':['0','1'],'equalities':[['1','1']],'rhs':[str(load)],'inequalities':[['1','0']],'upper_rhs':[str(limit)]}
        request['scope']='R61 instantaneous frozen thermal boundary feasibility; no parameter fit or proof of time-uniform viability.'
    if allocation.get('physical_identification'):
        if type(allocation['physical_identification']) is not bool:raise ValueError('physical_identification must be boolean')
        # Raw pump equations in dimensionless flow q/m_nom, not inferred parameters.
        # Each operating point supplies measured head and the pump/system closure.
        request['fields']=[]
        request['identification_spec']={'axes':['h0','kp','kr'],'maps':{
            'steady':{'head1':'kr','balance1':'h0-kp-kr'},
            'two_speeds':{'head1':'kr','balance1':'h0-kp-kr','head2':'kr/4','balance2':'(h0-kp-kr)/4'},
            'augmented':{'head1':'kr','balance1':'h0-kp-kr','head2':'kr/4','balance2':'(h0-kp-kr)/4','shutoff':'h0'}}}
        request['scope']='R62 exact structural identification of R61 normalized pump and resistance parameters. No actual ISS pump measurements; shutoff is a hypothetical independent bench datum, not a command to flight hardware.'
    if allocation.get('physical_passive_graph'):
        if type(allocation['physical_passive_graph']) is not bool:raise ValueError('physical_passive_graph must be boolean')
        # Ground the finite passive subgraph in the existing R61 conductances.
        # Remove radiation, forcing, and feedback by explicit scope, freeze duty=1.
        cs=[ct,R59_PANEL_CAPACITY,R59_SHELL_CAPACITY,*R60_CAPACITIES,R46_RADIATOR_CAPACITY]
        g=r61_hydraulics(1.,1.)['hydraulic_conductance_w_k']
        edges=[(1,2,R59_PANEL_SHELL_G),(2,0,R59_SHELL_CABIN_G),(3,0,R60_MODULE_G[0]),(4,0,R60_MODULE_G[1]),(0,5,g[0]),(5,6,g[1]),(6,7,g[2])]
        C=[Fraction(str(x)) for x in cs];A=[[Fraction(0) for _ in C] for _ in C]
        for i,j,conductance in edges:
            G=Fraction(str(conductance));A[i][i]-=G/C[i];A[i][j]+=G/C[i];A[j][j]-=G/C[j];A[j][i]+=G/C[j]
        request['fields']=[]
        # R63: exact representation only, not a supplied Lyapunov candidate.
        # Positive time reparameterization and a sum of literal rationals preserve
        # every coefficient. The signed parser's per-literal contract is unchanged.
        limit=10**12;scale=1
        coeffs=[a for row in A for a in row if a]
        while any((a*scale).denominator>limit for a in coeffs):
            previous=[(a*scale).denominator for a in coeffs]
            scale*=10
            if previous==[(a*scale).denominator for a in coeffs]:raise ValueError('Exact time representation unavailable for these denominators; native rational frontier remains open')
        def encoded(a):
            x=a*scale;whole=int(x);parts=[Fraction(whole),x-whole]
            if any(abs(v.numerator)>limit or v.denominator>limit for v in parts):raise ValueError('Exact literal representation exceeds native per-literal contract')
            if sum(parts,Fraction(0))!=x:raise ArithmeticError('Exact coefficient encoding failed')
            return [v for v in parts if v]
        request['functional_spec']={'kind':'QUADRATIC_EVOLUTION_FUNCTIONAL_BIRTH','evolution':[{'terms':[{'coefficient':str(v),'powers':[int(k==j) for k in range(len(C))]} for j,a in enumerate(row) for v in encoded(a)]} for row in A]}
        request['passive_graph_encoding']={'time_scale':str(scale),'relation':'t = scale * tau; dT/dtau = scale * A * T','exact_coefficient_reconstruction':True,'native_per_literal_contract':limit,'scope':'Exact input encoding only; no candidate functional supplied; not a universal extension of Atlas arithmetic'}
        request['passive_graph']={'nodes':['cabin','panel','shell','zvezda','destiny','water','ammonia','radiator'],'capacities_j_k':[str(c) for c in C],'edges':edges,'matrix':[[str(a) for a in row] for row in A]}
        request['scope']='R63 exact time-reparameterized frozen eight-temperature passive heat-exchange graph; source terms, radiation and feedback excluded. Native functional candidate may be rejected; no full stability theorem.'
    if allocation.get('switching_viability'):
        if type(allocation['switching_viability']) is not bool:raise ValueError('switching_viability must be boolean')
        request['fields']=[]
        # Task, actual model premises and existing mathematical context, no target
        # invariant, selected proof technique, or fitted observations.
        request['switching_viability']={'question':'Discover or refute a controlled invariant region and reachability conditions for the RSO coupled 50-dimensional thermal, electrical, gas, water and attitude dynamics dx/dt=F_sigma(x,u,p,w). State is continuous across discrete source/feeder and pump switching, OGA and water recovery operations; thermal and electrical priority load saturate. Inputs and nonlinear external orbital heat flux vary. Determine conditions for 291.15<=T_cabin<=300.15 K, nonnegative energy and material stocks, admissible actuator states; distinguish arbitrary switching from admissible control and finite resource feasibility. Discover needed new axes and operators without a supplied candidate functional. The reference executable is core.coupled_rates and its functions r61_bus, r61_hydraulics, coupled_wheel3, solar_environment_at and r61_earth_radiation. The existing model has 1500 W discretionary load; its original 48-hour trajectory violates the temperature objective; nominal electrolysis .001 mol/s and respiration .0014 mol/s, draw .003 and recovery .0024 mol/s. Full switched nonlinear field is not supplied in a typed symbolic representation; this is an open scientific obligation, not a local passive theorem.', 'source_sha256':__import__('hashlib').sha256(Path(__file__).read_bytes()).hexdigest(),'include_shared_mathematical_context':True,'commit_resident_state':False,'candidate_birth_execution':{'mathematical_search_epochs':actions,'mathematical_candidate_budget_per_epoch':basis}}
        request['scope']='R65 open autonomous invariant-region research; source-bound question, finite read-only tranche. A source digest and natural-language premises are not an executable exact field or theorem.'
    return request

def _binding_resident_certificate(api,field):
    """Read and replay the already qualified first native action, not the live cursor.

    Identity is the signed owner's field/step/action identity contract; this
    supplies no mathematical expression and does not open a second portfolio.
    """
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    from source.organs.foundation.schema import digest_payload
    import sympy as sp
    names=field['coordinates'];normalized=T.derive(coordinates=names,evolution=field['evolution'],observable=names[0])['vector_field']
    fd=digest_payload({'coordinates':list(names),'evolution':dict(normalized)})
    # Existing signed autonomous_exact_law cycle starts at POLYNOMIAL_LIE_D1_R1.
    first_id='MATH-EXACT-'+digest_payload((fd,0,'POLYNOMIAL_LIE_D1_R1'))[:24].upper()
    try:candidate=api.get_persistent_formal_mathematical_candidate(candidate_id=first_id)
    except KeyError:return None
    action=candidate.get('frozen_action',{}).get('selected_action',candidate.get('frozen_action',{}))
    if candidate.get('semantic_context',{}).get('field_digest')!=fd:raise ValueError('R88 resident certificate field mismatch')
    checks=[];symbols={n:sp.Symbol(n,real=True) for n in names};vector={n:sp.sympify(normalized[n],locals=symbols) for n in names}
    for row in candidate.get('independent_local_formal_checks',[]):
        if not row.get('verified'):continue
        proof=row['proof_artifact'];expr=sp.sympify(row['candidate_expression'],locals=symbols)
        derivative=str(sum(sp.diff(expr,symbols[n])*vector[n] for n in names))
        # Same frozen theorem binding as the native owner, not a discovery route.
        spec=proof['lemmas'][0]['verification']
        if proof['theorem_id']!='EXACT_LIE_'+digest_payload((fd,row['candidate_expression']))[:20] or spec['symbols']!=list(names) or spec['lhs']!=derivative or spec['rhs']!='0':raise ValueError('R88 resident proof no longer binds actual field')
        replay=V(api.runtime.root).verify(proof)
        if not replay.get('verified') or not replay.get('conclusion_verified') or replay['digest']!=row['formal_check']['digest']:raise ValueError('R88 resident formal replay failed')
        checks.append(replay['digest'])
    if not checks:raise ValueError('OPEN: resident first action lacks verified physical certificate')
    return {'status':'RESIDENT_NATIVE_CERTIFICATE_REPLAY','start_step':0,'next_step':1,'actions_executed':[{'candidate':candidate,'candidate_digest':candidate['digest'],'candidate_id':first_id,'local_formal_verified':True}], 'replayed_formal_digests':checks,'cursor_advanced':False,'state_owner':'existing scientific portfolio'}

def _atlas_engineering_worker(api,req,seal,*,replay_binding=False):
    import sympy as sp
    results=[];commit=bool(req.get('commit_resident_state',False))
    for field in req['fields']:
        question=('RSO R61 physical network / ' if field['id'].startswith('physical_') else 'RSO R60 distributed network / ' if field['id'].startswith('distributed_') else 'RSO R59 thermal network / ' if field['id'].startswith('thermal_network_') else 'RSO R50 hybrid topology / ' if field['id'].startswith('hybrid_') else 'RSO R49 contact impulse / ' if field['id'].startswith('capture_') else 'RSO R48 free COM physical flow / ' if field['id'].startswith('free_cm') else 'RSO R47 spatial physical flow / ' if field['id'].startswith('spatial_momentum') else 'RSO R46 local physical flow / ')+field['id']+('' if commit else ' / reproducible qualification')
        raw=_binding_resident_certificate(api,field) if replay_binding and not commit and req['action_budget']==1 else None
        if raw is None:raw=api.run_autonomous_exact_law_cycle(question=question,coordinates=field['coordinates'],evolution=field['evolution'],action_budget=req['action_budget'],monomial_budget=req['monomial_budget'],persist=commit)
        verified=[]
        for action in raw['actions_executed']:
            for row in action['candidate']['independent_local_formal_checks']:
                expr=row['candidate_expression']
                if row['verified'] and not ({str(x) for x in sp.sympify(expr).free_symbols}&set(field['inputs'])):
                    if expr not in [v['expression'] for v in verified]:verified.append({'expression':expr,'formal_check':row['formal_check'],'candidate_digest':action['candidate_digest']})
        results.append({'id':field['id'],'native_cycle':raw,'arbitrary_input_invariants':verified})
    if 'identification_spec' in req:
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T
        spec=req['identification_spec'];axes=spec['axes']
        for label,obs in spec['maps'].items():
            rank=T.derive_observation_history_operator(coordinates=axes,observables=obs,vector_field=dict.fromkeys(axes,'0'),maximum_order=2)
            algebra={'equations':[k+'-('+v+')' for k,v in obs.items()],'hidden_variables':[],'observable_variables':axes+list(obs),'nonzero_assumptions':[]}
            research=api.run_universal_dynamics_research(question='RSO R62 normalized pump parameter identification / '+label,specification={'kind':'exact_symbolic_algebraic','algebraic_model':algebra},research_budget=req['action_budget'],persist=commit)
            proof=research.get('research_receipt',research)
            replay=api.verify_exact_symbolic_laws(proof['exact_derivation'])
            if not replay['verified'] or not proof['exact_replay']['verified']:raise ArithmeticError('R62 native identification replay failed')
            results.append({'id':'physical_identification_'+label,'rank':rank,'native_research':research,'formal_replay':replay,'arbitrary_input_invariants':[]})
    if 'switching_viability' in req:
        if commit:raise ValueError('R65 open question preview only; use native proof transaction for qualified result')
        task=dict(req['switching_viability']);task.pop('source_sha256')
        research=api.run_autonomous_research(task)
        results.append({'id':'switching_viability','native_research':research,'arbitrary_input_invariants':[]})
    functional=None
    if 'functional_spec' in req:
        functional=api.analyze_phi_functional_estimate(req['functional_spec'])
        if commit and functional.get('status') in ('CONDITIONAL_EVOLUTION_FUNCTIONAL_BORN','REJECTED_ENERGY_DISSIPATION_CANDIDATE') and functional.get('proof_artifact'):
            # Retain exact verification or refutation through the public native owner.
            # A rejected candidate remains an unpromoted research experience.
            verification=api.verify_phi_proof(functional['proof_artifact'])
        else:verification=None
        results.append({'id':'physical_passive_graph' if 'passive_graph' in req else 'physical_isolated_stability','native_functional':functional,'formal_replay':verification,'arbitrary_input_invariants':[]})
    if 'capacity_spec' in req:
        cap=api.run_universal_dynamics_research(question='RSO R61 frozen thermal boundary capacity',specification={'kind':'exact_nonnegative_optimization','optimization_model':req['capacity_spec']},research_budget=req['action_budget'],persist=commit)
        results.append({'id':'physical_boundary_capacity','native_capacity':cap,'arbitrary_input_invariants':[]})
    return {'status':'PASS_SCOPED_ENGINEERING_RESEARCH','release':'Atlas R92R','seal':seal,'input':req,'results':results,'memory_commit_requested':commit,'scope':'Signed Atlas native discovery and separate exact verification. Only input-independent invariants apply to time-varying input rates. No world novelty or full nonlinear 44D/58D theorem; memory only through explicit native transaction.'}

# R88: material-flow premises are extracted from the existing coupled owner.
def _nominal_resource_rates():
    import ast,inspect
    from fractions import Fraction as Q
    tree=ast.parse(inspect.getsource(coupled_rates));names={'resp','electro','draw','recovery'};found={}
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names and isinstance(node.value,ast.Constant) and type(node.value.value) in (int,float):
            name=node.targets[0].id
            if name in found:raise ValueError('Ambiguous nominal resource premise')
            found[name]=Q(str(node.value.value))
    if set(found)!=names or min(found.values())<=0:raise ValueError('Nominal resource premises unresolved')
    return found

def _resource_viability_worker(api,seal,persist=False):
    # Native exact extrema over the full independently allowed equipment fractions.
    # The water filter and feeder isolation only shrink this enclosing control box.
    from fractions import Fraction as Q
    import sympy as sp
    n=_nominal_resource_rates();e,r=n['electro'],n['recovery'];resp,draw=n['resp'],n['draw']
    # The material owner already exposes typed exact flow fields: reuse them.
    material=atlas_engineering_input({'material_switching':True,'action_budget':1,'monomial_budget':40})
    native=_atlas_engineering_worker(api,material,seal,replay_binding=True)
    indices={'material_atmosphere':{'o':22,'c':24,'r':29,'s':28,'h':27},'material_water':{'w':25,'v':26,'h':27}}
    laws=[]
    for field in native['results']:
        mapping=indices[field['id']]
        for law in field['arbitrary_input_invariants']:
            expr=sp.sympify(law['expression']);sym=sorted(expr.free_symbols,key=str)
            if not sym or not {str(x) for x in sym}<=set(mapping):continue
            poly=sp.Poly(expr,*sym)
            if poly.total_degree()!=1 or poly.TC()!=0 or not law['formal_check']['conclusion_verified']:continue
            laws.append({**law,'field':field['id'],'state_coefficients':{str(mapping[str(x)]):str(poly.coeff_monomial(x)) for x in sym},'unit':'mol'})
    if not laws:raise ValueError('OPEN: no verified source-bound material relation')
    channels={'oxygen':([e,0,0,0],-resp,22),'water':([-2*e,0,r,0],-draw,25),'waste':([0,0,-r,0],draw,26)}
    bounds={}
    for name,(cost,offset,index) in channels.items():
        extrema={}
        for side,sign in [('lower',1),('upper',-1)]:
            spec={'kind':'rational_linear_program','variables':['electro_fraction','electro_slack','recovery_fraction','recovery_slack'],'objective':[str(sign*Q(c)) for c in cost],'equalities':[[1,1,0,0],[0,0,1,1]],'rhs':['1','1']}
            receipt=api.derive_exact_nonnegative_optimization(spec);replay=api.verify_exact_nonnegative_optimization(receipt);raw=receipt['native_result']
            if not replay.get('verified') or raw['status']!='EXACT_OPTIMUM':raise ValueError('OPEN: native resource extremum '+name+' '+side)
            extrema[side]={'rate_mol_s':str(offset+sign*Q(raw['certificate']['value'])),'receipt':receipt,'replay':replay}
            if persist:
                # Existing universal research owner, not a local database writer.
                committed=api.run_universal_dynamics_research(question='RSO R88 nominal resource rate '+name+' '+side,specification={'kind':'exact_nonnegative_optimization','optimization_model':spec},research_budget=1,persist=True)
                extrema[side]['native_transaction']=committed
        bounds[name]={'state_index':index,**extrema}
    return {'status':'PASS_SCOPED_NOMINAL_RESOURCE_BOUNDS','seal':seal,'premises':{k:str(v) for k,v in n.items()},'material_laws':laws,'bounds':bounds,'native_material_input':material,'material_routes':[{ 'id':f['id'],'status':f['native_cycle']['status'],'candidate_digests':[a['candidate_digest'] for a in f['native_cycle']['actions_executed']]} for f in native['results']],'scope':'Undocked closed resource owner, no resupply, nominal respiration/draw and no f_electro/f_recovery/f_resp/f_draw offsets; arbitrary equipment fractions in [0,1]. Exact real rate bounds, no whole-plant or binary64 proof.','infinite_horizon_nonnegative_oxygen_possible':Q(bounds['oxygen']['upper']['rate_mol_s'])>=0,'infinite_horizon_nonnegative_water_possible':Q(bounds['water']['upper']['rate_mol_s'])>=0,'persist_requested':persist,'operational_authorization':False}

def _resource_binding_check(binding,rows,prior,faults):
    from fractions import Fraction as Q
    laws=binding['material_laws'];indices=sorted({int(k) for law in laws for k in law['state_coefficients']});baseline={str(i):rows[0]['state'][i] for i in indices}
    previous=((prior or {}).get('math_guard') or {}).get('resource_viability',{})
    digests=[law['candidate_digest'] for law in laws]
    if previous:
        if previous['candidate_digests']!=digests:raise ValueError('R88 material proof changed; explicit reset required')
        baseline=previous['baseline_mol']
    residual=0.
    for row in rows:
        for law in laws:
            co={k:float(Q(v)) for k,v in law['state_coefficients'].items()};scale=max(map(abs,co.values()))
            residual=max(residual,abs(m.fsum(co[k]/scale*(row['state'][int(k)]-baseline[k]) for k in co)))
    if residual>1e-8:raise ValueError('R88 sampled material invariant violation; no commit')
    out={'status':'PASS_SCOPED_MATERIAL_SAMPLES','candidate_digests':digests,'baseline_mol':baseline,'max_sample_residual_mol':residual,'tolerance_mol':1e-8,'continuous_full_plant_certified':False}
    if any(faults.get(k,0.)!=0 for k in ('f_resp','f_electro','f_draw','f_recovery')):
        return {**out,'resource_envelope_status':'OUTSIDE_NOMINAL_RATE_SCOPE'}
    # Exact-real comparison bound from the native extrema. Only this stock
    # projection is continuous; RK4 states are checked as samples separately.
    first=rows[0];duration=Q.from_float(float(rows[-1]['dt']-first['dt']));envelopes={}
    for name,b in binding['bounds'].items():
        idx=b['state_index'];x=Q.from_float(float(first['state'][idx]));lo=Q(b['lower']['rate_mol_s']);hi=Q(b['upper']['rate_mol_s'])
        minimum=x+min(lo,0)*duration
        if minimum<0:raise ValueError('R88 insufficient conservative '+name+' stock for full segment; no commit')
        for row in rows:
            t=Q.from_float(float(row['dt']-first['dt']));v=Q.from_float(float(row['state'][idx]));tol=Q(1,10**8)
            if not x+lo*t-tol<=v<=x+hi*t+tol:raise ValueError('R88 sampled '+name+' outside native rate envelope; no commit')
        envelopes[name]={'rate_lower_mol_s':str(lo),'rate_upper_mol_s':str(hi),'continuous_stock_lower_mol':float(minimum),'stock_upper_at_end_mol':float(x+hi*duration),'latest_nonnegative_horizon_s_if_same_scope':float(x/(-hi)) if hi<0 else None,'receipt_digests':[b[k]['receipt']['digest'] for k in ('lower','upper')]}
    return {**out,'resource_envelope_status':'PASS_SCOPED_EXACT_REAL_COMPARISON','duration_s':float(duration),'envelopes':envelopes,'infinite_horizon_viability':'REFUTED_WITHOUT_RESUPPLY_IN_NOMINAL_SCOPE','machine_integration_certified':False}

# R87: source-owned binding, native discovery, no client-provided proof or executable formula.
def _physical_binding_worker(api,seal):
    from fractions import Fraction as Q
    import sympy as sp
    req=atlas_engineering_input({'distributed_full':True,'action_budget':1,'monomial_budget':40})
    native=_atlas_engineering_worker(api,req,seal,replay_binding=True)
    axes=set(req['fields'][0]['coordinates'])-set(req['fields'][0]['inputs'])
    laws=[]
    for row in native['results'][0]['arbitrary_input_invariants']:
        expr=sp.sympify(row['expression']);sym=sorted(expr.free_symbols,key=str)
        if {str(x) for x in sym}!=axes or sp.Poly(expr,*sym).total_degree()!=1:continue
        poly=sp.Poly(expr,*sym)
        if poly.TC()!=0 or not row['formal_check']['verified'] or not row['formal_check']['conclusion_verified']:continue
        laws.append({**row,'coefficients':{str(x):str(poly.coeff_monomial(x)) for x in sym},'unit':'J'})
    if not laws:raise ValueError('OPEN: no complete native affine energy relation for physical binding')
    # Boundary optimization from actual valve dynamics (target-current)/tau.
    # Five faces of the admissible polygon, inputs constrained by the existing owner.
    tau=Q(str(WATER_DRIVE['valve_time_s']));low=Q(str(WATER_DRIVE['min_total_opening']));r=1/tau
    # Project each face onto its inward command coordinate. The unused command
    # can attain 1, so at and bt each range over [0,1]; their sum ranges [low,2].
    # This affine reparameterization preserves the full attainable derivative
    # range and avoids the degenerate redundant-slack input of the native LP.
    faces=[('a_lower','at',Q(1)),('a_upper','1-at',Q(1)),('b_lower','bt',Q(1)),('b_upper','1-bt',Q(1)),('sum_lower','at+bt-low',2-low)]
    certs=[]
    for name,coordinate,width in faces:
        spec={'kind':'rational_linear_program','variables':['inward_target','remaining_range'],'objective':[str(r),'0'],'equalities':[[1,1]],'rhs':[str(width)]}
        receipt=api.derive_exact_nonnegative_optimization(spec);replay=api.verify_exact_nonnegative_optimization(receipt)
        raw=receipt['native_result']
        if not replay.get('verified') or raw['status']!='EXACT_OPTIMUM' or Q(raw['certificate']['value'])<0:raise ValueError('OPEN: native valve boundary '+name)
        certs.append({'face':name,'inward_coordinate':coordinate,'range':['0',str(width)],'receipt':receipt,'replay':replay,'minimum_per_s':raw['certificate']['value']})
    return {'status':'PASS_SCOPED_NATIVE_BINDING','seal':seal,'native_input':req,'energy_route':native['results'][0]['native_cycle']['status'],'laws':laws,'valve_boundary':certs,'resource_viability':_resource_viability_worker(api,seal),'physical_model_changed':False,'operational_authorization':False,'scope':'Exact projected energy law and exact inward derivative minima of valve polygon; physical lift and floating integration not universally certified.'}

@lru_cache(maxsize=1)
def _physical_binding_cached(source_digest,manifest_digest,root,python,state_directory):
    return atlas_worker_call({'task':'physical_binding'},180,wait=False)

def physical_binding():
    import hashlib,os,copy
    root,python=atlas_location();source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if atlas_readiness()['status']!='INPUT_READY':raise ValueError('Signed Atlas not ready')
    manifest=hashlib.sha256((root/'RELEASE_MANIFEST.json').read_bytes()).hexdigest()
    out=copy.deepcopy(_physical_binding_cached(source,manifest,str(root),python,os.environ.get('PHI_STATE_DIR','')))
    return {**out,'physical_source_sha256':source,'physical_owner':'resource_session / coupled_preview','admission':'OPTIONAL_SAMPLE_GUARD_ONLY','continuous_valve_scope':'Exact real piecewise-continuous command field, convex polygon, identity reset; not a binary64 interval certificate.'}

def physical_binding_values(row):
    # Same audited energy partition as r60_energy_values; only the 78D R85 spatial owner.
    y=row['state'];water=row['water_drive_state'];o=row['observations']['water_drive']
    if len(y)!=64 or len(water)!=14 or o['status']!='SPATIAL_WATER_COM_COUPLING' or not all(m.isfinite(v) for v in y+water):raise ValueError('R87 binding outside 78D spatial domain')
    if not (0<=water[3]<=1 and 0<=water[4]<=1 and water[3]+water[4]>=WATER_DRIVE['min_total_opening']-1e-12):raise ValueError('R87 valve polygon sample violation')
    rot=m.fsum([.5*float(I)*w*w for I,w in zip(COUPLED_INERTIA,y[14:17])]+[.5*h*h/float(I) for I,h in zip(COUPLED_WHEEL_INERTIA,y[17:20])])
    cz,cd,cw,ca=R60_CAPACITIES;tp,ts,tz,td,tw,ta=y[-6:]
    values={'c':m.fsum([coupled_parameters()['heat_capacity']*y[7],y[30],y[40],y[41],rot,o['stored_energy_j']]),'e':y[6],'p':R59_PANEL_CAPACITY*tp,'s':R59_SHELL_CAPACITY*ts,'r':R46_RADIATOR_CAPACITY*y[37],'z':cz*tz,'d':cd*td,'h':cw*tw,'a':ca*ta,'w':y[9]}
    if not all(m.isfinite(v) for v in values.values()):raise ValueError('R87 nonfinite energy')
    return values

def physical_binding_check(rows,prior=None,*,faults=None,expected_times=None):
    from fractions import Fraction
    if not rows or (expected_times is not None and [r['dt'] for r in rows]!=expected_times):raise ValueError('R88 incomplete or unordered physical sample schedule; no commit')
    binding=physical_binding();laws=binding['laws'];base=physical_binding_values(rows[0]);digests=[x['candidate_digest'] for x in laws]
    if prior:
        # Command changes reset neither the full continuous coordinates nor cumulative ledgers.
        if rows[0]['state']!=prior['state'] or rows[0]['water_drive_state']!=prior['water_drive']:raise ValueError('R87 nonidentity state transition; no commit')
        previous=prior.get('math_guard')
        if previous:
            if previous['physical_source_sha256']!=binding['physical_source_sha256'] or previous['candidate_digests']!=digests:raise ValueError('R87 binding changed; explicit reset required')
            base=previous['baseline_j']
    residual=0.
    for row in rows:
        v=physical_binding_values(row)
        for law in laws:
            coeff={k:float(Fraction(c)) for k,c in law['coefficients'].items()}
            # Normalize arbitrary native scaling, so the existing 1e-4 J criterion is meaningful.
            scale=max(map(abs,coeff.values()))
            residual=max(residual,abs(m.fsum(coeff[k]/scale*(v[k]-base[k]) for k in coeff)))
    if residual>1e-4:raise ValueError('R87 sampled native energy residual exceeds 1e-4 J; no commit')
    return {'status':'PASS_SCOPED_SAMPLES','candidate_digests':digests,'physical_source_sha256':binding['physical_source_sha256'],'baseline_j':base,'max_sample_residual_j':residual,'tolerance_j':1e-4,'sample_count':len(rows),'identity_reset_checked':prior is not None,'valve_exact_boundary_faces':len(binding['valve_boundary']),'continuous_full_plant_certified':False,'operational_authorization':False,'resource_viability':_resource_binding_check(binding['resource_viability'],rows,prior,faults or {})}

def atlas_relative_input(t):
    """Existing RSO dockGravity in dimensionless time s=n*t, velocity v/n.
    No target invariant, closure relation or optimizer is supplied."""
    import hashlib
    if not m.isfinite(t):raise ValueError('Некорректная эпоха')
    js=(ROOT/'web/app.js').read_text(encoding='utf-8')
    import re
    match=re.search(r'function dockGravity\(x,r,v\)\{[^\n]+?\}',js)
    expected='function dockGravity(x,r,v){let n=x.n;return [3*n*n*r[0]+2*n*v[1],-2*n*v[0],-n*n*r[2]];}'
    if not match or match.group()!=expected:raise ValueError('CW source changed; requalify premises')
    coords=['x','y','z','u','v','w'];field=dict(zip(coords,['u','v','w','3*x+2*v','-2*u','-z']))
    # Representation of the existing vector field, not a proposed law.
    A=[[0,0,0,1,0,0],[0,0,0,0,1,0],[0,0,0,0,0,1],[3,0,0,0,2,0],[0,0,0,-2,0,0],[0,0,-1,0,0,0]]
    return {'task':'relative_research','epoch':t,'source':'web/app.js::dockGravity/navAdvance/navPredict; normalized CW free motion n>0; s=n*t, u,v,w=physical velocity/n','source_sha256':hashlib.sha256(match.group().encode()).hexdigest(),'coordinates':coords,'evolution':field,'operator_model':{'representation':'rational_matrix','coordinates':coords,'closure':'associative','generators':{'flow':A}},'finite_tranche':{'max_degree':2,'monomial_budget':27,'action_budget':64},'correction_experiment':{'step':'1/4','target_position':['1/10','-1/5','1/20'],'initial_position':['0','0','0'],'initial_velocity':['0','0','0'],'cost':'L1 norm of normalized impulse; single RK4 step, no obstacles or collision clearance'},'atmosphere_premise':{'coordinates':['u','v','w','k'],'evolution':{'u':'-k*u','v':'-k*v','w':'-k*w','k':'0'},'observable':'(u**2+v**2+w**2)/2','scope':'Instantaneous isolated relative-velocity drag term, frozen nonnegative coefficient k; excludes rotating-frame and gravity terms'}}


def _atlas_relative_worker(root,api,req,seal):
    """All discoveries delegated to shipped Atlas organs; no alternate engine."""
    import sympy as sp,importlib.metadata as md
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    coords=req['coordinates'];field=req['evolution'];tr=req['finite_tranche'];model=req['operator_model']
    # Exact finite action, with the established formal verification owner.
    # Full autonomous spectral pass was resource-blocked in initial qualification.
    inv=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=field,max_degree=tr['max_degree'],monomial_budget=tr['monomial_budget'],maximum_invariants=tr['monomial_budget'])
    verifier=V(root);proofs=[]
    for i,b in enumerate(inv['full_lie_kernel_basis']):
        d=api.derive_typed_coordinate_evolution({'coordinates':coords,'evolution':field,'observable':b['polynomial'],'axis_id':'integral'})
        lhs=' + '.join('('+x+')' for x in d['termwise_certificate'].values());statement=lhs+' = 0'
        proof={'theorem_id':'RSO_CW_'+str(i),'statement':statement,'assumptions':[],'lemmas':[{'id':'LIE','statement':statement,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':coords,'lhs':lhs,'rhs':'0'}}],'conclusion_id':'LIE'}
        checked=verifier.verify(proof);proofs.append({'polynomial':b['polynomial'],'derivation':d,'proof':proof,'verification':checked})
    if not inv['full_lie_kernel_basis_complete'] or not proofs or not all(x['verification']['verified'] and x['derivation']['derivative']=='0' for x in proofs):raise ValueError('CW invariant replay failed')
    # Native orchestration and full formal verification of associative closure.
    alg=api.run_universal_dynamics_research(question='RSO normalized CW: exact algebra of the free-flow generator',specification={'kind':'exact_operator_algebra','operator_model':model},research_budget=tr['action_budget'],persist=False)
    a=alg['generated_candidate'];cert=a['exact_operator_algebra']
    if not a['formal_verification']['verified'] or cert['pending_pairs'] or cert['status']!='EXACT_GENERATED_SPAN_CLOSED':raise ValueError('CW operator closure remains open')
    # Exact second moments: the observable calculus differentiates all symmetric products.
    # Coefficient extraction just serializes the native derivatives; it is not a discovery engine.
    xs=[sp.Symbol(n) for n in coords];pairs=[(i,j) for i in range(6) for j in range(i,6)];products=[xs[i]*xs[j] for i,j in pairs];rows=[];C=[]
    for k,(i,j) in enumerate(pairs):
        inp={'coordinates':coords,'evolution':field,'observable':str(products[k]),'axis_id':'moment'+str(k)}
        d=api.derive_typed_coordinate_evolution(inp);p=sp.Poly(d['derivative'],*xs,domain=sp.QQ)
        coeff=[p.coeff_monomial(z) for z in products];reconstructed=sum(v*z for v,z in zip(coeff,products));lhs=' + '.join('('+v+')' for v in d['termwise_certificate'].values());rhs=str(reconstructed)
        st=lhs+' = '+rhs;proof={'theorem_id':'RSO_MOMENT_'+str(k),'statement':st,'assumptions':[],'lemmas':[{'id':'MOMENT','statement':st,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':coords,'lhs':lhs,'rhs':rhs}}],'conclusion_id':'MOMENT'};check=verifier.verify(proof)
        if not check['verified'] or not d['exact_identity_verified']:raise ValueError('Moment operator replay failed')
        rows.append({'pair':[i,j],'input':inp,'derivation':d,'proof':proof,'verification':check});C.append([str(v) for v in coeff])
    # LP premises use the existing RK4 stage recurrence, encoded exactly from its known coefficients.
    # The optimum is not computed here; native Atlas gives primal/dual certificate.
    A=sp.Matrix(model['generators']['flow']);h=sp.Rational(req['correction_experiment']['step']);I=sp.eye(6)
    F=I+h*A+h**2*A**2/2+h**3*A**3/6+h**4*A**4/24
    B=F[:3,3:6];M=B.row_join(-B)
    opt={'kind':'rational_linear_program','variables':['ux_plus','uy_plus','uz_plus','ux_minus','uy_minus','uz_minus'],'objective':[1]*6,'equalities':[[str(x) for x in M.row(i)] for i in range(3)],'rhs':req['correction_experiment']['target_position']}
    opt_result=api.derive_exact_nonnegative_optimization(opt);opt_replay=api.verify_exact_nonnegative_optimization(opt_result)
    if opt_result['status']!='EXACT_OPTIMUM' or not opt_replay['verified']:raise ValueError('Exact correction optimum not certified')
    drag=req['atmosphere_premise'];drag_input={k:drag[k] for k in ('coordinates','evolution','observable')};dr=api.derive_typed_coordinate_evolution(drag_input);lhs=' + '.join('('+x+')' for x in dr['termwise_certificate'].values());st=lhs+' = '+dr['derivative'];pr={'theorem_id':'RSO_DRAG_LOCAL','statement':st,'assumptions':[],'lemmas':[{'id':'DRAG','statement':st,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':drag['coordinates'],'lhs':lhs,'rhs':dr['derivative']}}],'conclusion_id':'DRAG'};dv=verifier.verify(pr)
    if not dv['verified']:raise ValueError('Drag derivative replay failed')
    return {'status':'PASS_SCOPED_RELATIVE_RESEARCH','release':'Atlas R92R','seal':seal,'release_manifest_sha256':atlas_fingerprints(root)['RELEASE_MANIFEST.json'],'input':req,'invariants':inv,'invariant_replay':proofs,'operator_research':alg,'covariance':{'pairs':[list(x) for x in pairs],'generator':C,'rows':rows,'scope':'Centered second moments for deterministic linear normalized CW; no process-noise model or CDM covariance propagation attested'},'correction':{'transition_rk4':[[str(x) for x in F.row(i)] for i in range(6)],'premises':opt,'certificate':opt_result,'replay':opt_replay,'scope':'Finite educational equality-constrained L1 impulse, fixed time, no actual avoidance/clearance'},'drag':{'derivation':dr,'proof':pr,'verification':dv},'open':['Pc3D encounter integral and independent validation','time-dependent full 6D CDM covariance and process-noise model','operational constrained collision avoidance','NRLMSIS external data validation','full autonomous all-order research and novelty assessment'],'dependencies':{n:md.version(n) for n in ('numpy','scipy','sympy','cryptography')},'scope':'Conditional dimensionless CW; finite degree tranche only. No operational maneuver advice, scientific memory commit or world attestation.'}


def atlas_deep_input(t,allocation=None,previous=None):
    """Finite execution allocation, never a global degree/arity/axis/order ceiling.
    Only native exact premises and a verified native continuation can enter."""
    defaults={'degree':4,'monomial_budget':209,'lie_actions':64,'differential_actions':[8,16,32],
              'connector_start':0,'connector_count':11,'connector_budget':600000,'connector_seconds':30}
    if allocation is not None and (not isinstance(allocation,dict) or set(allocation)-set(defaults)):
        raise ValueError('Unknown Atlas research allocation')
    if previous is not None:
        if not isinstance(previous,dict) or previous.get('status')!='EXACT_SCOPED_DEEP_RESEARCH_WITH_OPEN_FRONTIER':raise ValueError('A previous native deep receipt is required')
        defaults['connector_start']=previous['deep']['connectors']['next_index']
        prior_a=previous['input']['allocation'];defaults['degree']=prior_a['degree']+int(bool(previous['deep']['polynomial'].get('search')));defaults['monomial_budget']=prior_a['monomial_budget']
    a={**defaults,**(allocation or {})}
    for key in ('degree','monomial_budget','lie_actions','connector_count','connector_budget','connector_start','connector_seconds'):
        if type(a[key]) is not int or a[key]<(0 if key in ('connector_count','connector_start') else 1):raise ValueError('Invalid finite allocation: '+key)
    if not isinstance(a['differential_actions'],list) or not a['differential_actions'] or any(type(n) is not int or n<1 for n in a['differential_actions']):raise ValueError('Positive finite differential action tranches required')
    req=atlas_relative_input(t);req['task']='deep_research';req['allocation']=a
    req['avoidance_experiment']={'initial_state':['0','0','1/10','0','0','-1/5'],'step':'1/4','steps':4,'axis':2,'lower_bound':'1/20','scope':'Dimensionless educational CW; separation along the specified positive z half-space at discrete checkpoints only; no real spacecraft or continuous clearance claim.'}
    if previous is not None:
        if any(previous['input'][k]!=req[k] for k in ('source_sha256','coordinates','evolution','operator_model')):raise ValueError('Previous research premises changed')
        req['previous_differential']={'model':previous['deep']['differential']['model'],'certificate':previous['deep']['differential']['tranches'][-1]['certificate']}
        req['previous_connectors']=previous['deep']['connectors']
        if 'structure' in previous['deep']:req['previous_structure']=previous['deep']['structure']['connectors']
    return req


def _atlas_deep_worker(root,api,req,seal):
    """Native owners only: arbitrary finite degree, ordered operator products,
    native fair connector families. Preserve unresolved prefixes and receipts."""
    from source.organs.mathematics.mathematical_invention import (TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V, MorphismDiscoveryOwner as M)
    import math,signal,sympy as sp
    base_req={k:v for k,v in req.items() if k not in ('allocation','previous_differential','previous_connectors','previous_structure','avoidance_experiment')};base_req['task']='relative_research'
    base=_atlas_relative_worker(root,api,base_req,seal)
    a=req['allocation'];coords=req['coordinates'];field=req['evolution'];verifier=V(root);n=len(coords)
    # Full basis of the requested polynomial space, not a selection of attractive formulas.
    dimension=math.comb(n+a['degree'],a['degree'])-1
    if dimension>a['monomial_budget']:
        higher={'status':'OPEN_FINITE_RESOURCE_DEFERRED','required_monomial_budget':dimension,'degree':a['degree'],'formal_replay':[]}
    else:
        inv=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=field,max_degree=a['degree'],monomial_budget=a['monomial_budget'],maximum_invariants=dimension)
        proofs=[]
        for k,b in enumerate(inv['full_lie_kernel_basis']):
            d=api.derive_typed_coordinate_evolution({'coordinates':coords,'evolution':field,'observable':b['polynomial'],'axis_id':'deep_integral','max_exponent':None})
            lhs=' + '.join('('+x+')' for x in d['termwise_certificate'].values());st=lhs+' = 0'
            proof={'theorem_id':'RSO_DEEP_'+str(a['degree'])+'_'+str(k),'statement':st,'assumptions':[],'lemmas':[{'id':'LIE','statement':st,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':coords,'lhs':lhs,'rhs':'0'}}],'conclusion_id':'LIE'}
            checked=verifier.verify(proof)
            if not checked['verified'] or d['derivative']!='0':raise ArithmeticError('Deep Lie replay failed')
            proofs.append({'polynomial':b['polynomial'],'derivation':d,'proof':proof,'verification':checked})
        higher={'status':inv['status'],'degree':a['degree'],'search':inv,'formal_replay':proofs}
    # Re-enter the native algebraic owner with the discovered low-order basis as
    # premises. No relation between these new axes is supplied by the adapter.
    polys=[b['polynomial'] for b in base['invariants']['full_lie_kernel_basis']];names=['I'+str(i+1) for i in range(len(polys))]
    prem={'equations':[z+'-('+p+')' for z,p in zip(names,polys)],'hidden_variables':coords,'observable_variables':names,'nonzero_assumptions':[]}
    rel=api.derive_exact_symbolic_laws(prem);relcheck=api.verify_exact_symbolic_laws(rel)
    if not relcheck['verified']:raise ArithmeticError('Born-axis relations replay failed')
    # Source force directions are the three existing independent CW acceleration
    # inputs. Atlas, not the integration adapter, chooses and composes the operators.
    generators={'flow':field,**{'force_'+z:{k:('1' if k==z else '0') for k in coords} for z in coords[3:]}}
    lie={'representation':'polynomial_derivation','coordinates':coords,'closure':'lie','generators':generators}
    controlled=api.run_autonomous_research({'question':'Exact ordered Lie composition of RSO CW free vector field and existing three independent force inputs','dynamics_specification':{'kind':'exact_operator_algebra','operator_model':lie},'research_budget':a['lie_actions'],'commit_resident_state':False})
    if controlled['status']!='SELECTED_EXISTING_METHOD_EXECUTED' or not controlled['executed_research']['generated_candidate']['formal_verification']['verified']:raise ArithmeticError('Native controlled-flow routing or replay failed')
    # The same exact carrier is now represented as differential operators.
    # Native Leibniz composition is not truncated in derivative or polynomial degree.
    diff={'representation':'polynomial_differential_operator','coordinates':coords,'closure':'associative','generators':{k:[{'derivative':[int(i==j) for i in range(n)],'coefficient':f[z]} for j,z in enumerate(coords) if f[z]!='0'] for k,f in generators.items()}}
    p=None
    if 'previous_differential' in req:
        old=req['previous_differential'];p=old['certificate']
        if old['model']!=diff or not V.verify_operator_algebra(model=diff,certificate=p)['verified']:raise ValueError('Invalid native differential continuation')
    tranches=[]
    for budget in a['differential_actions']:
        p=T.close_exact_operator_algebra(model=diff,action_budget=budget,previous=p,compact_frontier=True)
        v=V.verify_operator_algebra(model=diff,certificate=p)
        if not v['verified']:raise ArithmeticError('Differential composition replay failed')
        tranches.append({'action_budget':budget,'certificate':p,'replay':v,'max_derivative_order':max(sum(x['derivative']) for row in p['basis'] for x in row)})
    # Connect the original state carrier to the moments just born in Atlas.
    moment={'representation':'rational_matrix','coordinates':['m'+str(i)+'_'+str(j) for i,j in base['covariance']['pairs']],'closure':'associative','generators':{'flow':base['covariance']['generator']}}
    definitions=[{'exact_operator_model':k} for k in (req['operator_model'],moment)]
    connectors=_atlas_connector_tranche(definitions,a,req.get('previous_connectors'))
    structure=_atlas_structure_tranche(base,a,req.get('previous_structure'))
    # A separate exact primal/dual experiment imposes a declared half-space at
    # all specified discrete epochs. Only the premises/coefficients are encoded
    # from the existing RK4 recurrence. Atlas alone obtains the optimum.
    ex=req['avoidance_experiment'];F=sp.Matrix(base['correction']['transition_rk4']).applyfunc(sp.Rational)
    x0=sp.Matrix([sp.Rational(x) for x in ex['initial_state']]);kmax=ex['steps'];ax=ex['axis'];lower=sp.Rational(ex['lower_bound']);rows=[];rhs=[]
    for j in range(1,kmax+1):
        G=F**j;b=G[ax,3:6];rows.append([str(x) for x in list(b)+list(-b)]+[str(-int(i==j-1)) for i in range(kmax)]);rhs.append(str(lower-(G*x0)[ax]))
    lp={'kind':'rational_linear_program','variables':['ux_plus','uy_plus','uz_plus','ux_minus','uy_minus','uz_minus']+['slack_'+str(i) for i in range(kmax)],'objective':[1]*6+[0]*kmax,'equalities':rows,'rhs':rhs}
    ar=api.derive_exact_nonnegative_optimization(lp);av=api.verify_exact_nonnegative_optimization(ar)
    if not av['verified'] or ar['status']!='EXACT_OPTIMUM':raise ArithmeticError('Educational separation optimum not certified')
    avoidance={'input':ex,'premises':lp,'certificate':ar,'replay':av,'scope':ex['scope']}
    # All results, including deferred/unknown objects, survive in the receipt.
    # No automatic physical promotion or silent commit into the user's portfolio.
    base.update(status='EXACT_SCOPED_DEEP_RESEARCH_WITH_OPEN_FRONTIER',input={k:v for k,v in req.items() if k not in ('previous_differential','previous_connectors','previous_structure')},deep={
        'polynomial':higher,'avoidance':avoidance,'born_axis_relations':{'input':prem,'certificate':rel,'replay':relcheck},'controlled_flow':controlled,
        'differential':{'model':diff,'previous_certificate_digest':req.get('previous_differential',{}).get('certificate',{}).get('digest'),'tranches':tranches,'pending_pairs':T.operator_pending_count(p)},
        'connectors':connectors,'structure':structure},
        scope='Native scoped exact results plus unresolved frontier. No global mathematical ceiling, world novelty claim, flight clearance, or Atlas memory commit.')
    return base

def _atlas_connector_tranche(definitions,a,prior=None):
    from source.organs.mathematics.mathematical_invention import FormalMathematicalVerificationOwner as V,MorphismDiscoveryOwner as M
    import signal
    owner=M();trials=[];prior=prior or {}
    if prior and prior['definitions']!=definitions:raise ValueError('Previous connector carrier changed')
    prior_open=set(prior.get('deferred_indices',[]));past=prior.get('history',[])+prior.get('trials',[])
    # Historical records retained, not newly admitted as current proofs.
    def timed(fn):
        if not hasattr(signal,'SIGALRM'):return fn()
        def stop(*_):raise TimeoutError('OPEN_FINITE_TIME_ALLOCATION')
        old=signal.signal(signal.SIGALRM,stop);signal.setitimer(signal.ITIMER_REAL,a['connector_seconds'])
        try:return fn()
        finally:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old)
    for i in range(a['connector_start'],a['connector_start']+a['connector_count']):
        family,address=owner._connector_family(i)
        args={'definitions':definitions,'trial_index':i,'address_index':address,'coefficient_budget':a['connector_budget']}
        rec=None
        try:
            rec=timed(lambda:owner.research_tensor_operator_connector(**args) if family=='tensor' else owner.research_polynomial_connector(**args,origin_preserving=family=='pointed'))
            checked=timed(lambda:V.verify_typed_operator_connector_trial(definitions=definitions,certificate=rec))
            if not checked.get('replay_identical'):raise ArithmeticError('Connector replay mismatch')
            status=rec['status']
        except TimeoutError:
            checked={'verified':False,'status':'OPEN_FINITE_TIME_ALLOCATION'};status='OPEN_FINITE_TIME_ALLOCATION'
        trials.append({'index':i,'address':address,'family':family,'status':status,'certificate':rec,'replay':checked})
        if status.startswith('OPEN') or not checked.get('verified'):prior_open.add(i)
        else:prior_open.discard(i)
    return {'definitions':definitions,'trials':trials,'history':past,'next_index':max(prior.get('next_index',0),a['connector_start']+a['connector_count']),'deferred_indices':sorted(prior_open),'scope':'Native fair union; each mathematical result applies only to its declared finite carrier. No global exclusion.'}


def _atlas_structure_tranche(base,allocation,prior=None):
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T,FormalMathematicalVerificationOwner as V
    model=base['input']['operator_model'];cert=base['operator_research']['generated_candidate']['exact_operator_algebra']
    v=V.verify_operator_algebra(model=model,certificate=cert)
    if not v['verified']:raise ArithmeticError('Structural carrier source replay failed')
    born={'representation':'rational_matrix','closure':'associative',**T.operator_structure_carrier(cert)}
    definitions=[{'exact_operator_model':k} for k in (model,born)]
    return {'source_certificate_digest':cert['digest'],'source_replay':v,'born_carrier':born,'connectors':_atlas_connector_tranche(definitions,allocation,prior),'scope':'Native structure-table left multiplication; mathematical carrier, not additional physical spacecraft state or a faithfulness claim.'}


# Native research over actual educational equations. The product
# of independent subsystems is NOT a coupled spacecraft or a flight model.
def atlas_twin_input(t,allocation=None):
    import hashlib
    from fractions import Fraction as Q
    if not m.isfinite(t):raise ValueError('Invalid epoch')
    a=dict(allocation or {});allowed={'arity','offset','budget','samples'}
    if set(a)-allowed:raise ValueError('Unsupported twin allocation')
    for key,default,minimum in [('arity',2,1),('offset',0,0),('budget',8,1)]:
        a.setdefault(key,default)
        if type(a[key]) is not int or a[key]<minimum:raise ValueError('Invalid finite connector allocation: '+key)
    text=(ROOT/'web/app.js').read_text(encoding='utf-8');start=text.index('const scenarioDefs=');end=text.index('function trendValues',start)
    digest=hashlib.sha256(text[start:end].encode()).hexdigest()
    if digest!='9d6778e363726887ebcfc7da60c55706dc229f9413be31986c9a80725398a73a':raise ValueError('Subsystem source changed; requalify exact premises')
    rel=atlas_relative_input(t); n=Q(str(m.tau/state(t)['iss']['period'])); names=['x','y','z','u','v','w','energy','temp','press','gas']
    # Coordinates are numerical values in fixed units: m,m/s,kWh,degC,kPa,ppm;
    # t in seconds. n is frozen at the existing circular-model epoch.
    base=dict(zip(names,['u','v','w',f'({3*n*n})*x+({2*n})*v',f'({-2*n})*u',f'({-n*n})*z','0','0','0','0']))
    leak=-Q('0.003')*Q('287.05')*Q('293.15')/100/1000
    rates={'idle':{},'energy_before':{'energy':'-1/1800'},'nominal_before':{'energy':'-1/7200'},'heat_before':{'temp':'1/1000'},'heat_after':{'temp':'-1/2000'},'leak_before':{'press':str(leak)},'gas_before':{'gas':'1/3'},'gas_after':{'gas':'(1000-gas)/3000'}}
    evolutions={k:{**base,**v} for k,v in rates.items()}
    # Four actual independent scenario samples at a common elapsed clock;
    # eliminate that clock, do not supply target cross-channel relations.
    slopes={'energy':Q(-1,1800),'temp':Q(1,1000),'press':leak,'gas':Q(1,3)}
    initial={'energy':Q(8),'temp':Q(22),'press':Q('101.3'),'gas':Q(1000)}
    observables=list(slopes)
    eqs=[f'{k}-({initial[k]})-({slopes[k]})*elapsed' for k in observables]
    joint={'equations':eqs,'hidden_variables':['elapsed'],'observable_variables':observables,'nonzero_assumptions':[]}
    clock={'equations':eqs,'hidden_variables':[],'observable_variables':observables+['elapsed'],'nonzero_assumptions':[]}
    # Data used ONLY after exact law synthesis, never for fitting.
    samples=a.pop('samples',[])
    if not isinstance(samples,list) or len(samples)>64:raise ValueError('Finite sample request exceeds transport budget')
    for row in samples:
        if not isinstance(row,dict) or set(row)!=set(observables+['elapsed']) or any(type(v) not in (int,float) or not m.isfinite(v) for v in row.values()):raise ValueError('Invalid diagnostic sample')
        if not 0<=row['elapsed']<min(float(-initial[k]/slopes[k]) for k in observables if slopes[k]<0):raise ValueError('Sample outside pre-action unsaturated domain')
    return {'task':'twin_research','epoch':t,'source':'web/app.js::scenarioDefs/scenarioSample/subsystemState + dockGravity; independent educational product, interior phases only','source_sha256':digest,'cw_sha256':rel['source_sha256'],'n':str(n),'units':dict(zip(names,['m']*3+['m/s']*3+['kWh','degC','kPa','ppm'])),'allocation':a,'samples':samples,'joint_model':{'coordinates':names,'evolutions':evolutions,'seed_observables':['z','energy','temp','press','gas']},'clock_free':joint,'clock_bound':clock,'pre_action_limit_s':min(float(-initial[k]/slopes[k]) for k in observables if slopes[k]<0),'scope':'Vertical CW and four independent subsystem channels; not a physically coupled model. No jumps, clipping, maneuvers, real uncertainty, or physical coupling claimed.'}


def _atlas_twin_worker(root,api,req,seal):
    from fractions import Fraction as Q
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    model=req['joint_model'];a=req['allocation']; question='Discover a common exact observable quotient of the existing RSO free CW and educational subsystem interior phase family, without a proposed reduced axis; continue into native product connectors.'
    # The native joint owner discovers the missing axes. No external projection.
    spec={'kind':'exact_joint_linear_lumping','joint_lumping_model':{**model,'connector_feedback':{'arity':a['arity'],'offset':a['offset']}}}
    routed=api.run_autonomous_research({'question':question,'dynamics_specification':spec,'research_budget':a['budget'],'commit_resident_state':False})
    research=routed['executed_research'];cert=research['exact_derivation'];replay=research['exact_replay']
    if not replay['verified']:raise ArithmeticError('Joint research replay failed')
    # The native owner may return an OPEN prefix for a small finite allocation.
    if cert['status']=='OPEN_EXACT_JOINT_LINEAR_LUMPING':
        return {'status':'PASS_SCOPED_TWIN_RESEARCH','release':'Atlas R92R','seal':seal,'input':req,'joint':routed,'diagnosis':None,'moments':None,'scope':'OPEN quotient prefix; not promoted or used in runtime'}
    # Native exact relations from independent scenario equations. Separate
    # clock-free and clock-bound discovery expose common-mode blind spots.
    diagnosis={}
    for key in ('clock_free','clock_bound'):
        premises=req[key];r=api.run_universal_dynamics_research(question='Find exact observable consistency relations of the supplied RSO scenario channels: '+key,specification={'kind':'exact_symbolic_algebraic','algebraic_model':premises},research_budget=1,persist=False)
        c=api.derive_exact_symbolic_laws(premises);v=api.verify_exact_symbolic_laws(c)
        if not v['verified'] or not r['exact_replay']['verified'] or not c['derived_relations']:raise ArithmeticError('Diagnostic law replay failed')
        rows=[];names=premises['observable_variables']
        for i,sample in enumerate(req['samples']):
            # Engineering interval only, fixed before observation; not sensor accuracy.
            def boxes(val):
                x=Q(str(val));e=max(abs(x),Q(1))*Q(1,10**9);return [str(x-e),str(x+e)]
            variants=[('unmodified',sample)]
            for k in ('energy','temp','press','gas'):
                corrupt=dict(sample);corrupt[k]+=max(abs(corrupt[k]),1)*.01;variants.append(('injected_'+k,corrupt))
            shifted=dict(sample);shifted['elapsed']+=30 if sample['elapsed']+30<req['pre_action_limit_s'] else -30;variants.append(('injected_clock',shifted))
            for label,values in variants:rows.append({'row_id':str(i)+'_'+label,'coordinates':{k:boxes(values[k]) for k in names}})
        checks=api.verify_exact_symbolic_laws(c,observation_boxes=rows) if rows else None
        diagnosis[key]={'research':r,'certificate':c,'replay':v,'checks':checks,'tolerance':'relative 1e-9, floor 1e-9; numerical regression only'}
    # Obtain centered moment derivatives via existing typed observable calculus
    # for the closed native quotient. The Jacobian only encodes the affine
    # input field; Atlas derives every product law, not an external solver.
    qs=cert['reduced_coordinates'];syms=sp.symbols(' '.join(qs));pairs=[(i,j) for i in range(len(qs)) for j in range(i,len(qs))];moments={}
    for label in model['evolutions']:
        field=cert['reduced_evolutions'][label];vec=sp.Matrix([sp.sympify(field[q],locals=dict(zip(qs,syms))) for q in qs]);J=vec.jacobian(syms)
        if any(x.free_symbols for x in J):raise ArithmeticError('Non-affine quotient: centered-moment premise invalid')
        centered=dict(zip(qs,map(str,J*sp.Matrix(syms))));receipts=[]
        for i,j in pairs:
            d=api.derive_typed_coordinate_evolution({'coordinates':qs,'evolution':centered,'observable':str(syms[i]*syms[j]),'axis_id':'moment'})
            if not d['exact_identity_verified']:raise ArithmeticError('Moment derivative failed')
            receipts.append(d)
        moments[label]={'centered_field':centered,'rows':receipts}
    # Export an executable sparse representation of the native certificates,
    # never JavaScript expressions or arbitrary code. Numeric evaluation in
    # the UI is diagnostic; exact box proof remains in Atlas.
    def monitor(c,variables):
        syms=sp.symbols(' '.join(variables));local=dict(zip(variables,syms));rows=[]
        for item in c['derived_relations']:
            poly=sp.Poly(sp.sympify(item['relation_zero'],locals=local),*syms,domain=sp.QQ)
            rows.append({'relation':item['relation_zero'],'terms':[{'coefficient':str(q),'powers':dict(zip(variables,p))} for p,q in poly.terms()]})
        return {'certificate_digest':c['digest'],'rows':rows}
    circ=atlas_circular_input(req['epoch']);cc=api.derive_exact_symbolic_laws(circ['premises']);cv=api.verify_exact_symbolic_laws(cc)
    if not cv['verified']:raise ArithmeticError('Circular control certificate replay failed')
    runtime={'clock':monitor(diagnosis['clock_bound']['certificate'],req['clock_bound']['observable_variables']),'circular':{**monitor(cc,circ['premises']['observable_variables']),'constants':{k:circ['values'][k] for k in ('mu','tau')},'certificate':cc,'replay':cv},'pre_action_limit_s':req['pre_action_limit_s'],'relative_tolerance':1e-9}
    commits=[]
    if req.get('commit_resident_state'):
        # Only the existing native owner admits executed evidence. Re-execute
        # frozen specifications, rather than importing a foreign proof or DB.
        # Persist the native quotient itself without the expensive portfolio
        # import of the entire connector candidate. Its full certified feedback
        # remains in the exported receipt; portfolio promotion is OPEN.
        pure={'kind':'exact_joint_linear_lumping','joint_lumping_model':model}
        saved=api.run_universal_dynamics_research(question=question,specification=pure,research_budget=a['budget'],persist=True)
        if saved['research_receipt']['exact_derivation']!=cert or not saved['research_receipt']['exact_replay']['verified']:raise ArithmeticError('Committed quotient differs from certified quotient')
        commits.append({'name':'joint_quotient_without_feedback','receipt_digest':saved['research_receipt']['digest'],'commit':saved['knowledge_commit'],'connector_candidate_import':'OPEN_RESOURCE_ALLOCATION'})
        for key in ('clock_free','clock_bound'):
            saved=api.run_universal_dynamics_research(question='Find exact observable consistency relations of the supplied RSO scenario channels: '+key,specification={'kind':'exact_symbolic_algebraic','algebraic_model':req[key]},research_budget=1,persist=True)
            if saved['research_receipt']['digest']!=diagnosis[key]['research']['digest']:raise ArithmeticError('Committed native evidence differs from read-only replay')
            commits.append({'name':key,'receipt_digest':diagnosis[key]['research']['digest'],'commit':saved['knowledge_commit']})
    return {'status':'PASS_SCOPED_TWIN_RESEARCH','release':'Atlas R92R','seal':seal,'input':req,'joint':routed,'diagnosis':diagnosis,'moments':moments,'runtime_monitors':runtime,'commits':commits,'scope':'Exact common linear quotient and formal product connectors; numerical regression not world evidence. No physical coupling, real covariance or flight control. Commit only via explicit existing native memory API.'}

# Coupled educational spacecraft: one physical state, one orbital force and RK4.
# Generic engineering parameters, NOT an ISS or Soyuz hardware passport.
COUPLED_PARAMETERS={'panel_area':'10','body_area':'5','mass':'10000','drag_cd':'11/5','eta':'1/4','alpha':'4/5','base_load':'1900','heat_capacity':'200000','radiator_coefficient':'45362995352/125000000000000000','sink_kelvin':'3','volume':'100','co2_source':'100/3','flow_per_watt':'1/3000','rho120':'1/50000000','scale_height':'30','battery_capacity':'43200000','body_inertia':'2000','wheel_inertia':'2','wheel_momentum_limit':'80','wheel_torque_limit':'1','motor_efficiency':'4/5','motor_idle':'20'}

def coupled_parameters():
    from fractions import Fraction
    return {k:float(Fraction(v)) for k,v in COUPLED_PARAMETERS.items()}

def solar_environment_at(t, position):
    """Approximate geometric Sun; uniform angular discs, not a flight eclipse ephemeris.
    Reuses the existing geocentric JPL teaching ephemeris and integrated position.
    """
    earth=sub(planet('earth',t),scale(moon_rel(t),1/82.30056))
    sun_vector=sub(rx(scale(earth,-1),m.radians(23.439291111)),position)
    distance=norm(sun_vector);r=norm(position)
    if r<=R or distance<=695700.:raise ValueError('Недопустимая геометрия затмения')
    sun=unit(sun_vector);earth_direction=scale(position,-1/r)
    a=m.asin(695700./distance);b=m.asin(R/r)
    d=m.atan2(norm(cross(sun,earth_direction)),dot(sun,earth_direction))
    if d>=a+b:visible=1.
    elif d<=abs(b-a):visible=0. if b>=a else 1-(b/a)**2
    else:
        # Circular overlap in angular coordinates; clamp only roundoff at tangency.
        ca=max(-1.,min(1.,(d*d+a*a-b*b)/(2*d*a)))
        cb=max(-1.,min(1.,(d*d+b*b-a*a)/(2*d*b)))
        rad=max(0.,(-d+a+b)*(d+a-b)*(d-a+b)*(d+a+b))
        overlap=a*a*m.acos(ca)+b*b*m.acos(cb)-.5*m.sqrt(rad)
        visible=max(0.,min(1.,1-overlap/(m.pi*a*a)))
    return {'sun':sun,'irradiance':1361*(AU/distance)**2,'shadow':visible==0.,'visible_fraction':visible,'sun_angular_radius_rad':a,'earth_angular_radius_rad':b,'separation_rad':d,'environment_epoch':t}


def coupled_environment(t):
    d=state(t);p,v=d['iss']['r'],d['iss']['v']
    return {'sun':d['sun_inertial'],'irradiance':1361/(norm(d['bodies']['earth']['r'])/AU)**2,'shadow':d['iss']['shadow'],'initial':p+v+[8*3600000,295.15,1000,0.]}

COUPLED_INERTIA=('2000','2400','2800')
COUPLED_WHEEL_INERTIA=('2','2','2')

def attitude_quaternion_product(a,b):
    return [a[0]*b[0]-dot(a[1:],b[1:])]+add(add(scale(b[1:],a[0]),scale(a[1:],b[0])),cross(a[1:],b[1:]))

def attitude_quaternion_rotate(q,v):
    q=unit(q);return attitude_quaternion_product(attitude_quaternion_product(q,[0.]+list(v)),[q[0],-q[1],-q[2],-q[3]])[1:]

def attitude_quaternion_angles(angles):
    q=[1.,0.,0.,0.]
    for i,angle in enumerate(angles):
        a=[m.cos(m.radians(angle)/2),0.,0.,0.];a[i+1]=m.sin(m.radians(angle)/2)
        q=attitude_quaternion_product(a,q)
    return unit(q)

def coupled_control(control,duration):
    if not isinstance(control,dict) or set(control)-{'target','kp','kd','torque_limit','extended'}:raise ValueError('Некорректный контракт трёхосного управления')
    target=control.get('target',[10.,15.,20.])
    if not isinstance(target,list) or len(target)!=3:raise ValueError('Три угла цели обязательны')
    target=list(map(float,target));kp=float(control.get('kp',1.0));kd=float(control.get('kd',35.));limit=float(control.get('torque_limit',.5))
    if not all(m.isfinite(v) for v in target+[kp,kd,limit]) or not all(-360<=v<=360 for v in target) or not (kp>0 and kd>0 and 0<limit<=coupled_parameters()['wheel_torque_limit']):raise ValueError('Недопустимые параметры трёхосного управления')
    # Physical resource envelope, NOT a mathematical search limit.
    if limit*duration>coupled_parameters()['wheel_momentum_limit']:raise ValueError('Непрерывный консервативный предел импульса: уменьшите момент или интервал')
    
    if type(control.get('extended',False)) is not bool:raise ValueError('extended must be boolean')
    return {'target':target,'kp':kp,'kd':kd,'torque_limit':limit,**({'extended':True} if control.get('extended') else {})}

def coupled_wheel3(y,environment,p,control,*,powered=True):
    q=list(y[10:14]);w=list(y[14:17]);h=list(y[17:20]);I=list(map(float,COUPLED_INERTIA));Iw=list(map(float,COUPLED_WHEEL_INERTIA))
    if abs(norm(q)-1)>1e-3 or max(map(abs,h))>p['wheel_momentum_limit']+1e-8:raise ValueError('Трёхосная модель: выход из области кватерниона или ресурса маховиков')
    qn=unit(q);target=environment['target_quaternion'];error=attitude_quaternion_product([qn[0],-qn[1],-qn[2],-qn[3]],target);sign=1 if error[0]>=0 else -1
    tau=[max(-control['torque_limit'],min(control['torque_limit'],2*control['kp']*sign*e-control['kd']*v)) for e,v in zip(error[1:],w)]
    H=add([j*v for j,v in zip(I,w)],h);gyro=cross(w,H)
    ext=[0.]*3;dump=[0.]*3
    if control.get('extended'):
        # Educational ideal external torque couple; not a flight thruster model.
        radial=unit(y[:3]);local=[dot(radial,v) for v in environment['attitude_basis']]
        body=attitude_quaternion_rotate([qn[0],-qn[1],-qn[2],-qn[3]],local)
        gg=scale(cross(body,[j*v for j,v in zip(I,body)]),3*MU/norm(y[:3])**3)
        dump=[max(-.15,min(.15,-.02*v)) for v in h] if powered else [0.]*3
        ext=add(gg,dump)
        # Counteract external torque within the original motor envelope.
        tau=[max(-control['torque_limit'],min(control['torque_limit'],a-b)) for a,b in zip(tau,ext)]
    if not powered:tau=[0.]*3
    wdot=[(a+e-b)/j for a,e,b,j in zip(tau,ext,gyro,I)]
    qdot=scale(attitude_quaternion_product(q,[0.]+w),.5);hdot=scale(tau,-1.)
    normal_local=attitude_quaternion_rotate(q,[1.,0.,0.]);normal=[sum(normal_local[j]*environment['attitude_basis'][j][i] for j in range(3)) for i in range(3)]
    mech=sum(a*(v-b/j) for a,v,b,j in zip(tau,w,h,Iw));motor=3*p['motor_idle']+sum(max(0.,a*(v-b/j))/p['motor_efficiency'] for a,v,b,j in zip(tau,w,h,Iw))
    if not powered:motor=0.
    pointing=2*m.acos(min(1.,abs(error[0])))*180/m.pi
    obs={'motor':motor,'mech':mech,'pointing_deg':pointing,'quat_norm':norm(q),'removed_rate':0.}
    for i,n in enumerate('xyz'):obs.update({'tau_'+n:tau[i],'omega_'+n:w[i],'wheel_'+n:h[i],'hdot_'+n:hdot[i],'wdot_'+n:wdot[i]})
    for i,n in enumerate('abcd'):obs['q_'+n]=q[i]
    if control.get('extended'):
        obs.update({'external_work':dot(ext,w),'unload_torque':norm(dump),'disturbance_torque':norm(sub(ext,dump))})
        for i,n in enumerate('xyz'):obs['external_'+n]=ext[i]
    return normal,mech,motor,qdot+wdot+hdot,obs

# R45: opt-in steady equipment closures; explicit teaching parameters, not ISS specifications.
EQUIPMENT_FACTORS=('eq_oga','eq_water','eq_thermal','eq_battery')
R64_NETWORK_CONTROLS=('eq_loop_water','eq_loop_ammonia','eq_battery_remaining','eq_power_isolated','eq_thermal_priority','eq_solar_connected','eq_zvezda_connected','eq_destiny_connected','eq_water_valve','eq_ammonia_valve','eq_water_bypass','eq_ammonia_bypass','eq_water_reserve','eq_ammonia_reserve')
EQUIPMENT_PARAMETERS={'water_head_pa':60000.,'water_flow_mol_s':.0024,'water_efficiency':.65,
    'coolant_head_pa':40000.,'coolant_flow_kg_s':.12,'coolant_density':1000.,'coolant_cp':4180.,
    'coolant_ua_w_k':180.,'coolant_efficiency':.65,'battery_voltage_v':120.,'battery_branch_r_ohm':.08,'battery_branch_limit_a':40.}
# Conceptual seven-revolute-joint SSRMS topology (3 shoulder, elbow, 3 wrist).
# Total straight length 17 m; offsets, axes, speeds and viscous coefficients are
# educational, not measured SSRMS DH parameters or certified motion limits.
ARM_AXES=((0,0,1),(0,1,0),(1,0,0),(0,1,0),(1,0,0),(0,1,0),(0,0,1))
ARM_OFFSETS=(.25,.25,7.8,7.8,.25,.25,.4)
ARM_INITIAL=(0.,-20.,0.,40.,0.,-20.,0.)
ARM_LIMIT_DEG=270.;ARM_STEP_DEG=10.;ARM_MOVE_S=5.;ARM_DAMPING=20.;ARM_EFFICIENCY=.8

def arm_fk(angles):
    if not isinstance(angles,(list,tuple)) or len(angles)!=7 or any(type(a) not in (int,float) or not m.isfinite(a) or abs(a)>ARM_LIMIT_DEG for a in angles):raise ValueError('Семь конечных углов в пределах ±270° обязательны')
    q=[1.,0.,0.,0.];p=[0.,0.,0.];points=[p];axes=[]
    for a,axis,l in zip(angles,ARM_AXES,ARM_OFFSETS):
        axes.append(attitude_quaternion_rotate(q,axis));h=m.radians(a)/2
        q=unit(attitude_quaternion_product(q,[m.cos(h)]+scale(axis,m.sin(h))))
        p=add(p,attitude_quaternion_rotate(q,[l,0.,0.]));points.append(p)
    jac=[cross(axis,sub(p,origin)) for axis,origin in zip(axes,points)]
    return {'angles_deg':list(angles),'points_m':points,'tip_m':p,'quaternion':q,'jacobian_m_rad':list(map(list,zip(*jac)))}

def arm_inverse(target,initial):
    """Position-only local damped least squares; no global IK or collision guarantee."""
    if not isinstance(target,list) or len(target)!=3 or any(type(v) not in (int,float) or not m.isfinite(v) for v in target) or norm(target)>sum(ARM_OFFSETS)+1e-8:raise ValueError('Цель должна быть конечной и в пределах геометрического радиуса')
    a=list(initial);arm_fk(a)
    for _ in range(120):
        f=arm_fk(a);e=sub(target,f['tip_m']);err=norm(e)
        if err<1e-4:return a
        j=f['jacobian_m_rad'];g=[[dot(j[r],j[c])+(.05**2 if r==c else 0.) for c in range(3)] for r in range(3)]
        bc,ca,ab=cross(g[1],g[2]),cross(g[2],g[0]),cross(g[0],g[1]);det=dot(g[0],bc)
        if det<=0:break
        w=scale(add(add(scale(bc,e[0]),scale(ca,e[1])),scale(ab,e[2])),1/det)
        delta=[m.degrees(dot(col,w)) for col in zip(*j)];ratio=min(1.,5/max(1e-12,max(map(abs,delta))))
        a=[max(-ARM_LIMIT_DEG,min(ARM_LIMIT_DEG,x+ratio*d)) for x,d in zip(a,delta)]
    raise ValueError('Локальная обратная кинематика не сошлась; задайте более близкую цель или другую конфигурацию')

def arm_motion(initial,target):
    arm_fk(initial);arm_fk(target);delta=sub(target,initial)
    if max(map(abs,delta))>ARM_STEP_DEG+1e-9:raise ValueError('Предел учебного привода: не более 10° на сустав за 5 с; разбейте движение')
    velocity=[m.radians(d)/ARM_MOVE_S for d in delta];torque=scale(velocity,ARM_DAMPING)
    return {'velocity_rad_s':velocity,'viscous_torque_nm':torque,'power_w':dot(torque,velocity)/ARM_EFFICIENCY+10.*sum(abs(v)>1e-12 for v in velocity)}

# R46: optional prescribed-trajectory inverse dynamics, fixed mounting frame.
# CSA total mass is used only as a scale; distribution and inertias are teaching assumptions.
ARM_LINK_MASS=(70.,70.,570.,570.,70.,70.,77.)
ARM_LINK_INERTIA=tuple(a*(l*l+.12**2)/12 for a,l in zip(ARM_LINK_MASS,ARM_OFFSETS))
ARM_PAYLOAD_KG=100.
R46_RADIATOR_CAPACITY=25000.
R46_TOOL_K=10000.
R46_TOOL_D=50.
R46_TOOL_GAP=.002
R46_TOOL_STROKE=.008

def arm_inverse_dynamics(angles,velocity,acceleration,tip_force=(0.,0.,0.)):
    """Fixed-base rigid links, isotropic COM inertias, optional point payload.
    World-frame Newton-Euler propagation and virtual-work projection. SI units.
    tip_force is force applied BY the tip on the environment, not the reaction.
    """
    f=arm_fk(angles)
    if len(velocity)!=7 or len(acceleration)!=7 or len(tip_force)!=3 or not all(m.isfinite(v) for v in list(velocity)+list(acceleration)+list(tip_force)):raise ValueError('Некорректная динамика 7R')
    q=[1.,0.,0.,0.];w=[0.]*3;alpha=[0.]*3;v=[0.]*3;a=[0.]*3;axes=[];wrenches=[];kinetic=0.
    for i,(angle,axis,length,mass,inertia) in enumerate(zip(angles,ARM_AXES,ARM_OFFSETS,ARM_LINK_MASS,ARM_LINK_INERTIA)):
        axis=attitude_quaternion_rotate(q,axis);axes.append(axis)
        alpha=add(alpha,add(scale(axis,acceleration[i]),scale(cross(w,axis),velocity[i])));w=add(w,scale(axis,velocity[i]))
        local=ARM_AXES[i];h=m.radians(angle)/2;q=unit(attitude_quaternion_product(q,[m.cos(h)]+scale(local,m.sin(h))))
        r=attitude_quaternion_rotate(q,[length,0.,0.]);c=scale(r,.5)
        vc=add(v,cross(w,c));ac=add(a,add(cross(alpha,c),cross(w,cross(w,c))))
        center=add(f['points_m'][i],c);wrenches.append((center,scale(ac,mass),scale(alpha,inertia)))
        kinetic+=.5*(mass*dot(vc,vc)+inertia*dot(w,w))
        v=add(v,cross(w,r));a=add(a,add(cross(alpha,r),cross(w,cross(w,r))))
    kinetic+=.5*ARM_PAYLOAD_KG*dot(v,v)
    wrenches.append((f['tip_m'],add(scale(a,ARM_PAYLOAD_KG),tip_force),[0.]*3))
    inertial=[sum(dot(axes[i],add(cross(sub(c,f['points_m'][i]),force),moment)) for c,force,moment in wrenches[i:]) for i in range(7)]
    torque=add(inertial,scale(velocity,ARM_DAMPING));base_force=[sum(z[1][k] for z in wrenches) for k in range(3)]
    base_moment=[sum(add(cross(z[0],z[1]),z[2])[k] for z in wrenches) for k in range(3)]
    return {**f,'velocity_rad_s':list(velocity),'acceleration_rad_s2':list(acceleration),'joint_torque_nm':torque,'viscous_torque_nm':scale(velocity,ARM_DAMPING),'kinetic_j':kinetic,'kinetic_rate_w':dot(inertial,velocity)-dot(tip_force,v),'tip_velocity_m_s':v,'support_force_n':base_force,'support_moment_nm':base_moment}

def arm_mass_matrix(angles):
    cols=[arm_inverse_dynamics(angles,[0.]*7,[float(j==i) for j in range(7)])['joint_torque_nm'] for i in range(7)]
    return list(map(list,zip(*cols)))

def arm_forward_acceleration(angles,velocity,torque,tip_force=(0.,0.,0.)):
    """Solve M(q) qdd=tau-b(q,qd,F) with a positive-definite Cholesky factor.
    Instantaneous dynamics, not free-motion integration or flight controller.
    """
    if len(torque)!=7 or not all(m.isfinite(v) for v in torque):raise ValueError('Семь моментов обязательны')
    mat=arm_mass_matrix(angles);bias=arm_inverse_dynamics(angles,velocity,[0.]*7,tip_force)['joint_torque_nm'];rhs=sub(torque,bias)
    L=[[0.]*7 for _ in range(7)]
    for i in range(7):
        for j in range(i+1):
            v=mat[i][j]-sum(L[i][k]*L[j][k] for k in range(j))
            if i==j:
                if v<=0:raise ValueError('Матрица масс не положительно определена')
                L[i][j]=m.sqrt(v)
            else:L[i][j]=v/L[j][j]
    y=[0.]*7;out=[0.]*7
    for i in range(7):y[i]=(rhs[i]-sum(L[i][j]*y[j] for j in range(i)))/L[i][i]
    for i in range(6,-1,-1):out[i]=(y[i]-sum(L[j][i]*out[j] for j in range(i+1,7)))/L[i][i]
    return out

def engineering_motion(angles,target,elapsed,tool=False):
    """C2 rest-to-rest path; tool moves axially against a local test fixture.
    Unilateral elastic force plus engaged viscous loss (compressive force clamp).
    No impact or flight collision claim. All commanded cycles start/end unloaded.
    """
    u=max(0.,min(1.,elapsed/ARM_MOVE_S));delta=sub(target,angles)
    a=10*u**3-15*u**4+6*u**5;b=30*u*u*(1-u)**2/ARM_MOVE_S;c=60*u*(1-u)*(1-2*u)/ARM_MOVE_S**2
    q=add(angles,scale(delta,a));v=scale(delta,m.pi/180*b);acc=scale(delta,m.pi/180*c)
    # Smooth stroke with zero velocity at both endpoints. Contact spring is unilateral;
    # damping acts on compression only (no tensile force on withdrawal).
    stroke=R46_TOOL_STROKE*m.sin(m.pi*u)**2 if tool else 0.
    speed=R46_TOOL_STROKE*m.pi/ARM_MOVE_S*m.sin(2*m.pi*u) if tool else 0.
    depth=max(0.,stroke-R46_TOOL_GAP);depth_rate=speed if depth>0 else 0.
    force=R46_TOOL_K*depth+R46_TOOL_D*max(0.,depth_rate);elastic=.5*R46_TOOL_K*depth**2;elastic_rate=R46_TOOL_K*depth*depth_rate
    tip_force=attitude_quaternion_rotate(arm_fk(q)['quaternion'],[force,0.,0.]);d=arm_inverse_dynamics(q,v,acc,tip_force)
    shaft=dot(d['joint_torque_nm'],v)+force*speed
    # No regeneration: negative shaft work becomes heat; losses remain nonnegative.
    electrical=max(0.,shaft)/ARM_EFFICIENCY+10.*sum(abs(x)>1e-12 for x in v)+(5. if tool and 0<u<1 else 0.)
    return {**d,'tool_stroke_m':stroke,'contact_depth_m':depth,'contact_force_n':force,'elastic_j':elastic,'elastic_rate_w':elastic_rate,'tool_work_w':force*speed,'tool_dissipation_w':force*speed-elastic_rate,'electrical_w':electrical,'heat_w':electrical-d['kinetic_rate_w']-elastic_rate}

# R47: rotation of the mounting body is dynamic, translation of the mounting
# origin is constrained. All quantities SI; this is NOT the ISS mass model.
def arm_spatial_state(y, command, wheel, *, impulse_metric=False, material_kinematics=False):
    import numpy as np
    q=np.asarray(y[44:51]);v=np.asarray(y[51:58]);w=np.asarray(y[14:17]);h=np.asarray(y[17:20]);I=np.asarray(COUPLED_INERTIA,dtype=float)
    f=arm_fk(np.degrees(q).tolist());points=np.asarray(f['points_m']);axes=[];rot=[1.,0.,0.,0.]
    for qi,axis in zip(q,ARM_AXES):
        axes.append(np.asarray(attitude_quaternion_rotate(rot,axis)));rot=attitude_quaternion_product(rot,[m.cos(qi/2)]+scale(axis,m.sin(qi/2)))
    def skew(a):
        x,b,c=a;return np.array([[0,-c,b],[c,0,-x],[-b,x,0]])
    M=np.zeros((10,10));M[:3,:3]=np.diag(I);bias=np.zeros(10);bias[:3]=np.cross(w,I*w+h)
    H=I*w+h;K=0.;vel=np.r_[w,v];body_w=w.copy();alpha=np.zeros(3);pv=np.zeros(3);pa=np.zeros(3);records=[]
    def body(center,mass,inertia,Jv,Jw,vc,ac,om,al):
        nonlocal M,bias,H,K
        if np.ndim(inertia)==0:
            M+=mass*Jv.T@Jv+inertia*Jw.T@Jw
            bias+=Jv.T@(mass*ac)+Jw.T@(inertia*al)
            H+=np.cross(center,mass*vc)+inertia*om;K+=.5*(mass*(vc@vc)+inertia*(om@om))
        else:
            M+=mass*Jv.T@Jv+Jw.T@inertia@Jw
            bias+=Jv.T@(mass*ac)+Jw.T@(inertia@al+np.cross(om,inertia@om))
            H+=np.cross(center,mass*vc)+inertia@om;K+=.5*(mass*(vc@vc)+om@inertia@om)
        records.append((mass,inertia,Jv,Jw,vc,ac,om,al,center))
    def jac(center,n):
        Jv=np.zeros((3,10));Jw=np.zeros((3,10));Jv[:,:3]=-skew(center);Jw[:,:3]=np.eye(3)
        for j in range(n):Jv[:,3+j]=np.cross(axes[j],center-points[j]);Jw[:,3+j]=axes[j]
        return Jv,Jw
    for i,(mass,inertia) in enumerate(zip(ARM_LINK_MASS,ARM_LINK_INERTIA)):
        axis=axes[i];alpha=alpha+np.cross(body_w,axis)*v[i];body_w=body_w+axis*v[i];r=points[i+1]-points[i];c=r/2
        vc=pv+np.cross(body_w,c);ac=pa+np.cross(alpha,c)+np.cross(body_w,np.cross(body_w,c));center=points[i]+c
        jv,jw=jac(center,i+1);body(center,mass,inertia,jv,jw,vc,ac,body_w,alpha)
        pv=pv+np.cross(body_w,r);pa=pa+np.cross(alpha,r)+np.cross(body_w,np.cross(body_w,r))
    jv,jw=jac(points[-1],7);body(points[-1],ARM_PAYLOAD_KG,0.,jv,jw,pv,pa,body_w,alpha)
    # R50: rigidly attached bodies in the tool's material frame. Their COM and
    # full anisotropic inertias enter the SAME mass, bias and power computation.
    attached=command.get('attached',[]);tool_R=np.column_stack([attitude_quaternion_rotate(f['quaternion'],np.eye(3)[i].tolist()) for i in range(3)]) if attached else None
    attached_geometry=[]
    for cargo in attached:
        frame=cargo.get('frame','tool');mass=float(cargo['mass']);local=np.asarray(cargo['center_tool_m'] if frame=='tool' else cargo['center_base_m'],float);tensor=np.asarray(cargo['inertia_tool'] if frame=='tool' else cargo['inertia_base'],float)
        if not (frame in ('tool','base') and np.isfinite(mass) and mass>0 and local.shape==(3,) and np.isfinite(local).all() and tensor.shape==(3,3) and np.isfinite(tensor).all() and np.allclose(tensor,tensor.T,atol=1e-10,rtol=0) and np.linalg.eigvalsh(tensor)[0]>0):raise ValueError('Invalid attached body')
        if frame=='tool':
            offset=tool_R@local;center=points[-1]+offset;inertia=tool_R@tensor@tool_R.T
            cjv,cjw=jac(center,7);cv=pv+np.cross(body_w,offset);ca=pa+np.cross(alpha,offset)+np.cross(body_w,np.cross(body_w,offset));om=body_w;al=alpha
        else:
            # R73 body fixed to mounting base, not to the seven-joint tool.
            center=local;inertia=tensor;cjv,cjw=jac(center,0);cv=np.cross(w,center);ca=np.cross(w,cv);om=w;al=np.zeros(3)
        body(center,mass,inertia,cjv,cjw,cv,ca,om,al)
        attached_geometry.append({'mass':mass,'center_m':center.tolist(),'inertia':inertia.tolist(),'linear_jacobian':np.c_[np.eye(3),cjv].tolist(),'angular_jacobian':np.c_[np.zeros((3,3)),cjw].tolist(),**({'frame':'base','ship':cargo.get('ship'),**({'ship_axes_base':cargo['ship_axes_base']} if 'ship_axes_base' in cargo else {})} if frame=='base' else {})})
    # R48: exact elimination of translational velocity in the constant-mass
    # local COM frame. Orbit states are COM states in this opt-in mode; common
    # external acceleration acts at the COM. No distributed drag/gradient model.
    free=command.get('free_cm',False)
    if type(free) is not bool:raise ValueError('free_cm must be boolean')
    mass_base=float(COUPLED_PARAMETERS['mass'])-sum(ARM_LINK_MASS)-ARM_PAYLOAD_KG;mass_total=float(COUPLED_PARAMETERS['mass'])+sum(float(c['mass']) for c in attached)
    if mass_base<=0:raise ValueError('Base mass must be positive')
    first=sum((mass*center for mass,_,_,_,_,_,_,_,center in records),np.zeros(3))
    P=sum((mass*vc for mass,_,_,_,vc,_,_,_,_ in records),np.zeros(3))
    Jp=sum((mass*Jv for mass,_,Jv,_,_,_,_,_,_ in records),np.zeros((3,10)))
    Pd0=sum((mass*ac for mass,_,_,_,_,ac,_,_,_ in records),np.zeros(3))
    cm=first/mass_total;recoil=-P/mass_total
    if impulse_metric:
        # Frozen full 13-speed metric; wheel momentum is unchanged across an impulse.
        full=np.block([[mass_total*np.eye(3),Jp],[Jp.T,M]])
        out={'mass':full,'tip':points[-1],'tip_linear':np.c_[np.eye(3),jv],
                'tip_angular':np.c_[np.zeros((3,3)),jw], 'mass_total':mass_total,'center_of_mass_m':cm,'attached_geometry':attached_geometry}
        if material_kinematics:
            # Exact body-coordinate time derivative from the SAME link records.
            # v and w already contain the joint and mounting angular velocities.
            axis_rates=[];point_rates=[];omega=np.zeros(3)
            for i,axis in enumerate(axes):
                axis_rates.append(np.cross(omega,axis));omega=omega+axis*v[i]
                point_rates.append(sum((np.cross(axes[j],points[i]-points[j])*v[j] for j in range(i)),np.zeros(3)))
            mdot=np.zeros_like(full)
            for mass,inertia,Jv,Jw,vc,ac,om,al,center in records:
                cd=vc-np.cross(w,center);J=np.c_[np.eye(3),Jv];W=np.c_[np.zeros((3,3)),Jw];Jd=np.zeros_like(J);Wd=np.zeros_like(W);Jd[:,3:6]=-skew(cd)
                for j,axis in enumerate(axes):
                    if np.linalg.norm(Jw[:,3+j])>.5:
                        Jd[:,6+j]=np.cross(axis_rates[j],center-points[j])+np.cross(axis,cd-point_rates[j]);Wd[:,6+j]=axis_rates[j]
                mdot+=mass*(Jd.T@J+J.T@Jd)
                if np.ndim(inertia)==0:mdot+=inertia*(Wd.T@W+W.T@Wd)
                else:
                    spin=skew(om-w);Id=spin@inertia-inertia@spin;mdot+=Wd.T@inertia@W+W.T@Id@W+W.T@inertia@Wd
            out.update({'metric_rate':mdot,'relative_bias':bias,'relative_linear_acceleration_sum':Pd0,'linear_jacobian_sum':Jp})
        return out
    if free:
        M-=Jp.T@Jp/mass_total;bias-=Jp.T@Pd0/mass_total
        H-=np.cross(cm,P);K-=float(P@P)/(2*mass_total)
    # Plane rigidly attached to the mounting frame: internal action/reaction.
    # Relative tip velocity is the joint-only Jacobian. No contact torque on
    # the combined base+arm; the fixture absorbs the opposite wrench.
    n=np.asarray(command['normal']);J=jv[:,3:];speed=float(n@J@v);depth=max(0.,float(n@points[-1])-command['plane_m']) if command['contact'] else 0.
    k=R46_TOOL_K;d=R46_TOOL_D;dr=speed if depth>0 else 0.;force=k*depth+d*max(0.,dr)
    if force>100.:raise ValueError('Контакт: превышение учебного предела 100 Н; состояние не принято')
    elastic=.5*k*depth**2;er=k*depth*dr;work=force*speed
    target=np.asarray(command['target_rad']);effective=M[3:,3:]-M[3:,:3]@np.linalg.solve(M[:3,:3],M[:3,3:]);tau=np.clip(effective@(4*(target-q)-4*v),-15000.,15000.)
    drive=tau-ARM_DAMPING*v;ext=np.array([wheel['external_'+a] for a in 'xyz']);wt=np.array([wheel['tau_'+a] for a in 'xyz']);rhs=np.r_[wt+ext,drive-J.T@(n*force)]
    contact=command.get('external_contact');contact_power=0.;contact_torque=np.zeros(3)
    if contact is not None:
        if not free:raise ValueError('Contact requires free COM')
        force_body=np.asarray(contact['force_body'],float);point=np.asarray(contact['point_body'],float)
        jac=np.c_[-skew(point),np.zeros((3,7))]-Jp/mass_total
        generalized=jac.T@force_body;rhs+=generalized;contact_power=float(generalized@vel);contact_torque=generalized[:3]
    acc=np.linalg.solve(M,rhs-bias);kd=sum(float(mass*vc@(ac+jv@acc)+(inertia*om if np.ndim(inertia)==0 else inertia@om)@(al+jw@acc)) for mass,inertia,jv,jw,vc,ac,om,al,_ in records)
    if free:kd-=float(P@(Pd0+Jp@acc))/mass_total
    correction=kd+float((I*w)@acc[:3]-w@(wt+ext))-contact_power;shaft=float(tau@v);electric=float(max(0.,shaft)/ARM_EFFICIENCY+10.*sum(min(1.,abs(x)/.001) for x in v))
    # Base-fixed ship belongs to the base subsystem, not the moving arm.
    docked=[c for c in attached_geometry if c.get('frame')=='base'];docked_mass=sum(c['mass'] for c in docked)
    baseP=mass_base*recoil;baseH=I*w+(np.cross(-cm,baseP) if free else 0)
    for c in docked:
        center=np.asarray(c['center_m']);inertia=np.asarray(c['inertia']);pc=c['mass']*(recoil+np.cross(w,center));baseP=baseP+pc;baseH=baseH+np.cross(center-cm if free else center,pc)+inertia@w

    # The complete internal mechanical-power ledger includes base correction.
    return {**f,'velocity_rad_s':v.tolist(),'acceleration_rad_s2':acc[3:].tolist(),'base_acceleration_rad_s2':acc[:3].tolist(),'joint_torque_nm':tau.tolist(),'viscous_torque_nm':(ARM_DAMPING*v).tolist(),'kinetic_j':float(K),'kinetic_rate_w':kd,'base_energy_correction_w':correction-kd,'elastic_j':elastic,'elastic_rate_w':er,'tool_stroke_m':depth,'contact_depth_m':depth,'contact_force_n':force,'tool_work_w':work,'tool_dissipation_w':work-er,'electrical_w':electric,'heat_w':electric-correction-er,'support_moment_nm':(I*acc[:3]-wt-ext+np.cross(w,I*w+h)).tolist(),'support_force_n':None,'free_cm':free,'attached_count':len(attached),'attached_mass_kg':sum(float(c['mass']) for c in attached),'attached_geometry':attached_geometry,'base_mass_kg':mass_base,'base_offset_from_com_m':(-cm).tolist() if free else [0.]*3,'base_velocity_from_com_m_s':recoil.tolist() if free else [0.]*3,'base_recoil_acceleration_m_s2':(-(Pd0+Jp@acc)/mass_total).tolist() if free else [0.]*3,'base_linear_momentum_kg_m_s':baseP.tolist() if free else None,'arm_linear_momentum_kg_m_s':(P+mass_total*recoil-baseP).tolist() if free else None,'mass_matrix_si':M.tolist(),'body_momentum_nms':H.tolist(),'body_base_momentum_nms':baseH.tolist(),'body_arm_momentum_nms':(H-h-baseH).tolist(),'docked_mass_kg':docked_mass,'tool_attached_mass_kg':sum(float(c['mass']) for c in attached)-docked_mass,'composite_mass_kg':mass_total,'mass_min_eigenvalue':float(np.linalg.eigvalsh(M)[0]),'state_rates':np.r_[v,acc[3:]].tolist(), 'external_contact_power_w':contact_power,'external_contact_torque_body_nm':contact_torque.tolist()}

def _contact_impulse_projection(metric, jacobian, velocity):
    """Shared frozen contact operator for one or many independent rows."""
    import numpy as np
    response=np.linalg.solve(metric,jacobian.T)
    W=jacobian@response
    return response,W,jacobian@velocity

# R49: local event operator, using the SAME R48 full inertial metric.
# Coordinates are frozen during impact. All vectors expressed in the common
# instantaneous mounting-frame axes (inertial for the duration of the event).
def arm_capture_event(angles, arm_velocity, cargo_velocity, cargo_spin, cargo_mass,
                      cargo_inertia, cargo_contact_offset, normal, *,
                      friction=0., restitution=0., latch=False, attached=None):
    """One coincident-point impact or perfectly inelastic 6-velocity lock.
    No approach propagation, geometry search, sustained weld or SIM/REAL mutation.
    Existing attached ARM_PAYLOAD_KG is retained; cargo is an additional body.
    """
    import numpy as np
    def vector(v,n):
        a=np.asarray(v,dtype=float)
        if a.shape!=(n,) or not np.isfinite(a).all():raise ValueError('invalid finite vector')
        return a
    q=vector(angles,7);av=vector(arm_velocity,13);cv=vector(cargo_velocity,3);cw=vector(cargo_spin,3)
    r=vector(cargo_contact_offset,3);n=vector(normal,3)
    if np.linalg.norm(n)<1e-12:raise ValueError('zero contact normal')
    n=n/np.linalg.norm(n);I=np.asarray(cargo_inertia,dtype=float)
    if not (np.isfinite(cargo_mass) and cargo_mass>0 and I.shape==(3,3) and np.isfinite(I).all() and np.allclose(I,I.T,rtol=0,atol=1e-12) and np.linalg.eigvalsh(I)[0]>0):raise ValueError('invalid cargo inertia/mass')
    if not (np.isfinite(friction) and friction>=0 and np.isfinite(restitution) and 0<=restitution<=1 and type(latch) is bool):raise ValueError('invalid impact parameters')
    y=[0.]*58;y[44:51]=np.radians(q).tolist()
    model=arm_spatial_state(y,{'attached':attached or []}, {},impulse_metric=True)
    A=model['mass'];tip=model['tip'];center=tip-r
    def skew(x):
        a,b,c=x;return np.array([[0,-c,b],[c,0,-a],[-b,a,0]])
    D=np.zeros((19,19));D[:13,:13]=A;D[13:16,13:16]=cargo_mass*np.eye(3);D[16:,16:]=I
    G=np.c_[-model['tip_linear'],np.eye(3),-skew(r)]
    if latch:G=np.r_[G,np.c_[-model['tip_angular'],np.zeros((3,3)),np.eye(3)]]
    v=np.r_[av,cv,cw];B,W,u=_contact_impulse_projection(D,G,v)
    if latch:
        # Perfectly inelastic bilateral velocity projection at pre-aligned pose.
        # No restitution/friction law or latch acquisition policy claimed.
        if restitution!=0:raise ValueError('latch is perfectly inelastic')
        j=np.linalg.solve(W,-u);kind='bilateral_velocity_lock'
    elif n@u>=0:
        j=np.zeros(3);kind='separating'
    else:
        # Normal restitution equality. Start with frictionless impulse, then
        # minimize kinetic energy along its feasible affine tangent direction.
        # This is a bounded dissipative friction surrogate, not exact Coulomb sliding.
        row=n@W;target=-(1+restitution)*float(n@u);j0=n*target/float(row@n)
        j=j0;kind='normal_impact'
        if friction>0:
            # Nullspace of the normal restitution row, independent of global axes.
            _,_,vh=np.linalg.svd(row.reshape(1,3));Z=vh[1:].T
            d=-Z@np.linalg.solve(Z.T@W@Z,Z.T@(u+W@j0))
            def feasible(a):
                z=j0+a*d;jn=float(n@z);return jn>=0 and np.linalg.norm(z-jn*n)<=friction*jn
            if feasible(1.):j=j0+d
            else:
                lo,hi=0.,1.
                for _ in range(60):
                    mid=(lo+hi)/2
                    if feasible(mid):lo=mid
                    else:hi=mid
                j=j0+lo*d
            kind='bounded_dissipative_friction'
    post=v+B@j;up=G@post
    def balance(z):
        p=A@z[:13];pc=cargo_mass*z[13:16]
        return p[:3]+pc,p[3:6]+np.cross(center,pc)+I@z[16:],float(.5*z@D@z)
    p0,h0,k0=balance(v);p1,h1,k1=balance(post)
    return {'mode':kind,'pre_velocity':v.tolist(),'post_velocity':post.tolist(),'relative_pre':u.tolist(),'relative_post':up.tolist(),
            'impulse':j.tolist(),'effective_inverse_mass':W.tolist(),'mass_metric':D.tolist(),'contact_jacobian':G.tolist(),
            'contact_point_m':tip.tolist(),'cargo_center_m':center.tolist(),'linear_momentum_before':p0.tolist(),'linear_momentum_after':p1.tolist(),
            'angular_momentum_before':h0.tolist(),'angular_momentum_after':h1.tolist(),'kinetic_before_j':k0,'kinetic_after_j':k1,
            'dissipated_j':k0-k1,'impulse_work_j':float(j@u+.5*j@W@j),'normal':n.tolist(),
            'scope':'Instantaneous event at coincident point; additional free rigid cargo; no sustained latch, geometry or resource-ledger integration. Teaching inertias.'}


def arm_capture_network(angles, arm_velocity, cargos, *, attached=None):
    """Simultaneous ideal velocity lock of an arbitrary finite number of cargo
    bodies at distinct points of one rigid tool. No collision/pose acquisition
    model and no sustained weld. The caller supplies pre-aligned contact geometry.
    Uses the same R48 full mass metric and R49 contact operator as a single event.
    Cargo velocities and inertias in instantaneous mounting-frame axes.
    """
    import numpy as np
    def vec(x,n):
        x=np.asarray(x,float)
        if x.shape!=(n,) or not np.isfinite(x).all():raise ValueError('invalid finite vector')
        return x
    def skew(x):
        a,b,c=x;return np.array([[0,-c,b],[c,0,-a],[-b,a,0]])
    if not isinstance(cargos,(list,tuple)) or not cargos:raise ValueError('finite nonempty cargo network required')
    q=vec(angles,7);av=vec(arm_velocity,13);y=[0.]*58;y[44:51]=np.radians(q).tolist();model=arm_spatial_state(y,{'attached':attached or []}, {},impulse_metric=True)
    N=len(cargos);D=np.zeros((13+6*N,13+6*N));D[:13,:13]=model['mass'];G=np.zeros((6*N,13+6*N));v=np.zeros(13+6*N);v[:13]=av;geometry=[]
    for i,c in enumerate(cargos):
        mass=float(c['mass']);I=np.asarray(c['inertia'],float);r=vec(c['offset'],3);tool=vec(c['tool_offset'],3)
        if not (np.isfinite(mass) and mass>0 and I.shape==(3,3) and np.isfinite(I).all() and np.allclose(I,I.T,rtol=0,atol=1e-12)):raise ValueError('invalid cargo mass/inertia')
        eig=np.linalg.eigvalsh(I)
        if eig[0]<=0 or eig[-1]>eig[0]+eig[1]+1e-12*eig[-1]:raise ValueError('nonphysical rigid inertia')
        k=13+6*i;h=6*i;frame=c.get('frame','tool')
        if frame=='base':
            point=tool;Jv=np.c_[np.eye(3),-skew(point),np.zeros((3,7))];Jw=np.c_[np.zeros((3,3)),np.eye(3),np.zeros((3,7))]
        elif frame=='tool':
            point=model['tip']+tool;Jv=model['tip_linear']-skew(tool)@model['tip_angular'];Jw=model['tip_angular']
        else:raise ValueError('Unknown attachment frame')
        center=point-r
        D[k:k+3,k:k+3]=mass*np.eye(3);D[k+3:k+6,k+3:k+6]=I;v[k:k+3]=vec(c['velocity'],3);v[k+3:k+6]=vec(c['spin'],3)
        G[h:h+3,:13]=-Jv;G[h:h+3,k:k+3]=np.eye(3);G[h:h+3,k+3:k+6]=-skew(r)
        G[h+3:h+6,:13]=-Jw;G[h+3:h+6,k+3:k+6]=np.eye(3)
        geometry.append({'point':point.tolist(),'center':center.tolist(),'mass':mass,'inertia':I.tolist(),**({'frame':'base','ship':c.get('ship')} if frame=='base' else {})})
    B,W,u=_contact_impulse_projection(D,G,v);j=np.linalg.solve(W,-u);post=v+B@j
    def balance(x):
        p=D[:13,:13]@x[:13];P=[p[:3]];H=[p[3:6]]
        for i,c in enumerate(geometry):
            k=13+6*i;pc=c['mass']*x[k:k+3];P.append(pc);H.append(np.cross(c['center'],pc)+np.asarray(c['inertia'])@x[k+3:k+6])
        return np.asarray(P),np.asarray(H),float(.5*x@D@x)
    P0,H0,K0=balance(v);P1,H1,K1=balance(post)
    return {'mode':'simultaneous_ideal_velocity_lock','body_count':N+1,'constraint_count':6*N,'mass_metric':D.tolist(),'contact_jacobian':G.tolist(),'effective_inverse_mass':W.tolist(),'pre_velocity':v.tolist(),'post_velocity':post.tolist(),'relative_pre':u.tolist(),'relative_post':(G@post).tolist(),'impulse':j.tolist(),'geometry':geometry,'linear_parts_before':P0.tolist(),'linear_parts_after':P1.tolist(),'angular_parts_before':H0.tolist(),'angular_parts_after':H1.tolist(),'linear_momentum_before':P0.sum(axis=0).tolist(),'linear_momentum_after':P1.sum(axis=0).tolist(),'angular_momentum_before':H0.sum(axis=0).tolist(),'angular_momentum_after':H1.sum(axis=0).tolist(),'kinetic_before_j':K0,'kinetic_after_j':K1,'dissipated_j':K0-K1,'impulse_work_j':float(j@u+.5*j@W@j),'scope':'Instantaneous simultaneous ideal bilateral lock, frozen pose; arbitrary finite number of supplied contact rows. No collision detection, friction network or persistent attachment.'}


def arm_topology_transition(state,environment,attached,cargos=None,*,release=False,release_frame='tool'):
    """R50 zero-duration ideal weld/unweld in the old COM translating frame.
    The orbital state tracks the current composite COM. Capture starts at a
    supplied coincident pose. Release returns free body initial data; outside
    bodies are not integrated by this session. Mechanical energy is tracked
    relative to the composite COM, with explicit open-system flux at the event.
    """
    import numpy as np
    y=list(state);q=np.degrees(y[44:51]).tolist();old=arm_spatial_state(y,{'attached':attached},{},impulse_metric=True)
    A=old['mass'];z=np.r_[y[14:17],y[51:58]];v=np.r_[-A[:3,3:]@z/old['mass_total'],z]
    Rtool=np.column_stack([attitude_quaternion_rotate(arm_fk(q)['quaternion'],np.eye(3)[i].tolist()) for i in range(3)])
    def world(vec):return np.asarray(environment['attitude_basis']).T@np.asarray(attitude_quaternion_rotate(y[10:14],np.asarray(vec).tolist()))
    def local(vec):return np.asarray(attitude_quaternion_rotate(y[10:14],np.asarray(vec).tolist()))
    Kold=float(.5*v@A@v);Hold=(A@v)[3:6];released=[];Kreleased=0.;Hreleased=np.zeros(3);Preleased=np.zeros(3)
    if release:
        if release_frame not in ('tool','base') or not any(c.get('frame','tool')==release_frame for c in attached):raise ValueError('Нет закреплённых тел выбранного типа')
        new=[c for c in attached if c.get('frame','tool')!=release_frame];diss=0.;post=v.copy();event=None
        # All released bodies retain their instantaneous inertial pose/twist.
        for c in old['attached_geometry']:
            if c.get('frame','tool')!=release_frame:continue
            center=np.asarray(c['center_m']);cv=np.asarray(c['linear_jacobian'])@v;cw=np.asarray(c['angular_jacobian'])@v
            I=np.asarray(c['inertia']);pc=c['mass']*cv;Kreleased+=.5*float(cv@pc+cw@I@cw);Hreleased+=np.cross(center,pc)+I@cw;Preleased+=pc
            released.append({'mass':c['mass'],'position_km':(np.asarray(y[:3])+world(center-old['center_of_mass_m'])/1000).tolist(),'velocity_km_s':(np.asarray(y[3:6])+world(cv)/1000).tolist(),'spin_inertial_rad_s':world(cw).tolist(),'inertia_inertial_kg_m2':(np.column_stack([world(np.eye(3)[i]) for i in range(3)])@I@np.column_stack([world(np.eye(3)[i]) for i in range(3)]).T).tolist(),'tool_axes_inertial':np.column_stack([world(Rtool[:,i]) for i in range(3)]).tolist(),**({'frame':'base','ship':c.get('ship'),'body_axes_inertial':np.column_stack([world(np.eye(3)[i]) for i in range(3)]).tolist(),**({'ship_axes_base':c['ship_axes_base']} if 'ship_axes_base' in c else {})} if release_frame=='base' else {})})
    else:
        if not cargos:raise ValueError('Нет свободных грузов')
        event=arm_capture_network(q,v,cargos,attached=attached);post=np.asarray(event['post_velocity'][:13]);diss=float(event['dissipated_j'])
        if diss < -1e-8:raise ValueError('Negative capture dissipation')
        diss=max(0.,diss)
        new=list(attached)+[({'frame':'base','ship':c.get('ship'),'mass':c['mass'],'center_base_m':c['center'],'inertia_base':c['inertia']} if c.get('frame')=='base' else {'mass':c['mass'],'center_tool_m':(Rtool.T@(np.asarray(c['center'])-old['tip'])).tolist(),'inertia_tool':(Rtool.T@np.asarray(c['inertia'])@Rtool).tolist()}) for c in event['geometry']]
    model=arm_spatial_state(y,{'attached':new},{},impulse_metric=True);B=model['mass'];mass=model['mass_total'];cm=model['center_of_mass_m']
    P=(B@post)[:3];H=(B@post)[3:6]-np.cross(cm,P);K=float(.5*post@B@post-P@P/(2*mass))
    if not release:
        pp=np.asarray(event['linear_momentum_before']);hh=np.asarray(event['angular_momentum_before'])
        if np.max(np.abs(P-pp))>1e-8 or np.max(np.abs(H-(hh-np.cross(cm,pp))))>1e-7 or abs(K-(event['kinetic_after_j']-pp@pp/(2*mass)))>1e-8:raise ValueError('Несогласованный переход структуры')
        incoming=float(event['kinetic_before_j']-pp@pp/(2*mass)-Kold)
        hflux=hh-np.cross(cm,pp)-Hold
    else:
        # Flux of the retained subsystem after partition and COM rebase;
        # independent split check is performed by qualification.
        incoming=-Kreleased-float(P@P)/(2*mass);hflux=-Hreleased-np.cross(cm,P)
        if np.max(np.abs(P+Preleased))>1e-8 or np.max(np.abs(H-Hold-hflux))>1e-7 or abs(K-Kold-incoming)>1e-8:raise ValueError('Несогласованный раздел импульса и энергии')
    y[:3]=(np.asarray(y[:3])+world(cm-old['center_of_mass_m'])/1000).tolist();y[3:6]=(np.asarray(y[3:6])+world(P/mass)/1000).tolist()
    y[14:17]=post[3:6].tolist();y[51:58]=post[6:13].tolist()
    baseI=np.asarray(COUPLED_INERTIA,dtype=float);base_delta=float(.5*(post[3:6]@(baseI*post[3:6])-z[:3]@(baseI*z[:3])))
    y[40]+=K-Kold-base_delta;y[7]+=diss/float(COUPLED_PARAMETERS['heat_capacity']);y[9]+=incoming;y[32:35]=(np.asarray(y[32:35])+local(hflux)).tolist()
    return {'state':y,'attached':new,'released':released,'event':{'kind':'release' if release else 'capture','mass_before_kg':old['mass_total'],'mass_after_kg':mass,'kinetic_before_j':Kold,'kinetic_after_j':K,'heat_j':diss,'boundary_energy_j':incoming,'boundary_angular_momentum_local_nms':local(hflux).tolist(),'com_shift_m':(cm-old['center_of_mass_m']).tolist(),'com_velocity_change_m_s':(P/mass).tolist(),'energy_event_residual_j':K-Kold+diss-incoming,'impulse':event,'pre_com_kinetic_j':Kold,'post_com_kinetic_j':K,'post_total_relative_kinetic_j':float(.5*post@B@post),'post_relative_momentum':P.tolist()}}

# Existing browser teaching ship mass and principal inertias. Port in this
# separate 64D bench is explicitly supplied in body axes, not registered GLB.
R73_SHIPS={'soyuz':(7200.,(32000.,32000.,8500.)),'progress':(7300.,(34000.,34000.,9000.))}
def station_ship_transition(state,environment,attached,ship=None,*,release=False,port=None,offset=None,relative_velocity=None,relative_spin=None):
    """Pre-aligned ideal bilateral docking/undocking experiment. The incoming
    ship has independent translational and angular velocity. No approach,
    SSVP hooks, soft capture, structural loads or flight-command qualification.
    offset is contact minus ship COM, all vectors in station body axes (SI).
    """
    import numpy as np
    if release:return arm_topology_transition(state,environment,attached,release=True,release_frame='base')
    if ship not in R73_SHIPS or any(c.get('frame')=='base' for c in attached):raise ValueError('R73: unknown ship or occupied teaching port')
    def vec(x,limit):
        if not isinstance(x,(list,tuple)) or len(x)!=3 or any(type(a) not in (float,int) or not m.isfinite(a) for a in x) or norm(x)>limit:raise ValueError('R73: invalid teaching vector')
        return np.asarray(x,float)
    point=vec(port,100.);r=vec(offset,10.);dv=vec(relative_velocity,.10);dw=vec(relative_spin,.035)
    mass,I=R73_SHIPS[ship];A=arm_spatial_state(state,{'attached':attached},{},impulse_metric=True);z=np.r_[state[14:17],state[51:58]];v=-A['mass'][:3,3:]@z/A['mass_total'];w=z[:3]
    # Relative translational velocity is at the coincident docking point.
    spin=w+dw;cv=v+np.cross(w,point)+dv-np.cross(spin,r)
    cargo={'frame':'base','ship':ship,'mass':mass,'inertia':np.diag(I),'offset':r,'tool_offset':point,'velocity':cv,'spin':spin}
    change=arm_topology_transition(state,environment,attached,[cargo]);ev=change['event']['impulse'];j=np.asarray(ev['impulse']);change['event'].update(kind='ship_ideal_lock',ship=ship,port_body_m=point.tolist(),relative_velocity_m_s=dv.tolist(),relative_spin_rad_s=dw.tolist(),constraint_residual=float(np.max(np.abs(ev['relative_post']))),ship_contact_impulse_ns=j[:3].tolist(),station_contact_impulse_ns=(-j[:3]).tolist(),station_angular_impulse_about_mount_nms=(-np.cross(point,j[:3])-j[3:]).tolist(),linear_balance_residual_ns=float(np.max(np.abs(np.asarray(ev['linear_momentum_after'])-ev['linear_momentum_before']))),angular_balance_residual_nms=float(np.max(np.abs(np.asarray(ev['angular_momentum_after'])-ev['angular_momentum_before']))))
    return change

# R74: frictionless point/plane contact with one independent rigid spacecraft.
# Geometry and material constants are teaching premises, not SSVP parameters.
# The same RK4 stages integrate station and ship. Ship attitude is in the
# station's fixed inertial attitude_basis (NOT its rotating body axes).
R74_CONTACT_K=R46_TOOL_K
R74_CONTACT_D=R46_TOOL_D
R74_PORT_RADIUS=.10
R74_MAX_DEPTH=.05
# Same contact spring; a captured local axial guide can transmit tension.
# Teaching latch only, no SSVP hooks, actuator geometry or seal.
SHIP_LATCH_MAX_GAP=.02
SHIP_LATCH_MAX_LATERAL=.005
SHIP_LATCH_CAPTURE_DEPTH=.005
SHIP_LATCH_MAX_FORCE=500.

def ship_latch_admissible(report):
    return (0.<report['depth_m']<=SHIP_LATCH_CAPTURE_DEPTH and
            report['closing_m_s']>=0. and report['relative_speed_m_s']<=.01 and
            report['lateral_m']<=.001 and report['attitude_error_deg']<=.05 and
            report['spin_error_rad_s']<=.001)

def ship_latch_engage(y,env,cmd,ship):
    if ship.get('latch'):raise ValueError('Soft capture already engaged')
    _,_,o=ship_contact_rates(y,ship['state'],env,cmd,ship)
    if not ship_latch_admissible(o):raise ValueError('Soft capture requires actual shallow compression and compatible pose/twist')
    a=arm_spatial_state(y,{'attached':cmd['attached']},{},impulse_metric=True)['mass_total']
    b=o['ship_mass_kg'];reduced=a*b/(a+b)
    # Reference axial damping based on reduced translation mass, not critical
    # damping of the full coupled 7R system. Same spring energy at engagement.
    return {**ship,'latch':{'damping_ns_m':float(2*m.sqrt(R74_CONTACT_K*reduced)),
                           'engagement_gap_m':o['gap_m']}}


def ship_body_rotation(q,env):
    import numpy as np
    return np.asarray(env['attitude_basis']).T@np.column_stack([attitude_quaternion_rotate(unit(list(q)),np.eye(3)[i].tolist()) for i in range(3)])

def ship_free_initial(y,env,attached,ship,port,offset,relative_velocity,relative_spin,gap):
    import numpy as np
    if ship not in R73_SHIPS or any(c.get('frame')=='base' for c in attached):raise ValueError('Port occupied or unknown ship')
    def vector(v,limit):
        if not isinstance(v,(list,tuple)) or len(v)!=3 or any(type(a) not in (int,float) or not m.isfinite(a) for a in v) or norm(v)>limit:raise ValueError('Invalid ship vector')
        return np.asarray(v,float)
    p=vector(port,100.);r=vector(offset,10.);dv=vector(relative_velocity,.10);dw=vector(relative_spin,.035)
    if norm(r)<.1 or type(gap) not in (int,float) or not .00001<=gap<=10:raise ValueError('Invalid port offset or gap')
    n=-r/norm(r);R=ship_body_rotation(y[10:14],env);A=arm_spatial_state(y,{'attached':attached},{},impulse_metric=True)
    z=np.r_[y[14:17],y[51:58]];v=-A['mass'][:3,3:]@z/A['mass_total'];w=z[:3];spin=w+dw
    center=p+n*gap-r;cv=v+np.cross(w,p+n*gap)+dv-np.cross(spin,r)
    data=np.r_[np.asarray(y[:3])+R@(center-A['center_of_mass_m'])/1000.,np.asarray(y[3:6])+R@cv/1000.,y[10:14],spin,0.]
    return {'ship':ship,'port':p.tolist(),'offset':r.tolist(),'normal':n.tolist(),'state':data.tolist()}

# R75: authoritative virtual DPO banks from the historical teaching allocator.
# Old cockpit axes (right, up, axial) map to common body (axial, right, up).
SHIP_DPO_ISP=285.
SHIP_DPO_RESERVE=350.
def ship_dpo_catalog():
    def axis(i,v):return [v if j==i else 0. for j in range(3)]
    def common(v):return [v[2],v[0],v[1]]
    return [{'id':f'{kind}{i+1}{"P" if sign>0 else "N"}{"B" if side>0 else "A"}',
             'type':kind,'axis':i,'sign':sign,'r':common(axis((i+1)%3,side*1.5)),
             'direction':common(axis(i,sign) if kind=='F' else axis((i+2)%3,sign*side)), 'max':400.}
            for kind in ('F','M') for i in range(3) for sign in (-1,1) for side in (-1,1)]

def ship_dpo_allocate(ship,axes,failed,duration):
    if not isinstance(axes,list) or len(axes)!=6 or any(type(v) not in (int,float) or not m.isfinite(v) or abs(v)>1 for v in axes):raise ValueError('DPO: six finite axes in [-1,1]')
    catalog=ship_dpo_catalog();ids={j['id'] for j in catalog}
    if not isinstance(failed,list) or any(not isinstance(v,str) or v not in ids for v in failed) or len(set(failed))!=len(failed):raise ValueError('DPO: invalid failed bank')
    if type(duration) not in (int,float) or not m.isfinite(duration) or not .25<=duration<=5:raise ValueError('DPO: pulse duration .25..5 s')
    mass,I=R73_SHIPS[ship['ship']];used=ship['state'][14] if len(ship['state'])==15 else 0.;mass-=used
    # Same manual acceleration/moment limits as the old cockpit, no manufacturer claim.
    a=axes[:3];r=axes[3:];a=scale(a,1/max(1.,norm(a)));r=scale(r,1/max(1.,norm(r)))
    F=[mass*.025*a[1],mass*.025*a[2],mass*.025*a[0]]
    M=[I[1]*.012*r[1],I[2]*.012*r[0],I[0]*.012*r[2]];M=scale(M,min(1.,1100./max(1e-30,norm(M))))
    rows=[];force=[0.,0.,0.];moment=[0.,0.,0.]
    for j in catalog:
        off=any(k['id'] in failed and (k['type'],k['axis'],k['sign'])==(j['type'],j['axis'],j['sign']) for k in catalog)
        demand=(F if j['type']=='F' else M)[j['axis']]
        thrust=0. if off else min(j['max'],max(0.,j['sign']*demand/(2. if j['type']=='F' else 3.)))
        rows.append({'id':j['id'],'thrust_n':thrust,'failed':j['id'] in failed,'pair_off':off})
        f=scale(j['direction'],thrust);force=add(force,f);moment=add(moment,cross(j['r'],f))
    flow=sum(j['thrust_n'] for j in rows)/(SHIP_DPO_ISP*9.80665)
    factor=min(1.,max(0.,SHIP_DPO_RESERVE-used)/(flow*duration)) if flow else 1.
    for j in rows:j['thrust_n']*=factor
    return {'jets':rows,'force_body_n':scale(force,factor),'moment_body_nm':scale(moment,factor),'flow_kg_s':flow*factor,'duration_s':duration,'axes':list(axes),'failed':list(failed)}

def ship_contact_rates(y,k,env,cmd,ship):
    import numpy as np
    k=np.asarray(k,float);mass,principal=R73_SHIPS[ship['ship']];I=np.asarray(principal,float)
    used=float(k[14]) if len(k)==15 else 0.
    if not -1e-9<=used<=SHIP_DPO_RESERVE+1e-8:raise ValueError('DPO fuel domain')
    mass-=used
    dpo=ship.get('pulse');thrust=np.asarray(dpo['force_body_n']) if dpo else np.zeros(3);moment=np.asarray(dpo['moment_body_nm']) if dpo else np.zeros(3);flow=dpo['flow_kg_s'] if dpo else 0.
    R=ship_body_rotation(y[10:14],env);Q=ship_body_rotation(k[6:10],env)
    A=arm_spatial_state(y,{'attached':cmd['attached']},{},impulse_metric=True);z=np.r_[y[14:17],y[51:58]];w=z[:3];recoil=-A['mass'][:3,3:]@z/A['mass_total'];cm=A['center_of_mass_m']
    p=np.asarray(ship['port']);r=np.asarray(ship['offset']);n=R@np.asarray(ship['normal']);rworld=Q@r
    # Relative subtraction before adding metre offsets avoids large-position cancellation.
    delta=(k[:3]-np.asarray(y[:3]))*1000.+rworld-R@(p-cm)
    gap=float(n@delta);lateral=delta-gap*n;lat=float(np.linalg.norm(lateral));point=p+R.T@lateral
    # station contact point is the orthogonal projection on its port plane.
    vs=R@(recoil+np.cross(w,point));vk=Q@np.cross(k[10:13],r)
    relative=(k[3:6]-np.asarray(y[3:6]))*1000.+vk-vs
    speed=float(relative@n);depth=max(0.,-gap)
    if depth>R74_MAX_DEPTH or (depth>0 and lat>R74_PORT_RADIUS):raise ValueError('Outside qualified point-plane contact domain')
    compression=max(0.,-speed) if depth>0 else 0.
    # Compression-only damping; no adhesive force or loss at separation.
    force=R74_CONTACT_K*depth+R74_CONTACT_D*compression if depth>0 else 0.
    heat=R74_CONTACT_D*compression**2;elastic=.5*R74_CONTACT_K*depth**2
    spring_rate=R74_CONTACT_K*depth*(-speed if depth>0 else 0.)
    latch=ship.get('latch')
    if latch:
        d=latch['damping_ns_m']
        if not (0.<d<1e6 and abs(gap)<=SHIP_LATCH_MAX_GAP and lat<=SHIP_LATCH_MAX_LATERAL):raise ValueError('Soft capture outside axial guide domain')
        # Positive force repels, negative force retains. Continuous stored
        # energy across engagement (requires existing compression).
        force=-R74_CONTACT_K*gap-d*speed;heat=d*speed**2
        if abs(force)>SHIP_LATCH_MAX_FORCE:raise ValueError('Soft capture load exceeds teaching envelope')
        elastic=.5*R74_CONTACT_K*gap**2;spring_rate=R74_CONTACT_K*gap*speed
    F=force*n
    tau=Q.T@np.cross(rworld,F);spin=k[10:13];wdot=(tau+moment-np.cross(spin,I*spin))/I
    qdot=np.asarray(attitude_quaternion_product(k[6:10].tolist(),[0.]+spin.tolist()))*.5
    # Same central/J2 gravity; unknown spacecraft drag area is not invented.
    acceleration=np.asarray(orbital_force(k[:3].tolist(),k[3:6].tolist(),0.,1.))+(F+Q@thrust)/(1000.*mass)
    rates=np.r_[k[3:6],acceleration,qdot,wdot,heat,*([flow] if len(k)==15 else [])]
    contact={'force_body':(-R.T@F).tolist(),'force_inertial':(-F).tolist(),'point_body':point.tolist(),'dissipation_w':heat}
    report={'ship':ship['ship'],'gap_m':gap,'lateral_m':lat,'closing_m_s':-speed,'relative_speed_m_s':float(np.linalg.norm(relative)),'force_n':force,'depth_m':depth,'station_force_inertial_n':(-F).tolist(),'ship_force_inertial_n':F.tolist(),'ship_torque_body_nm':tau.tolist(),'elastic_j':elastic,'dissipation_w':heat,'dissipated_j':float(k[13]),'attitude_error_deg':2*m.degrees(m.acos(min(1.,abs(dot(unit(y[10:14]),unit(k[6:10].tolist())))))),'spin_error_rad_s':float(np.linalg.norm(Q@spin-R@w)),'contact_power_residual_w':float(force*speed+spring_rate+heat)}
    report.update(latched=bool(latch),capture_ready=not latch and ship_latch_admissible(report),lock_ready=bool(latch and abs(gap)<=1e-4 and lat<=1e-3 and report['relative_speed_m_s']<=.002 and report['attitude_error_deg']<=.05 and report['spin_error_rad_s']<=.001),ship_mass_kg=mass,propellant_used_kg=used,propellant_remaining_kg=SHIP_DPO_RESERVE-used,dpo=dpo or ship_dpo_allocate(ship,[0.]*6,ship.get("failed",[]),1.),ship_position_km=k[:3].tolist(),ship_velocity_km_s=k[3:6].tolist(),relative_port_body_m=(R.T@delta).tolist(),relative_velocity_body_m_s=(R.T@relative).tolist(),station_cm_body_m=cm.tolist(),port_body_m=p.tolist(),ship_center_body_m=(p+R.T@delta-R.T@rworld).tolist(),ship_axes_station=(R.T@Q).tolist())
    return rates.tolist(),contact,report

def ship_lock_from_free(y,env,attached,cmd,ship):
    import numpy as np
    k=np.asarray(ship['state']);_,_,report=ship_contact_rates(y,k,env,cmd,ship)
    # Ideal bilateral lock only when actual pose and velocity already agree.
    # No snap to a fabricated target, no hook/SSVP qualification.
    if (report['gap_m']<0 and not ship.get('latch')) or abs(report['gap_m'])>1e-4 or report['lateral_m']>1e-3 or report['relative_speed_m_s']>.002 or report['attitude_error_deg']>.05 or report['spin_error_rad_s']>.001:raise ValueError('Actual geometry/twist not compatible with ideal lock')
    R=ship_body_rotation(y[10:14],env);Q=ship_body_rotation(k[6:10],env);A=arm_spatial_state(y,{'attached':attached},{},impulse_metric=True)
    center=A['center_of_mass_m']+R.T@((k[:3]-np.asarray(y[:3]))*1000.)
    offset=R.T@Q@np.asarray(ship['offset']);point=center+offset;mass,I=R73_SHIPS[ship['ship']];mass-=float(k[14]) if len(k)==15 else 0.;B=R.T@Q
    cargo={'frame':'base','ship':ship['ship'],'mass':mass,'inertia':B@np.diag(I)@B.T,'offset':offset,'tool_offset':point,'velocity':R.T@((k[3:6]-np.asarray(y[3:6]))*1000.),'spin':B@k[10:13]}
    change=arm_topology_transition(y,env,attached,[cargo]);ev=change['event']['impulse'];j=np.asarray(ev['impulse']);change['event'].update(kind='ship_geometry_lock',ship=ship['ship'],geometry_evidence=report,station_contact_impulse_ns=(-j[:3]).tolist(),ship_contact_impulse_ns=j[:3].tolist())
    # Preserve the actual orientation in the retained body; release reconstructs it.
    change['attached'][-1]['ship_axes_base']=B.tolist()
    if ship.get('latch'):
        # Compression energy remains stored in the frozen contact geometry;
        # tension energy is dissipated at lock (no tensile spring after release).
        e=report['elastic_j'];stored=e if report['gap_m']<0 else 0.
        loss=e-stored;change['state'][7]+=loss/float(COUPLED_PARAMETERS['heat_capacity']);change['state'][9]+=loss
        change['event']['heat_j']+=loss;change['event']['boundary_energy_j']+=loss
        change['event']['locked_elastic_j']=stored;change['event']['retained_spring_heat_j']=loss
        change['event']['kind']='ship_retained_lock'
    return change

def ship_service_initial(parameters):
    limits={'capacity_j':(1e4,1e9),'energy_j':(0.,1e9),'thermal_capacity_j_k':(1e3,1e8),'temperature_k':(200.,400.),'conductance_w_k':(.01,100.),'charge_limit_w':(1.,500.)}
    if set(parameters)!=set(limits) or any(type(parameters[k]) not in (int,float) or not m.isfinite(parameters[k]) or not lo<=parameters[k]<=hi for k,(lo,hi) in limits.items()) or not 0.<parameters['energy_j']<=parameters['capacity_j'] or not 200.<parameters['temperature_k']<400.:raise ValueError('Specify finite positive teaching ship energy, temperature and link parameters')
    return {'enabled':True,'parameters':{k:float(v) for k,v in parameters.items() if k not in ('energy_j','temperature_k')},'state':[float(parameters['energy_j']),float(parameters['temperature_k'])]}

# Closed three-volume teaching fixture: all gas is within the declared wet
# mass of the ship. Constant mechanical inertia is the existing lumped model;
# no station transfer, vacuum exhaust or true docking-seal certification.
SHIP_GAS_R=8.314462618
SHIP_GAS_CV=(20.786156545,20.786156545,28.46) # J/(mol K), teaching constant-cv range
SHIP_GAS_MOLAR_MASS=(.0319988,.0280134,.0440095)
SHIP_GAS_NAMES=('cabin','vestibule','witness')

def ship_gas_initial(parameters,ship_mass):
    if not isinstance(parameters,dict) or set(parameters)!={'volumes_m3','pressures_pa','temperatures_k','fractions','valve_mol_s_pa','leak_mol_s_pa','limit_mol_s','test_duration_s'}:raise ValueError('Specify all closed gas fixture parameters')
    def scalar(x,lo,hi):
        if type(x) not in (int,float) or not m.isfinite(x) or not lo<=x<=hi:raise ValueError('Gas fixture parameter outside declared teaching domain')
        return float(x)
    def triple(x,lo,hi):
        if not isinstance(x,list) or len(x)!=3:raise ValueError('Three volume parameters required')
        return [scalar(v,lo,hi) for v in x]
    volumes=triple(parameters['volumes_m3'],.01,100.);pressures=triple(parameters['pressures_pa'],1000.,200000.);temps=triple(parameters['temperatures_k'],250.,350.)
    composition=parameters['fractions']
    fractions=[triple(x,0.,1.) for x in composition] if isinstance(composition,list) and len(composition)==3 and all(isinstance(x,list) for x in composition) else [triple(composition,0.,1.)]*3
    if any(abs(sum(x)-1.)>1e-10 for x in fractions):raise ValueError('Each gas mole fraction vector must sum to one')
    valve=scalar(parameters['valve_mol_s_pa'],1e-9,1e-4);leak=scalar(parameters['leak_mol_s_pa'],0.,1e-5);limit=scalar(parameters['limit_mol_s'],1e-9,.01);duration=scalar(parameters['test_duration_s'],4.,300.)
    if not pressures[1]>pressures[2]:raise ValueError('Witness pressure must start below test vestibule')
    state=[]
    for vol,p,t,composition in zip(volumes,pressures,temps,fractions):
        n=[p*vol/(SHIP_GAS_R*t)*x for x in composition];state+=n+[sum(a*c for a,c in zip(n,SHIP_GAS_CV))*t]
    mass=sum(state[4*i+j]*SHIP_GAS_MOLAR_MASS[j] for i in range(3) for j in range(3))
    if not 0<mass<ship_mass*.1:raise ValueError('Declared gas inventory exceeds teaching wet-mass allocation')
    return {'volumes_m3':volumes,'valve_mol_s_pa':valve,'leak_mol_s_pa':leak,'limit_mol_s':limit,'test_duration_s':duration,'mode':'isolated','test':None,'declared_gas_mass_kg':mass},state

def material_face_flux(species_rate,molar_mass,enthalpy_w,*,face_m=None,velocity_m_s=None):
    """Signed advective face flux, SI, same inertial reference on both sides.
    Enthalpy excludes macroscopic kinetic energy. With no resolved velocity
    and face location, mechanical flux is UNKNOWN, not zero. No pipe closure.
    """
    if len(species_rate)!=len(molar_mass) or not len(species_rate) or not all(m.isfinite(x) for x in [*species_rate,*molar_mass,enthalpy_w]) or min(molar_mass)<=0:raise ValueError('Invalid material flux')
    if min(species_rate)<0<max(species_rate):raise ValueError('Single advective face requires common species flux direction')
    mass=float(sum(a*b for a,b in zip(species_rate,molar_mass)))
    if (face_m is None)!=(velocity_m_s is None):raise ValueError('Specify both face location and transported inertial velocity')
    if face_m is None:momentum=angular=energy=None
    else:
        if len(face_m)!=3 or len(velocity_m_s)!=3 or not all(m.isfinite(x) for x in [*face_m,*velocity_m_s]):raise ValueError('Invalid material face geometry/velocity')
        momentum=scale(velocity_m_s,mass);angular=cross(face_m,momentum);energy=enthalpy_w+.5*mass*dot(velocity_m_s,velocity_m_s)
    return {'mass_rate_kg_s':mass,'species_rate_mol_s':list(species_rate),'enthalpy_w':enthalpy_w,'momentum_rate_n':momentum,'angular_momentum_rate_nm':angular,'total_energy_flux_w':energy,'mechanical_flux_resolved':face_m is not None}

def material_face_incidence(rates,i,j,flux):
    """One face, one evaluation, equal/opposite incidence for a finite graph."""
    if i==j or not (0<=i<len(rates) and 0<=j<len(rates)) or len(rates[i])!=len(flux) or len(rates[j])!=len(flux):raise ValueError('Invalid material face incidence')
    for k,x in enumerate(flux):rates[i][k]-=x;rates[j][k]+=x

def material_frozen_metric(state,attached,positions,reference_masses,masses,mass_rates):
    """Existing full 13-speed arm metric. Declared point inventories are
    ALREADY INCLUDED in its wet reference masses/inertia. Redistribute only
    their differences at fixed mounting-frame points. Frozen geometry, no
    fluid flight, no time evolution, no modification of live mechanics.
    """
    import numpy as np
    pos=np.asarray(positions,float);ref=np.asarray(reference_masses,float);cur=np.asarray(masses,float);dr=np.asarray(mass_rates,float)
    if pos.ndim!=2 or pos.shape[1]!=3 or any(x.shape!=(len(pos),) for x in (ref,cur,dr)) or not len(pos) or not all(np.isfinite(x).all() for x in (pos,ref,cur,dr)) or min(ref)<0 or min(cur)<0:raise ValueError('Invalid material inventory geometry')
    if abs(float(sum(cur-ref)))>1e-10 or abs(float(sum(dr)))>1e-10:raise ValueError('Closed redistribution requires conserved mass and balanced rates')
    model=arm_spatial_state(state,{'attached':attached},{},impulse_metric=True)
    A=model['mass'].copy();D=np.zeros_like(A);delta=cur-ref;total=model['mass_total'];first=np.array(model['center_of_mass_m'])*total;dfirst=dr@pos
    if sum(ref)>=total:raise ValueError('Material reference exceeds wet mass')
    def point_metric(x):
        a,b,c=x;J=np.c_[np.eye(3),-np.array([[0,-c,b],[c,0,-a],[-b,a,0]]),np.zeros((3,7))];return J.T@J
    dry=A.copy()
    for r,m0,dm,dotm in zip(pos,ref,delta,dr):
        G=point_metric(r);dry-=m0*G;A+=dm*G;D+=dotm*G
    if min(np.linalg.eigvalsh(dry))<=0 or min(np.linalg.eigvalsh(A))<=0:raise ValueError('Material allocation incompatible with positive wet/dry metric')
    first+=delta@pos;cm=first/total;S=A[:3,3:];dS=D[:3,3:]
    reduced=A[3:,3:]-S.T@S/total;d_reduced=D[3:,3:]-(dS.T@S+S.T@dS)/total
    return {'mass_total_kg':total,'mass_matrix_si':A.tolist(),'mass_matrix_rate_si':D.tolist(),'center_of_mass_m':cm.tolist(),'center_of_mass_rate_body_m_s':(dfirst/total).tolist(),'inertia_about_mount_kg_m2':A[3:6,3:6].tolist(),'inertia_rate_about_mount_kg_m2_s':D[3:6,3:6].tolist(),'frozen_reduced_metric_si':reduced.tolist(),'frozen_reduced_metric_rate_si':d_reduced.tolist(),'minimum_eigenvalue':float(np.linalg.eigvalsh(A)[0]),'scope':'Frozen mounting geometry and declared point inventory redistribution; not a moving COM velocity constraint, pipe momentum closure or integrated variable-mass dynamics.'}

def material_frozen_momentum(metric,positions,masses,relative_velocities,joint_rates,wheel_momentum,target_momentum):
    """Reconstruct six mounting-frame speeds at one frozen configuration.
    Material relative velocities are DECLARED, not inferred from scalar flow.
    The target is total linear/angular momentum about the same mounting point,
    in the same instantaneous inertial axes, including wheel momentum.
    No differential or energy closure and no change of a saved state.
    """
    import numpy as np
    A=np.asarray(metric['mass_matrix_si'],float);r=np.asarray(positions,float);mass=np.asarray(masses,float);u=np.asarray(relative_velocities,float);v=np.asarray(joint_rates,float);h=np.asarray(wheel_momentum,float);target=np.asarray(target_momentum,float)
    if r.ndim!=2 or r.shape[1]!=3 or u.shape!=r.shape or mass.shape!=(len(r),) or v.shape!=(7,) or h.shape!=(3,) or target.shape!=(6,) or A.shape!=(13,13) or not len(mass) or min(mass)<0 or not all(np.isfinite(a).all() for a in (A,r,mass,u,v,h,target)):raise ValueError('Invalid momentum reconstruction premises')
    if not np.allclose(A,A.T,atol=1e-10,rtol=0) or np.linalg.eigvalsh(A)[0]<=0:raise ValueError('Nonpositive material metric')
    p=mass[:,None]*u;relative=np.r_[p.sum(axis=0),np.cross(r,p).sum(axis=0)];wheel=np.r_[np.zeros(3),h]
    base=np.linalg.solve(A[:6,:6],target-A[:6,6:]@v-relative-wheel)
    total=A[:6,:]@np.r_[base,v]+relative+wheel
    return {'base_velocity_m_s':base[:3].tolist(),'base_angular_velocity_rad_s':base[3:].tolist(),'relative_material_momentum':relative.tolist(),'momentum_residual':(total-target).tolist(),'scope':'Instantaneous reconstruction with declared internal flow and target momentum. No assumption that the moving material is at rest in the body frame; no constitutive flow or work closure.'}

def material_moving_prepare(state,attached,parcels,*,mobile_arm=False):
    """Use the existing wet arm metric with locked or passive mobile seven joints.
    Each positive parcel is ALREADY in the wet reference at origin_m (s=0).
    Uniform line support and optional two compliant chambers, no tank depletion, orbit or operational valve. Bounds refer to guide centre, not contact with endpoints.
    A finite number of parcels is allowed, without a mathematical count cap.
    """
    import numpy as np
    if not isinstance(parcels,list) or not parcels:raise ValueError('Declare moving parcels')
    if type(mobile_arm) is not bool or len(state)<58 or not np.isfinite(state[:58]).all() or (not mobile_arm and any(abs(x)>1e-14 for x in state[51:58])) or any(abs(x)>1e-14 for x in state[17:20]):raise ValueError('Moving material fixture requires declared arm mode and zero wheel momentum')
    def skew(r):
        x,y,z=r;return np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    wet=arm_spatial_state(state,{'attached':attached},{},impulse_metric=True)
    dry=wet['mass'].copy();refs=[];axes=[];masses=[];bounds=[];drive=[];damping=[];half=[];hydraulic=[];quadrature=[]
    for p in parcels:
        r=np.asarray(p['origin_m'],float);e=np.asarray(p['axis'],float);b=np.asarray(p['bounds_m'],float)
        mass=float(p['mass_kg']);a=float(p['drive_n']);d=float(p['damping_ns_m'])
        if r.shape!=(3,) or e.shape!=(3,) or b.shape!=(2,) or not np.isfinite(np.r_[r,e,b,mass,a,d]).all() or abs(np.linalg.norm(e)-1)>1e-12 or not b[0]<=0<=b[1] or b[0]>=b[1] or mass<=0 or d<0:raise ValueError('Invalid parcel or guide')
        ell=float(p.get('half_length_m',0.))
        if not m.isfinite(ell) or ell<0:raise ValueError('Invalid distributed line half-length')
        # One generalized displacement per guide; the two Gauss points share it.
        # Exactly integrates degree <= 3 in the line coordinate, not a particle approximation.
        nodes=[(r,mass)] if ell==0 else [(r-e*ell/m.sqrt(3),mass/2),(r+e*ell/m.sqrt(3),mass/2)]
        for rp,mp in nodes:
            J=np.c_[np.eye(3),-skew(rp),np.zeros((3,7))];dry-=mp*(J.T@J)
        hp=p.get('hydraulic')
        if hp is not None:
            if not isinstance(hp,dict) or set(hp)!={'area_m2','pressure_a_pa','pressure_b_pa','compliance_a_m3_pa','compliance_b_m3_pa'}:raise ValueError('Declare both chamber pressures, compliances and piston area')
            hp={k:float(v) for k,v in hp.items()}
            if not all(m.isfinite(v) and v>0 for v in hp.values()):raise ValueError('Nonpositive hydraulic parameter')
        refs.append(r);axes.append(e);masses.append(mass);bounds.append(b);drive.append(a);damping.append(d);half.append(ell);hydraulic.append(hp);quadrature.append(nodes)
    if sum(masses)>=wet['mass_total'] or np.linalg.eigvalsh(dry)[0]<=0:raise ValueError('Incompatible dry metric')
    # Central inertia of the locked carrier must be physically realizable.
    md=float(dry[0,0]);first=np.array([dry[1,5],dry[2,3],dry[0,4]])
    if not np.allclose(dry[:3,3:6],-skew(first),rtol=0,atol=1e-8):raise ValueError('Invalid spatial first moment')
    cm=first/md;Ic=dry[3:6,3:6]-md*((cm@cm)*np.eye(3)-np.outer(cm,cm));ev=np.linalg.eigvalsh(Ic)
    if ev[0]<=0 or ev[2]>ev[0]+ev[1]+1e-8:raise ValueError('Dry carrier central inertia not realizable')
    return {'dry_metric':dry,'origins':np.array(refs),'axes':np.array(axes),'masses':np.array(masses),'bounds':np.array(bounds),'drive':np.array(drive),'damping':np.array(damping),'dry_mass':md,'dry_first':first,'wet_mass':wet['mass_total'],'mobile_arm':mobile_arm,'reference_state':list(state),'attached':__import__('copy').deepcopy(attached),'reference_metric_subtract':wet['mass']-dry,'half_lengths':np.array(half),'hydraulic':hydraulic,'quadrature':quadrature}

def material_moving_rates(y,model):
    """Closed moving point or uniform line parcels, arbitrary finite straight guide family.
    State [mount inertial position 3, body->inertial quaternion 4, mounting
    velocity in body axes 3, spin 3, guide displacements N, rates N, optional
    arm angles 7 and rates 7, heat, supplied actuator work]. No wheel momentum
    or external wrench. Passive arm uses existing damping. Optional linear compliant impermeable piston pressure work. No endpoint
    impact, servo, material flow closure or operational session mutation.
    """
    import numpy as np
    n=len(model['masses']);x=np.asarray(y,float);mobile=model['mobile_arm']
    if x.shape!=(15+2*n+14*mobile,) or not np.isfinite(x).all() or np.linalg.norm(x[3:7])<.5:raise ValueError('Invalid moving material state')
    r=x[:3];q=x[3:7];v=x[7:10];w=x[10:13];s=x[13:13+n];u=x[13+n:13+2*n]
    if np.any(s<model['bounds'][:,0]) or np.any(s>model['bounds'][:,1]):raise ValueError('Guide endpoint contact not qualified')
    def skew(a):
        i,j,k=a;return np.array([[0,-k,j],[k,0,-i],[-j,i,0]])
    # Full wet reference metric and existing R48 bias, then remove the declared
    # reference parcels and add their current inertial velocities/accelerations.
    dry=model['dry_metric'];dry_rate=np.zeros_like(dry);first=model['dry_first'];jv=np.zeros(7)
    if mobile:
        qa=x[13+2*n:20+2*n];jv=x[20+2*n:27+2*n]
        if max(abs(qa))>m.radians(ARM_LIMIT_DEG):raise ValueError('Joint limit impact not qualified')
        st=model['reference_state'][:];st[14:17]=w.tolist();st[44:51]=qa.tolist();st[51:58]=jv.tolist()
        wet=arm_spatial_state(st,{'attached':model['attached']},{},impulse_metric=True,material_kinematics=True)
        dry=wet['mass']-model['reference_metric_subtract'];dry_rate=wet['metric_rate'];first=wet['mass_total']*wet['center_of_mass_m']-model['masses']@model['origins']
        if np.linalg.eigvalsh(dry)[0]<=0:raise ValueError('Nonpositive dry metric during motion')
        a0=np.cross(w,v);dry_bias_full=np.r_[wet['relative_linear_acceleration_sum']+wet['mass_total']*a0,wet['relative_bias']+wet['linear_jacobian_sum'].T@a0]
        for nodes in model['quadrature']:
            for p,mass in nodes:
                J=np.c_[np.eye(3),-skew(p),np.zeros((3,7))];dry_bias_full-=mass*J.T@(a0+np.cross(w,np.cross(w,p)))
        nb=13;zbase=np.r_[v,w,jv];D=dry;dry_bias=dry_bias_full
    else:
        nb=6;zbase=np.r_[v,w];D=dry[:6,:6];p0=D@zbase;dry_bias=np.r_[np.cross(w,p0[:3]),np.cross(w,p0[3:])+np.cross(v,p0[:3])]
    z=np.r_[zbase,u];ids=np.r_[np.arange(nb),np.arange(13,13+n)];p0=D@zbase
    A=np.zeros((13+n,13+n));A[:13,:13]=dry;Ad=np.zeros_like(A);Ad[:13,:13]=dry_rate
    bias=np.r_[dry_bias,np.zeros(n)];points=model['origins']+s[:,None]*model['axes'];jacs=[];mom=np.r_[p0,np.zeros(n)];energy=.5*zbase@D@zbase
    hydraulic_force=np.zeros(n);pressure_energy=0.;pressure_power=0.;pressure_rows=[]
    for i,hp in enumerate(model['hydraulic']):
        if hp is None:pressure_rows.append(None);continue
        area=hp['area_m2'];ca=hp['compliance_a_m3_pa'];cb=hp['compliance_b_m3_pa'];pa=hp['pressure_a_pa']-area*s[i]/ca;pb=hp['pressure_b_pa']+area*s[i]/cb
        if min(pa,pb)<=0:raise ValueError('Chamber pressure outside positive compliance domain')
        hydraulic_force[i]=area*(pa-pb);energy_i=.5*(ca*pa*pa+cb*pb*pb);power_i=-hydraulic_force[i]*u[i]
        pressure_energy+=energy_i;pressure_power+=power_i
        pressure_rows.append({'pressure_a_pa':float(pa),'pressure_b_pa':float(pb),'volume_displacement_m3':float(area*s[i]),'displacement_rate_m3_s':float(area*u[i]),'pressure_force_n':float(hydraulic_force[i]),'stored_energy_j':float(energy_i),'stored_energy_rate_w':float(power_i),'dissipation_w':float(model['damping'][i]*u[i]**2),'scope':'Impermeable piston, linear elastic compliance, not a material valve'})
    drive=model['drive']+hydraulic_force-model['damping']*u;joint_force=-ARM_DAMPING*jv if mobile else np.empty(0)
    # Exactly integrate affine velocity and quadratic moments of each uniform line.
    # Each quadrature node belongs to the SAME guide coordinate and speed.
    for i,(p,e,mass) in enumerate(zip(points,model['axes'],model['masses'])):
        for rp,mp in model['quadrature'][i]:
            p=rp+s[i]*e
            J=np.zeros((3,13+n));J[:,:3]=np.eye(3);J[:,3:6]=-skew(p);J[:,13+i]=e
            Jd=np.zeros_like(J);Jd[:,3:6]=-skew(e*u[i]);A+=mp*J.T@J;Ad+=mp*(Jd.T@J+J.T@Jd)
            j=J[:,ids];vp=j@z;ab=np.cross(w,v)+np.cross(w,np.cross(w,p))+2*np.cross(w,e*u[i]);bias+=mp*j.T@ab
            mom+=mp*j.T@vp;energy+=.5*mp*(vp@vp);jacs.append((i,p,mp,j,ab))
    B=A[np.ix_(ids,ids)];rhs=np.r_[np.zeros(6),joint_force,drive];acc=np.linalg.solve(B,rhs-bias)
    force=np.zeros((n,3));torque=np.zeros((n,3))
    for i,p,mp,j,ab in jacs:
        f=mp*(j@acc+ab);force[i]+=f;torque[i]+=np.cross(p,f)
    reaction=-np.r_[force.sum(axis=0),torque.sum(axis=0)]
    carrier_res=D@acc[:nb]+dry_bias-np.r_[reaction,joint_force]
    heat=float(np.dot(model['damping'],u*u)+(ARM_DAMPING*(jv@jv) if mobile else 0.));work=float(model['drive']@u)
    qdot=np.asarray(attitude_quaternion_product(q.tolist(),[0.]+w.tolist()))*.5
    rot=np.column_stack([attitude_quaternion_rotate(q,np.eye(3)[i].tolist()) for i in range(3)])
    pi=rot@mom[:3];li=rot@mom[3:6]+np.cross(r,pi);body_cm=(first+model['masses']@points)/model['wet_mass'];cm=r+rot@body_cm
    # Independent differential metric ledger includes BOTH geometry changes.
    kd=float(z@B@acc+.5*z@Ad[np.ix_(ids,ids)]@z)
    dy=np.r_[rot@v,qdot,acc[:6],u,acc[nb:],jv if mobile else np.empty(0),acc[6:13] if mobile else np.empty(0),heat,work]
    return dy.tolist(),{'mass_matrix_si':A.tolist(),'mass_matrix_rate_si':Ad.tolist(),'kinetic_j':float(energy),'heat_j':float(x[-2]),'work_j':float(x[-1]),'power_residual_w':kd+heat+pressure_power-work,'pressure_energy_j':float(pressure_energy),'pressure_energy_rate_w':float(pressure_power),'hydraulic_chambers':pressure_rows,'guide_torque_body_nm':torque.tolist(),'line_half_lengths_m':model['half_lengths'].tolist(),'total_momentum_body_at_mount':mom[:6].tolist(),'relative_material_momentum_body':(model['masses']@(model['axes']*u[:,None])).tolist(),'relative_material_angular_momentum_body':np.cross(points,model['masses'][:,None]*model['axes']*u[:,None]).sum(axis=0).tolist(),'linear_momentum_inertial':pi.tolist(),'angular_momentum_origin_inertial':li.tolist(),'center_of_mass_inertial_m':cm.tolist(),'center_of_mass_body_m':body_cm.tolist(),'material_center_of_mass_rate_body_m_s':(model['masses']@(model['axes']*u[:,None])/model['wet_mass']).tolist(),'parcel_force_body_n':force.tolist(),'carrier_reaction_body':reaction.tolist(),'carrier_balance_residual':carrier_res.tolist(),'guide_drive_residual_n':(np.sum(force*model['axes'],axis=1)-drive).tolist(),'min_eigenvalue':float(np.linalg.eigvalsh(B)[0]),'scope':'Closed point or uniformly distributed rigid translating line, optional linear compliant piston, locked or passive 7R, zero wheels, no external wrench, no inter-volume mass flow or operational trajectory admission.'}

def material_pressure_preview(req):
    """Existing RK4 and moving material operator; no saved or REAL state mutation.
    Explicit teaching parameters: uniform line constrained to translation, two
    linear compliant chambers separated by an impermeable piston. No mass flow.
    """
    import numpy as np
    allowed={'mode','op','mass_kg','half_length_m','area_m2','pressure_a_pa','pressure_b_pa','compliance_a_m3_pa','compliance_b_m3_pa','damping_ns_m','duration_s','mobile_arm'}
    if set(req)-allowed or req.get('mode')!='study' or type(req.get('mobile_arm',False)) is not bool:raise ValueError('Only explicit teaching material controls')
    limits={'mass_kg':(0.1,100.),'half_length_m':(0.,2.),'area_m2':(1e-5,.01),'pressure_a_pa':(10000.,250000.),'pressure_b_pa':(10000.,250000.),'compliance_a_m3_pa':(1e-9,1e-4),'compliance_b_m3_pa':(1e-9,1e-4),'damping_ns_m':(0.,100.),'duration_s':(.02,4.)}
    if not set(limits)<=set(req) or any(type(req[k]) not in (int,float) for k in limits):raise ValueError('Declare every numerical teaching parameter')
    v={k:float(req[k]) for k in limits}
    if any(not m.isfinite(v[k]) or not a<=v[k]<=b for k,(a,b) in limits.items()):raise ValueError('Outside bounded teaching experiment')
    y=[0.]*64;y[44:51]=np.radians(ARM_INITIAL).tolist();mobile=req.get('mobile_arm',False)
    ship_mass,I=R73_SHIPS['soyuz'];attached=[{'frame':'base','ship':'soyuz','mass':ship_mass,'center_base_m':[-8.,0.,0.],'inertia_base':np.diag(I).tolist()}]
    p={'mass_kg':v['mass_kg'],'origin_m':[-3.,0.,0.],'axis':[1.,0.,0.],'bounds_m':[-2.,2.],'drive_n':0.,'damping_ns_m':v['damping_ns_m'],'half_length_m':v['half_length_m'],'hydraulic':{k:v[k] for k in ('area_m2','pressure_a_pa','pressure_b_pa','compliance_a_m3_pa','compliance_b_m3_pa')}}
    model=material_moving_prepare(y,attached,[p],mobile_arm=mobile);x=[0.]*(17+14*mobile);x[3]=1.
    if mobile:x[15:22]=y[44:51]
    # Resource bound applies only to the UI tranche. Reject stiffness outside the explicit RK4 teaching envelope.
    steps=m.ceil(v['duration_s']/.02);dt=v['duration_s']/steps;mu=v['mass_kg']*model['dry_mass']/model['wet_mass'];ks=v['area_m2']**2*(1/v['compliance_a_m3_pa']+1/v['compliance_b_m3_pa'])
    if dt*m.sqrt(ks/mu)>.1 or dt*v['damping_ns_m']/mu>.1:raise ValueError('Stiffness requires smaller qualified step; trial rejected')
    rhs=lambda z,t:material_moving_rates(z,model)[0]
    _,a=material_moving_rates(x,model);E0=a['kinetic_j']+a['pressure_energy_j'];rows=[];max_error=0.;max_p=0.;max_l=0.
    for i in range(steps+1):
        _,o=material_moving_rates(x,model);e=o['kinetic_j']+o['heat_j']+o['pressure_energy_j']-o['work_j']-E0
        max_error=max(max_error,abs(e));max_p=max(max_p,max(abs(np.array(o['linear_momentum_inertial'])-a['linear_momentum_inertial'])));max_l=max(max_l,max(abs(np.array(o['angular_momentum_origin_inertial'])-a['angular_momentum_origin_inertial'])))
        rows.append({'t_s':i*dt,'displacement_m':x[13],'velocity_m_s':x[14],'kinetic_j':o['kinetic_j'],'heat_j':o['heat_j'],'pressure_energy_j':o['pressure_energy_j'],'energy_residual_j':e,'reaction_n':o['carrier_reaction_body'][:3],'reaction_nm':o['carrier_reaction_body'][3:],'center_of_mass_body_m':o['center_of_mass_body_m'],**o['hydraulic_chambers'][0]})
        if i<steps:x=rk4_step(rhs,x,i*dt,dt)
    return {'scope':'SIM research trial only; same core and RK4, no operational state change, no mass transfer or real valve command.','status':'OBSERVED_NUMERICAL_TRIAL','parameters':v,'mobile_arm':mobile,'step_s':dt,'samples':rows,'max_energy_residual_j':max_error,'max_linear_momentum_residual':max_p,'max_angular_momentum_residual':max_l,'mass_kg':model['wet_mass'],'final_state':x}

def hydraulic_edge_rate(pressure_difference, head, loss, inertance):
    """SI branch momentum balance; caller supplies constitutive laws."""
    return (pressure_difference+head-loss)/inertance


def hydraulic_mobile_prepare(model,geometry,*,reference_state=None,reference_attached=None):
    """Explicit closed pipe graph mounted on existing wet 13-speed apparatus.
    Fixed pipe inventory, point reservoir masses, uniform straight segment plug
    flow; L=rho*length/area. The wet reference already includes all fluid.
    No operational admission, external wrench or active arm/wheels."""
    import numpy as np
    if not isinstance(geometry,dict) or set(geometry)!={'nodes_m','edge_bends_m','mobile_arm'} or type(geometry['mobile_arm']) is not bool:raise ValueError('Declare pipe geometry and passive-arm mode')
    def point(p):
        if not isinstance(p,list) or len(p)!=3 or any(type(v) not in (int,float) or not m.isfinite(v) or abs(v)>20 for v in p):raise ValueError('Invalid pipe point (body metres)')
        return np.array(p,float)
    n=len(model['nodes']);edges=model['edges'];rho=model['rho'];nodes=geometry['nodes_m'];bends=geometry['edge_bends_m']
    if not isinstance(nodes,list) or len(nodes)!=n or not isinstance(bends,dict) or set(bends)!={e['id'] for e in edges}:raise ValueError('Declare every active node and edge path')
    nodes=np.array([point(p) for p in nodes]);parcels=[];pipes=[];cross=[];delta=[];inc=np.zeros((n,len(edges)))
    def parcel(p,mass,axis=(1.,0.,0.),half=0.):return {'origin_m':p.tolist(),'mass_kg':float(mass),'axis':list(axis),'half_length_m':float(half),'bounds_m':[-1.,1.],'drive_n':0.,'damping_ns_m':0.}
    for r,a in zip(nodes,model['nodes']):parcels.append(parcel(r,rho*a['v0']))
    for k,e in enumerate(edges):
        i,j=e['i'],e['j'];bp=bends[e['id']]
        if not isinstance(bp,list):raise ValueError('Invalid pipe bends')
        path=np.array([nodes[i],*[point(p) for p in bp],nodes[j]]);ds=np.diff(path,axis=0);length=np.linalg.norm(ds,axis=1);ell=float(sum(length))
        if min(length)<=1e-8:raise ValueError('Degenerate pipe segment')
        area=rho*ell/e['inertance'];segments=[]
        for a,b,l,d in zip(path[:-1],path[1:],length,ds):
            mass=rho*area*l;center=(a+b)/2;axis=d/l;parcels.append(parcel(center,mass,axis,l/2));segments.append({'center_m':center.tolist(),'axis':axis.tolist(),'length_m':float(l),'mass_kg':float(mass)})
        pipes.append({'id':e['id'],'path_m':path.tolist(),'area_m2':area,'length_m':ell,'mass_kg':rho*area*ell,'segments':segments});delta.append(rho*(nodes[j]-nodes[i]));cross.append(rho*np.cross(path[:-1],path[1:]).sum(axis=0));inc[i,k]=-1;inc[j,k]=1
    st=[0.]*64;st[44:51]=np.radians(ARM_INITIAL).tolist();mass,I=R73_SHIPS['soyuz'];attached=[{'frame':'base','ship':'soyuz','mass':mass,'center_base_m':[-8.,0.,0.],'inertia_base':np.diag(I).tolist()}]
    if reference_state is not None:
        st=list(reference_state);st[17:20]=[0.]*3;attached=list(reference_attached or [])
    ref=material_moving_prepare(st,attached,parcels,mobile_arm=geometry['mobile_arm'])
    return {'geometry':geometry,'nodes_m':nodes.tolist(),'pipes':pipes,'incidence':inc.tolist(),'linear_flux_jacobian':np.array(delta).T.tolist(),'angular_flux_jacobian':np.array(cross).T.tolist(),'reference_state':st,'attached':attached,'dry_metric':ref['dry_metric'].tolist(),'reference_metric_subtract':ref['reference_metric_subtract'].tolist(),'dry_first':ref['dry_first'].tolist(),'dry_mass':ref['dry_mass'],'wet_mass':ref['wet_mass'],'reference_quadrature':[[[p.tolist(),float(mass)] for p,mass in row] for row in ref['quadrature']],'mobile_arm':geometry['mobile_arm']}


def hydraulic_mobile_rates(y,model,*,stage=None):
    """One coupled Lagrangian graph operator, not prescribed carrier motion.
    Reservoir transfer coordinates have velocities Q; body twist equations
    use body momentum transport. Same hydraulic constitutive RHS as fixture.
    Lumped storage and plug flow, no moving pipe geometry or local wall stress."""
    import numpy as np
    c=model['carrier'];n=len(model['nodes']);ne=len(model['edges']);nh=2*n+ne+1;mobile=c['mobile_arm'];nb=13 if mobile else 6;x=np.asarray(y,float)
    if x.shape!=(nh+14+14*mobile,) or not np.isfinite(x).all() or np.linalg.norm(x[nh+3:nh+7])<.5:raise ValueError('Invalid mobile hydraulic state')
    if stage is None:hd,o=hydraulic_network_rates(x[:nh].tolist(),{k:v for k,v in model.items() if k!='carrier'})
    else:
        if not mobile:raise ValueError('Operational carrier requires mobile 7R')
        hd=list(stage['hydraulic_rates']);o=stage['hydraulic_observations']
    r=x[nh:nh+3];quat=x[nh+3:nh+7];v=x[nh+7:nh+10];w=x[nh+10:nh+13];Q=x[2*n:2*n+ne];rho=model['rho'];nodes=np.array(c['nodes_m']);B=np.array(c['incidence']);G=np.array(c['linear_flux_jacobian']);K=np.array(c['angular_flux_jacobian']);L=np.array([e['inertance'] for e in model['edges']]);D=np.array(c['dry_metric']);Dd=np.zeros_like(D);first=np.array(c['dry_first']);jv=np.zeros(7)
    def skew(a):
        i,j,k=a;return np.array([[0,-k,j],[k,0,-i],[-j,i,0]])
    def jac(p):return np.c_[np.eye(3),-skew(p),np.zeros((3,7))]
    if mobile:
        qa=x[nh+13:nh+20];jv=x[nh+20:nh+27]
        if max(abs(qa))>m.radians(ARM_LIMIT_DEG):raise ValueError('Joint limit impact not qualified')
        st=c['reference_state'][:];st[14:17]=w.tolist();st[44:51]=qa.tolist();st[51:58]=jv.tolist();st[17:20]=stage['wheel_momentum'] if stage is not None else [0.]*3;wet=arm_spatial_state(st,{'attached':c['attached']},{},impulse_metric=True,material_kinematics=True)
        if stage is not None:
            # Zero internal linear momentum in the total COM frame. Only
            # the mass variations and relative flow differ from wet reference.
            dm=rho*(x[:n]-np.array([a['v0'] for a in model['nodes']]))
            if abs(sum(dm))>1e-8:raise ValueError('Closed ring inventory mismatch')
            v=-(wet['linear_jacobian_sum']@np.r_[w,jv]+np.cross(w,dm@nodes)+G@Q)/wet['mass_total']
        D=wet['mass']-np.array(c['reference_metric_subtract']);Dd=wet['metric_rate'];first=wet['mass_total']*wet['center_of_mass_m']-sum((mass*np.array(p) for row in c['reference_quadrature'] for p,mass in row),np.zeros(3));a0=np.cross(w,v)
        db=np.r_[wet['relative_linear_acceleration_sum']+wet['mass_total']*a0,wet['relative_bias']+wet['linear_jacobian_sum'].T@a0]
        for row in c['reference_quadrature']:
            for p,mass in row:p=np.array(p);db-=mass*jac(p).T@(a0+np.cross(w,np.cross(w,p)))
        zb=np.r_[v,w,jv]
    else:
        D=D[:6,:6];Dd=Dd[:6,:6];zb=np.r_[v,w];mom=D@zb;db=np.r_[np.cross(w,mom[:3]),np.cross(w,mom[3:6])+np.cross(v,mom[:3])]
    if np.linalg.eigvalsh(D)[0]<=0:raise ValueError('Nonpositive dry carrier metric')
    z=np.r_[zb,Q];F=np.zeros((nb+ne,nb+ne));Fd=np.zeros_like(F);gradient=np.zeros(ne);sfluid=np.zeros(3);mf=rho*x[:n]
    for i,(p,mass) in enumerate(zip(nodes,mf)):
        j=jac(p)[:,:nb];g=j.T@j;F[:nb,:nb]+=mass*g;Fd[:nb,:nb]+=rho*hd[i]*g;gradient+=.5*rho*float(zb@g@zb)*B[i];sfluid+=mass*p
    # Fixed pipe mass integrated over its actual line segments. Cross terms
    # are rho * integral (dr, r cross dr), including every declared bend.
    for pipe in c['pipes']:
        for seg in pipe['segments']:
            p=np.array(seg['center_m']);e=np.array(seg['axis']);mass=seg['mass_kg'];half=seg['length_m']/2;sfluid+=mass*p
            for u in (-1,1):
                j=jac(p+u*half/m.sqrt(3)*e)[:,:nb];F[:nb,:nb]+=.5*mass*j.T@j
    F[:3,nb:]=G;F[3:6,nb:]=K;F[nb:,:nb]=F[:nb,nb:].T;F[nb:,nb:]=np.diag(L)
    A=F.copy();A[:nb,:nb]+=D;Ad=Fd.copy();Ad[:nb,:nb]+=Dd
    if np.linalg.eigvalsh(A)[0]<=0:raise ValueError('Nonpositive coupled hydraulic metric')
    fluid_mom=F@z;bias=Fd@z;bias[:3]+=np.cross(w,fluid_mom[:3]);bias[3:6]+=np.cross(w,fluid_mom[3:6])+np.cross(v,fluid_mom[:3]);bias[nb:]-=gradient
    bias[:nb]+=db;force=np.r_[np.zeros(6),-ARM_DAMPING*jv if mobile else np.empty(0),L*np.array(hd[2*n:2*n+ne])]
    if stage is not None:force[:nb]=np.asarray(stage['carrier_force'],float)
    acc=np.linalg.solve(A,force-bias)
    hd[2*n:2*n+ne]=acc[nb:].tolist();rot=np.column_stack([attitude_quaternion_rotate(quat,np.eye(3)[i].tolist()) for i in range(3)]);qd=.5*np.array(attitude_quaternion_product(quat.tolist(),[0.]+w.tolist()));mom=A@z;pi=rot@mom[:3];ang=rot@(mom[3:6]+(np.array(stage['wheel_momentum']) if stage is not None else 0))+np.cross(r,pi);cm=r+rot@(first+sfluid)/c['wet_mass'];reaction=D@acc[:nb]+db
    if stage is not None:reaction-=force[:nb]
    armheat=float(ARM_DAMPING*(jv@jv)) if mobile else 0.;kin=.5*float(z@A@z);kd=float(z@A@acc+.5*z@Ad@z);pd=sum(a['pressure_pa']*d for a,d in zip(o['nodes'],hd[:n]));td=sum(hd[n:2*n]);power=kd+pd+td+armheat-hd[-1]
    fluid_rate=F@acc+Fd@z;fluid_wrench=np.r_[fluid_rate[:3]+np.cross(w,fluid_mom[:3]),fluid_rate[3:6]+np.cross(w,fluid_mom[3:6])+np.cross(v,fluid_mom[:3])]
    qextra=np.r_[rot@v,qd,acc[:6],jv if mobile else np.empty(0),acc[6:13] if mobile else np.empty(0),armheat]
    o.update({'mechanical_energy_j':kin,'power_residual_w':power,'carrier':{'mount_position_m':r.tolist(),'quaternion':quat.tolist(),'mount_velocity_body_m_s':v.tolist(),'spin_body_rad_s':w.tolist(),'joint_rates_rad_s':jv.tolist(),'total_mass_kg':c['dry_mass']+float(sum(mf))+sum(p['mass_kg'] for p in c['pipes']),'fluid_mass_kg':float(sum(mf))+sum(p['mass_kg'] for p in c['pipes']),'center_of_mass_inertial_m':cm.tolist(),'center_of_mass_body_m':((first+sfluid)/c['wet_mass']).tolist(),'linear_momentum_inertial':pi.tolist(),'angular_momentum_origin_inertial':ang.tolist(),'relative_flow_momentum_body':(G@Q).tolist(),'relative_flow_angular_momentum_body':(K@Q).tolist(),'fluid_first_moment_rate_body':(rho*nodes.T@np.array(hd[:n])).tolist(),'first_moment_flux_residual':(rho*nodes.T@np.array(hd[:n])-G@Q).tolist(),'reaction_force_body_n':reaction[:3].tolist(),'reaction_torque_body_nm':reaction[3:6].tolist(),'reaction_balance_residual':(reaction[:6]+fluid_wrench).tolist(),'mount_acceleration_body_m_s2':(acc[:3]+np.cross(w,v)).tolist(),'angular_acceleration_rad_s2':acc[3:6].tolist(),'spatial_metric_min_eigenvalue':float(np.linalg.eigvalsh(A)[0]),'inertia_about_mount_kg_m2':A[3:6,3:6].tolist(),'inertia_rate_kg_m2_s':Ad[3:6,3:6].tolist(),'arm_heat_j':float(x[-1]),'kinetic_energy_j':kin,'scope':'Total closed fluid-to-dry carrier wrench; no local wall-load distribution. Ideal rigid geometry, point storage, uniform plug velocity, passive 7R or locked, no external force/wheel/servo.'}})
    for i,e in enumerate(o['edges']):e['relative_momentum_rate_body_n']=(G[:,i]*acc[nb+i]).tolist();e['relative_angular_momentum_rate_nm']=(K[:,i]*acc[nb+i]).tolist()
    if stage is not None:
        o['carrier'].update({'generalized_acceleration':acc.tolist(),'generalized_velocity':z.tolist(),'kinetic_rate_w':kd,'body_momentum_with_wheels_nms':(mom[3:6]+np.array(stage['wheel_momentum'])).tolist(),'metric_reduced_si':(A[3:,3:]-A[3:,:3]@np.linalg.solve(A[:3,:3],A[:3,3:])).tolist(),'scope':'Closed rigid teaching ring in total COM frame, active station wheel torque and joint servo, imposed external torque about COM; balanced ideal pump rotor pairs; no contact or topology transition.'})
    return hd+qextra.tolist(),o


def hydraulic_network_rates(y, model):
    """Finite directed hydraulic graph in a fixed fixture. SI.
    Reservoir V,U; edge volume flow Q; cumulative signed pump work.
    Same conservative material-face incidence as gas. Pipe fluid inventory
    is fixed, pipe thermal residence omitted; pressure work is in the
    compliance and inertance ledger, NOT counted again as sensible heat.
    """
    if 'carrier' in model:return hydraulic_mobile_rates(y,model)
    rho,cp=model['rho'],model['cp'];nodes,edges=model['nodes'],model['edges'];n=len(nodes);ne=len(edges)
    if len(y)!=2*n+ne+1 or not all(m.isfinite(v) for v in y):raise ValueError('Invalid hydraulic state')
    volumes=y[:n];heat=y[n:2*n];flow=y[2*n:2*n+ne]
    if min(volumes)<=0 or min(heat)<=0:raise ValueError('Hydraulic inventory depleted: reject trial, no clipping')
    pressure=[a['p0']+(v-a['v0'])/a['compliance'] for a,v in zip(nodes,volumes)]
    temperature=[u/(rho*cp*v) for u,v in zip(heat,volumes)]
    if min(pressure)<=0 or min(temperature)<=0:raise ValueError('Outside liquid pressure / thermal domain')
    rates=[[0.,0.] for _ in nodes];dq=[];rows=[];power=0.;diss=0.
    for e,q in zip(edges,flow):
        i,j=e['i'],e['j'];source=i if q>=0 else j;dest=j if q>=0 else i
        # A finite opening is a resistive element, not an instantaneous reset.
        loss=e['resistance']/(e['opening']**2)*q;pd=loss*q;head=e['head'];pw=head*q
        flux=material_face_flux([rho*q/.01801528],[.01801528],rho*q*cp*temperature[source])
        material_face_incidence(rates,i,j,[flux['mass_rate_kg_s']/rho,flux['enthalpy_w']]);rates[dest][1]+=pd
        dq.append(hydraulic_edge_rate(pressure[i]-pressure[j],head,loss,e['inertance']));power+=pw;diss+=pd
        rows.append({'id':e['id'],'from':i,'to':j,'flow_l_s':q*1000,'mass_rate_kg_s':flux['mass_rate_kg_s'],'sensible_enthalpy_w':flux['enthalpy_w'],'head_pa':head,'loss_pa':loss,'pump_work_w':pw,'friction_heat_w':pd,'opening':e['opening'],'momentum_rate_n':None})
    ep=sum(.5*a['compliance']*p*p for a,p in zip(nodes,pressure));ek=sum(.5*e['inertance']*q*q for e,q in zip(edges,flow))
    dE=sum(p*r[0] for p,r in zip(pressure,rates))+sum(e['inertance']*q*d for e,q,d in zip(edges,flow,dq))+sum(r[1] for r in rates)
    return [r[0] for r in rates]+[r[1] for r in rates]+dq+[power],{'nodes':[{'id':a['id'],'volume_l':v*1000,'mass_kg':rho*v,'pressure_pa':p,'temperature_k':t,'sensible_energy_j':u,'mass_rate_kg_s':rho*r[0]} for a,v,p,t,u,r in zip(nodes,volumes,pressure,temperature,heat,rates)],'edges':rows,'mass_kg':rho*sum(volumes),'pressure_energy_j':ep,'flow_energy_j':ek,'sensible_energy_j':sum(heat),'pump_work_j':y[-1],'pump_power_w':power,'friction_heat_w':diss,'mass_rate_residual_kg_s':rho*sum(r[0] for r in rates),'power_residual_w':dE-power}

def hydraulic_network_preview(req):
    """Explicit teaching inputs; fixed or mobile three-volume loop and catch tank.
    Edge flow is a genuine dynamic state, not quasi-steady algebraic head.
    Zero leak setting removes the edge before the experiment. No live port.
    """
    limits={'volume_a_l':(1.,100.),'volume_b_l':(1.,100.),'volume_c_l':(1.,100.),'pressure_a_kpa':(20.,250.),'pressure_b_kpa':(20.,250.),'pressure_c_kpa':(20.,250.),'temperature_a_k':(280.,330.),'temperature_b_k':(280.,330.),'temperature_c_k':(280.,330.),'compliance_l_kpa':(.02,2.),'inertance_pa_s2_m3':(1e5,1e8),'resistance_pa_s_m3':(1e6,1e9),'pump_head_kpa':(0.,80.),'pump_speed':(0.,1.),'valve_opening':(.1,1.),'return_opening':(.1,1.),'leak_opening':(0.,1.),'leak_alarm_kg_s':(1e-6,1.),'duration_s':(.02,10.)}
    if req.get('mode')!='study' or set(req)-set(limits)-{'mode','op','carrier_geometry'} or not set(limits)<=set(req) or any(type(req[k]) not in (int,float) or not m.isfinite(req[k]) or not a<=req[k]<=b for k,(a,b) in limits.items()):raise ValueError('Declare valid hydraulic teaching parameters')
    v={k:float(req[k]) for k in limits}
    if 0.<v['leak_opening']<.05:raise ValueError('Leak path opening below the declared teaching domain')
    rho=1000.;cp=4180.;C=v['compliance_l_kpa']*1e-6;L=v['inertance_pa_s2_m3'];R=v['resistance_pa_s_m3'];nodes=[{'id':k.upper(),'v0':v['volume_'+k+'_l']/1000,'p0':v['pressure_'+k+'_kpa']*1000,'compliance':C} for k in 'abc'];edges=[{'id':'supply','i':0,'j':1,'opening':v['valve_opening'],'head':1000*v['pump_head_kpa']*v['pump_speed']**2,'inertance':L,'resistance':R},{'id':'return','i':1,'j':0,'opening':v['return_opening'],'head':0.,'inertance':L,'resistance':R}]
    if v['leak_opening']>0:edges.append({'id':'leak','i':1,'j':2,'opening':v['leak_opening'],'head':0.,'inertance':L,'resistance':R})
    model={'nodes':nodes,'edges':edges,'rho':rho,'cp':cp};initial=[a['v0'] for a in nodes]+[rho*cp*a['v0']*v['temperature_'+k+'_k'] for a,k in zip(nodes,'abc')]+[0.]*len(edges)+[0.]
    if 'carrier_geometry' in req:
        model['carrier']=hydraulic_mobile_prepare(model,req['carrier_geometry']);extra=[0.]*(14+14*model['carrier']['mobile_arm']);extra[3]=1.
        if model['carrier']['mobile_arm']:extra[13:20]=model['carrier']['reference_state'][44:51]
        initial+=extra
    # Conservative numerical step guard based on the fastest damped edge and
    # a graph degree bound; not a universal stability certificate.
    rate=max(max(R/(L*e['opening']**2) for e in edges),m.sqrt(2*len(edges)/(L*C)))
    steps=m.ceil(v['duration_s']/min(.02,.08/rate));
    if steps>20000:raise ValueError('Requested stiffness exceeds this computational tranche; no state changed')
    dt=v['duration_s']/steps;y=initial[:];_,o=hydraulic_network_rates(y,model);E0=o['pressure_energy_j']+o.get('mechanical_energy_j',o['flow_energy_j'])+o['sensible_energy_j']+o.get('carrier',{}).get('arm_heat_j',0.);M0=o['mass_kg'];reference=o.get('carrier');checks={k:0. for k in ('linear_momentum_inertial','angular_momentum_origin_inertial','center_of_mass_inertial_m','reaction_balance_residual','first_moment_flux_residual','total_mass_kg','quaternion_norm_error')} if reference else {};rows=[];me=ee=pe=0.;stride=max(1,m.ceil(steps/200))
    for i in range(steps+1):
        _,o=hydraulic_network_rates(y,model);e=o['pressure_energy_j']+o.get('mechanical_energy_j',o['flow_energy_j'])+o['sensible_energy_j']+o.get('carrier',{}).get('arm_heat_j',0.)-o['pump_work_j']-E0;mass=o['mass_kg']-M0;me=max(me,abs(mass));ee=max(ee,abs(e));pe=max(pe,abs(o['power_residual_w']))
        if reference:
            c=o['carrier']
            for k in ('linear_momentum_inertial','angular_momentum_origin_inertial','center_of_mass_inertial_m'):checks[k]=max(checks[k],max(abs(a-b) for a,b in zip(c[k],reference[k])))
            for k in ('reaction_balance_residual','first_moment_flux_residual'):checks[k]=max(checks[k],max(abs(a) for a in c[k]))
            checks['total_mass_kg']=max(checks['total_mass_kg'],abs(c['total_mass_kg']-reference['total_mass_kg']));checks['quaternion_norm_error']=max(checks['quaternion_norm_error'],abs(norm(c['quaternion'])-1.))
        if i%stride==0 or i==steps:
            leak=next((x for x in o['edges'] if x['id']=='leak'),None);diagnosis={'status':'NO_PATH' if leak is None else 'ABOVE_THRESHOLD' if abs(leak['mass_rate_kg_s'])>v['leak_alarm_kg_s'] else 'BELOW_THRESHOLD','signed_flow_kg_s':None if leak is None else leak['mass_rate_kg_s'],'threshold_kg_s':v['leak_alarm_kg_s'],'scope':'Instantaneous calculated flow in closed catch branch, not a seal certificate'}
            rows.append({'t_s':i*dt,**o,'energy_residual_j':e,'mass_residual_kg':mass,'leak_diagnostic':diagnosis})
        if i<steps:y=rk4_step(lambda z,t:hydraulic_network_rates(z,model)[0],y,i*dt,dt)
    return {'status':'OBSERVED_NUMERICAL_TRIAL','scope':('SIM closed mobile graph, declared geometry, passive/locked 7R, no external wrench, not operational admission or continuum CFD.' if 'carrier' in model else 'SIM fixed-fixture closed loop, captured leak, no intership valve or carrier force closure. Signed ideal pump, no real equipment calibration.'),'parameters':v,'samples':rows,'steps':steps,'step_s':dt,'max_mass_residual_kg':me,'max_energy_residual_j':ee,'max_power_residual_w':pe,**({'carrier_residuals':checks} if reference else {}),'model':model,'initial_state':initial,'final_state':y}

def ship_gas_rates(state,gas):
    if len(state)!=12 or not all(m.isfinite(v) for v in state):raise ValueError('Invalid gas fixture state')
    if gas['mode'] not in ('isolated','test','equalize'):raise ValueError('Invalid gas fixture mode')
    obs=[]
    for i,vol in enumerate(gas['volumes_m3']):
        n=state[4*i:4*i+3];u=state[4*i+3];total=sum(n);cv=sum(a*c for a,c in zip(n,SHIP_GAS_CV))
        if min(n)<0 or total<=0 or cv<=0:raise ValueError('Nonpositive gas inventory')
        t=u/cv;p=total*SHIP_GAS_R*t/vol
        if not 200<t<400 or not 0<p<250000:raise ValueError('Gas fixture outside ideal-gas teaching domain')
        obs.append({'name':SHIP_GAS_NAMES[i],'moles':list(n),'temperature_k':t,'pressure_pa':p,'internal_energy_j':u,'mass_kg':sum(a*b for a,b in zip(n,SHIP_GAS_MOLAR_MASS))})
    rates=[[0.]*4 for _ in range(3)]
    def edge(i,j,conductance):
        a,b=obs[i],obs[j];f=conductance*(a['pressure_pa']-b['pressure_pa']);up=a if f>=0 else b
        flux=[f*n/sum(up['moles']) for n in up['moles']];enthalpy=sum(x*(c+SHIP_GAS_R)*up['temperature_k'] for x,c in zip(flux,SHIP_GAS_CV))
        face=material_face_flux(flux,SHIP_GAS_MOLAR_MASS,enthalpy)
        material_face_incidence(rates,i,j,flux+[enthalpy])
        return {'molar_rate_mol_s':f,**face}
    valve=edge(0,1,gas['valve_mol_s_pa'] if gas['mode']=='equalize' else 0.)
    leak=edge(1,2,gas['leak_mol_s_pa'])
    return [x for row in rates for x in row],{'mode':gas['mode'],'volumes':obs,'valve':valve,'leak':leak,'test':gas['test'],'total_species_mol':[sum(state[4*i+j] for i in range(3)) for j in range(3)],'total_internal_energy_j':sum(state[4*i+3] for i in range(3)),'total_mass_kg':sum(a['mass_kg'] for a in obs),'volume_mass_rates_kg_s':[sum(row[k]*SHIP_GAS_MOLAR_MASS[k] for k in range(3)) for row in rates],'scope':'Замкнутый учебный стенд на корабле; контрольная камера, не утечка в космос; клапан станции и люки закрыты. Постоянная инерция, без физики крюков.'}

def ship_gas_command(services,action,parameters,elapsed,ship_mass):
    if services is None:raise ValueError('First register ship energy inventories')
    gas=services.get('gas');state=list(services['state'])
    if action=='register':
        if gas is not None:raise ValueError('Cannot reinitialize gas inventory')
        gas,extra=ship_gas_initial(parameters,ship_mass);state+=extra
    else:
        if gas is None or parameters is not None:raise ValueError('Register gas fixture once; no parameter reset')
        gas=dict(gas);_,o=ship_gas_rates(state[2:],gas);v,w=o['volumes'][1:]
        if action=='test_start':
            if gas['mode']!='isolated' or v['pressure_pa']<=w['pressure_pa']:raise ValueError('Isolate valve and provide positive test pressure differential')
            gas.update(mode='test',test={'status':'IN_PROGRESS','start_s':elapsed,'witness_moles':sum(w['moles']),'vestibule_moles':sum(v['moles']),'start_dp_pa':v['pressure_pa']-w['pressure_pa']})
        elif action=='test_finish':
            if gas['mode']!='test' or elapsed-gas['test']['start_s']<gas['test_duration_s']:raise ValueError('Leak test interval incomplete')
            test=dict(gas['test']);duration=elapsed-test['start_s'];rate=(sum(w['moles'])-test['witness_moles'])/duration;dp=v['pressure_pa']-w['pressure_pa']
            # A zero differential is not evidence of a good seal.
            passed=0<=rate<=gas['limit_mol_s'] and dp>=.5*test['start_dp_pa'] and abs((test['vestibule_moles']-sum(v['moles']))-rate*duration)<1e-8
            test.update(status='PASS_SCOPED' if passed else 'FAIL_SCOPED',duration_s=duration,mean_leak_mol_s=rate,end_dp_pa=dp,end_s=elapsed)
            gas.update(mode='isolated',test=test)
        elif action=='equalize':
            if gas['mode']!='isolated' or not gas['test'] or gas['test']['status']!='PASS_SCOPED':raise ValueError('Closed fixture test must pass before internal valve opens')
            gas.update(mode='equalize',test={**gas['test'],'status':'CONSUMED_SCOPED'})
        elif action=='isolate':
            gas.update(mode='isolated',test=({**gas['test'],'status':'ABORTED'} if gas['mode']=='test' else gas['test']))
        else:raise ValueError('Unknown gas fixture command')
    ship_gas_rates(state[2:],gas)
    return {**services,'gas':gas,'state':state}

def ship_service_rates(y,state,services):
    """One ideal current-limited charge port and one conductive thermal port.
    Disconnected teaching ship inventory is isolated, not a full ship ECLSS.
    Optional closed internal gas fixture shares this same state; no flow
    between spacecraft or claim of gas seal/hardware parameters.
    Link power is an actual load of the station feeder.
    """
    p=services['parameters'];e,t=state[:2]
    if not (0.<e<=p['capacity_j']+1e-8 and 200.<t<400.):raise ValueError('Ship service inventory outside teaching domain')
    enabled=services['enabled'];power=p['charge_limit_w']*max(0.,1-e/p['capacity_j']) if enabled else 0.
    heat=p['conductance_w_k']*(t-y[7]) if enabled else 0.
    rates=[power,-heat/p['thermal_capacity_j_k']];report={'enabled':enabled,'energy_j':e,'temperature_k':t,'power_export_w':power,'heat_to_station_w':heat,'parameters':p,'scope':'Учебные тепло- и электропорты; межкорабельный газовый/водный обмен не разрешён'}
    if services.get('gas'):
        extra,gas_report=ship_gas_rates(state[2:],services['gas']);rates+=extra
        # Observe the real station molar state, never duplicate it or pass its
        # derived gas energy into the existing thermal ledger a second time.
        n=y[22:25];temperature=y[7];volume=float(COUPLED_PARAMETERS['volume'])
        gas_report['station_observation']={'moles':list(n),'temperature_k':temperature,'volume_m3':volume,'pressure_pa':sum(n)*SHIP_GAS_R*temperature/volume,'derived_internal_energy_j':sum(a*c for a,c in zip(n,SHIP_GAS_CV))*temperature,'water_mol':y[25],'gas_mass_kg':sum(a*b for a,b in zip(n,SHIP_GAS_MOLAR_MASS)),'station_valve':'BLOCKED_VARIABLE_MASS'}
        report['gas_fixture']=gas_report
    elif len(state)!=2:raise ValueError('Invalid energy inventory dimension')
    return rates,report

def ship_free_release(body,env,fixture):
    import numpy as np
    # R73 release exports station axes; R74 locks only nearly aligned and
    # explicitly stores relative ship rotation for exact restoration.
    B=np.asarray(body.get('ship_axes_base',np.eye(3)));R=np.asarray(body['body_axes_inertial'])@B
    L=np.asarray(env['attitude_basis'])@R
    from scipy.spatial.transform import Rotation
    q=Rotation.from_matrix(L).as_quat();q=[float(q[3]),*q[:3].tolist()]
    spin=R.T@np.asarray(body['spin_inertial_rad_s'])
    return {**fixture,'state':[*body['position_km'],*body['velocity_km_s'],*q,*spin.tolist(),float(fixture.get('dissipated_j',0.)),*([R73_SHIPS[fixture['ship']][0]-body['mass']] if fixture.get('powered') else [])]}

def equipment_rates(factors,temperature,radiated,*,thermal_duty=1.):
    a=EQUIPMENT_PARAMETERS
    oga,water,thermal,battery=(factors.get(k,1.) for k in EQUIPMENT_FACTORS)
    if not all(0<=v<=1 for v in (oga,water,thermal)) or battery not in (.5,1.):
        raise ValueError('Недопустимый режим оборудования / нет резервной ветви')
    # Filter fouling is a hydraulic-resistance multiplier, not a contaminant mass state.
    filter_r=factors.get('eq_filter',1.)
    if not 1<=filter_r<=20:raise ValueError('Учебный фильтр: предел сопротивления')
    water_fraction=water*m.sqrt(2/(1+filter_r))
    wr=a['water_flow_mol_s']*water_fraction;wp=a['water_head_pa']*filter_r*water_fraction**2
    if not 0<=thermal_duty<=1:raise ValueError('Некорректная команда теплоотвода')
    actual_thermal=thermal*thermal_duty
    cq=a['coolant_flow_kg_s']*actual_thermal;cp=a['coolant_head_pa']*actual_thermal**2
    pump=wp*wr*.01801528/1000/a['water_efficiency']+cp*cq/a['coolant_density']/a['coolant_efficiency']
    def conductance(q):
        c=q*a['coolant_cp'];return -c*m.expm1(-a['coolant_ua_w_k']/c) if c else 0.
    g=conductance(cq)
    # Couple radiator surface temperature to the exchanger; solve the monotone
    # steady balance G(T-Tr)=k(Tr^4-T_sink^4). No independent thermal solver.
    sink=3.;k=radiated/(temperature**4-sink**4);lo=sink;hi=temperature
    for _ in range(48):
        mid=(lo+hi)/2
        if g*(temperature-mid)>k*(mid**4-sink**4):lo=mid
        else:hi=mid
    tr=(lo+hi)/2;heat=g*(temperature-tr)
    return {'equipment_oga_fraction':oga,'equipment_water_fraction':water_fraction,'water_filter_resistance_ratio':filter_r,'equipment_thermal_fraction':thermal,
        'equipment_battery_branches':int(2*battery),'water_pump_head_pa':wp,'water_pump_flow_mol_s':wr,
        'coolant_head_pa':cp,'coolant_flow_kg_s':cq,'heat_exchanger_w_k':g,'equipment_pump_power_w':pump,
        'equipment_heat_rejection_w':heat,'radiator_temperature_k':tr,'heat_exchanger_residual_w':heat-k*(tr**4-sink**4)}
def equipment_battery(bus_net,branches):
    if branches not in (1,2) or not m.isfinite(bus_net):raise ValueError('Некорректная батарейная ветвь')
    a=EQUIPMENT_PARAMETERS;v=a['battery_voltage_v'];r=a['battery_branch_r_ohm']/branches
    demand=-bus_net;disc=v*v-4*r*demand
    if disc<=0:raise ValueError('Электрошина: нет допустимой рабочей точки батареи')
    current=2*demand/(v+m.sqrt(disc))
    if abs(current)>branches*a['battery_branch_limit_a']:raise ValueError('Электрошина: предел тока батареи')
    return {'battery_current_a':current,'battery_terminal_v':v-r*current,'battery_loss_w':r*current**2}

# R59: explicit educational thermal nodes and priority load controller.
# Areal mass 5 kg/m2, specific heat 900 J/kg/K, two radiating faces;
# shell effective capacity 100 kJ/K. No identification against ISS telemetry.
R59_PANEL_CAPACITY=45000.
R59_SHELL_CAPACITY=100000.
R59_SIGMA=5.670374419e-8
R59_PANEL_EMISSIVITY=.8
R59_SHELL_EMISSIVITY=.8
R59_PANEL_SHELL_G=2.
R59_SHELL_CABIN_G=5.
R59_DISCRETIONARY_W=1500.
R59_CHARGE_TIME=60.
R59_CABIN_CONTROL_LOW=291.15
R59_CABIN_CONTROL_HIGH=300.15

def r59_bus(net, energies, branches, capacity):
    """Independent branch dispatch; power not accepted is curtailed at array.
    Discharge remains a physically bounded domain, not a fictitious source."""
    active=[0,1] if branches==2 else [1]
    powers=[0.,0.];loss=[0.,0.];currents=[0.,0.];volts=[None,None]
    if net>=0:
        caps=[max(0.,(capacity/2-energies[i])/R59_CHARGE_TIME) for i in active]
        total=sum(caps);accepted=min(net,total)
        allocation=[accepted*c/total if total else 0. for c in caps]
    else:
        total=sum(energies[i] for i in active)
        if total<=0:raise ValueError('R59: доступная батарея разряжена')
        allocation=[net*energies[i]/total for i in active];accepted=net
    for i,b in zip(active,allocation):
        q=equipment_battery(b,1);loss[i]=q['battery_loss_w'];powers[i]=b-loss[i];currents[i]=q['battery_current_a'];volts[i]=q['battery_terminal_v']
    return powers,loss,currents,volts,max(0.,net-accepted)

# R60: two representative module equipment nodes and two fluid energy stores.
# Educational allocation, not measured Zvezda/Destiny parameters or EPS topology.
R60_CAPACITIES=(50000.,70000.,20000.,30000.)
R60_MODULE_G=(80.,120.)
R60_EARTH_IR=237.
R60_EARTH_ALBEDO=.30
R60_FLOW_RESISTANCE=(.15,.25,.60)
# Full flow at the existing nominal cabin setpoint, rather than at its upper
# acceptance limit. Keep the R59 lower/upper acceptance criteria unchanged.
R60_CABIN_SETPOINT=295.15

def r60_earth_radiation(q,normal,sun,flux,p):
    """Finite visible Earth disk, uniform OLR and Lambert local reflection.
    3 Gauss nodes in cos(theta), 8 equally spaced azimuths. Not a certified
    quadrature or CERES map; panels receive on both faces, shell/radiator
    represented by isotropic equivalent area (no identified radiator pose).
    """
    r=norm(q);nadir=scale(q,-1/r);mu0=m.sqrt(1-(R/r)**2)
    tangent=sub(sun,scale(nadir,dot(sun,nadir)))
    if norm(tangent)<1e-10:tangent=cross(nadir,[1.,0.,0.] if abs(nadir[0])<.9 else [0.,1.,0.])
    e=unit(tangent);f=cross(nadir,e)
    nn,ne,nf=dot(normal,nadir),dot(normal,e),dot(normal,f)
    sn,se,sf=dot(sun,nadir),dot(sun,e),dot(sun,f)
    ir_panel=alb_panel=ir_iso=alb_iso=0.
    for node,weight in ((-.7745966692414834,5/9),(0.,8/9),(.7745966692414834,5/9)):
        mu=(1+mu0+(1-mu0)*node)/2;st=m.sqrt(1-mu*mu)
        # Near intersection with the visible spherical Earth surface.
        distance=r*mu-m.sqrt(max(0.,R*R-r*r*st*st))
        w=weight*(1-mu0)/8 # dOmega/pi
        for co,si in ((1.,0.),(.7071067811865476,.7071067811865476),(0.,1.),(-.7071067811865476,.7071067811865476),(-1.,0.),(-.7071067811865476,-.7071067811865476),(0.,-1.),(.7071067811865476,-.7071067811865476)):
            proj=abs(nn*mu+st*(ne*co+nf*si))
            lit=max(0.,min(1.,(-r*sn+distance*(mu*sn+st*(se*co+sf*si)))/R))
            ir=w*R60_EARTH_IR;alb=w*R60_EARTH_ALBEDO*flux*lit
            ir_panel+=ir*proj;alb_panel+=alb*proj;ir_iso+=ir;alb_iso+=alb
    panel_ir=R59_PANEL_EMISSIVITY*p['panel_area']*ir_panel;panel_alb=p['alpha']*p['panel_area']*alb_panel
    shell_ir=R59_SHELL_EMISSIVITY*p['body_area']/4*ir_iso;shell_alb=.2*p['body_area']/4*alb_iso
    ar=p['radiator_coefficient']/R59_SIGMA
    radiator_ir=ar/4*ir_iso;radiator_alb=.2*ar/4*alb_iso
    return {'earth_panel_ir_w':panel_ir,'earth_panel_albedo_w':panel_alb,'earth_shell_ir_w':shell_ir,'earth_shell_albedo_w':shell_alb,'earth_radiator_ir_w':radiator_ir,'earth_radiator_albedo_w':radiator_alb}

# R61: optional engineering network, same energy stores and RK4.
# Pump reference water flow from Columbus maximum (1050 kg/h); not measured
# Zvezda/Destiny flow. Other values are explicit design assumptions.
R61_WATER_FLOW=1050./3600.
R61_AMMONIA_FLOW=.12
R61_EXCHANGER_UA=(600.,600.,600.)
R61_CONVERTER_EFF=.95
R61_BUS_VOLTAGES=(28.,120.)

# Teaching parameters, not ISS component identification. The closed ring has
# fixed coolant inventory; rotor/flow reaction on the carrier is not closed.
WATER_DRIVE={'inertance_pa_s2_m3':2e8,'rotor_inertia_kg_m2':.002,'rated_speed_rad_s':100.,
             'bearing_ns_m':.0001,'motor_efficiency':.85,'motor_torque_limit_nm':2.,
             'speed_time_s':.5,'valve_time_s':.4,'min_total_opening':.25,'rho':1000.}


WATER_PRESSURE={'nodes':4,'reference_pa':100000.,'total_compliance_m3_pa':2e-8,'max_abs_pressure_pa':250000.,'min_abs_pressure_pa':20000.,'warn_low_pa':50000.,'warn_high_pa':150000.}


def water_pressure_refine(x):
    """Explicit refinement of a lumped checkpoint. Equal flows and zero
    incremental pressure preserve flow/rotor energy; not measured pressure.
    No reset of rotor speeds, valves or integrated work/heat."""
    if len(x)!=7:raise ValueError('Pressure refinement requires a seven-coordinate water drive')
    n=WATER_PRESSURE['nodes'];return list(x)+[0.]*n+[x[0]]*(n-1)


def hydraulic_pressure_ring(flows,pressure,head,losses,inertance,compliance):
    """Oriented finite cycle, edge i enters node i from node i-1. Equal
    inertance/compliance per element. Pressure is deviation from reference.
    Algebraic material incidence, not a second time integrator."""
    n=len(flows)
    if n<2 or len(pressure)!=n or len(losses)!=n or not all(m.isfinite(v) for v in [*flows,*pressure,*losses,head,inertance,compliance]) or min(inertance,compliance)<=0:raise ValueError('Invalid pressure graph')
    dp=[(flows[i]-flows[(i+1)%n])/compliance for i in range(n)]
    dq=[hydraulic_edge_rate(pressure[i-1]-pressure[i],head if i==0 else 0.,losses[i],inertance) for i in range(n)]
    pe=.5*compliance*sum(p*p for p in pressure);ke=.5*inertance*sum(q*q for q in flows)
    pr=compliance*sum(p*d for p,d in zip(pressure,dp));kr=inertance*sum(q*d for q,d in zip(flows,dq));loss=sum(q*d for q,d in zip(flows,losses))
    return dq,dp,{'pressure_energy_j':pe,'flow_energy_j':ke,'pressure_rate_w':pr,'flow_rate_w':kr,'friction_heat_w':loss,'volume_rate_residual_m3_s':compliance*sum(dp),'fluid_power_residual_w':head*flows[0]-loss-pr-kr}


def water_drive_initial(faults):
    a=float(faults.get('eq_water_valve',1.));b=float(faults.get('eq_water_bypass',0.))
    if not (0<=a<=1 and 0<=b<=1 and a+b>=WATER_DRIVE['min_total_opening']):raise ValueError('Water drive: open main or bypass before activation')
    return [0.,0.,0.,a,b,0.,0.] # Q, two rotor speeds, two valve positions, electricity/heat integrals


def water_drive_rates(x,station,faults):
    """Fixed total inventory, concentrated or finite pressure ring; two rotors, ideal exclusive
    hydraulic selector, inertance, quadratic losses and finite valve travel.
    Stored rotor and flow energy is not instantaneous cabin heat. No spatial
    momentum closure, intership transfer, calibrated water hammer or pump identification.
    """
    d=WATER_DRIVE;Q,w1,w2,a,b,work,heat=x[:7]
    distributed=len(x)>7;n=WATER_PRESSURE['nodes'];ring_size=7+2*n-1
    Qn=R61_WATER_FLOW/d['rho'];L=d['inertance_pa_s2_m3'];J=d['rotor_inertia_kg_m2'];wn=d['rated_speed_rad_s'];B=d['bearing_ns_m']
    if len(x) not in (7,ring_size) or not all(m.isfinite(v) for v in x) or not ((-3*Qn if distributed else 0.)<=Q<=(3 if distributed else 2)*Qn and 0<=w1<=1.05*wn and 0<=w2<=1.05*wn and 0<=a<=1 and 0<=b<=1 and a+b>=d['min_total_opening']-1e-12 and work>=0 and heat>=0):raise ValueError('Water drive: outside qualified local state domain')
    f=faults or {};at=float(f.get('eq_water_valve',1.));bt=float(f.get('eq_water_bypass',0.));primary=float(f.get('eq_loop_water',1.));reserve=float(f.get('eq_water_reserve',0.));thermal=float(f.get('eq_thermal',1.))
    if not all(m.isfinite(v) and 0<=v<=1 for v in (at,bt,primary,reserve,thermal)) or at+bt<d['min_total_opening']:raise ValueError('Water drive: keep main or bypass open (sum >= .25)')
    if f.get('eq_power_isolated',0.) or not f.get('eq_destiny_connected',1.):thermal=0.
    duty=max(0.,min(1.,(station[7]-R59_CABIN_CONTROL_LOW)/(R60_CABIN_SETPOINT-R59_CABIN_CONTROL_LOW)))
    selected=1 if primary==0 and reserve>0 else 0
    speeds=[w1,w2];target=[0.,0.];target[selected]=wn*duty*thermal*(primary if selected==0 else reserve)
    H=80000.*(speeds[selected]/wn)**2
    k=40000./Qn**2;loss_pump=k*Q*Q;loss_branch=k*Q*Q/(a+b)**2
    tail=[];ring=None;pressure_energy=0.;pressure_rate=0.;Qout=Q
    if distributed:
        pressure=x[7:7+n];flows=[Q]+x[7+n:];Qout=flows[-1];C=WATER_PRESSURE['total_compliance_m3_pa']/n;Le=L/n
        absolute=[WATER_PRESSURE['reference_pa']+v for v in pressure]
        if not (min(absolute)>WATER_PRESSURE['min_abs_pressure_pa'] and max(absolute)<WATER_PRESSURE['max_abs_pressure_pa'] and max(abs(v) for v in flows)<=3*Qn):raise ValueError('Pressure ring: outside teaching pressure/flow domain, no clipping')
        # Split the former upstream resistance among series elements; the
        # old terminal valve/bypass equivalent remains, with signed flow.
        losses=[k/(n-1)*v*abs(v) for v in flows[:-1]]+[k*Qout*abs(Qout)/(a+b)**2]
        dq,dp,ring=hydraulic_pressure_ring(flows,pressure,H,losses,Le,C)
        qdot=dq[0];tail=dp+dq[1:];loss_pump=sum(losses[:-1]);loss_branch=losses[-1];pressure_energy=ring['pressure_energy_j'];pressure_rate=ring['pressure_rate_w']
        ring.update({'node_pressure_pa':absolute,'node_pressure_rate_pa_s':dp,'edge_flow_m3_s':flows,'edge_flow_rate_m3_s2':dq,'edge_loss_pa':losses,'compliance_m3_pa':C,'inertance_pa_s2_m3':Le,'node_volume_delta_m3':[C*p for p in pressure],'total_volume_delta_m3':C*sum(pressure),'pump_flow_kg_s':Q*d['rho'],'terminal_flow_kg_s':Qout*d['rho'],'inventory_rate_kg_s':d['rho']*(Q-Qout),'pressure_span_pa':max(absolute)-min(absolute),'sample_pressure_min_pa':min(absolute),'sample_pressure_max_pa':max(absolute),'carrier_force_n':None})
    else:qdot=hydraulic_edge_rate(0.,H,loss_pump+loss_branch,L)
    shaft=[80000.*w*Q/wn**2 if i==selected else 0. for i,w in enumerate(speeds)]
    motor=[max(0.,min(d['motor_torque_limit_nm'],J*(u-w)/d['speed_time_s']+(B*w+load if u>0 else 0.))) for u,w,load in zip(target,speeds,shaft)]
    wd=[(t-B*w-load)/J for t,w,load in zip(motor,speeds,shaft)]
    mechanical=sum(t*w for t,w in zip(motor,speeds));electric=mechanical/d['motor_efficiency'];bearing=B*(w1*w1+w2*w2);friction=ring['friction_heat_w'] if distributed else (loss_pump+loss_branch)*Q;motor_heat=electric-mechanical;loss=bearing+friction+motor_heat
    stored=(ring['flow_energy_j']+pressure_energy if distributed else .5*L*Q*Q)+.5*J*(w1*w1+w2*w2);stored_rate=(ring['flow_rate_w']+pressure_rate if distributed else L*Q*qdot)+J*(w1*wd[0]+w2*wd[1]);main=Qout*a/(a+b)*d['rho'];bypass=Qout*b/(a+b)*d['rho'];mass_flow=Qout*d['rho']
    return [qdot,*wd,(at-a)/d['valve_time_s'],(bt-b)/d['valve_time_s'],electric,loss]+tail,{
        'status':'DYNAMIC_PRESSURE_RING_ENERGY_COUPLING' if distributed else 'DYNAMIC_FIXED_INVENTORY_ENERGY_COUPLING','pressure_ring':ring,'selected_pump':'primary' if selected==0 else 'reserve','primary_speed_rad_s':w1,'reserve_speed_rad_s':w2,'target_speed_rad_s':target,'motor_torque_nm':motor,'electric_power_w':electric,'shaft_power_w':mechanical,'pump_head_pa':H,'branch_pressure_drop_pa':loss_branch,'pump_internal_loss_pa':ring['edge_loss_pa'][0] if distributed else loss_pump,'upstream_total_loss_pa':loss_pump,'flow_m3_s':Q,'flow_rate_m3_s2':qdot,'main_kg_s':main,'bypass_kg_s':bypass,'total_kg_s':mass_flow,'valve':a,'bypass_open':b,'valve_target':at,'bypass_target':bt,'primary_command':primary,'reserve_command':reserve,'speed_fraction':speeds[selected]/wn,'stored_energy_j':stored,'stored_rate_w':stored_rate,'heat_w':loss,'bearing_heat_w':bearing,'friction_heat_w':friction,'motor_heat_w':motor_heat,'work_j':work,'heat_j':heat,'power_residual_w':electric-loss-stored_rate,'mass_flow_residual_kg_s':mass_flow-main-bypass,'carrier_force_n':None,'carrier_torque_nm':None,'scope':('Finite four-node compliant pressure ring; signed local flows, ideal pump selector and terminal parallel split. No calibrated wave speed, mobile-carrier reaction, or valve-actuator power.' if distributed else 'Fixed-inventory lumped ring; ideal exclusive pump selector. Energy and flow coupling only; pressure wave, spatial reaction, variable reservoir mass and valve-actuator power OPEN.')}


# R85: explicitly declared teaching geometry, not an ISS registration.
# Balanced contra-rotating pump pairs: effective scalar J and speed are the
# R82 motor model, with zero net relative rotor angular momentum. Locked rotor
# inertia is included in the existing wet carrier reference. No extra mass.
WATER_SPATIAL_GEOMETRY={'nodes_m':[[1.,0.,0.],[1.,1.,0.],[0.,1.,0.],[0.,0.,0.]],'edge_bends_m':{'e0':[],'e1':[],'e2':[],'e3':[]},'mobile_arm':True}
WATER_SPATIAL_V0_M3=.005

def water_spatial_descriptor():
    from copy import deepcopy
    return {'id':'R85_RIGID_SPATIAL_RING_V1','geometry':deepcopy(WATER_SPATIAL_GEOMETRY),'reference_node_volume_m3':WATER_SPATIAL_V0_M3,'pressure':dict(WATER_PRESSURE),'drive':dict(WATER_DRIVE),'rotor_model':'balanced_counterrotating_ideal_pairs'}

def water_spatial_prepare(station):
    n=WATER_PRESSURE['nodes'];L=WATER_DRIVE['inertance_pa_s2_m3']/n
    model={'rho':WATER_DRIVE['rho'],'nodes':[{'v0':WATER_SPATIAL_V0_M3} for _ in range(n)],'edges':[{'id':'e'+str(i),'i':(i-1)%n,'j':i,'inertance':L} for i in range(n)]}
    model['carrier']=hydraulic_mobile_prepare(model,WATER_SPATIAL_GEOMETRY,reference_state=station,reference_attached=[])
    return model

def water_spatial_stage(station,water,wr,report,command,wheel,engineering,model):
    """Use R84 spatial graph solve for the existing R83 pressure ring.
    Partition kinetic energy into pure flow (water ledger) and carrier plus
    cross terms (station ledger); book the reciprocal power exactly once.
    Station position/velocity remain total COM, not a second trajectory.
    """
    import numpy as np
    if not command['free_cm'] or command.get('attached') or command.get('external_contact') is not None or command.get('contact') or len(water)!=14:raise ValueError('Spatial water requires undocked, contact-free COM apparatus')
    ring=report['pressure_ring'];n=len(model['nodes']);C=ring['compliance_m3_pa'];L=ring['inertance_pa_s2_m3'];Q=np.asarray(ring['edge_flow_m3_s']);p=np.asarray(water[7:7+n]);V=WATER_SPATIAL_V0_M3+C*p
    if min(V)<=0:raise ValueError('Spatial water: nonpositive storage')
    hd=[C*v for v in ring['node_pressure_rate_pa_s']]+[0.]*n+list(ring['edge_flow_rate_m3_s2'])+[0.]
    w=np.asarray(station[14:17]);jv=np.asarray(station[51:58]);wt=np.array([wheel['tau_'+a] for a in 'xyz']);ext=np.array([wheel['external_'+a] for a in 'xyz']);tau=np.asarray(engineering['joint_torque_nm']);drive=tau-ARM_DAMPING*jv
    stage={'hydraulic_rates':hd,'hydraulic_observations':{'nodes':[{'pressure_pa':v} for v in ring['node_pressure_pa']],'edges':[{} for _ in range(n)]},'wheel_momentum':list(station[17:20]),'carrier_force':np.r_[np.zeros(3),wt+ext,drive]}
    x=np.r_[V,np.zeros(n),Q,0.,np.zeros(3),station[10:14],np.zeros(3),w,station[44:51],jv,0.]
    _,o=hydraulic_mobile_rates(x,model,stage=stage);c=o['carrier'];acc=np.asarray(c['generalized_acceleration']);qd=acc[13:];kdot=c['kinetic_rate_w'];flow_rate=float(L*(Q@qd));flow_old=ring['flow_rate_w'];transfer=flow_old-flow_rate;I=np.asarray(COUPLED_INERTIA,float);base_rate=float((I*w)@acc[3:6]);base_energy=.5*float((I*w)@w)
    kd=kdot-base_rate-flow_rate;kc=c['kinetic_energy_j']-base_energy-ring['flow_energy_j'];correction=base_rate-float(w@(wt+ext))-transfer
    # The generalized power identity is independent of the thermal ledger.
    mech_residual=kdot-float(w@(wt+ext)+jv@drive)-flow_old
    if abs(mech_residual)>1e-6:raise ValueError('Spatial water mechanical power residual')
    engineering.update({'base_acceleration_rad_s2':acc[3:6].tolist(),'acceleration_rad_s2':acc[6:13].tolist(),'state_rates':np.r_[jv,acc[6:13]].tolist(),'kinetic_j':None,'kinetic_rate_w':kd,'base_energy_correction_w':correction,'heat_w':engineering['electrical_w']-kd-correction,'base_offset_from_com_m':(-np.asarray(c['center_of_mass_body_m'])).tolist(),'base_velocity_from_com_m_s':c['mount_velocity_body_m_s'],'base_recoil_acceleration_m_s2':c['mount_acceleration_body_m_s2'],'body_momentum_nms':c['body_momentum_with_wheels_nms'],'body_base_momentum_nms':None,'body_arm_momentum_nms':None,'base_linear_momentum_kg_m_s':None,'arm_linear_momentum_kg_m_s':None,'support_moment_nm':None,'mass_matrix_si':np.asarray(c['metric_reduced_si'])[:10,:10].tolist(),'mass_min_eigenvalue':c['spatial_metric_min_eigenvalue'],'spatial_water_kinetic_correction_j':kc})
    wr=list(wr);wr[0]=float(qd[0]);wr[11:14]=qd[1:].tolist();ring.update({'edge_flow_rate_m3_s2':qd.tolist(),'flow_rate_w':flow_rate,'fluid_power_residual_w':report['pump_head_pa']*float(Q[0])-ring['friction_heat_w']-ring['pressure_rate_w']-flow_rate-transfer,'carrier_force_n':c['reaction_force_body_n']})
    c['frame']='body vectors, and local inertial axes fixed at session initialization; origin is instantaneous total COM for momentum (zero internal P)';c['center_of_mass_offset_local_m']=c.pop('center_of_mass_inertial_m')
    c['carrier_kinetic_correction_j']=kc
    report.update({'status':'SPATIAL_WATER_COM_COUPLING','flow_rate_m3_s2':float(qd[0]),'stored_rate_w':report['stored_rate_w']-transfer,'power_residual_w':report['electric_power_w']-report['heat_w']-(report['stored_rate_w']-transfer)-transfer,'carrier_force_n':c['reaction_force_body_n'],'carrier_torque_nm':c['reaction_torque_body_nm'],'carrier_power_w':transfer,'spatial_mechanical_power_residual_w':mech_residual,'spatial_state_rates':wr,'carrier':c,'geometry':model['carrier']['geometry'],'node_mass_kg':(model['rho']*V).tolist(),'scope':'Spatial closed water ring: explicit rigid teaching geometry, compliant storage, balanced ideal pump pairs, active 7R and wheels. No contact/topology, local wall stress or intership transfer.'})
    return engineering,report

def r61_hydraulics(duty,thermal,water=1.,ammonia=1.,*,topology=None,water_dynamic=None):
    """Two quasi-steady closed circuits; head curve and quadratic loss.
    Rated head 40 kPa at nominal flow; shutoff head 80 kPa. Speed ratio
    scales the pump curve, never invents pressure/flow when stopped.
    Heat conductance is bounded by both stream capacity rates and UA.
    """
    if not all(type(v) in (int,float) and m.isfinite(v) and 0<=v<=1 for v in (duty,thermal,water,ammonia)):raise ValueError("R64: недопустимая команда насоса")
    speed=duty*thermal
    def loop(nom,rho,cp,speed):
        resistance=40000./nom**2
        flow=speed*nom
        head=resistance*flow**2
        return flow,head,head*flow/rho/.65,flow*cp
    topology=topology or {}
    def network(label,nom,rho,cp,primary):
        # Two parallel identical teaching pumps with ideal check valves, two
        # parallel passive branches (heat exchanger and bypass). The existing
        # 40/80 kPa curve and nominal flow define all conductance scales.
        valve=topology.get('eq_'+label+'_valve',1.);bypass=topology.get('eq_'+label+'_bypass',0.);reserve=topology.get('eq_'+label+'_reserve',0.)
        if not all(type(v) in (int,float) and m.isfinite(v) and 0<=v<=1 for v in (valve,bypass,reserve)):raise ValueError('R65: команда гидравлической ветви вне [0,1]')
        sp=speed*primary;sr=speed*reserve
        if valve==1. and bypass==0. and reserve==0.:
            # Preserve the exact old numerical route in the original topology.
            q,h,p,c=loop(nom,rho,cp,sp);return (q,h,p,c,{'main':q,'bypass':0.,'primary':q,'reserve':0.,'balance':0.,'valve':valve,'bypass_open':bypass,'reserve_command':reserve})
        hmax=80000.*max(sp,sr)*max(sp,sr)
        def flows(h):
            pump=[nom*m.sqrt(max(0.,(80000.*v*v-h)/40000.)) for v in (sp,sr)]
            root=nom*m.sqrt(max(0.,h/40000.));return pump[0],pump[1],valve*root,bypass*root
        lo=0.;hi=hmax
        for _ in range(60):
            h=(lo+hi)/2;qp,qr,qm,qb=flows(h)
            if qp+qr>qm+qb:lo=h
            else:hi=h
        h=(lo+hi)/2 if valve+bypass>0. else hmax
        qp,qr,qm,qb=flows(h);residual=qp+qr-qm-qb
        if abs(residual)>1e-10:raise ValueError('R65: невязка непрерывности расхода')
        return qm,h,h*(qp+qr)/rho/.65,qm*cp,{'main':qm,'bypass':qb,'primary':qp,'reserve':qr,'balance':residual,'valve':valve,'bypass_open':bypass,'reserve_command':reserve}
    if water_dynamic is None:w,hw,pw,cw,wn=network('water',R61_WATER_FLOW,1000.,4180.,water)
    else:
        h=water_dynamic;w=h['main_kg_s'];hw=h['branch_pressure_drop_pa'];pw=h['electric_power_w'];cw=abs(w)*4180.
        pump=(h.get('pressure_ring') or {}).get('pump_flow_kg_s',h['total_kg_s']);accum=(h.get('pressure_ring') or {}).get('inventory_rate_kg_s',0.)
        wn={'main':w,'bypass':h['bypass_kg_s'],'primary':pump if h['selected_pump']=='primary' else 0.,'reserve':pump if h['selected_pump']=='reserve' else 0.,'inventory_rate_kg_s':accum,'balance':pump-w-h['bypass_kg_s']-accum,'valve':h['valve'],'bypass_open':h['bypass_open'],'reserve_command':h['reserve_command']}
    a,ha,pa,ca,an=network('ammonia',R61_AMMONIA_FLOW,650.,4700.,ammonia)
    def conductance(c,ua):return -c*m.expm1(-ua/c) if c else 0.
    # Counterflow effectiveness for the two finite-capacity streams.
    cmin=min(cw,ca);cmax=max(cw,ca)
    if cmin:
        cr=cmin/cmax;ntu=R61_EXCHANGER_UA[1]/cmin
        if abs(1-cr)<1e-10:eps=ntu/(1+ntu)
        else:
            h=-m.expm1(-ntu*(1-cr));eps=h/(1-cr+cr*h)
        gw=cmin*eps
    else:gw=0.
    gs=[conductance(cw,R61_EXCHANGER_UA[0]),gw,conductance(ca,R61_EXCHANGER_UA[2])]
    return {'water_coolant_flow_kg_s':w,'ammonia_coolant_flow_kg_s':a,'water_coolant_head_pa':hw,'ammonia_coolant_head_pa':ha,'water_coolant_pump_w':pw,'ammonia_coolant_pump_w':pa,'water_capacity_rate_w_k':cw,'ammonia_capacity_rate_w_k':ca,'hydraulic_conductance_w_k':gs,'hydraulic_speed_fraction':speed,'water_speed_fraction':speed*water if water_dynamic is None else water_dynamic['speed_fraction'],'ammonia_speed_fraction':speed*ammonia,'water_hydraulic_network':wn,'ammonia_hydraulic_network':an}

def r61_bus(gen,loads,energies,branches,capacity,remaining=2,*,feeders=(True,True)):
    """Two regulated load buses behind a common PV distribution source.
    Branch isolation reroutes source through remaining storage, not a
    second energy source. Explicit local conversion losses on both feeders.
    """
    if len(feeders)!=2 or any(not f and l!=0. for f,l in zip(feeders,loads)):raise ValueError('R65: открытый фидер не может питать нагрузку')
    demand=[x/R61_CONVERTER_EFF for x in loads];loss=[d-x for d,x in zip(demand,loads)]
    if branches==0 and all(x==0. for x in loads) and gen>=0.:
        # Explicit source/feeder isolation. Unharvested PV power returns to
        # the panel thermal ledger via curtailment. No battery discharge.
        return [0.,0.],[0.,0.],[0.,0.],[None,None],gen,{'bus_zvezda_voltage_v':0.,'bus_destiny_voltage_v':0.,'bus_zvezda_load_w':0.,'bus_destiny_load_w':0.,'bus_zvezda_current_a':0.,'bus_destiny_current_a':0.,'converter_loss_w':0.,'bus_source_demand_w':0.,'bus_storage_transfer_w':0.,'bus_transfer_limit_w':EQUIPMENT_PARAMETERS['battery_voltage_v']*EQUIPMENT_PARAMETERS['battery_branch_limit_a'],'primary_branch_1_net_w':0.,'primary_branch_2_net_w':0.,'bus_power_residual_w':0.,'battery_1_connected':False,'battery_2_connected':False}
    if branches not in (1,2) or remaining not in (1,2):raise ValueError("R64: недопустимая конфигурация АКБ")
    net=gen-sum(demand);active=[0,1] if branches==2 else [int(remaining)-1]
    powers=[0.,0.];losses=[0.,0.];currents=[0.,0.];volts=[None,None]
    if net>=0:
        caps=[max(0.,(capacity/2-energies[i])/R59_CHARGE_TIME) for i in active];accepted=min(net,sum(caps))
        alloc=[accepted*c/sum(caps) if sum(caps) else 0. for c in caps]
    else:
        accepted=net
        total=sum(energies[i] for i in active)
        if total<=0:raise ValueError('R61: доступная батарея разряжена')
        alloc=[net*energies[i]/total for i in active]
    # Measured at the common primary source before battery ohmic losses.
    nominal_share=[net*d/sum(demand) if sum(demand) else net/2 for d in demand]
    actual=[0.,0.]
    for i,b in zip(active,alloc):actual[i]=b
    # Curtailment is allocated in proportion to demand (equal if zero).
    curtailed=max(0.,net-accepted);base=nominal_share[0]-(curtailed*demand[0]/sum(demand) if sum(demand) else curtailed/2)
    transfer=actual[0]-base
    # Common feeder rating uses the existing 120 V branch current limit.
    transfer_limit=EQUIPMENT_PARAMETERS['battery_voltage_v']*EQUIPMENT_PARAMETERS['battery_branch_limit_a']
    if abs(transfer)>transfer_limit:raise ValueError('R61: предел перетока первичной шины')
    for i,b in zip(active,alloc):
        bq=equipment_battery(b,1);losses[i]=bq['battery_loss_w'];powers[i]=b-losses[i];currents[i]=bq['battery_current_a'];volts[i]=bq['battery_terminal_v']
    return powers,losses,currents,volts,max(0.,net-accepted),{'bus_zvezda_voltage_v':28. if feeders[0] else 0.,'bus_destiny_voltage_v':120. if feeders[1] else 0.,'bus_zvezda_load_w':loads[0],'bus_destiny_load_w':loads[1],'bus_zvezda_current_a':loads[0]/28.,'bus_destiny_current_a':loads[1]/120.,'converter_loss_w':sum(loss),'bus_source_demand_w':sum(demand),'bus_storage_transfer_w':transfer,'bus_transfer_limit_w':transfer_limit,'primary_branch_1_net_w':actual[0],'primary_branch_2_net_w':actual[1],'bus_power_residual_w':gen-sum(demand)-curtailed-sum(actual),'battery_1_connected':0 in active,'battery_2_connected':1 in active}

# 8-point Gauss-Legendre on [0,1], precomputed; azimuth integration uses
# exact mean |a+b cos(phi)| for IR. Albedo remains finite quadrature.
_R61_GAUSS=tuple((.5*(1+x),.5*w) for x,w in zip((-.9602898564975363,-.7966664774136267,-.5255324099163290,-.1834346424956498,.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363),(.1012285362903763,.2223810344533745,.3137066458778873,.3626837833783620,.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763)))
_R61_AZ=tuple((m.cos(2*m.pi*i/16),m.sin(2*m.pi*i/16)) for i in range(16))
def r61_earth_radiation(q,normal,sun,flux,p):
    r=norm(q);nadir=scale(q,-1/r);theta_max=m.asin(R/r);mu0=m.cos(theta_max)
    tangent=sub(sun,scale(nadir,dot(sun,nadir)))
    if norm(tangent)<1e-10:tangent=cross(nadir,[1.,0.,0.] if abs(nadir[0])<.9 else [0.,1.,0.])
    e=unit(tangent);f=cross(nadir,e);nn,ne,nf=dot(normal,nadir),dot(normal,e),dot(normal,f);sn,se,sf=dot(sun,nadir),dot(sun,e),dot(sun,f)
    bnorm=m.hypot(ne,nf);a_norm=abs(nn);split=m.asin(min(1.,a_norm))
    # Break at the projected sign-change boundary, integrate polar theta.
    ir=0.
    for lo,hi in ((0.,min(split,theta_max)),(min(split,theta_max),theta_max)):
        for x,w in _R61_GAUSS:
            theta=lo+(hi-lo)*x;mu=m.cos(theta);st=m.sin(theta);aa=a_norm*mu;bb=bnorm*st
            mean=aa if aa>=bb else 2/m.pi*(m.sqrt(max(0.,bb*bb-aa*aa))+aa*m.asin(aa/bb))
            ir+=2*w*(hi-lo)*st*mean*R60_EARTH_IR
    alb_panel=alb_iso=0.
    for x,w in _R61_GAUSS:
        mu=mu0+(1-mu0)*x*x;st=m.sqrt(max(0.,1-mu*mu));distance=r*mu-m.sqrt(max(0.,R*R-r*r*st*st));weight=4*w*(1-mu0)*x/16
        for co,si in _R61_AZ:
            lit=max(0.,min(1.,(-r*sn+distance*(mu*sn+st*(se*co+sf*si)))/R));a=weight*R60_EARTH_ALBEDO*flux*lit
            alb_iso+=a;alb_panel+=a*abs(nn*mu+st*(ne*co+nf*si))
    ir_iso=2*(1-mu0)*R60_EARTH_IR;ar=p['radiator_coefficient']/R59_SIGMA
    return {'earth_panel_ir_w':R59_PANEL_EMISSIVITY*p['panel_area']*ir,'earth_panel_albedo_w':p['alpha']*p['panel_area']*alb_panel,'earth_shell_ir_w':R59_SHELL_EMISSIVITY*p['body_area']/4*ir_iso,'earth_shell_albedo_w':.2*p['body_area']/4*alb_iso,'earth_radiator_ir_w':ar/4*ir_iso,'earth_radiator_albedo_w':.2*ar/4*alb_iso}

def coupled_rates(y,environment,angle,fan,parameters=None,*,torque=None,control=None,resource_faults=None,engineering=None,spatial_command=None,ship_link=None,water_dynamic=None,water_spatial=None,water_state=None):
    """State (r km,v km/s,E J,T K,C ppm,external J); explicit SI rates.
    Constrained normal or planar inertial attitude with internal reaction wheel.
    Motor electrical power minus mechanical work becomes heat.
    ECLSS effective clean-air flow proportional to fan power by explicit assumption.
    Reject eclipse switching and battery saturation rather than fake continuation."""
    p=parameters or coupled_parameters();q,u=list(y[:3]),list(y[3:6]);energy,temp,gas,external=y[6:10]
    thermal_network=environment.get('thermal_network',False)
    distributed=environment.get('distributed_network',False)
    physical_network=environment.get('physical_network',False)
    if physical_network and not distributed:raise ValueError('R61 requires R60')
    if water_dynamic is not None and not (physical_network and len(y)==64 and spatial_command is not None):raise ValueError('Dynamic water requires common 64D plant')
    isolation=(resource_faults or {}).get('eq_power_isolated',0.)
    if isolation not in (0.,1.):raise ValueError('R65: дискретная команда изоляции питания')
    blackout=bool(isolation)
    thermal_priority=(resource_faults or {}).get('eq_thermal_priority',0.)
    if thermal_priority not in (0.,1.) or (thermal_priority and (not physical_network or not environment.get('priority_load',False))):raise ValueError('R65: тепловой приоритет требует R61 и регулятор нагрузки')
    if blackout and (not physical_network or spatial_command is not None or len(y)!=50 or engineering is None or any(abs(engineering.get(k,0.))>1e-12 for k in ('electrical_w','kinetic_rate_w','elastic_rate_w'))):raise ValueError('R65: потеря питания квалифицируется только в 50D без активного 7R')
    switches=[(resource_faults or {}).get(k,1.) for k in ('eq_solar_connected','eq_zvezda_connected','eq_destiny_connected')]
    if any(v not in (0.,1.) for v in switches):raise ValueError('R65: дискретная команда контактора')
    solar_connected,zvezda_connected,destiny_connected=[bool(v) and not blackout for v in switches]
    if (not destiny_connected or blackout) and (not physical_network or spatial_command is not None or len(y)!=50 or engineering is None or any(abs(engineering.get(k,0.))>1e-12 for k in ('electrical_w','kinetic_rate_w','elastic_rate_w'))):raise ValueError('R65: отключение фидера оборудования только в 50D без активного 7R')
    if not destiny_connected:fan=0.
    export=0.;ship_heat=0.
    if ship_link is not None:
        if not (physical_network and destiny_connected and spatial_command is not None and any(c.get('frame')=='base' for c in spatial_command.get('attached',[]))):raise ValueError('Ship service port requires attached physical network and enabled feeder')
        export=ship_link['power_export_w'];ship_heat=ship_link['heat_to_station_w']
        if not (m.isfinite(export) and m.isfinite(ship_heat) and 0<=export<=500.):raise ValueError('Invalid ship service flux')
    tail=6 if distributed else 2
    if distributed and (not thermal_network or len(y) not in (50,64) or not all(200<x<400 for x in y[-4:-2]) or not 273.15<y[-2]<373.15 or not 195.4<y[-1]<350):raise ValueError('R60: модуль или однофазный теплоноситель вне учебной области')
    if thermal_network and (len(y) not in ((50,64) if distributed else (46,60)) or not 3<y[-tail]<500 or not 3<y[1-tail]<500):raise ValueError('R59: наружный тепловой узел вне области модели')
    if resource_faults is not None:
        if not (control and control.get('extended')):raise ValueError('Возмущения ресурсов требуют связанной молярной модели')
        if set(resource_faults)-set(DIAGNOSIS_AXES+('f_capture_gain',)+EQUIPMENT_FACTORS+('eq_arm_power','eq_filter')+(R64_NETWORK_CONTROLS if physical_network else ())) or not all(type(v) in (float,int) and m.isfinite(v) for v in resource_faults.values()):raise ValueError('Некорректный физический поток')
    if not (0<energy and (energy<=p['battery_capacity'] if thermal_network else energy<p['battery_capacity']) and 200<temp<400 and gas>=0 and norm(q)>R+100):raise ValueError('Связанный опыт: выход из области модели (запас, температура, газ или высота)')
    radial=unit(q);transverse=unit(sub(u,scale(radial,dot(u,radial))));theta=m.radians(angle)
    # Fixed pointing is a constrained physical experiment; dynamic pointing
    # uses the same force/balance owner and an inertially fixed initial plane.
    motor=mechanical=removed=0.;extra=[];wheel_obs={}
    if control is not None:
        normal,mechanical,motor,extra,wheel_obs=coupled_wheel3(y,environment,p,control,powered=destiny_connected)
        if spatial_command is not None:
            engineering=arm_spatial_state(y,spatial_command,wheel_obs)
            if water_spatial is not None:
                wr,water_dynamic=water_drive_rates(water_state,y,resource_faults)
                engineering,water_dynamic=water_spatial_stage(y,water_state,wr,water_dynamic,spatial_command,wheel_obs,engineering,water_spatial)
            extra[4:7]=engineering['base_acceleration_rad_s2']
            for i,n in enumerate('xyz'):wheel_obs['wdot_'+n]=extra[4+i]
        extra += [p['flow_per_watt']*fan*gas,motor]
        wheel_obs['removed_rate']=extra[-2]
    elif torque is not None:
        theta,omega,h,removed,motor_energy=y[10:15]
        if abs(torque)>p['wheel_torque_limit'] or abs(h)>p['wheel_momentum_limit']+1e-10:raise ValueError('Ориентация: предел момента или накопленного импульса маховика')
        normal=add(scale(environment['attitude_basis'][0],m.cos(theta)),scale(environment['attitude_basis'][1],m.sin(theta)))
        # h is the absolute wheel angular momentum. No external torques or unloading.
        mechanical=torque*(omega-h/p['wheel_inertia'])
        motor=p['motor_idle']+max(0.,mechanical)/p['motor_efficiency']
        extra=[omega,torque/p['body_inertia'],-torque,p['flow_per_watt']*fan*gas,motor]
    else:normal=add(scale(radial,m.cos(theta)),scale(transverse,m.sin(theta)))
    rel=atmosphere_relative(q,u);speed=norm(rel)*1000;ram=unit(rel)
    shadow=cylindrical_shadow(q,environment['sun'])
    if 'visible_fraction' in environment:
        visible=environment['visible_fraction']
    else:
        if shadow!=environment['shadow']:raise ValueError('Граница тени: требуется отдельное исследование перехода; сократите интервал')
        visible=0. if shadow else 1.
    s=visible*max(0.,dot(normal,environment['sun']));d=abs(dot(normal,ram));flux=environment['irradiance']
    incident=p['panel_area']*flux*s;gen=p['eta']*incident;absorbed=p['alpha']*incident;load=p['base_load']+fan+motor
    radiated=p['radiator_coefficient']*(temp**4-p['sink_kelvin']**4);flow=p['flow_per_watt']*fan
    shed=0.;thermal_shed=0.
    if thermal_network and environment.get('priority_load',False):
        remaining=(resource_faults or {}).get('eq_battery_remaining',2) if physical_network else 2
        if remaining not in (1,2):raise ValueError('R64: активная ветвь АКБ должна быть 1 или 2')
        active_energy=sum(y[35:37]) if (resource_faults or {}).get('eq_battery',1.)==1. else 2*y[34+int(remaining)]
        soc=active_energy/p['battery_capacity']
        shed=R59_DISCRETIONARY_W*max(0.,min(1.,(.5-soc)/.25))
        # Explicit optional load-priority policy: existing cabin setpoint,
        # upper criterion and discretionary load only; no altered plant constants.
        if thermal_priority:thermal_shed=R59_DISCRETIONARY_W*max(0.,min(1.,(temp-R60_CABIN_SETPOINT)/(R59_CABIN_CONTROL_HIGH-R60_CABIN_SETPOINT)))
        shed=max(shed,thermal_shed);load-=shed
    if blackout:load=0.;shed=0.;thermal_shed=0.
    base_requested=p['base_load']-shed;z_base=.4*base_requested if zvezda_connected else 0.;d_base=base_requested-.4*base_requested if destiny_connected else 0.
    if not blackout and not (zvezda_connected and destiny_connected):load-=base_requested-z_base-d_base
    edot=gen-load;tdot=(absorbed-gen+load-radiated-mechanical)/p['heat_capacity'];cdot=(p['co2_source']-flow*gas)/p['volume']
    rho=atmosphere_density(q,p['rho120'],p['scale_height']);area=p['body_area']+p['panel_area']*d;ballistic=p['mass']/(p['drag_cd']*area)
    drag=.5*rho*p['drag_cd']*area*speed**2;outside=absorbed-radiated
    obs={'solar':s,'ram':d,'flux':flux,'fan':fan,'temp':temp,'gas':gas,'rho':rho,'speed':speed,'gen':gen,'edot':edot,'tdot':tdot,'cdot':cdot,'drag':drag,'outside':outside,'visible_fraction':visible}
    if 'environment_epoch' in environment:obs['environment_epoch']=environment['environment_epoch']
    if control is not None:obs.update(wheel_obs)
    elif torque is not None:
        obs.update({'motor':motor,'mech':mechanical,'torque':torque,'omega':omega,'wheel_h':h,'cos_theta':m.cos(theta),'sin_theta':m.sin(theta),'removed_rate':extra[3]})
    if control is not None and control.get('extended'):
        # Additional states: O2,N2,CO2 (mol), water/waste (mol), vented H2,
        # captured CO2, respiration integral, chemical energy, fuel, external impulse xyz.
        o2,n2,co2,water,waste,h2,captured,respired,chemical,fuel,*impulse=y[22:35]
        total=o2+n2+co2
        if min(o2,n2,co2,water,waste,h2,captured,respired,chemical,fuel)<-1e-8 or total<=0:raise ValueError('Недопустимый запас СЖО или топлива')
        resp=0.0014; electro=0.001; draw=.003; recovery=.0024
        faults=resource_faults or {}
        resp+=faults.get('f_resp',0.);electro+=faults.get('f_electro',0.);draw+=faults.get('f_draw',0.);recovery+=faults.get('f_recovery',0.)
        extra_load=0. if not destiny_connected else faults.get('f_load',0.)+export;extra_radiation=faults.get('f_radiator',0.)
        equipment=None
        if blackout or any(k in faults for k in EQUIPMENT_FACTORS+('eq_arm_power','eq_filter')):
            duty=max(0.,min(1.,(temp-R59_CABIN_CONTROL_LOW)/((R60_CABIN_SETPOINT if distributed else R59_CABIN_CONTROL_HIGH)-R59_CABIN_CONTROL_LOW))) if thermal_network else 1.
            effective_faults={**faults,'eq_oga':0.,'eq_water':0.,'eq_thermal':0.} if not destiny_connected else faults
            equipment=equipment_rates(effective_faults,temp,radiated,thermal_duty=duty)
            if blackout:equipment['equipment_battery_branches']=0
            if thermal_network:equipment['thermal_control_fraction']=duty
            electro*=equipment['equipment_oga_fraction'];recovery*=equipment['equipment_water_fraction']
            arm_power=engineering['electrical_w'] if engineering is not None else faults.get('eq_arm_power',0.)
            if not 0<=arm_power<=(2500 if engineering is not None else 500):raise ValueError('Недопустимая мощность учебного привода')
            equipment['equipment_arm_power_w']=arm_power
            if physical_network:
                hyd=r61_hydraulics(duty,effective_faults.get('eq_thermal',1.),faults.get('eq_loop_water',1.),faults.get('eq_loop_ammonia',1.),topology=faults,water_dynamic=water_dynamic)
                previous_pump=equipment['coolant_head_pa']*equipment['coolant_flow_kg_s']/EQUIPMENT_PARAMETERS['coolant_density']/EQUIPMENT_PARAMETERS['coolant_efficiency']
                equipment['equipment_pump_power_w']+=hyd['water_coolant_pump_w']+hyd['ammonia_coolant_pump_w']-previous_pump
                equipment.update(hyd)
            extra_load+=equipment['equipment_pump_power_w']+arm_power
            if engineering is not None:
                tr=y[37];g=equipment['heat_exchanger_w_k'];transfer=g*(temp-tr)
                emission=p['radiator_coefficient']*(tr**4-p['sink_kelvin']**4)
                if not 3<tr<400 or emission<0:raise ValueError('Радиатор вне области модели')
                equipment.pop('heat_exchanger_residual_w',None) # steady closure is not a transient residual
                equipment.update({'radiator_temperature_k':tr,'equipment_heat_rejection_w':emission,'radiator_transfer_w':transfer,'radiator_rate_k_s':(transfer-emission)/R46_RADIATOR_CAPACITY})
                extra_radiation+=transfer-radiated
            else:extra_radiation+=equipment['equipment_heat_rejection_w']-radiated
        # All are explicitly educational mol/s. Carbon from metabolism is an open boundary.
        capture=0. if not destiny_connected else flow*co2/p['volume']*(1+faults.get('f_capture_gain',0.))+faults.get('f_capture',0.)
        if min(resp,electro,draw,recovery,capture,1+faults.get('f_capture_gain',0.),p['base_load']+extra_load,radiated+extra_radiation)<0:raise ValueError('Отрицательный физический поток в диагностическом опыте')
        od=electro-resp; nd=0.; gd=resp-capture
        wd=-2*electro-draw+recovery; waste_d=draw-recovery; h2d=2*electro
        chem_rate=480000*electro; electrical=chem_rate/.7
        pressure=total*8.314462618*temp/p['volume']
        cdot=1e6*(gd*total-co2*(od+nd+gd))/total**2
        ext_body=[obs['external_'+n] for n in 'xyz'];
        if engineering is not None and spatial_command is not None and spatial_command.get('external_contact') is not None:ext_body=add(ext_body,engineering['external_contact_torque_body_nm'])
        ext_local=attitude_quaternion_rotate(y[10:14],ext_body)
        fuel_rate=-obs['unload_torque']/2000. # ideal 1 m effective moment arm, 2000 m/s exhaust
        ballistic=(p['mass']-10+fuel+(engineering.get('attached_mass_kg',0.) if engineering else 0.))/(p['drag_cd']*area)
        # Electrical electrolysis load and chemical energy exported/stored in separate ledger.
        edot-=electrical+extra_load; tdot+=(electrical-chem_rate+extra_load-extra_radiation)/p['heat_capacity'];outside+=obs['external_work']-extra_radiation
        if water_dynamic is not None and equipment is None:raise ValueError('Dynamic water requires active equipment ledger')
        if equipment is not None:
            if thermal_network:
                if physical_network:
                    local_loads=[z_base,gen-edot-z_base if destiny_connected else 0.]
                    if min(local_loads)<0:raise ValueError('R61 negative feeder load')
                    source_gen=gen if solar_connected else 0.
                    rates,losses,currents,volts,curtail,bus=r61_bus(source_gen,local_loads,y[35:37],equipment['equipment_battery_branches'],p['battery_capacity'],remaining=int(faults.get('eq_battery_remaining',2)) if faults.get('eq_battery_remaining',2) in (1,2) else 0,feeders=(zvezda_connected,destiny_connected))
                    curtail+=gen-source_gen
                    edot-=bus['converter_loss_w'];tdot+=bus['converter_loss_w']/p['heat_capacity'];equipment.update(bus)
                else:rates,losses,currents,volts,curtail=r59_bus(edot,y[35:37],equipment['equipment_battery_branches'],p['battery_capacity'])
                battery={'battery_current_a':sum(currents),'battery_loss_w':sum(losses),'battery_terminal_v':min((v for v in volts if v is not None),default=0.),'battery_branch_terminal_v':volts}
                equipment['equipment_bus_net_w']=edot-curtail
                edot=sum(rates);tdot+=sum(losses)/p['heat_capacity']
            else:
                battery=equipment_battery(edot,equipment['equipment_battery_branches'])
                equipment['equipment_bus_net_w']=edot
                edot-=battery['battery_loss_w'];tdot+=battery['battery_loss_w']/p['heat_capacity']
            obs.update(equipment);obs.update(battery)
        extra[-2]=1e6*capture/total*p['volume'] # legacy equivalent-volume removal counter, not molar ledger
        extra += [od,nd,gd,wd,waste_d,h2d,capture,resp,chem_rate,fuel_rate]+ext_local
        if engineering is not None:
            if equipment is None or len(y) not in ((50,64) if distributed else (46,60) if thermal_network else (44,58)):raise ValueError('Расширенное состояние требует оборудование')
            # Battery branches share the existing bus; branch 1 isolated in one-branch mode.
            fraction=.5 if equipment['equipment_battery_branches']==2 else 0.
            if not all(0<x and (x<=p['battery_capacity']/2 if thermal_network else x<p['battery_capacity']/2) for x in y[35:37]):raise ValueError('Индивидуальный запас батареи вне области модели')
            mech=engineering['kinetic_rate_w']+engineering['elastic_rate_w']+engineering.get('base_energy_correction_w',0.)
            tdot-=mech/p['heat_capacity'];outside+=equipment['radiator_transfer_w']-equipment['equipment_heat_rejection_w']
            extra += (rates if thermal_network else [fraction*edot,(1-fraction)*edot])+[equipment['radiator_rate_k_s'],electro,recovery,engineering['kinetic_rate_w'],engineering['elastic_rate_w'],engineering['tool_work_w'],engineering['tool_dissipation_w']]
            if spatial_command is not None:
                extra+=engineering['state_rates'];obs['spatial_arm']=engineering
            obs.update({'battery_1_j':y[35],'battery_2_j':y[36],'battery_1_soc_pct':200*y[35]/p['battery_capacity'],'battery_2_soc_pct':200*y[36]/p['battery_capacity'],'battery_1_current_a':fraction*battery['battery_current_a'],'battery_2_current_a':(1-fraction)*battery['battery_current_a'],'oga_output_mol':y[38],'water_processed_mol':y[39],'arm_kinetic_j':engineering['kinetic_j'],'tool_elastic_j':engineering['elastic_j'],'tool_contact_n':engineering['contact_force_n'],'tool_work_j':y[42],'tool_dissipation_j':y[43],'arm_peak_torque_nm':max(map(abs,engineering['joint_torque_nm'])),'arm_heat_w':engineering['heat_w']})

        if thermal_network:
            tp,ts=y[-tail:2-tail] if distributed else y[-2:];qp=R59_PANEL_SHELL_G*(tp-ts);qs=R59_SHELL_CABIN_G*(ts-temp)
            rp=R59_SIGMA*R59_PANEL_EMISSIVITY*2*p['panel_area']*(tp**4-p['sink_kelvin']**4)
            rs=R59_SIGMA*R59_SHELL_EMISSIVITY*p['body_area']*(ts**4-p['sink_kelvin']**4)
            tdot+=(qs-(absorbed-gen))/p['heat_capacity']
            extra.extend([(absorbed-gen+curtail-qp-rp)/R59_PANEL_CAPACITY,(qp-qs-rs)/R59_SHELL_CAPACITY]);outside-=rp+rs
            obs.update({'gen':gen-curtail,'potential_generation_w':gen,'curtailed_w':curtail,'shed_w':shed,'panel_temperature_k':tp,'shell_temperature_k':ts,'panel_radiation_w':rp,'shell_radiation_w':rs,'panel_shell_w':qp,'shell_cabin_w':qs,'battery_1_current_a':currents[0],'battery_2_current_a':currents[1]})
            if distributed:
                tz,td,tw,ta=y[-4:];cz,cd,cw,ca=R60_CAPACITIES
                # The existing base load is allocated, not added a second time.
                base=z_base+d_base if not (zvezda_connected and destiny_connected) else p['base_load']-shed; lz=z_base;ld=d_base
                qz=R60_MODULE_G[0]*(tz-temp);qd=R60_MODULE_G[1]*(td-temp)
                g=equipment['heat_exchanger_w_k'];qcw=g/R60_FLOW_RESISTANCE[0]*(temp-tw);qwa=g/R60_FLOW_RESISTANCE[1]*(tw-ta);qar=g/R60_FLOW_RESISTANCE[2]*(ta-tr)
                if physical_network:
                    gcw,gwa,gar=equipment['hydraulic_conductance_w_k'];qcw=gcw*(temp-tw);qwa=gwa*(tw-ta);qar=gar*(ta-tr)
                earth=(r61_earth_radiation if physical_network else r60_earth_radiation)(q,normal,environment['sun'],flux,p)
                ep=earth['earth_panel_ir_w']+earth['earth_panel_albedo_w'];es=earth['earth_shell_ir_w']+earth['earth_shell_albedo_w'];er=earth['earth_radiator_ir_w']+earth['earth_radiator_albedo_w']
                tdot+=(qz+qd-base+equipment['radiator_transfer_w']-qcw)/p['heat_capacity']
                # extra begins at y[10]; radiator state y[37] is shared with R59.
                extra[27]=(qar-emission+er)/R46_RADIATOR_CAPACITY
                extra[-2]+=ep/R59_PANEL_CAPACITY;extra[-1]+=es/R59_SHELL_CAPACITY
                extra.extend([(lz-qz)/cz,(ld-qd)/cd,(qcw-qwa)/cw,(qwa-qar)/ca]);outside+=ep+es+er
                if water_dynamic is not None:
                    # The prior bus load booked electricity as cabin heat.
                    # Replace it by actual heat to the water loop; the rest
                    # resides in the two rotor and fluid kinetic states.
                    tdot-=water_dynamic['electric_power_w']/p['heat_capacity'];extra[-2]+=water_dynamic['heat_w']/cw
                    obs['water_drive']=water_dynamic
                obs.update(earth);obs.update({'earth_absorbed_w':ep+es+er,'module_zvezda_k':tz,'module_destiny_k':td,'module_zvezda_load_w':lz,'module_destiny_load_w':ld,'module_zvezda_cabin_w':qz,'module_destiny_cabin_w':qd,'water_loop_k':tw,'ammonia_loop_k':ta,'cabin_water_w':qcw,'water_ammonia_w':qwa,'ammonia_radiator_w':qar,'radiator_transfer_w':qar,'radiator_rate_k_s':extra[27],'radiator_net_rejection_w':emission-er})

        if physical_network:obs.update(power_isolated=blackout,thermal_priority_enabled=bool(thermal_priority),thermal_priority_shed_w=thermal_shed,solar_connected=solar_connected,zvezda_connected=zvezda_connected,destiny_connected=destiny_connected,base_unserved_w=base_requested-z_base-d_base if not (zvezda_connected and destiny_connected) else 0.)
        obs.update({'edot':edot,'tdot':tdot,'cdot':cdot,'outside':outside,'removed_rate':extra[10],
                    'o2':o2,'n2':n2,'co2':co2,'water':water,'waste':waste,'h2':h2,'captured':captured,'respired':respired,'chemical':chemical,'fuel':fuel,
                    'o2_rate':od,'n2_rate':nd,'co2_rate':gd,'water_rate':wd,'waste_rate':waste_d,'h2_rate':h2d,'capture_rate':capture,'resp_rate':resp,'electro_rate':electro,
                    'chemical_rate':chem_rate,'electro_power':electrical,'draw_rate':draw,'recovery_rate':recovery,'pressure_pa':pressure,'oxygen_pa':o2*8.314462618*temp/p['volume'],'fuel_rate':fuel_rate})
    if ship_link is not None:
        # Export was charged as actual feeder load; it does not heat the cabin.
        tdot+=(ship_heat-export)/p['heat_capacity'];outside+=ship_heat-export
        obs.update(tdot=tdot,outside=outside)
    acceleration=orbital_force(q,u,rho,ballistic)
    if spatial_command is not None and spatial_command.get('external_contact') is not None:
        contact=spatial_command['external_contact'];mass=engineering['composite_mass_kg'];heat=contact['dissipation_w'];power=engineering['external_contact_power_w']
        acceleration=add(acceleration,scale(contact['force_inertial'],1./(1000.*mass)))
        tdot+=heat/p['heat_capacity'];outside+=power+heat
        obs.update(tdot=tdot,outside=outside)
    return u+acceleration+[edot,tdot,cdot,outside]+extra,obs

def coupled_preview(t,angle=0.,fan=100.,duration=120.,step=2.,*,torque=None,initial_delta=None,reduction=None,control=None,sample_times=None,fault_plan=None,engineering_path=None,spatial_path=None,spatial_checkpoint=None,resource_checkpoint=None,live_environment=False,thermal_network=False,priority_load=False,distributed_network=False,physical_network=False,free_ship=None,ship_services=None,water_drive=None,water_spatial=False):
    if not all(m.isfinite(x) for x in (t,angle,fan,duration,step)) or not (-360<=angle<=360 and 0<=fan<=500 and (.25 if free_ship is not None else 1)<=duration<=300 and (.01 if spatial_path is not None else .25)<=step<=4):raise ValueError('Недопустимые параметры учебного связанного опыта')
    env=coupled_environment(t);params=coupled_parameters();y=env['initial'][:];dt=0.;samples=[]
    if control is not None:
        if torque is not None or (reduction and not isinstance(reduction,dict)):raise ValueError('Не смешивайте одноосное управление, его редукцию и трёхосный опыт')
        control=coupled_control(control,duration);radial=unit(y[:3]);transverse=unit(sub(y[3:6],scale(radial,dot(y[3:6],radial))))
        env['attitude_basis']=[radial,transverse,unit(cross(radial,transverse))];env['target_quaternion']=attitude_quaternion_angles(control['target'])
        y+=attitude_quaternion_angles([0.,0.,angle])+[0.]*8
        if control.get('extended'):
            total=101325*params['volume']/(8.314462618*y[7]);y += [.21*total,.789*total,.001*total,5000.,0.,0.,0.,0.,0.,10.,0.,0.,0.]
            if reduction:raise ValueError('Редукция замкнутого момента не применима при внешнем моменте')
        env['initial']=y[:]
    elif torque is not None:
        if not m.isfinite(torque) or abs(torque)>params['wheel_torque_limit']:raise ValueError('Недопустимый момент маховика')
        radial=unit(y[:3]); transverse=unit(sub(y[3:6],scale(radial,dot(y[3:6],radial))))
        env['attitude_basis']=[radial,transverse]
        y += [m.radians(angle),0.,0.,0.,0.]
        env['initial']=y[:]
    if engineering_path is not None or spatial_path is not None:
        if engineering_path is not None and spatial_path is not None:raise ValueError("Choose one physical mode")
        if not (control and control.get('extended') and fault_plan is not None and not reduction):raise ValueError('R46 требует полный связанный контур')
        tr=equipment_rates({},y[7],params['radiator_coefficient']*(y[7]**4-params['sink_kelvin']**4))['radiator_temperature_k']
        y += [y[6]/2,y[6]/2,tr,0.,0.,0.,0.,0.,0.]
        if spatial_path is not None:y += [m.radians(a) for a in ARM_INITIAL]+[0.]*7
        env['initial']=y[:]
    if thermal_network:
        if not live_environment or len(y) not in (44,58):raise ValueError('R59 требует расширенный сеанс с переменной средой')
        y.extend([y[7],y[7]]);env['initial']=y[:]
    if distributed_network:
        if not thermal_network:raise ValueError('R60 требует R59')
        y.extend([y[7],y[7],y[7],max(220.,y[37])]);env['initial']=y[:]
    free_cm=spatial_path(0.).get('free_cm',False) if spatial_path is not None else False
    if type(free_cm) is not bool:raise ValueError('free_cm must be boolean')
    attached_initial=spatial_path(0.).get('attached',[]) if spatial_path is not None else []
    if attached_initial and not free_cm:raise ValueError('R50: закрепление требует свободного режима ЦМ')
    def spatial_at(offset):
        if spatial_path is None:return None
        command=spatial_path(offset)
        if command.get('free_cm',False)!=free_cm or command.get('attached',[])!=attached_initial:raise ValueError('Нельзя менять структуру или физический смысл координат внутри траектории')
        return command
    if spatial_checkpoint is not None:
        if spatial_checkpoint.get('free_cm',False)!=free_cm or spatial_checkpoint.get('attached',[])!=attached_initial:raise ValueError('Состояние и структура механических связей не совпадают')
        if spatial_path is None or initial_delta is not None:raise ValueError('Checkpoint only for spatial dynamics')
        y=list(spatial_checkpoint['state']);env=dict(spatial_checkpoint['environment'])
        if len(y)!=((60 if thermal_network else 58)+(4 if distributed_network else 0)) or not all(m.isfinite(x) for x in y):raise ValueError('Некорректное сохранённое состояние')
        env['initial']=y[:]
    if resource_checkpoint is not None:
        if spatial_checkpoint is not None or spatial_path is not None or reduction or initial_delta is not None or not (control and control.get('extended')):
            raise ValueError('Checkpoint requires the existing extended resource model')
        y=list(resource_checkpoint['state']);env=dict(resource_checkpoint['environment'])
        if len(y)!=((46 if thermal_network else 44 if engineering_path is not None else 35)+(4 if distributed_network else 0)) or not all(m.isfinite(x) for x in y):raise ValueError('Некорректное сохранённое состояние ресурсов')
        env['initial']=y[:]
    if physical_network and not distributed_network:raise ValueError('R61 requires R60')
    if (resource_checkpoint is not None or spatial_checkpoint is not None) and bool(env.get('physical_network',False))!=physical_network:raise ValueError('R61: нельзя изменить модель сети при продолжении состояния')
    if thermal_network:env.update(thermal_network=True,priority_load=priority_load,distributed_network=distributed_network,physical_network=physical_network)
    if live_environment and control is not None:env['target_quaternion']=attitude_quaternion_angles(control['target'])
    if initial_delta is not None:
        if len(initial_delta)!=len(y) or not all(m.isfinite(v) for v in initial_delta):raise ValueError('Некорректное возмущение начального состояния')
        y=add(y,initial_delta)
        if control is not None:
            y[10:14]=unit(y[10:14])
            if control.get('extended'):y[8]=1e6*y[24]/sum(y[22:25])
        env['initial']=y[:]
    if fault_plan is not None and not (control and control.get("extended") and not reduction):raise ValueError("План возмущений требует полного ресурсного контура")
    active_faults=None
    # The integral envelope covers arbitrary bounded feedback over the whole interval,
    # independent of samples. Battery, temperature, pointing etc. have no such proof.
    if control is not None and max(map(abs,y[17:20]))+control['torque_limit']*duration>params['wheel_momentum_limit']:raise ValueError('Недостаточный непрерывный резерв импульса маховиков')
    momentum_envelope=[abs(h)+control['torque_limit']*duration for h in y[17:20]] if control is not None else None
    resource_envelope=None
    if control is not None and control.get('extended') and spatial_path is None and not live_environment:
        # Exact rate bounds under the specified constant flows and bounded unloading.
        resource_envelope={'oxygen_mol_min':y[22]-.0004*duration,'nitrogen_mol_min':y[23],
            'water_mol_min':y[25]-.0026*duration,'waste_mol_min':y[26],
            'fuel_kg_min':y[31]-m.sqrt(3)*.15/2000*duration,'co2_mol_min':0.}
        # Bounds conditional on valid orbit (r>R+100), fixed solar flux, and unit q.
        I=list(map(float,COUPLED_INERTIA));H0=norm(add([j*w for j,w in zip(I,y[14:17])],y[17:20]));
        external_bound=3*MU*max(I)/(R+100)**3+m.sqrt(3)*.15
        wbound=(H0+external_bound*duration+m.sqrt(3)*params['wheel_momentum_limit'])/min(I)
        mech_bound=3*control['torque_limit']*(wbound+params['wheel_momentum_limit']/min(map(float,COUPLED_WHEEL_INERTIA)))
        motor_bound=3*params['motor_idle']+mech_bound/params['motor_efficiency']
        load_bound=params['base_load']+fan+motor_bound+480/.7
        incident_bound=params['panel_area']*env['irradiance'];gen_bound=params['eta']*incident_bound
        rad_bound=params['radiator_coefficient']*(400**4-params['sink_kelvin']**4)
        tmin=y[7]-(rad_bound+mech_bound)*duration/params['heat_capacity']
        tmax=y[7]+(params['alpha']*incident_bound+load_bound+mech_bound)*duration/params['heat_capacity']
        resource_envelope.update({'energy_J_min':y[6]-load_bound*duration,'energy_J_max':y[6]+gen_bound*duration,
            'temperature_K_min':tmin,'temperature_K_max':tmax,'co2_mol_max':y[24]+.0014*duration,
            'pressure_Pa_min':(resource_envelope['oxygen_mol_min']+y[23])*8.314462618*tmin/params['volume'],
            'pressure_Pa_max':(y[22]+y[23]+y[24]+.0014*duration)*8.314462618*tmax/params['volume']})
        if min(resource_envelope.values())<0 or resource_envelope['energy_J_min']<=0 or resource_envelope['energy_J_max']>=params['battery_capacity'] or not 200<tmin<=tmax<400:raise ValueError('Непрерывный консервативный резерв ресурсов недостаточен')
    if fault_plan is not None and any(any(v!=0 or k.startswith('eq_') for k,v in faults.items()) for _,faults in fault_plan):resource_envelope=None
    # Constant torque gives affine wheel momentum: endpoints bound the whole interval.
    if torque is not None and max(abs(y[12]),abs(y[12]-torque*duration))>params['wheel_momentum_limit']:raise ValueError('Маховик: насыщение в заданном интервале')
    # Execute only a supplied, replayed native triangular invariant certificate.
    # The same RHS and RK4 are used for both full and projected state.
    names={'e':6,'temp':7,'gas':8,'external':9,'omega':11,'h':12,'removed':13}
    spatial_rules=reduction if control is not None and reduction else None
    if spatial_rules and spatial_rules.get('schema')!='native_spatial_momentum_reconstruction':raise ValueError('Непроверенный тип пространственной редукции')
    rules=[] if spatial_rules else reduction or []; eliminated=set(range(17,20)) if spatial_rules else {names[r['axis']] for r in rules}; keep=[j for j in range(len(y)) if j not in eliminated]
    from fractions import Fraction
    def evaluate(terms,values,clock):
        def value(k):return clock if k=='clock' else values[names[k]]
        return sum(float(Fraction(term['coefficient']))*m.prod(value(k)**n for k,n in term['powers'].items()) for term in terms)
    levels=[evaluate(r['terms'],y,0.)+float(Fraction(r['coefficient']))*y[names[r['axis']]] for r in rules]
    if spatial_rules:
        # Compile certificate coefficients once, not at every RK4 stage.
        compiled=[[[ (float(Fraction(term['coefficient'])),tuple(('abcd'.index(k)+10,n) for k,n in term['powers'].items())) for term in cell] for cell in row] for row in spatial_rules['matrix']]
        def matrix(full):
            return [[sum(c*m.prod(full[k]**n for k,n in powers) for c,powers in cell) for cell in row] for row in compiled]
        H=add([float(j)*w for j,w in zip(COUPLED_INERTIA,y[14:17])],y[17:20]);spatial_levels=[dot(row,H) for row in matrix(y)]
    def project(v):return [v[j] for j in keep]
    def lift(v,clock):
        full=[0.]*len(env['initial'])
        for j,value in zip(keep,v):full[j]=value
        for r,level in zip(rules,levels):full[names[r['axis']]]=(level-evaluate(r['terms'],full,clock))/float(Fraction(r['coefficient']))
        if spatial_rules:
            a,b,c=matrix(full);bc,ca,ab=cross(b,c),cross(c,a),cross(a,b);det=dot(a,bc)
            if not m.isfinite(det) or abs(det)<.5:raise ValueError('Выход из проверенной численной области нативного восстановления H')
            H=scale(add(add(scale(bc,spatial_levels[0]),scale(ca,spatial_levels[1])),scale(ab,spatial_levels[2])),1/det)
            full[17:20]=[v-float(j)*w for v,j,w in zip(H,COUPLED_INERTIA,full[14:17])]
        return full
    def stage_environment(full,offset):
        return {**env,**solar_environment_at(t+offset,full[:3])} if live_environment else env
    def rhs(v,offset,water_dynamic=None):
        full=lift(v,offset)
        return project(coupled_rates(full,stage_environment(full,offset),angle,fan,params,torque=torque,control=control,resource_faults=active_faults,engineering=engineering_path(offset) if engineering_path else None,spatial_command=spatial_at(offset),water_dynamic=water_dynamic)[0])
    if free_ship is not None:
        if free_ship.get('pulse') and (len(free_ship['state'])!=15 or abs(free_ship['pulse']['duration_s']-duration)>1e-10):raise ValueError('DPO pulse must occupy its exact integration interval')
        if len(y)!=64 or not free_cm or reduction or not physical_network or any(c.get('frame')=='base' for c in attached_initial):raise ValueError('Free spacecraft requires undocked 64D resource state')
        if len(free_ship['state']) not in (14,15) or not all(m.isfinite(x) for x in free_ship['state']):raise ValueError('Invalid free spacecraft checkpoint')
    base_rhs=rhs
    def evaluate_ship(full,offset,water_dynamic=None):
        station=full[:64];k=full[64:];env_at=stage_environment(station,offset);command=spatial_at(offset)
        ship_rates,contact,report=ship_contact_rates(station,k,env_at,command,free_ship)
        rates,obs=coupled_rates(station,env_at,angle,fan,params,torque=torque,control=control,resource_faults=active_faults,engineering=None,spatial_command={**command,'external_contact':contact},water_dynamic=water_dynamic)
        obs['free_ship']=report
        return rates+ship_rates,obs
    if ship_services is not None:
        if len(y)!=64 or not physical_network or not free_cm or reduction or (ship_services['enabled'] and (free_ship is not None or not any(c.get('frame')=='base' for c in attached_initial))):raise ValueError('Ship service state needs common 64D plant and locked vessel for connection')
        if len(ship_services['state'])!=(14 if ship_services.get('gas') else 2):raise ValueError('Invalid ship service state')
    service_size=len(ship_services['state']) if ship_services is not None else 0
    def evaluate_services(full,offset,water_dynamic=None):
        plant=full[:-service_size];ss=full[-service_size:]
        if free_ship is not None:
            station=plant[:64];sr,report=ship_service_rates(station,ss,ship_services);rates,obs=evaluate_ship(plant,offset,water_dynamic)
        else:
            station=lift(plant,offset);sr,report=ship_service_rates(station,ss,ship_services)
            rates,obs=coupled_rates(station,stage_environment(station,offset),angle,fan,params,torque=torque,control=control,resource_faults=active_faults,engineering=None,spatial_command=spatial_at(offset),ship_link=report if ship_services['enabled'] else None,water_dynamic=water_dynamic)
            rates=project(rates)
        obs['ship_services']=report
        return rates+sr,obs
    if water_drive is not None and not (physical_network and len(y)==64 and free_cm and not reduction and step<=.0125):raise ValueError('Dynamic water requires common 64D and step <= .0125 s')
    if type(water_spatial) is not bool:raise ValueError('Invalid spatial water configuration')
    if water_spatial and (not physical_network or len(y)!=64 or reduction or step>.0125 or water_drive is None or len(water_drive)!=14 or free_ship is not None or ship_services is not None or attached_initial or not free_cm):raise ValueError('Spatial water requires standalone free COM station and distributed water')
    water_geometry=water_spatial_prepare(y) if water_spatial else None
    def split_water(v):
        return (v[:-len(water_drive)],v[-len(water_drive):]) if water_drive is not None else (v,None)
    def rhs(v,offset):
        plant,water=split_water(v)
        if water_geometry is not None:
            rates,obs=coupled_rates(plant,stage_environment(plant,offset),angle,fan,params,torque=torque,control=control,resource_faults=active_faults,spatial_command=spatial_at(offset),water_spatial=water_geometry,water_state=water)
            return rates+obs['water_drive']['spatial_state_rates']
        wr,report=water_drive_rates(water,plant[:64],active_faults) if water is not None else ([],None)
        if ship_services is not None:rates=evaluate_services(plant,offset,report)[0]
        elif free_ship is not None:rates=evaluate_ship(plant,offset,report)[0]
        else:rates=base_rhs(plant,offset,report)
        return rates+wr
    y=project(y)+(list(free_ship['state']) if free_ship is not None else [])+(list(ship_services['state']) if ship_services is not None else [])+(list(water_drive) if water_drive is not None else [])
    def sample():
        combined,water=split_water(y);report=water_drive_rates(water,combined[:64],active_faults)[1] if water is not None else None
        plant=combined[:-service_size] if ship_services is not None else combined
        full=plant[:64] if free_ship is not None else lift(plant,dt)
        if water_geometry is not None:_,obs=coupled_rates(full,stage_environment(full,dt),angle,fan,params,torque=torque,control=control,resource_faults=active_faults,spatial_command=spatial_at(dt),water_spatial=water_geometry,water_state=water)
        elif ship_services is not None:_,obs=evaluate_services(combined,dt,report)
        elif free_ship is not None:_,obs=evaluate_ship(plant,dt,report)
        else:_,obs=coupled_rates(full,stage_environment(full,dt),angle,fan,params,torque=torque,control=control,resource_faults=active_faults,engineering=engineering_path(dt) if engineering_path else None,spatial_command=spatial_at(dt),water_dynamic=report)
        lon,lat,h=geodetic(to_fixed(full[:3],t+dt))
        return {'dt':dt,'state':full,'lon':lon,'lat':lat,'alt_km':h,'observations':obs,**({'free_ship_state':plant[64:]} if free_ship is not None else {}),**({'ship_services_state':combined[-service_size:]} if ship_services is not None else {}),**({'water_drive_state':water} if water is not None else {})}
    # All stages of one RK4 step use the same physical flux regime. Split
    # exactly at the command epoch; never integrate across a discontinuity.
    plan=fault_plan or [(0.,{})]
    if not plan or plan[0][0]!=0 or any(not 0<=a<duration for a,_ in plan) or any(b[0]<=a[0] for a,b in zip(plan,plan[1:])):raise ValueError('Некорректная шкала вмешательства')
    def phase(t):return next(f for a,f in reversed(plan) if a<=t)
    active_faults=phase(0.) if fault_plan is not None else None
    samples.append(sample())
    targets=sorted(set([duration]+list(sample_times if sample_times is not None else (duration/2,duration))+[a for a,_ in plan if a>0]))
    if any(not m.isfinite(a) or not 0<a<=duration for a in targets):raise ValueError('Некорректные эпохи снимков')
    for target in targets:
        while dt<target:
            h=min(step,target-dt);y=rk4_step(rhs,y,dt,h);dt=min(target,dt+h)
        active_faults=phase(dt) if fault_plan is not None else None
        samples.append(sample())
    return {'epoch':t,'angle_deg':angle,'fan_w':fan,'duration_s':duration,'step_s':step,'environment':env,'parameters':COUPLED_PARAMETERS,'samples':samples,'attitude_mode':'wheel3d' if control is not None else 'wheel' if torque is not None else 'constrained','torque_nm':torque,'control':control,'momentum_envelope_Nms':momentum_envelope,'integrated_dimensions':len(y),'resource_envelope':resource_envelope,'scope':(('R50: 58 координат, свободная отдача относительно ЦМ при постоянных массах, общая внешняя ускоряющая сила в ЦМ. ' if free_cm else 'R47: 58 координат, вращающееся основание с закреплённым центром. ')+'Локальная плоскость, учебные параметры. ' if spatial_path is not None else '')+'Учебный аппарат; общая орбита, энергия, тепло и CO2. '+('Три оси, гравитационный градиент, идеальная внешняя пара разгрузки, молярные балансы СЖО; не паспорт оборудования. ' if control is not None and control.get('extended') else 'Три оси, обратная связь кватерниона, три идеальных маховика, без внешних моментов и разгрузки. ' if control is not None else 'Плоская инерциальная ориентация, маховик, без внешнего момента/разгрузки. ' if torque is not None else 'Идеальная ориентация. ')+('Экспоненциальная атмосфера, приближённое Солнце на каждом этапе RK4, угловые диски/полутень; остановка вне области ресурсов; не полётный допуск.' if live_environment else 'Экспоненциальная атмосфера, фиксированное Солнце, без смены тени и насыщения батареи; не полётный допуск.')}

def coupled_uncertainty(t,angle,fan,duration,torque,scale_factor=1.,*,control=None):
    """Finite symmetric initial-state distribution, not instrument/CDM covariance.
    Population moments of the propagated atoms; no Gaussian or process-noise claim."""
    import numpy as np
    if not m.isfinite(scale_factor) or not 0<scale_factor<=10:raise ValueError('Масштаб учебной неопределённости: (0,10]')
    nominal=coupled_preview(t,angle,fan,duration,torque=torque,control=control)
    indices=[0,1,2,3,4,5,6,7,8,10,11,12]
    names=['rx_km','ry_km','rz_km','vx_km_s','vy_km_s','vz_km_s','energy_J','temp_K','co2_ppm','external_J','theta_rad','omega_rad_s','wheel_h_Nms','removed_ppm_m3','motor_J']
    sigmas=np.array([.01,.01,.01,1e-5,1e-5,1e-5,1000,.1,10,.002,1e-5,.05])*scale_factor
    if control is not None:
        indices=list(range(9))+list(range(11,20))
        names=['rx_km','ry_km','rz_km','vx_km_s','vy_km_s','vz_km_s','energy_J','temp_K','co2_ppm','external_J','q0','q1','q2','q3','wx','wy','wz','hx','hy','hz','removed_ppm_m3','motor_J']
        sigmas=np.array([.01]*3+[1e-5]*3+[1000,.1,10]+[.0005]*3+[1e-5]*3+[.05]*3)*scale_factor
    if control is not None and control.get('extended'):
        names+=['oxygen_mol','nitrogen_mol','co2_mol','water_mol','waste_mol','vented_h2_mol','captured_co2_mol','respired_mol','chemical_J','fuel_kg','external_impulse_x','external_impulse_y','external_impulse_z']
        # ppm is derived from molar inventories, not an independent noisy input.
        at=indices.index(8);indices.pop(at);sigmas=np.delete(sigmas,at)
        indices += [22,23,24,25,31];sigmas=np.concatenate([sigmas,np.array([.1,.1,.01,.1,.01])*scale_factor])
    n=len(indices);initial=[];final=[];linear=[];center=np.array(nominal['samples'][-1]['state'])
    for i,sd in zip(indices,sigmas):
        pair=[]
        for sign in (-1,1):
            delta=np.zeros(len(center));delta[i]=sign*m.sqrt(n)*sd
            atom=coupled_preview(t,angle,fan,duration,torque=torque,initial_delta=delta.tolist(),control=control)
            initial.append(atom['samples'][0]['state']);final.append(atom['samples'][-1]['state'])
            near=coupled_preview(t,angle,fan,duration,torque=torque,initial_delta=(delta*.01).tolist(),control=control)
            pair.append(np.array(near['samples'][-1]['state']))
        tangent=(pair[1]-pair[0])/(.02)
        linear.extend([center-tangent,center+tangent])
    def moment(atoms):
        a=np.array(atoms);mean=a.mean(axis=0);d=a-mean;return mean,d.T@d/len(a)
    mi,ci=moment(initial);mf,cf=moment(final);ml,cl=moment(linear)
    # Compare covariance in dimensionless per-coordinate units to avoid mixed-unit norm.
    std=np.sqrt(np.maximum(np.diag(cf),0));den=np.outer(np.maximum(std,1e-15),np.maximum(std,1e-15));err=float(np.max(np.abs(cf-cl)/den))
    return {'state_axes':names,'initial_active_axes':[names[i] for i in indices],'initial_sigmas':sigmas.tolist(),'atoms':2*n,'mean_initial':mi.tolist(),'cov_initial':ci.tolist(),'mean_final':mf.tolist(),'cov_final':cf.tolist(),'cov_local_linear':cl.tolist(),'std_final':std.tolist(),'max_scaled_covariance_difference':err,'scope':'Учебное конечное симметричное распределение; распространение всех атомов общим RK4. Касательная оценка центральной разностью, без Q/измерений, не CDM. Незамкнутые режимы отклоняются.'}

def coupled_tradeoff(t,angle,fan,duration,torque,candidates=None,*,control=None):
    """Freeze a finite, explicit physical experiment table before native optimization."""
    if control is not None:
        control=coupled_control(control,duration)
        if candidates is None:candidates=[{'kp':control['kp']*gain,'fan':f} for gain in (.5,1.,1.5) for f in sorted(set([max(0,fan-100),fan,min(500,fan+100)]))]
        if not isinstance(candidates,list) or not candidates:raise ValueError('Требуется конечный набор сравниваемых управлений')
        rows=[];rejected=[]
        for i,a in enumerate(candidates):
            if not isinstance(a,dict) or set(a)!={'kp','fan'}:raise ValueError('Пара трёхосного управления: kp, fan')
            gain,f=float(a['kp']),float(a['fan']);candidate={**control,'kp':gain}
            try:p=coupled_preview(t,angle,f,duration,control=candidate)
            except ValueError as e:rejected.append({'index':i,'kp':gain,'fan':f,'reason':str(e)});continue
            x,y=p['samples'][0]['state'],p['samples'][-1]['state'];err=p['samples'][-1]['observations']['pointing_deg'];wheel=norm(y[17:20]);rows.append({'index':i,'kp':gain,'fan':f,'target':control['target'],'costs':[x[6]-y[6],y[7]-x[7],y[8],wheel,err],'final':[y[6],y[7],y[8],wheel,err],'wheel_bound':p['momentum_envelope_Nms']})
        if not rows:raise ValueError('Нет допустимых в модели кандидатов')
        return {'objectives':['energy_spent_J','temperature_rise_K','co2_final_ppm','wheel_momentum_norm_Nms','pointing_error_deg'],'rows':rows,'rejected':rejected,'scope':'Одна цель ориентации, конечная таблица численных обратных связей и нагрузок; не непрерывный глобальный оптимум и не полётный допуск.'}
    if candidates is None:
        limit=min(coupled_parameters()['wheel_torque_limit'],coupled_parameters()['wheel_momentum_limit']/duration)*.8
        spread=max(abs(torque),limit/2)
        candidates=[{'torque':q,'fan':f} for q in sorted(set([-spread,0.,torque,spread])) for f in sorted(set([max(0,fan-100),fan,min(500,fan+100)]))]
    if not isinstance(candidates,list) or not candidates:raise ValueError('Требуется конечный набор сравниваемых управлений')
    rows=[];rejected=[]
    for i,a in enumerate(candidates):
        if not isinstance(a,dict) or set(a)!={'torque','fan'}:raise ValueError('Пара управления: torque, fan')
        q,f=float(a['torque']),float(a['fan'])
        try:p=coupled_preview(t,angle,f,duration,torque=q)
        except ValueError as e:rejected.append({'index':i,'torque':q,'fan':f,'reason':str(e)});continue
        x,y=p['samples'][0]['state'],p['samples'][-1]['state']
        rows.append({'index':i,'torque':q,'fan':f,'costs':[x[6]-y[6],y[7]-x[7],y[8],abs(y[12])],'final':[y[6],y[7],y[8],y[12]],'wheel_bound':max(abs(x[12]),abs(y[12]))})
    if not rows:raise ValueError('Нет допустимых в модели кандидатов')
    return {'objectives':['energy_spent_J','temperature_rise_K','co2_final_ppm','wheel_momentum_abs_Nms'],'rows':rows,'rejected':rejected,'scope':'Конечный набор численных опытов, не непрерывная оптимизация и не полётный допуск. Условия батареи/тепла проверяются на стадиях RK4.'}


def atlas_coupled_input(t,allocation=None):
    a=dict(allocation or {});allowed={'angle','fan','duration','torque','degree','monomial_budget','uncertainty_scale','tradeoff','candidates','balance_degree','balance_budget','control','spatial_degree','spatial_budget'}
    if set(a)-allowed:raise ValueError('Unknown coupled experiment parameter')
    a={**a,**{k:float(a.get(k,v)) for k,v in [('angle',0),('fan',100),('duration',120)]}}
    if 'torque' in a:a['torque']=float(a['torque'])
    for k,v in [('degree',3),('monomial_budget',34),('balance_degree',2),('balance_budget',77)]:
        a.setdefault(k,v)
        if type(a[k]) is not int or a[k]<1:raise ValueError('Положительный конечный ресурс исследования обязателен')
    preview=coupled_preview(t,a['angle'],a['fan'],a['duration'],torque=a.get('torque'),control=a.get('control'));p={k:'('+v+')' for k,v in COUPLED_PARAMETERS.items()}
    if preview['control'] and preview['control'].get('extended'):
        # Split typed premise families to avoid falsely reusing the isolated-momentum certificate.
        equations=["o2_rate-electro_rate+resp_rate","n2_rate","co2_rate-resp_rate+capture_rate","water_rate+2*electro_rate+draw-recovery","waste_rate-draw+recovery","h2_rate-2*electro_rate","chemical_rate-480000*electro_rate","7*electro_power-10*chemical_rate","capture_rate-co2*fan/300000","pressure_pa-(o2+n2+co2)*4157231309*temp/50000000000","oxygen_pa-o2*4157231309*temp/50000000000","gas*(o2+n2+co2)-1000000*co2","edot-gen+1900+fan+motor+electro_power","200000*tdot-absorbed+gen-1900-fan-motor-electro_power+chemical_rate+radiated+mech","outside-absorbed+radiated-external_work"]
        obs=['o2_rate','n2_rate','co2_rate','water_rate','waste_rate','h2_rate','chemical_rate','electro_power','capture_rate','resp_rate','electro_rate','pressure_pa','oxygen_pa','o2','n2','co2','temp','fan','gas','edot','gen','motor','tdot','mech','outside','external_work']
        full={'equations':equations,'hidden_variables':['draw','recovery','absorbed','radiated'],'observable_variables':obs,'nonzero_assumptions':[]}
        concealed=['electro_rate','resp_rate','capture_rate','fan'];partial={'equations':equations,'hidden_variables':['draw','recovery','absorbed','radiated']+concealed,'observable_variables':[x for x in obs if x not in concealed],'nonzero_assumptions':[]}
        req={'task':'coupled_research','epoch':t,'source':'core.coupled_rates: molar resource balance premises; generic educational model','allocation':a,'models':{'full':full,'partial':partial},'preview':preview,'resource_research':True}
        if 'uncertainty_scale' in a:req['uncertainty']=coupled_uncertainty(t,a['angle'],a['fan'],a['duration'],None,float(a['uncertainty_scale']),control=preview['control'])
        if a.get('tradeoff',False):req['tradeoff']=coupled_tradeoff(t,a['angle'],a['fan'],a['duration'],None,a.get('candidates'),control=preview['control'])
        return req
    # Physical component balances are premises; no target cross-system relation,
    # invariant, or optimizer is supplied. No observations enter discovery.
    equations=[f"incident-{p['panel_area']}*flux*solar",f"gen-{p['eta']}*incident",f"absorbed-{p['alpha']}*incident",f"load-{p['base_load']}-fan",f"radiated-{p['radiator_coefficient']}*(temp**4-{p['sink_kelvin']}**4)","edot-gen+load",f"{p['heat_capacity']}*tdot-absorbed+gen-load+radiated",f"flow-{p['flow_per_watt']}*fan",f"{p['volume']}*cdot-{p['co2_source']}+flow*gas",f"2*drag-rho*{p['drag_cd']}*({p['body_area']}+{p['panel_area']}*ram)*speed**2","outside-absorbed+radiated"]
    if 'torque' in a:
        # These are physical component premises, not target derived relations.
        equations[3]=f"load-{p['base_load']}-fan-motor"
        equations[6]=f"{p['heat_capacity']}*tdot-absorbed+gen-load+radiated+mech"
        equations.extend([f"mech-torque*(omega-wheel_h/{p['wheel_inertia']})","removed_rate-flow*gas"])
    if 'control' in a:
        equations[3]=f"load-{p['base_load']}-fan-motor"
        equations[6]=f"{p['heat_capacity']}*tdot-absorbed+gen-load+radiated+mech"
        work='+'.join(f'tau_{n}*(omega_{n}-wheel_{n}/({j}))' for n,j in zip('xyz',COUPLED_WHEEL_INERTIA))
        equations.extend(['mech-('+work+')','removed_rate-flow*gas'])
        for n in 'xyz':equations.append(f'hdot_{n}+tau_{n}')
    hidden=['incident','absorbed','load','radiated','flow'];observable=list(preview['samples'][0]['observations']);
    if 'control' in a:observable=[v for v in observable if v not in ('pointing_deg','quat_norm') and not v.startswith(('q_','wdot_'))]
    full={'equations':equations,'hidden_variables':hidden,'observable_variables':observable,'nonzero_assumptions':[]}
    # Second instrument projection: generation, fan power and irradiation are unobserved.
    # Search for relationships surviving their elimination, rather than inventing them.
    concealed=['gen','fan','flux','outside'];partial={'equations':equations,'hidden_variables':hidden+concealed,'observable_variables':[x for x in observable if x not in concealed],'nonzero_assumptions':[]}
    req={'task':'coupled_research','epoch':t,'source':'core.coupled_rates + state + orbital_force; generic educational model, no real spacecraft parameters','allocation':a,'models':{'full':full,'partial':partial},'preview':preview}
    if 'control' in a:
        req['spatial_model']=coupled_spatial_premises(a)
        if 'uncertainty_scale' in a:req['uncertainty']=coupled_uncertainty(t,a['angle'],a['fan'],a['duration'],None,float(a['uncertainty_scale']),control=preview['control'])
        if a.get('tradeoff',False):req['tradeoff']=coupled_tradeoff(t,a['angle'],a['fan'],a['duration'],None,a.get('candidates'),control=preview['control'])
    if 'torque' in a:
        if 'uncertainty_scale' in a:req['uncertainty']=coupled_uncertainty(t,a['angle'],a['fan'],a['duration'],a['torque'],float(a['uncertainty_scale']))
        if a.get('tradeoff',False):req['tradeoff']=coupled_tradeoff(t,a['angle'],a['fan'],a['duration'],a['torque'],a.get('candidates'))
    return req

def coupled_spatial_premises(allocation):
    coords=['a','b','c','d','hx','hy','hz','wx','wy','wz']
    field={'a':'-(b*wx+c*wy+d*wz)/2','b':'(a*wx+c*wz-d*wy)/2','c':'(a*wy+d*wx-b*wz)/2','d':'(a*wz+b*wy-c*wx)/2',
           'hx':'wz*hy-wy*hz','hy':'wx*hz-wz*hx','hz':'wy*hx-wx*hy','wx':'0','wy':'0','wz':'0'}
    degree=allocation.get('spatial_degree',3);budget=allocation.get('spatial_budget',285)
    if type(degree) is not int or degree<1 or type(budget) is not int or budget<1:raise ValueError('Требуется конечный положительный транш исследования')
    required=m.comb(len(coords)+degree,degree)-1
    return {'coordinates':coords,'evolution':field,'arbitrary_inputs':['wx','wy','wz'],'degree':degree,'budget':budget,'required':required,
            'scope':'H is total body-frame angular momentum; omega arbitrary instantaneous inputs. Only input-independent invariant polynomials receive arbitrary-input applicability.'}

def _atlas_spatial_research(root,api,req):
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    model=req['spatial_model'];coords=model['coordinates'];field=model['evolution']
    if model['required']>model['budget']:return {'status':'OPEN_RESOURCE_ALLOCATION','model':model,'proofs':[],'scope':'Insufficient finite allocation, not mathematical refutation'}
    # Presentation quota does not truncate native full_lie_kernel_basis. All independent-of-input rows replay below.
    found=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=field,max_degree=model['degree'],monomial_budget=model['budget'],maximum_invariants=1)
    proofs=[];verifier=V(root);inputs=set(model['arbitrary_inputs'])
    for i,b in enumerate(found['full_lie_kernel_basis']):
        expr=sp.sympify(b['polynomial'])
        if {str(v) for v in expr.free_symbols}&inputs:continue
        d=api.derive_typed_coordinate_evolution({'coordinates':coords,'evolution':field,'observable':b['polynomial'],'axis_id':'spatial_attitude_integral'})
        lhs=' + '.join('('+v+')' for v in d['termwise_certificate'].values());st=lhs+' = 0'
        replay=verifier.verify({'theorem_id':'RSO_SPATIAL_'+str(i),'statement':st,'assumptions':[],'lemmas':[{'id':'LIE','statement':st,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':coords,'lhs':lhs,'rhs':'0'}}],'conclusion_id':'LIE'})
        if not replay['verified'] or d['derivative']!='0':raise ArithmeticError('Spatial invariant replay failed')
        proofs.append({'polynomial':b['polynomial'],'derivation':d,'verification':replay})
    # Independent numeric evaluation of frozen discovered polynomials on the actual RSO trajectory.
    def values(sample):
        v=sample['state'];H=add([float(j)*w for j,w in zip(COUPLED_INERTIA,v[14:17])],v[17:20]);return v[10:14]+H+v[14:17]
    symbols=sp.symbols(' '.join(coords));initial=values(req['preview']['samples'][0]);checks=[]
    for proof in proofs:
        f=sp.lambdify(symbols,sp.sympify(proof['polynomial']),modules='math');base=float(f(*initial));res=[abs(float(f(*values(sample)))-base) for sample in req['preview']['samples']]
        checks.append({'polynomial':proof['polynomial'],'initial':base,'max_numeric_residual':max(res)})
    # Discover a reconstructible subset among native polynomials. No target invariant was supplied.
    hs=sp.symbols('hx hy hz');qs=sp.symbols('a b c d');candidates=[];norm_candidates=[]
    for proof in proofs:
        expr=sp.sympify(proof['polynomial']);poly=sp.Poly(expr,*hs)
        if poly.total_degree()==1 and poly.coeff_monomial((0,0,0))==0:
            row=[poly.coeff_monomial(h) for h in hs]
            if all(x.free_symbols<=set(qs) for x in row):candidates.append((proof,row))
        if expr.free_symbols<=set(qs) and expr.free_symbols:norm_candidates.append(proof)
    # Native derivation supplies the exact unit-quaternion norm identity via q kinematics.
    # Select independent rows on the actual initial unit q, then certify global determinant on q^2=1.
    selected=[];q_initial=dict(zip(qs,initial[:4]));rank=0
    for proof,row in candidates:
        trial=sp.Matrix([x[1] for x in selected]+[row]).subs(q_initial).evalf();newrank=trial.rank(iszerofunc=lambda z:abs(float(z))<1e-10)
        if newrank>rank:selected.append((proof,row));rank=newrank
        if rank==3:break
    reconstruction=None;comparison=[]
    norm_proof=next((x for x in norm_candidates if sp.expand(sp.sympify(x['polynomial'])-sum(q*q for q in qs))==0),None)
    if len(selected)==3 and norm_proof:
        matrix=sp.Matrix([x[1] for x in selected]);det=sp.expand(matrix.det());det_symbol=sp.Symbol('det_reconstruction')
        # Determinant is a new observable of the born coefficient matrix; only its definition
        # and the previously native unit-norm relation are passed. Atlas eliminates q.
        spec={'equations':[norm_proof['polynomial']+'-1','det_reconstruction-('+str(det)+')'],'hidden_variables':list(map(str,qs)),'observable_variables':['det_reconstruction'],'nonzero_assumptions':[]}
        cert=api.derive_exact_symbolic_laws(spec);replay=api.verify_exact_symbolic_laws(cert);constant=None
        if replay['verified']:
            for row in cert['derived_relations']:
                pol=sp.Poly(sp.sympify(row['relation_zero']),det_symbol,domain=sp.QQ)
                if pol.degree()==1 and pol.coeff_monomial(1)!=0:constant=-pol.coeff_monomial(1)/pol.coeff_monomial(det_symbol);break
        if constant is not None and constant!=0:
            def terms(expr):return [{'coefficient':str(c),'powers':{str(k):n for k,n in zip(qs,powers) if n}} for powers,c in sp.Poly(expr,*qs,domain=sp.QQ).terms()]
            reconstruction={'schema':'native_spatial_momentum_reconstruction','matrix':[[terms(matrix[i,j]) for j in range(3)] for i in range(3)],'native_polynomials':[x[0]['polynomial'] for x in selected],'unit_norm_polynomial':norm_proof['polynomial'],'determinant':str(det),'native_determinant_constant':str(constant),'determinant_certificate':cert,'determinant_replay':replay}
            # Frozen native levels must be evaluated per initial state, including nonzero total momentum.
            args=(req['epoch'],req['preview']['angle_deg'],req['preview']['fan_w'],req['preview']['duration_s'],req['preview']['step_s']);control=req['preview']['control']
            for delta in (None,[.005,0,0,0,0,0,100,.05,1,0,0,.001,-.002,.003,.0001,-.00015,.0002,.12,-.25,.31,0,0]):
                full=coupled_preview(*args,control=control,initial_delta=delta);red=coupled_preview(*args,control=control,initial_delta=delta,reduction=reconstruction)
                errors=[max(abs(v-w) for v,w in zip(x['state'],y['state'])) for x,y in zip(full['samples'],red['samples'])]
                comparison.append({'initial_delta':delta,'full_dimension':full['integrated_dimensions'],'reduced_dimension':red['integrated_dimensions'],'max_abs_difference_mixed_units':max(errors),'per_axis_final_difference':[abs(v-w) for v,w in zip(full['samples'][-1]['state'],red['samples'][-1]['state'])]})
    return {'status':'EXACT_SPATIAL_SCOPED_RESEARCH','model':model,'search':found,'proofs':proofs,'checks':checks,'reconstruction':reconstruction,'comparison':comparison,'scope':'Native finite exact kernel; arbitrary-input certificates only for rows independent of inputs. Exact reconstruction conditional on unit q and zero external moment; no proof of complete invariant ring, full attitude control stability or flight suitability.'}

def _atlas_open_momentum(root,api,req):
    """Reuse the native isolated-body invariant basis as observable axes, then
    research forced evolution and the enlarged impulse space. No target
    polynomial is supplied to the two invariant searches."""
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
    model=coupled_spatial_premises(req['allocation']);coords=model['coordinates'];field=model['evolution']
    if model['required']>model['budget']:return {'status':'OPEN_RESOURCE_ALLOCATION','model':model,'proofs':[]}
    found=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=field,max_degree=model['degree'],monomial_budget=model['budget'],maximum_invariants=1)
    hs=sp.symbols('hx hy hz');qs=sp.symbols('a b c d');candidates=[]
    for row in found['full_lie_kernel_basis']:
        expr=sp.sympify(row['polynomial']);poly=sp.Poly(expr,*hs)
        if poly.total_degree()==1 and poly.coeff_monomial((0,0,0))==0:
            coeff=[poly.coeff_monomial(h) for h in hs]
            if all(x.free_symbols<=set(qs) for x in coeff):candidates.append((row['polynomial'],coeff))
    selected=[];rank=0
    for poly,coeff in candidates:
        trial=sp.Matrix([x[1] for x in selected]+[coeff]).subs(dict(zip(qs,[1,0,0,0])));nr=trial.rank()
        if nr>rank:selected.append((poly,coeff));rank=nr
        if rank==3:break
    if rank!=3:return {'status':'OPEN_OBSERVABLE_BASIS','model':model,'search':found,'proofs':[]}
    extcoords=coords+['ex','ey','ez'];extfield={**field,**{k:'0' for k in ('ex','ey','ez')}}
    for k,e in zip(('hx','hy','hz'),('ex','ey','ez')):extfield[k]+='+'+e
    verifier=V(root);proofs=[]
    for i,(pol,coeff) in enumerate(selected):
        d=api.derive_typed_coordinate_evolution({'coordinates':extcoords,'evolution':extfield,'observable':pol,'axis_id':'forced_momentum'})
        # Independent physics-side coordinate transformation, verified by the native organ.
        expected=str(sum(a*b for a,b in zip(coeff,sp.symbols('ex ey ez'))));lhs=d['derivative'];stmt=lhs+' = '+expected
        check=verifier.verify({'theorem_id':'RSO_OPEN_MOMENTUM_'+str(i),'statement':stmt,'assumptions':[],'lemmas':[{'id':'LIE','statement':stmt,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':extcoords,'lhs':lhs,'rhs':expected}}],'conclusion_id':'LIE'})
        if not check['verified']:raise ArithmeticError('Forced momentum derivative replay failed')
        proofs.append({'polynomial':pol,'derivation':d,'verification':check})
    # The newly born rate axes are input-independent only after the external
    # impulse coordinates are included; allow any instantaneous input rate.
    axes=['j1','j2','j3','k1','k2','k3','f1','f2','f3'];flow={k:('f'+k[-1] if k[0] in 'jk' else '0') for k in axes}
    allocation=req['allocation'];degree=allocation.get('balance_degree',2);budget=allocation.get('balance_budget',77);need=m.comb(len(axes)+degree,degree)-1
    if budget<need:return {'status':'OPEN_IMPULSE_ALLOCATION','model':model,'proofs':proofs,'impulse_required':need}
    kernel=T.synthesize_polynomial_first_integrals(coordinates=axes,evolution=flow,max_degree=degree,monomial_budget=budget,maximum_invariants=1)
    closure=[]
    for i,row in enumerate(kernel['full_lie_kernel_basis']):
        pol=row['polynomial'];expr=sp.sympify(pol)
        if {str(v) for v in expr.free_symbols}&set(axes[-3:]):continue
        d=api.derive_typed_coordinate_evolution({'coordinates':axes,'evolution':flow,'observable':pol,'axis_id':'external_impulse_balance'})
        if d['derivative']!='0':raise ArithmeticError('Impulse replay failed')
        closure.append({'polynomial':pol,'derivation':d})
    # Coordinate values come from the actual integration, not the discovery.
    # The chosen basis can differ from canonical J coordinates; map the physical
    # impulse by the same basis at identity (a constant change of basis).
    transform=[[float(c.subs(dict(zip(qs,[1,0,0,0])))) for c in coeff] for _,coeff in selected]
    symbols=sp.symbols(' '.join(coords));functions=[sp.lambdify(symbols,sp.sympify(pol),modules='math') for pol,_ in selected]
    def values(sample):
        y=sample['state'];H=add([float(j)*w for j,w in zip(COUPLED_INERTIA,y[14:17])],y[17:20]);z=y[10:14]+H+y[14:17];return [float(f(*z)) for f in functions]+[dot(row,y[32:35]) for row in transform]+[0.]*3
    initial=values(req['preview']['samples'][0]);checks=[]
    for row in closure:
        f=sp.lambdify(sp.symbols(' '.join(axes)),sp.sympify(row['polynomial']),modules='math');base=float(f(*initial));checks.append({'polynomial':row['polynomial'],'max_residual':max(abs(float(f(*values(v)))-base) for v in req['preview']['samples'])})
    return {'status':'EXACT_FORCED_MOMENTUM_SCOPED','model':model,'isolated_search':found,'proofs':proofs,'impulse_axes':axes,'impulse_evolution':flow,'impulse_search':kernel,'impulse_proofs':closure,'checks':checks,'scope':'Exact arbitrary-input relations in the transformed impulse model. Finite native search; no flight qualification.'}

def _atlas_coupled_worker(root,api,req,seal):
    from fractions import Fraction as Q
    out={};preview=req['preview'];p=preview['parameters']
    for label,model in req['models'].items():
        # Native autonomous route and independent native replay, not an external elimination.
        question='Discover exact relations in the physically linked educational spacecraft instrument projection: '+label
        routed=api.run_autonomous_research({'question':question,'dynamics_specification':{'kind':'exact_symbolic_algebraic','algebraic_model':model},'research_budget':16,'commit_resident_state':False})
        c=api.derive_exact_symbolic_laws(model);v=api.verify_exact_symbolic_laws(c)
        r=routed['executed_research']
        if not (v['verified'] and r['exact_replay']['verified'] and r['exact_derivation']['derived_relations']==c['derived_relations'] and c['derived_relations']):raise ArithmeticError('Native coupled certificate replay failed')
        def box(value):
            x=Q(str(value));eps=max(abs(x)*Q(1,10**9),Q(1,10**23));return [str(x-eps),str(x+eps)]
        rows=[]
        for i,sample in enumerate(preview['samples']):
            values=sample['observations'];variants=[('clean',values)]
            for k in (('o2_rate','water_rate','co2_rate','pressure_pa') if req.get('resource_research') else ('edot','tdot','cdot','drag')):
                corrupt=dict(values);corrupt[k]+=max(abs(corrupt[k])*.01, {'edot':1,'tdot':.00001,'cdot':.001,'drag':.000001,'o2_rate':.00001,'water_rate':.00001,'co2_rate':.00001,'pressure_pa':1}[k]);variants.append(('fault_'+k,corrupt))
            for tag,vals in variants:rows.append({'row_id':str(i)+'_'+tag,'coordinates':{k:box(vals[k]) for k in model['observable_variables']}})
        combined=[]
        if preview['attitude_mode']=='wheel':
            for i,sample in enumerate(preview['samples']):
                values=sample['observations']
                for fault_label,changes in [('bus_heat',{'edot':10,'tdot':-10/float(Q(p['heat_capacity']))}),('motor_and_gas',{'motor':1,'cdot':.01}),('wheel_and_work',{'wheel_h':.1,'mech':.1}),('flow_and_gas',{'removed_rate':1,'cdot':.01})]:
                    vals=dict(values)
                    for k,delta_value in changes.items():vals[k]+=delta_value
                    combined.append({'row_id':str(i)+'_'+fault_label,'coordinates':{k:box(vals[k]) for k in model['observable_variables']}})
        if preview['attitude_mode']=='wheel3d' and not req.get('resource_research'):
            for i,sample in enumerate(preview['samples']):
                values=sample['observations']
                for name,changes in [('bus_heat',{'edot':10,'tdot':-10/float(Q(p['heat_capacity']))}),('torque_x',{'tau_x':.03}),('wheel_sensor_x',{'hdot_x':.03}),('motor_and_gas',{'motor':1,'cdot':.01}),('two_axis',{'tau_x':.03,'hdot_y':.04})]:
                    vals=dict(values)
                    for k,delta_value in changes.items():vals[k]+=delta_value
                    combined.append({'row_id':str(i)+'_'+name,'coordinates':{k:box(vals[k]) for k in model['observable_variables']}})
        checks=api.verify_exact_symbolic_laws(c,observation_boxes=rows);clean=[x for x in checks['rows'] if x['row_id'].endswith('_clean')];bad=[x for x in checks['rows'] if not x['row_id'].endswith('_clean')]
        if any(x['excluded'] for x in clean):raise ArithmeticError('Atlas rejected clean physical model')
        out[label]={'research':routed,'certificate':c,'replay':v,'boxes':checks,'clean':[len(clean),sum(not x['excluded'] for x in clean)],'faults':[len(bad),sum(x['excluded'] for x in bad)],'combined_checks':api.verify_exact_symbolic_laws(c,observation_boxes=combined) if combined else None}
        if preview['attitude_mode']=='wheel3d' and not req.get('resource_research'):
            groups={};byfault={}
            for item in out[label]['combined_checks']['rows']:
                tag,fault=item['row_id'].split('_',1);signature=tuple(i for i,check in enumerate(item['checks']) if check['status']=='EXCLUDED_BY_BOX');byfault.setdefault(fault,[]).append((int(tag),signature))
            for fault,rows_for_fault in byfault.items():groups.setdefault(tuple(sorted(rows_for_fault)),[]).append(fault)
            out[label]['diagnostic_signature_classes']=[{'hypotheses':names,'epoch_signatures':sig,'distinguishable_within_frozen_cases':len(names)==1} for sig,names in groups.items()]

    attitude=None;balance=None;spatial=_atlas_spatial_research(root,api,req) if 'spatial_model' in req else None;forced=_atlas_open_momentum(root,api,req) if req.get('resource_research') else None
    if preview['attitude_mode']=='wheel':
        from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, FormalMathematicalVerificationOwner as V
        coords=['c','s','omega','h'];torque=Q(str(preview['torque_nm']));a=req['allocation'];field={'c':'-omega*s','s':'omega*c','omega':str(torque/Q(p['body_inertia'])),'h':str(-torque)}
        import sympy as sp
        verifier=V(root)
        def native_integrals(coords,field,degree,budget,excluded=()):
            inv=T.synthesize_polynomial_first_integrals(coordinates=coords,evolution=field,max_degree=degree,monomial_budget=budget,maximum_invariants=budget)
            proofs=[]
            for i,b in enumerate(inv['full_lie_kernel_basis']):
                expr=sp.sympify(b['polynomial'])
                # Reject dependence on arbitrary-input placeholders. Their
                # instantaneous derivatives are not assumed zero in reality.
                if {str(v) for v in expr.free_symbols}&set(excluded):continue
                d=api.derive_typed_coordinate_evolution({'coordinates':coords,'evolution':field,'observable':b['polynomial'],'axis_id':'coupled_integral'})
                lhs=' + '.join('('+v+')' for v in d['termwise_certificate'].values());st=lhs+' = 0'
                checked=verifier.verify({'theorem_id':'RSO_COUPLED_'+str(i),'statement':st,'assumptions':[],'lemmas':[{'id':'LIE','statement':st,'depends_on':[],'verification':{'method':'EXACT_SYMBOLIC_IDENTITY','symbols':coords,'lhs':lhs,'rhs':'0'}}],'conclusion_id':'LIE'})
                if not checked['verified'] or d['derivative']!='0':raise ArithmeticError('Coupled invariant replay failed')
                proofs.append({'polynomial':b['polynomial'],'derivation':d,'verification':checked})
            return inv,proofs
        inv,proofs=native_integrals(coords,field,a['degree'],a['monomial_budget'])
        attitude={'coordinates':coords,'evolution':field,'search':inv,'proofs':proofs,'scope':'Planar isolated rotor, constant applied internal torque; finite degree tranche, no external torque. Exact lifted dynamics, not full coupled nonlinear closure.'}
        # Present only balance input fields, not energy, gas or momentum invariants.
        # Electrical/external/removal rates remain arbitrary instantaneous inputs.
        bcoords=['e','temp','omega','h','external','gas','removed','clock','input_e','input_out','input_removed']
        bf={'e':'input_e','temp':f"(input_out-input_e-({torque})*(omega-h/({p['wheel_inertia']})))/({p['heat_capacity']})",'omega':str(torque/Q(p['body_inertia'])),'h':str(-torque),'external':'input_out','gas':f"(({p['co2_source']})-input_removed)/({p['volume']})",'removed':'input_removed','clock':'1','input_e':'0','input_out':'0','input_removed':'0'}
        bi,bp=native_integrals(bcoords,bf,a['balance_degree'],a['balance_budget'],bcoords[-3:])
        # A triangular representation of already proven polynomials. Coefficient
        # extraction serializes a native certificate; it is not discovery or fitting.
        rules=[];unknown={'h','external','removed'}
        for axis in ['h','external','removed']:
            var=sp.Symbol(axis)
            for proof in bp:
                expr=sp.sympify(proof['polynomial']);symbols={str(v) for v in expr.free_symbols}
                if axis not in symbols or (symbols&unknown)-{axis}:continue
                polynomial=sp.Poly(expr,var);coef=polynomial.coeff_monomial(var)
                if polynomial.degree()!=1 or not coef.is_Rational or not coef:continue
                rest=sp.expand(expr-coef*var);vars_=sorted(rest.free_symbols,key=str)
                terms=[{'coefficient':str(q),'powers':{str(v):n for v,n in zip(vars_,powers) if n}} for powers,q in sp.Poly(rest,*vars_,domain=sp.QQ).terms()] if vars_ else [{'coefficient':str(rest),'powers':{}}]
                rules.append({'axis':axis,'coefficient':str(coef),'terms':terms,'native_polynomial':proof['polynomial']});unknown.remove(axis);break
        comparison=[]
        if rules:
            for delta in (None,[.005,0,0,0,0,0,100,.05,1,0,.001,.00001,.03,0,0]):
                args=(req['epoch'],preview['angle_deg'],preview['fan_w'],preview['duration_s'],preview['step_s'])
                f=coupled_preview(*args,torque=preview['torque_nm'],initial_delta=delta)
                red=coupled_preview(*args,torque=preview['torque_nm'],initial_delta=delta,reduction=rules)
                errors=[max(abs(v-w) for v,w in zip(x['state'],y['state'])) for x,y in zip(f['samples'],red['samples'])]
                comparison.append({'initial_delta':delta,'full_dimension':f['integrated_dimensions'],'reduced_dimension':red['integrated_dimensions'],'max_abs_difference_mixed_units':max(errors),'per_axis_final_difference':[abs(v-w) for v,w in zip(f['samples'][-1]['state'],red['samples'][-1]['state'])]})
        balance={'coordinates':bcoords,'evolution':bf,'search':bi,'input_independent_proofs':bp,'reduction_rules':rules,'comparison':comparison,'scope':'Input-independent exact identities from the finite native basis. No completeness claim for arbitrary-input invariant subspace. Levels retained per initial state; not a reduction of uncertain parameters.'}
    optimization=None
    if 'tradeoff' in req:
        table=req['tradeoff']['rows'];costs=[[Q(str(v)) for v in x['costs']] for x in table];n=len(costs)
        dimensions=len(costs[0]);lo=[min(x[j] for x in costs) for j in range(dimensions)];hi=[max(x[j] for x in costs) for j in range(dimensions)]
        normalized=[[(v-lo[j])/(hi[j]-lo[j] or 1) for j,v in enumerate(x)] for x in costs]
        results=[]
        for name,weights in [('balanced',[1]*dimensions)]+[(name,[4 if i==j else 1 for i in range(dimensions)]) for j,name in enumerate(['energy','thermal','air','wheel','pointing'][:dimensions])]:
            objective=[sum(w*v for w,v in zip(weights,row)) for row in normalized]
            spec={'kind':'rational_linear_program','variables':['option_'+str(i) for i in range(n)],'objective':[str(v) for v in objective],'equalities':[[1]*n],'rhs':[1]}
            opt=api.derive_exact_nonnegative_optimization(spec);replay=api.verify_exact_nonnegative_optimization(opt)
            if opt['status']!='EXACT_OPTIMUM' or not replay['verified']:raise ArithmeticError('Finite resource optimization replay failed')
            selected=[table[i]['index'] for i,v in enumerate(opt['native_result']['certificate']['primal']) if Q(v)>0]
            results.append({'priority':name,'weights':weights,'certificate':opt,'replay':replay,'support':selected})
        optimization={'normalized_costs':[[str(v) for v in row] for row in normalized],'results':results,'scope':'Exact optimum of weighted frozen finite numerical table; not optimality of nonlinear continuous physical control. Weights are explicit engineering preferences.'}
    commits=[]
    if req.get('commit_resident_state'):
        for label,model in req['models'].items():
            saved=api.run_universal_dynamics_research(question='Discover exact relations in the physically linked educational spacecraft instrument projection: '+label,specification={'kind':'exact_symbolic_algebraic','algebraic_model':model},research_budget=16,persist=True)
            rec=saved['research_receipt']
            if not rec['exact_replay']['verified'] or rec['exact_derivation']['derived_relations']!=out[label]['certificate']['derived_relations']:raise ArithmeticError('Committed coupled evidence differs')
            commits.append({'view':label,'receipt_digest':rec['digest'],'commit':saved['knowledge_commit']})
        if spatial and spatial.get('reconstruction'):
            d=spatial['reconstruction'];spec={'equations':[d['unit_norm_polynomial']+'-1','det_reconstruction-('+d['determinant']+')'],'hidden_variables':list('abcd'),'observable_variables':['det_reconstruction'],'nonzero_assumptions':[]}
            saved=api.run_universal_dynamics_research(question='Determine the determinant of the reconstruction matrix born from spatial attitude first integrals on unit quaternions.',specification={'kind':'exact_symbolic_algebraic','algebraic_model':spec},research_budget=16,persist=True)
            rec=saved['research_receipt']
            if not rec['exact_replay']['verified'] or rec['exact_derivation']['derived_relations']!=d['determinant_certificate']['derived_relations']:raise ArithmeticError('Committed spatial reconstruction evidence differs')
            commits.append({'view':'spatial_reconstruction','receipt_digest':rec['digest'],'commit':saved['knowledge_commit']})
    return {'status':'PASS_SCOPED_COUPLED_RESEARCH','release':'Atlas R92R','seal':seal,'input':req,'views':out,'attitude':attitude,'balance':balance,'spatial':spatial,'forced':forced,'optimization':optimization,'commits':commits,'scope':'Exact conditional component balances and shared numerical orbit; no real spacecraft, physical novelty or operational safety attestation. Partial projection may be blind to faults.'}


# Inverse diagnosis: deviations of actual physical fluxes at a common state and
# known command, not additive edits to displayed measurements. No real TMI.
DIAGNOSIS_AXES=('f_electro','f_resp','f_capture','f_draw','f_recovery','f_load','f_radiator')
DIAGNOSIS_LABELS={'f_electro':'Электролиз','f_resp':'Дыхание','f_capture':'Удаление CO₂','f_draw':'Расход воды','f_recovery':'Возврат воды','f_load':'Электрическая нагрузка','f_radiator':'Теплоотвод'}
DIAGNOSIS_MAP={'d_o2':'f_electro-f_resp','d_co2':'f_resp-f_capture','d_water':'-2*f_electro-f_draw+f_recovery','d_waste':'f_draw-f_recovery','d_h2':'2*f_electro','d_energy':'-4800000/7*f_electro-f_load','d_heat':'(4800000/7-480000)*f_electro+f_load-f_radiator'}
DIAGNOSIS_PROBES={'d_electro_power':'4800000/7*f_electro','d_capture':'f_capture','d_draw':'f_draw','d_recovery':'f_recovery'}
DIAGNOSIS_CHANNELS={'d_o2':'o2_rate','d_co2':'co2_rate','d_water':'water_rate','d_waste':'waste_rate','d_h2':'h2_rate','d_energy':'edot','d_heat':'tdot','d_electro_power':'electro_power','d_capture':'capture_rate','d_draw':'draw_rate','d_recovery':'recovery_rate'}

def atlas_diagnosis_input(t,allocation=None):
    a=dict(allocation or {})
    if set(a)-{'duration','jet_order','research_budget','seed','faults'}:raise ValueError('Неизвестный параметр обратной диагностики')
    duration=float(a.get('duration',120));order=a.get('jet_order',2);budget=a.get('research_budget',16);seed=a.get('seed',2901)
    if type(order) is not int or order<1 or type(budget) is not int or budget<1 or type(seed) is not int:raise ValueError('Некорректный конечный ресурс опыта')
    # Faults are physical flux deviations, not measured residuals; user values are optional.
    faults=a.get('faults',{'f_electro':-.0002,'f_capture':-.0001,'f_draw':.0003,'f_recovery':-.0002,'f_load':80.,'f_radiator':-60.})
    if not isinstance(faults,dict) or set(faults)-set(DIAGNOSIS_AXES) or not all(type(v) in (float,int) and m.isfinite(v) for v in faults.values()):raise ValueError('Некорректные физические возмущения')
    return {'task':'diagnosis_research','epoch':t,'allocation':{'duration':duration,'jet_order':order,'research_budget':budget,'seed':seed,'faults':faults},'axes':list(DIAGNOSIS_AXES),'observation_map':DIAGNOSIS_MAP,'additional_observables':DIAGNOSIS_PROBES,'scope':'Exact chart of instantaneous rate differences at the same state and command; constant independent flux deviations; no sensor biases, unmodeled faults or real spacecraft claim.'}

def _atlas_diagnosis_worker(root,api,req,seal):
    import hashlib,json,random
    from fractions import Fraction as Q
    import sympy as sp
    from source.organs.mathematics.mathematical_invention import TypedObservableEvolutionCalculus as T, AutonomousMathematicalCandidateBirthEngine as Birth
    a=req['allocation'];axes=req['axes'];base=req['observation_map'];probes=req['additional_observables'];budget=a['research_budget']
    def history(obs):return T.derive_observation_history_operator(coordinates=axes,observables=obs,vector_field=dict.fromkeys(axes,'0'),maximum_order=a['jet_order'])
    rank=history(base);choices={k:history({**base,k:v}) for k,v in probes.items()}
    # Select an observation using the native ranks; keep unresolved alternatives.
    selected=next((k for k in probes if choices[k]['generic_jacobian_rank']==len(axes)),None)
    if selected is None:raise ArithmeticError('OPEN: no identifying observation in the supplied candidate set')
    full={**base,selected:probes[selected]}
    def model(obs,hidden):
        return {'equations':[k+'-('+v+')' for k,v in obs.items()], 'hidden_variables':list(hidden),'observable_variables':[x for x in axes if x not in hidden]+list(obs),'nonzero_assumptions':[]}
    # Atlas chooses the unobservable direction from the chart for each physical axis.
    evidence=hashlib.sha256(json.dumps(base,sort_keys=True).encode()).hexdigest()
    fibers={}
    for ax in axes:
        f=Birth().discover_grounded_relation_geometry(question='Determine whether this physical flux is distinguishable from the common measurement projection.',coordinates=axes,observables={**base,'target_flux':ax},target='target_flux',evidence_digest=evidence,research_budget=budget)
        if f['directional_operator_birth']:fibers[ax]=f
    # Complete affine fiber: derive equations for differences of two explanations.
    fiber_spec={'equations':list(base.values()),'hidden_variables':[],'observable_variables':axes,'nonzero_assumptions':[]}
    fiber_cert=api.derive_exact_symbolic_laws(fiber_spec);fiber_replay=api.verify_exact_symbolic_laws(fiber_cert)
    if not fiber_replay['verified']:raise ArithmeticError('Fiber replay failed')
    models={'partial':model(base,[]),'augmented':model(full,[])};views={}
    for label,spec in models.items():
        question='Derive exact inverse relations between physical flux deviations and '+label+' rate observations of the coupled RSO model.'
        research=api.run_universal_dynamics_research(question=question,specification={'kind':'exact_symbolic_algebraic','algebraic_model':spec},research_budget=budget,persist=False)
        cert=api.derive_exact_symbolic_laws(spec);replay=api.verify_exact_symbolic_laws(cert)
        if not (replay['verified'] and research['exact_replay']['verified'] and cert['derived_relations']==research['exact_derivation']['derived_relations']):raise ArithmeticError('Inverse replay failed')
        # Serialization of a native affine relation, never solve a new system here.
        observed=set(base if label=='partial' else full);rules={}
        for ax in axes:
            x=sp.Symbol(ax)
            for relation in cert['derived_relations']:
                expr=sp.sympify(relation['relation_zero']);coef=expr.coeff(x);rest=sp.expand(expr-coef*x)
                if coef.is_Rational and coef!=0 and {str(v) for v in rest.free_symbols}<=observed:
                    rules[ax]={'native_relation':relation['relation_zero'],'coefficient':str(coef),'terms':{str(k):str(rest.coeff(sp.Symbol(k))) for k in observed if rest.coeff(sp.Symbol(k))!=0},'constant':str(rest.subs({v:0 for v in rest.free_symbols}))};break
        views[label]={'research':research,'certificate':cert,'replay':replay,'rules':rules}
    if len(views['augmented']['rules'])!=len(axes):raise ArithmeticError('OPEN: native inverse rules incomplete')
    # Native projection onto measurements alone: the residual must first satisfy
    # necessary consistency identities. An interval overlap is NOT feasibility.
    projection={'equations':models['augmented']['equations'],'hidden_variables':axes,'observable_variables':list(full),'nonzero_assumptions':[]}
    measurement_certificate=api.derive_exact_symbolic_laws(projection)
    measurement_replay=api.verify_exact_symbolic_laws(measurement_certificate)
    if not measurement_replay['verified']:raise ArithmeticError('Measurement projection replay failed')

    def invert(rules,obs):
        values={k:Q(str(v)) for k,v in obs.items()}
        return {k:float(-(Q(r['constant'])+sum(Q(c)*values[j] for j,c in r['terms'].items()))/Q(r['coefficient'])) for k,r in rules.items()}
    # Native inverse action: impose zero residual AFTER an ideal additive
    # intervention at the physical flux level. Eliminate the unknown original
    # deviations; the target command formula is not given to Atlas.
    action_axes=['a_'+x[2:] for x in axes];symbols={x:sp.Symbol(x) for x in axes+action_axes}
    displacement={symbols[f]:symbols[f]+symbols[a] for f,a in zip(axes,action_axes)}
    def post_equations(obs):return [str(sp.expand(sp.sympify(v).subs(displacement,simultaneous=True))) for v in obs.values()]
    actions={};action_models={}
    for label,obs in [('partial',base),('augmented',full)]:
        spec={'equations':[k+'-('+v+')' for k,v in obs.items()]+post_equations(obs),'hidden_variables':axes,'observable_variables':action_axes+list(obs),'nonzero_assumptions':[]}
        action_models[label]=spec;question='Derive the admissible ideal flux corrections that make the '+label+' physical rate residual vanish.'
        research=api.run_universal_dynamics_research(question=question,specification={'kind':'exact_symbolic_algebraic','algebraic_model':spec},research_budget=budget,persist=False)
        cert=api.derive_exact_symbolic_laws(spec);replay=api.verify_exact_symbolic_laws(cert)
        if not (replay['verified'] and research['exact_replay']['verified'] and cert['derived_relations']==research['exact_derivation']['derived_relations']):raise ArithmeticError('Native correction replay failed')
        rules={}
        for ax in action_axes:
            x=sp.Symbol(ax)
            for relation in cert['derived_relations']:
                expr=sp.sympify(relation['relation_zero']);coef=expr.coeff(x);rest=sp.expand(expr-coef*x)
                if coef.is_Rational and coef!=0 and {str(v) for v in rest.free_symbols}<=set(obs):
                    rules[ax]={'native_relation':relation['relation_zero'],'coefficient':str(coef),'terms':{str(k):str(rest.coeff(sp.Symbol(k))) for k in obs if rest.coeff(sp.Symbol(k))!=0},'constant':str(rest.subs({v:0 for v in rest.free_symbols}))};break
        actions[label]={'research':research,'certificate':cert,'replay':replay,'rules':rules}
    if len(actions['augmented']['rules'])!=len(axes):raise ArithmeticError('OPEN: full ideal intervention not identified')
    post_spec={'equations':post_equations(full),'hidden_variables':[],'observable_variables':axes+action_axes,'nonzero_assumptions':[]}
    post_cert=api.derive_exact_symbolic_laws(post_spec);post_replay=api.verify_exact_symbolic_laws(post_cert)
    if not post_replay['verified']:raise ArithmeticError('Post-action native replay failed')
    # Independent check of the returned ideal identity, after discovery. A
    # full zero observation residual forces every additive flux error to zero.
    born=[sp.sympify(x['relation_zero']) for x in post_cert['derived_relations']]
    if not all(any(sp.expand(r-symbols[f]-symbols[a])==0 or sp.expand(r+symbols[f]+symbols[a])==0 for r in born) for f,a in zip(axes,action_axes)):raise ArithmeticError('Post-action exact closure not established')

    # Frozen predictions precede physical test states; no fitting or access to truth in inverse.
    preview=coupled_preview(req['epoch'],0,150,a['duration'],control={'extended':True})
    par=coupled_parameters();env=preview['environment'];control=preview['control']
    def snapshot(y,faults):
        _,nom=coupled_rates(y,env,0,150,par,control=control);_,actual=coupled_rates(y,env,0,150,par,control=control,resource_faults=faults)
        return {k:(actual[v]-nom[v])*(par['heat_capacity'] if k=='d_heat' else 1.) for k,v in DIAGNOSIS_CHANNELS.items()}
    rng=random.Random(a['seed']);trials=[]
    scales=[.00015,.00015,.00008,.0002,.0002,60.,50.]
    for sample in preview['samples']:
        for j in range(8):
            faults={k:rng.uniform(-s,s) for k,s in zip(axes,scales)} if j else {k:0. for k in axes}
            # Faults are constant physical flux deviations with known state; test all simultaneous combinations.
            obs=snapshot(sample['state'],faults);est=invert(views['augmented']['rules'],obs);partial=invert(views['partial']['rules'],obs)
            err={k:abs(est[k]-faults[k]) for k in axes};trials.append({'epoch_offset':sample['dt'],'case':j,'truth':faults,'observations':obs,'estimate':est,'partial_estimate':partial,'absolute_error':err})
    tolerances={k:(1e-10 if k not in ('f_load','f_radiator') else 1e-7) for k in axes}
    if not all(all(v<=tolerances[k] for k,v in z['absolute_error'].items()) for z in trials):raise ArithmeticError('Physical inverse heldout regression failed')
    # Independently validate a native fiber direction globally on the affine chart
    # using two feasible physical RHS calls at the same state. Retain the witness.
    y=preview['samples'][0]['state'];faults={k:float(a['faults'].get(k,0)) for k in axes};observed=snapshot(y,faults);estimated=invert(views['augmented']['rules'],observed)
    one=next(iter(fibers.values()))['directional_operator_birth'];direction={k:float(Q(v)) for k,v in one['direction'].items()};other={k:faults[k]+.0001*direction.get(k,0.) for k in axes};obs2=snapshot(y,other)
    same=max(abs(observed[k]-obs2[k]) for k in base);separation=abs(observed[selected]-obs2[selected])
    def obs_box(tag,values):
        box={}
        for k in full:
            x=Q(str(values[k]));eps=Q(1,10**11) if k not in ('d_energy','d_heat') else Q(1,10**7)
            box[k]=[str(x-eps),str(x+eps)]
        return {'row_id':tag,'coordinates':box}
    bad=dict(observed);bad['d_waste']+=.0002
    box_result=api.verify_exact_symbolic_laws(measurement_certificate,observation_boxes=[obs_box('physical',observed),obs_box('inconsistent_waste_sensor',bad)])
    if box_result['rows'][0]['excluded'] or not box_result['rows'][1]['excluded']:raise ArithmeticError('Measurement inconsistency interlock failed')
    # Nonlinear extension: distinguish an additive capture loss from a gain
    # change. Commanded baseline flow is a new observed coordinate. Derive
    # the inverse from the two physical rate equations, not a supplied target.
    nonlinear_model={'equations':['d1-offset-gain*b1','d2-offset-gain*b2'],'hidden_variables':[],'observable_variables':['offset','gain','b1','b2','d1','d2'],'nonzero_assumptions':['b2-b1']}
    nonlinear_question='Identify additive and proportional deviations of the physical CO2 capture flux under two distinct known baseline fluxes.'
    nonlinear_research=api.run_universal_dynamics_research(question=nonlinear_question,specification={'kind':'exact_symbolic_algebraic','algebraic_model':nonlinear_model},research_budget=budget,persist=False)
    nonlinear_cert=api.derive_exact_symbolic_laws(nonlinear_model);nonlinear_replay=api.verify_exact_symbolic_laws(nonlinear_cert)
    if not (nonlinear_replay['verified'] and nonlinear_research['exact_replay']['verified'] and nonlinear_cert['derived_relations']==nonlinear_research['exact_derivation']['derived_relations']):raise ArithmeticError('Nonlinear capture replay failed')
    nrules={};nprojections={};nobs=set(('b1','b2','d1','d2'))
    for ax in ('offset','gain'):
        x=sp.Symbol(ax);hidden=['gain' if ax=='offset' else 'offset'];spec={**nonlinear_model,'hidden_variables':hidden,'observable_variables':[k for k in nonlinear_model['observable_variables'] if k not in hidden]}
        cert=api.derive_exact_symbolic_laws(spec);replay=api.verify_exact_symbolic_laws(cert)
        if not replay['verified']:raise ArithmeticError('Nonlinear projection replay failed')
        nprojections[ax]={'certificate':cert,'replay':replay}
        for relation in cert['derived_relations']:
            expr=sp.sympify(relation['relation_zero']);coef=sp.expand(expr).coeff(x);rest=sp.expand(expr-coef*x)
            if coef!=0 and {str(v) for v in coef.free_symbols|rest.free_symbols}<=nobs:
                nrules[ax]={'native_relation':relation['relation_zero'],'coefficient':str(coef),'remainder':str(rest)};break
    if len(nrules)!=2:raise ArithmeticError('OPEN: nonlinear native inverse not recovered')
    def nonlinear_inverse(values):
        z={sp.Symbol(k):sp.Rational(str(v)) for k,v in values.items()}
        if z[sp.Symbol('b1')]==z[sp.Symbol('b2')]:return None
        result={}
        for k,r in nrules.items():
            c=sp.sympify(r['coefficient']).subs(z);rest=sp.sympify(r['remainder']).subs(z)
            if c==0 or c.free_symbols or rest.free_symbols:return None
            result[k]=float(-rest/c)
        return result
    def nonlinear_observation(y,fan1,fan2,offset,gain):
        values={}
        for j,command in enumerate((fan1,fan2),1):
            _,n=coupled_rates(y,env,0,command,par,control=control);_,f=coupled_rates(y,env,0,command,par,control=control,resource_faults={'f_capture':offset,'f_capture_gain':gain})
            values['b'+str(j)]=n['capture_rate'];values['d'+str(j)]=f['capture_rate']-n['capture_rate']
        return values
    nonlinear_trials=[]
    for sample in preview['samples']:
        for j in range(5):
            offset=rng.uniform(-.00004,.00004);gain=rng.uniform(-.3,.3);fan1=rng.uniform(80,140);fan2=rng.uniform(180,240)
            values=nonlinear_observation(sample['state'],fan1,fan2,offset,gain);estimate=nonlinear_inverse(values)
            if estimate is None or abs(estimate['offset']-offset)>1e-10 or abs(estimate['gain']-gain)>1e-8:raise ArithmeticError('Nonlinear heldout flux inverse failed')
            nonlinear_trials.append({'epoch_offset':sample['dt'],'fan_w':[fan1,fan2],'observations':values,'truth':{'offset':offset,'gain':gain},'estimate':estimate})
    equal=nonlinear_observation(y,150,150,.00005,-.2)
    if nonlinear_inverse(equal) is not None:raise ArithmeticError('Degenerate nonlinear chart must abstain')
    # For equal baselines, discover the exact ambiguity on the difference of
    # two explanations without assuming a target relation or nonzero baseline.
    degenerate={'equations':['delta_offset+b*delta_gain'],'hidden_variables':[],'observable_variables':['delta_offset','delta_gain','b'],'nonzero_assumptions':[]}
    degenerate_cert=api.derive_exact_symbolic_laws(degenerate);degenerate_replay=api.verify_exact_symbolic_laws(degenerate_cert)
    if not degenerate_replay['verified']:raise ArithmeticError('Degenerate fiber replay failed')
    # Independent concrete indistinguishable witness using two actual RHS calls.
    b=equal['b1'];other_equal=nonlinear_observation(y,150,150,.00005-b*.1,-.1)
    if max(abs(equal[k]-other_equal[k]) for k in equal)>1e-12:raise ArithmeticError('Nonlinear equal-baseline witness failed')
    nonlinear={'model':nonlinear_model,'research':nonlinear_research,'certificate':nonlinear_cert,'replay':nonlinear_replay,'rules':nrules,'projections':nprojections,'trials':nonlinear_trials,'degenerate_certificate':degenerate_cert,'degenerate_replay':degenerate_replay,'equal_baseline_status':'NONIDENTIFIABLE_ABSTAIN','equal_baseline_witness':[equal,other_equal],'scope':'Two hypothetical commanded flow settings at the same frozen physical state, constant gain/offset, exact known baseline. Does not certify sensor or actuator dynamics, robustness near equal flow, or continuous physical maneuver.'}

    if same>1e-8 or separation<=1e-8:raise ArithmeticError('Fiber physical witness failed')
    # Hypothetical restoration of identified flux deviations (not a flight actuator
    # or diagnosis of equipment internals). Verify from the same state. The original
    # nominal preview supplies conditional continuous resource bounds after repair.
    # Do NOT use nominal bounds for a faulted segment.
    command=invert(actions['augmented']['rules'],observed)
    if box_result['rows'][0]['excluded']:raise ArithmeticError('No correction for inconsistent observations')
    remaining={k:faults[k]+command['a_'+k[2:]] for k in axes};post=snapshot(y,remaining)
    h=preview['step_s'];duration=preview['duration_s'];faulted=y[:];repaired=y[:];dt=0.
    def rhs(f):return lambda v,t:coupled_rates(v,env,0,150,par,control=control,resource_faults=f)[0]
    while dt<duration:
        step=min(h,duration-dt);faulted=rk4_step(rhs(faults),faulted,dt,step);repaired=rk4_step(rhs(remaining),repaired,dt,step);dt+=step
    end=preview['samples'][-1]['state'];diff=[abs(x-y) for x,y in zip(end,repaired)]
    faulted_observed=snapshot(faulted,faults);faulted_estimate=invert(views['augmented']['rules'],faulted_observed)
    if any(abs(faulted_estimate[k]-faults[k])>tolerances[k] for k in axes):raise ArithmeticError('Integrated fault-state inverse failed')
    if max(diff)>1e-5:raise ArithmeticError('Hypothetical restored rates disagree with nominal propagation')
    commits=[]
    if req.get('commit_resident_state'):
        for label,spec in models.items():
            saved=api.run_universal_dynamics_research(question='Derive exact inverse relations between physical flux deviations and '+label+' rate observations of the coupled RSO model.',specification={'kind':'exact_symbolic_algebraic','algebraic_model':spec},research_budget=budget,persist=True)
            r=saved['research_receipt']
            if not r['exact_replay']['verified'] or r['exact_derivation']['derived_relations']!=views[label]['certificate']['derived_relations']:raise ArithmeticError('Commit differs from native result')
            commits.append({'view':label,'receipt_digest':r['digest'],'commit':saved['knowledge_commit']})
        saved=api.run_universal_dynamics_research(question=nonlinear_question,specification={'kind':'exact_symbolic_algebraic','algebraic_model':nonlinear_model},research_budget=budget,persist=True)
        r=saved['research_receipt']
        if not r['exact_replay']['verified'] or r['exact_derivation']['derived_relations']!=nonlinear_cert['derived_relations']:raise ArithmeticError('Nonlinear commit differs')
        commits.append({'view':'nonlinear_capture','receipt_digest':r['digest'],'commit':saved['knowledge_commit']})
        for label,spec in action_models.items():
            saved=api.run_universal_dynamics_research(question='Derive the admissible ideal flux corrections that make the '+label+' physical rate residual vanish.',specification={'kind':'exact_symbolic_algebraic','algebraic_model':spec},research_budget=budget,persist=True)
            r=saved['research_receipt']
            if not r['exact_replay']['verified'] or r['exact_derivation']['derived_relations']!=actions[label]['certificate']['derived_relations']:raise ArithmeticError('Action commit differs')
            commits.append({'view':'action_'+label,'receipt_digest':r['digest'],'commit':saved['knowledge_commit']})
    return {'status':'PASS_SCOPED_INVERSE_DIAGNOSIS','release':'Atlas R92R','seal':seal,'input':req,'rank':rank,'additional_ranks':choices,'selected_observation':selected,'fibers':fibers,'fiber_certificate':fiber_cert,'fiber_replay':fiber_replay,'views':views,'measurement_projection':{'certificate':measurement_certificate,'replay':measurement_replay,'box_check':box_result},'nonlinear_capture':nonlinear,'actions':actions,'post_action':{'certificate':post_cert,'replay':post_replay,'scope':'For exact constant additive flux restoration and full observation, post-residual zero implies all seven plant deviations vanish for the entire modeled interval. Conditional nominal envelope only; actuator feasibility not proved.'},'trials':trials,'tolerances':tolerances,'max_errors':{k:max(z['absolute_error'][k] for z in trials) for k in axes},'example':{'faults':faults,'observations':observed,'estimate':estimated,'partial_estimate':invert(views['partial']['rules'],observed),'other_faults':other,'other_observations':obs2,'base_max_difference':same,'additional_difference':separation,'post_repair_residuals':post,'ideal_flux_correction':command,'faulted_endpoint_estimate':faulted_estimate,'faulted_endpoint_observations':faulted_observed,'faulted_final':faulted,'restored_final':repaired,'nominal_final':end,'restored_max_difference':max(diff),'nominal_conditional_envelope':preview['resource_envelope'],'action_scope':'Hypothetical restoration of all identified physical fluxes at the same starting state; nominal bounds apply to exactly restored nominal model only. No actual command or hardware diagnosis.'},'commits':commits,'open_frontier':['Unmodeled faults and sensor bias; physical hardware cause versus flux deviation','Time varying faults, noisy derivative measurements, unknown state and commands','Actual actuator feasibility and continuous safety of faulted or imperfectly repaired trajectory','Nonlinear physical identification outside the affine flux chart; arbitrary finite connectors remain open'],'scope':req['scope']}


# Operational projection of immutable native certificates. No new discovery
# engine: replay uses the shipped Atlas API; runtime evaluates its coefficients.
WORKSPACE_LOCK=RLock()
WORKSPACE_EPOCH=1796323200.0

@lru_cache(maxsize=1)
def workspace_catalog():
    import re,json,hashlib
    book=(ROOT/'docs/MATHEMATICAL_BOOK.md').read_text(encoding='utf-8')
    appendix=book[book.index('# Приложение. Неизменяемые нативные сертификаты'):]
    heads=list(re.finditer(r'^## C(\d+)\. ([^\n]+)',appendix,re.M))
    entries=[];payload={}
    uses={1:('Орбита','Повторная проверка круговой модели'),2:('Орбита','Свободная CW, моменты, конечная коррекция; не манёвр'),3:('Исследование','Базис третьей степени'),4:('Исследование','Рекурсивный носитель'),5:('ЦУП','Оперативный монитор учебных инвариантов'),6:('Исследование','Формальный фактор, коннекторы'),7:('Память','Транзакции'),8:('Обучение','Связанный аппарат'),9:('Обучение','Одноосное управление'),10:('Исследование','Редукция, условная применимость'),11:('Обучение','Трёхосная модель; редукция не быстрее полной'),12:('Память','Транзакции'),13:('Поставка','Состав доказательных входов'),14:('Исследование','Ограниченная проекция СЖО'),15:('Телеметрия','Ресурсные остатки и внешний импульс'),16:('Обучение','Неопределённость, конечные альтернативы'),17:('Сценарии','Обратная диагностика и коррекция'),18:('ЦУП','Производная квадрата дальности; уточнение TCA, не полнота скрининга'),19:('ЦУП','Конечный выбор по числу наблюдаемых геометрических групп, не вероятность и не допуск'),20:('ЦУП','Непрерывное исключение номинальных кубических эфемерид; не SGP4'),21:('Исследование','Полиномиальная ошибка интерполяции, конечная порция 4–8; не SGP4')}
    for i,head in enumerate(heads):
        n=int(head[1]);body=appendix[head.end():heads[i+1].start() if i+1<len(heads) else len(appendix)]
        match=re.search(r'```json\n(.*?)\n```',body,re.S)
        if not match:raise ValueError('Отсутствует приложение '+str(n))
        raw=match[1];digest=hashlib.sha256(raw.encode()).hexdigest();decl=re.search(r'SHA-256 ([0-9a-f]{64})',head[2]);
        fenced=hashlib.sha256(match[0].encode()).hexdigest()
        if decl and decl[1] not in (digest,fenced):raise ValueError('Повреждён сертификат C'+str(n))
        payload[n]=json.loads(raw)
        page,scope=uses.get(n,('Исследование','Требует классификации'))
        entries.append({'id':'C'+str(n),'page':page,'scope':scope,'sha256':digest,'declared_digest':decl[1] if decl else None,'digest_scope':('JSON' if decl[1]==digest else 'FENCED_MARKDOWN') if decl else None,'status':'DIGEST_MATCH' if decl else 'INVENTORIED'})
    return entries,payload

def _workspace_replay(api,seal):
    import sympy as sp
    entries,certs=workspace_catalog();d=certs[17];r=certs[15];c=certs[1]
    if d['input']['observation_map']!=DIAGNOSIS_MAP or d['input']['additional_observables']!=DIAGNOSIS_PROBES or d['input']['axes']!=list(DIAGNOSIS_AXES):raise ValueError('Физический контракт диагностики изменён')
    expected=atlas_circular_input(WORKSPACE_EPOCH)['premises']
    if c['input']['premises']!=expected:raise ValueError('Изменились предпосылки круговой модели')
    # Re-use the exact premise builder for the resource model (not a fitted model).
    model=atlas_coupled_input(WORKSPACE_EPOCH,{'angle':0,'fan':150,'duration':120,'control':{'extended':True}})['models']
    if model!=r['input']['models']:raise ValueError('Изменились физические предпосылки ресурсных отношений')
    checks={};rederivations={}
    def verify(name,cert):
        try:v=api.verify_exact_symbolic_laws(cert)
        except ValueError as exc:
            if str(exc)!='NATIVE_DERIVATION_TRACE_REPLAY_MISMATCH':raise
            v=api.verify_exact_symbolic_laws(cert,rederive_historical=True)
            if not (v.get('historical_mathematical_content_reproduced') and v.get('current_native_derivation_trace_reproduced') and v.get('historical_source_attested') is False):raise ValueError('Не подтверждено повторное получение '+name)
            rederivations[name]=v['current_receipt_digest']
        if not v.get('verified'):raise ValueError('Нативный replay не прошёл: '+name)
        checks[name]=cert['digest']
    def polynomial(expr):
        x=sp.sympify(expr);symbols=sorted(x.free_symbols,key=str)
        if not symbols:return [{'coefficient':str(x),'powers':{}}]
        return [{'coefficient':str(c),'powers':{str(k):n for k,n in zip(symbols,p) if n}} for p,c in sp.Poly(x,*symbols,domain=sp.QQ).terms()]
    def rows(cert):return [{'relation':x['relation_zero'],'terms':polynomial(x['relation_zero'])} for x in cert['derived_relations']]
    for k in ('partial','augmented'):
        verify('inverse_'+k,d['views'][k]['certificate']);verify('action_'+k,d['actions'][k]['certificate'])
    verify('measurement',d['measurement_projection']['certificate']);verify('post_action',d['post_action']['certificate']);verify('nonlinear',d['nonlinear_capture']['certificate']);verify('equal_baselines',d['nonlinear_capture']['degenerate_certificate']);verify('circular',c['certificate'])
    for k in ('full','partial'):verify('resource_'+k,r['views'][k]['certificate'])
    # Do not trust serialized inverse coefficients separately from the replayed law.
    def rules(view):
        born={x['relation_zero'] for x in view['certificate']['derived_relations']};result={}
        for k,r in view['rules'].items():
            if r['native_relation'] not in born:raise ValueError('Правило не принадлежит сертификату')
            expr=sp.sympify(r['native_relation']);coef=sp.sympify(r['coefficient']);rest=sp.sympify(r['constant'])+sum(sp.sympify(v)*sp.Symbol(a) for a,v in r['terms'].items())
            if sp.expand(expr-coef*sp.Symbol(k)-rest)!=0:raise ValueError('Ошибка сериализации правила')
            result[k]={'coefficient':polynomial(coef),'remainder':polynomial(rest)}
        return result
    nonlinear={}
    for k,x in d['nonlinear_capture']['rules'].items():
        cert=d['nonlinear_capture']['projections'][k]['certificate'];verify('nonlinear_'+k,cert)
        coef=sp.sympify(x['coefficient']);rest=sp.sympify(x['remainder']);law=x['native_relation']
        if law not in {z['relation_zero'] for z in cert['derived_relations']} or sp.expand(sp.sympify(law)-coef*sp.Symbol(k)-rest)!=0:raise ValueError('Некорректное нативное нелинейное правило')
        nonlinear[k]={'coefficient':polynomial(coef),'remainder':polynomial(rest)}
    cw=certs[2];current=atlas_relative_input(WORKSPACE_EPOCH)
    if cw['input']['source_sha256']!=current['source_sha256'] or cw['input']['evolution']!=current['evolution']:raise ValueError('Изменился исходный оператор CW')
    relative=[]
    for item in cw['invariant_replay']:
        v=api.derive_typed_coordinate_evolution({'coordinates':current['coordinates'],'evolution':current['evolution'],'observable':item['polynomial'],'axis_id':'runtime_integral'})
        if v['derivative']!='0' or not v['exact_identity_verified']:raise ValueError('CW: нативный replay не прошёл')
        relative.append({'relation':item['polynomial'],'terms':polynomial(item['polynomial'])})
    # Re-derive native second-moment coefficients and compare with the stored
    # matrix. Compilation of returned derivatives, not a surrogate solver.
    coords=current['coordinates'];xs=[sp.Symbol(k) for k in coords];pairs=cw['covariance']['pairs'];products=[xs[i]*xs[j] for i,j in pairs];moment=[]
    for i,item in enumerate(cw['covariance']['rows']):
        v=api.derive_typed_coordinate_evolution(item['input']);expr=sp.Poly(v['derivative'],*xs,domain=sp.QQ);row=[str(expr.coeff_monomial(x)) for x in products]
        if row!=cw['covariance']['generator'][i] or not v['exact_identity_verified']:raise ValueError('CW: изменился оператор ковариаций')
        moment.append(row)
    checks['cw']=cw['invariants']['digest'];checks['cw_moments']=cw['covariance']['rows'][0]['derivation']['digest']
    forced=[]
    for item in r['forced']['impulse_proofs']:
        v=api.derive_typed_coordinate_evolution({'coordinates':r['forced']['impulse_axes'],'evolution':r['forced']['impulse_evolution'],'observable':item['polynomial'],'axis_id':'runtime_external_impulse'})
        if v['derivative']!='0' or not v['exact_identity_verified'] or set(sp.sympify(item['polynomial']).free_symbols)&{sp.Symbol(x) for x in ('f1','f2','f3')}:raise ValueError('Внешний импульс: replay не прошёл')
        forced.append({'relation':item['polynomial'],'terms':polynomial(item['polynomial'])})
    checks['external_impulse']=r['forced']['impulse_search']['digest']
    return {'relative':relative,'relative_matrix':current['operator_model']['generators']['flow'],'relative_coordinates':coords,'moment_matrix':moment,'moment_pairs':pairs,'forced':forced,'status':'PASS_WORKSPACE_REPLAY','seal':seal['status'],'digests':checks,'historical_rederivations':rederivations,'diagnosis':{k:rules(d['views'][k]) for k in ('partial','augmented')},'actions':rules(d['actions']['augmented']),'measurement':rows(d['measurement_projection']['certificate']),'nonlinear':nonlinear,'resource':{k:rows(r['views'][k]['certificate']) for k in ('full','partial')},'circular':rows(c['certificate']),'probe':d['selected_observation'],'rank':d['rank']['generic_jacobian_rank'],'rank_full':d['additional_ranks'][d['selected_observation']]['generic_jacobian_rank'],'catalog':entries}

@lru_cache(maxsize=1)
def workspace_certificate():
    with WORKSPACE_LOCK:
        out=atlas_worker_call({'task':'workspace_replay'},180)
        if out.get('status')!='PASS_WORKSPACE_REPLAY':raise ValueError('Нет нативного разрешения на исполнение')
        return out


def workspace_terms(terms,values):
    from fractions import Fraction
    parts=[float(Fraction(t['coefficient']))*m.prod(values[k]**n for k,n in t['powers'].items()) for t in terms]
    return m.fsum(parts),m.fsum(abs(x) for x in parts)

def workspace_rules(rules,values):
    result={}
    for key,r in rules.items():
        a,_=workspace_terms(r['coefficient'],values);b,_=workspace_terms(r['remainder'],values)
        if not m.isfinite(a) or a==0:raise ValueError('Неразличимые причины')
        result[key]=-b/a
    return result

def workspace_residuals(rows,values,tolerance=1e-9):
    out=[]
    for r in rows:
        if not all(k in values for term in r['terms'] for k in term['powers']):continue
        residual,scale_=workspace_terms(r['terms'],values);threshold=tolerance*max(1.,scale_)
        out.append({'relation':r['relation'],'residual':residual,'threshold':threshold,'consistent':abs(residual)<=threshold})
    return out

def workspace_run(req):
    import hashlib,json
    if not isinstance(req,dict) or req.get('mode')!='study':raise ValueError('Только учебный физический контур')
    op=req.get('op');t=float(req.get('t',WORKSPACE_EPOCH))
    if not m.isfinite(t):raise ValueError('Некорректная эпоха')
    if op=='material_pressure':return material_pressure_preview(req)
    if op=='hydraulic_network':return hydraulic_network_preview(req)
    if op=='catalog':return {'catalog':workspace_catalog()[0],'atlas':atlas_readiness(),'scope':'Инвентаризация приложений; не все результаты имеют физический runtime.'}
    if atlas_readiness()['status']!='INPUT_READY':raise ValueError('Atlas недоступен; исполнение сертификата остановлено')
    cert=workspace_certificate();provenance={'seal':cert['seal'],'digests':cert['digests'],'status':cert['status']}
    if op=='orbit':
        x=atlas_circular_input(t)['values'];return {'epoch':t,'values':x,'residuals':workspace_residuals(cert['circular'],x),'provenance':provenance,'scope':'Учебная круговая орбита; не GP/SGP4.'}
    if op=='relative':
        from fractions import Fraction
        coords=cert['relative_coordinates'];initial=req.get('initial',[10,20,5,0,1,2]);duration=float(req.get('duration',1.));sigma=float(req.get('sigma',1.))
        if not isinstance(initial,list) or len(initial)!=6 or not all(type(v) in (float,int) and m.isfinite(v) for v in initial) or not (0<duration<=10 and 0<sigma<=1000):raise ValueError('Некорректный диапазон относительного опыта')
        y=list(map(float,initial));A=cert['relative_matrix'];B=[[float(Fraction(v)) for v in row] for row in cert['moment_matrix']];pairs=cert['moment_pairs'];cov=[sigma*sigma if i==j else 0. for i,j in pairs]
        # The sole numerical stepper and the actual CW generator are reused.
        def rhs(M):return lambda v,t:[dot(row,v) for row in M]
        base=[workspace_terms(x['terms'],dict(zip(coords,y)))[0] for x in cert['relative']];samples=[]
        for k in range(101):
            v=dict(zip(coords,y));residuals=[{'relation':row['relation'],'residual':workspace_terms(row['terms'],v)[0]-level} for row,level in zip(cert['relative'],base)];samples.append({'dt':duration*k/100,'state':y,'variance':[cov[k] for k,(i,j) in enumerate(pairs) if i==j],'residuals':residuals})
            if k<100:
                h=duration/100;y=rk4_step(rhs(A),y,k*h,h);cov=rk4_step(rhs(B),cov,k*h,h)
        return {'epoch':t,'samples':samples,'coordinates':coords,'covariance_pairs':pairs,'covariance_final':cov,'provenance':provenance,'scope':'Нормированная свободная CW (s=n·t, скорости /n), без тяги, шума и столкновений. Не план реального манёвра.'}
    if op=='capture':
        fan1=float(req['fan1']);fan2=float(req['fan2']);offset=float(req['offset'])*1e-6;gain=float(req['gain'])/100
        if not all(m.isfinite(x) for x in (fan1,fan2,offset,gain)) or not (0<=fan1<=500 and 0<=fan2<=500):raise ValueError('Некорректный диапазон лаборатории')
        p=coupled_preview(t,0,150,1,control={'extended':True});y=p['samples'][0]['state'];env=p['environment'];par=coupled_parameters();values={}
        for j,fan in enumerate((fan1,fan2),1):
            _,a=coupled_rates(y,env,0,fan,par,control=p['control']);_,b=coupled_rates(y,env,0,fan,par,control=p['control'],resource_faults={'f_capture':offset,'f_capture_gain':gain})
            values['b'+str(j)]=a['capture_rate'];values['d'+str(j)]=b['capture_rate']-a['capture_rate']
        estimate=None if abs(values['b1']-values['b2'])<=1e-12 else workspace_rules(cert['nonlinear'],values)
        return {'epoch':t,'observations':values,'estimate':estimate,'status':'IDENTIFIED_CONDITIONAL' if estimate is not None else 'NONIDENTIFIABLE_ABSTAIN','provenance':provenance,'scope':'Два условных известных потока в одном замороженном состоянии; не измерения и не устойчивость к шуму.'}
    if op=='uncertainty':return {'epoch':t,'result':coupled_uncertainty(t,float(req.get('angle',0)),float(req.get('fan',150)),float(req.get('duration',120)),None,float(req.get('scale',1)),control={'extended':True,'target':req.get('target',[10,15,20]),'torque_limit':float(req.get('torque_limit',.5))}),'provenance':provenance}
    if op=='tradeoff':
        allocation={'angle':float(req.get('angle',0)),'fan':float(req.get('fan',150)),'duration':float(req.get('duration',120)),'control':{'extended':True,'target':req.get('target',[10,15,20]),'torque_limit':float(req.get('torque_limit',.5))},'tradeoff':True}
        result=atlas_execute(t,'coupled_research',allocation)
        return {'epoch':t,'optimization':result['optimization'],'tradeoff':result['input']['tradeoff'],'scope':'Нативная оптимизация конечной таблицы. Не непрерывный оптимум.','provenance':provenance}
    if op!='simulate':raise ValueError('Неизвестный физический опыт')
    angle=float(req.get('angle',0));fan=float(req.get('fan',150));duration=float(req.get('duration',120));delay=float(req.get('delay',60));probe=req.get('probe',True);repair=req.get('repair',True);bias=float(req.get('bias',0))*1e-6
    if type(probe) is not bool or type(repair) is not bool or not m.isfinite(bias) or not 0<=delay<duration:raise ValueError('Некорректные параметры вмешательства')
    faults=req.get('faults',{});axes=DIAGNOSIS_AXES
    if not isinstance(faults,dict) or set(faults)-set(axes) or any(type(v) not in (int,float) or not m.isfinite(v) for v in faults.values()):raise ValueError('Некорректное возмущение')
    faults={k:float(faults.get(k,0)) for k in axes};control={'extended':True,'target':req.get('target',[10,15,20]),'torque_limit':float(req.get('torque_limit',.5))}
    times=sorted(set([duration*i/60 for i in range(1,61)]+([delay] if delay else [])))
    nominal=coupled_preview(t,angle,fan,duration,control=control,sample_times=times);env=nominal['environment'];p=coupled_parameters();control=nominal['control']
    def observe(y,f):
        _,a=coupled_rates(y,env,angle,fan,p,control=control);_,b=coupled_rates(y,env,angle,fan,p,control=control,resource_faults=f)
        values={k:(b[v]-a[v])*(p['heat_capacity'] if k=='d_heat' else 1.) for k,v in DIAGNOSIS_CHANNELS.items() if k in DIAGNOSIS_MAP or k==cert['probe'] and probe};values['d_waste']+=bias
        checks=workspace_residuals(cert['measurement'],values,1e-11)
        good=bool(checks) and all(x['consistent'] for x in checks)
        view='augmented' if probe else 'partial';estimate=workspace_rules(cert['diagnosis'][view],values) if good else None
        return {'observations':values,'residuals':checks,'estimate':estimate,'rank':cert['rank_full'] if probe else cert['rank'],'status':'IDENTIFIED_CONDITIONAL' if good and probe else 'PARTIAL_NONIDENTIFIABLE' if good else 'INCONSISTENT_ABSTAIN'}
    faulted=coupled_preview(t,angle,fan,duration,control=control,sample_times=times,fault_plan=[(0.,faults)])
    at=next(x for x in faulted['samples'] if x['dt']==delay);diagnosis=observe(at['state'],faults)
    command=None;repaired=None;remaining=None
    if repair and diagnosis['status']=='IDENTIFIED_CONDITIONAL':
        command=workspace_rules(cert['actions'],diagnosis['observations']);remaining={k:faults[k]+command['a_'+k[2:]] for k in axes}
        repaired=coupled_preview(t,angle,fan,duration,control=control,sample_times=times,fault_plan=([(0.,faults)] if delay else [])+[(delay,remaining)])
    def compact(run,plan):
        if run is None:return None
        def momentum(y):
            H=add([float(j)*w for j,w in zip(COUPLED_INERTIA,y[14:17])],y[17:20]);J=attitude_quaternion_rotate(y[10:14],H)
            return {**dict(zip(('j1','j2','j3'),J)),**dict(zip(('k1','k2','k3'),y[32:35]))}
        levels=[workspace_terms(x['terms'],momentum(run['samples'][0]['state']))[0] for x in cert['forced']]
        result=[]
        for sample in run['samples']:
            dt=sample['dt'];f=next(a for start,a in reversed(plan) if start<=dt);y=sample['state'];o=sample['observations'];q=observe(y,f)
            # Nominal fixed-parameter relations are not interpreted as faults
            # when physical input premises changed. No false safety declaration.
            balances=workspace_residuals(cert['resource']['full'],o) if not any(abs(v)>1e-10 for v in f.values()) else None
            result.append({'dt':dt,'state':y,'observations':o,'diagnosis':q,'balances':balances,'momentum':[{'relation':r['relation'],'residual':workspace_terms(r['terms'],momentum(y))[0]-level} for r,level in zip(cert['forced'],levels)],'lat':sample['lat'],'lon':sample['lon'],'alt_km':sample['alt_km']})
        return result
    record={'epoch':t,'duration':duration,'delay':delay,'fan':fan,'angle':angle,'probe':probe,'faults':faults,'command':command,'diagnosis':diagnosis,'nominal_envelope':nominal['resource_envelope'],'nominal':compact(nominal,[(0.,{})]),'faulted':compact(faulted,[(0.,faults)]),'repaired':compact(repaired,([(0.,faults)] if delay else [])+[(delay,remaining)]) if repaired else None,'provenance':provenance,'scope':'Учебный аппарат; отдельная шкала опыта; компенсация изменяет потоки, не сбрасывает состояние; непрерывный допуск возмущённой/восстановленной траектории не доказан.'}
    record['id']=hashlib.sha256(json.dumps(record,sort_keys=True,allow_nan=False).encode()).hexdigest();return record


# Operational catalog, common sampled geometry and provenance. All risk claims
# remain conditional; neither a GP screening gate nor a missing event is clearance.
TRAFFIC_GROUPS={'active':'active','starlink':'starlink','oneweb':'oneweb','debris_fengyun':'fengyun-1c-debris','debris_iridium':'iridium-33-debris','debris_cosmos':'cosmos-2251-debris','recent':'last-30-days','analyst':'analyst','geo_plus':'gpz-plus'}
TRAFFIC_FILES={**{k:'gp_'+k+'.csv' for k in TRAFFIC_GROUPS},'imported':'gp_imported.json'}

@lru_cache(maxsize=10)
def _traffic_rows(raw,fmt='json'):
    import json,csv,io
    rows=json.loads(raw) if fmt=='json' else list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    return parse_gp(rows,require_iss=False)

@lru_cache(maxsize=2)
def satcat_rows(raw):
    import csv,io
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if not {'NORAD_CAT_ID','OBJECT_NAME','OBJECT_TYPE'}<=set(reader.fieldnames or []):raise ValueError('SATCAT CSV schema')
    out={}
    for r in reader:
        n=int(r['NORAD_CAT_ID'])
        if n<=0 or n in out:raise ValueError('SATCAT invalid/duplicate NORAD')
        out[n]={k:r.get(k) or None for k in ('OBJECT_NAME','OBJECT_ID','OBJECT_TYPE','OPS_STATUS_CODE','OWNER','LAUNCH_DATE','LAUNCH_SITE','DECAY_DATE','DATA_STATUS_CODE','ORBIT_CENTER','ORBIT_TYPE')}
    if not out:raise ValueError('SATCAT empty')
    return out

def satellite_metadata():
    import json,hashlib
    p=ROOT/'data/satcat.csv';f=ROOT/'data/download_manifest.json'
    if not p.exists():return {},{'status':'UNAVAILABLE','count':0}
    try:
        raw=p.read_bytes();rows=satcat_rows(raw);h=hashlib.sha256(raw).hexdigest();r=json.loads(f.read_text()).get('satcat',{}) if f.exists() else {}
        return rows,{'status':'CACHED' if r.get('sha256')==h else 'LOCAL_UNVERIFIED','count':len(rows),'sha256':h,'retrieved':r.get('retrieved_utc') if r.get('sha256')==h else None}
    except Exception as e:return {},{'status':'INVALID','count':0,'detail':str(e)}

@lru_cache(maxsize=32)
def _source_sha(path, size, mtime_ns, ctime_ns, inode):
    import hashlib
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def source_inventory(t=None):
    """One read-only view of current cache/attempt state; not a telemetry feed."""
    import json,hashlib,time
    from fetch_assets import SOURCES,source_period,provider_next_attempt
    now=time.time();t=now if t is None else float(t);f=ROOT/'data/download_manifest.json'
    manifest=json.loads(f.read_text()) if f.exists() else {};out={}
    def stamp(v):
        try:return datetime.fromisoformat(v).timestamp() if v and 'T' in v else None
        except (ValueError,TypeError):return None
    for k,(url,rel,kind) in SOURCES.items():
        p=ROOT/rel;r=manifest.get(k,{});period=source_period(k);last=stamp(r.get('last_attempt_utc'));got=stamp(r.get('retrieved_utc'));exists=p.is_file()
        if k=='stations' and not exists and gp_data_file().is_file():
            p=gp_data_file();r=manifest.get('stations_latest_tle' if p.name=='stations_latest.tle' else 'stations_current_tle' if p.name=='stations_current.tle' else 'stations_tle',{});exists=True;got=stamp(r.get('retrieved_utc'))
        st=p.stat() if exists else None
        sha=_source_sha(str(p),st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_ino) if st else None
        verified=bool(sha and sha==r.get('sha256'));next_at=max(last+period if last is not None and period else 0,provider_next_attempt(url,manifest)) or None
        quality='MISSING' if not exists else 'LOCAL_UNVERIFIED' if not verified else 'AGE_UNKNOWN' if got is None else 'CACHE_OLD' if period and now-got>period else 'CACHED'
        out[k]={'source':r.get('source') if verified else url,'path':str(p.relative_to(ROOT)),'status':quality,'sha256':sha,'retrieved_utc':r.get('retrieved_utc') or r.get('retrieved_utc_date') if verified else None,'age_s':max(0,now-got) if verified and got is not None else None,'next_attempt':next_at,'last_result':manifest.get(k,{}).get('last_result'),'last_error':manifest.get(k,{}).get('last_error'),'bytes':st.st_size if st else 0}
    p=ROOT/'data/gp_imported.json';r=manifest.get('imported',{})
    if p.is_file():
        st=p.stat();sha=_source_sha(str(p),st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_ino);out['imported']={'source':'OPERATOR_IMPORTED_OMM_UNVERIFIED','path':'data/gp_imported.json','status':'LOCAL_UNVERIFIED','sha256':sha,'retrieved_utc':r.get('retrieved_utc') if r.get('sha256')==sha else None,'bytes':st.st_size,'age_s':None,'next_attempt':None}
    else:out['imported']={'status':'MISSING','bytes':0,'path':'data/gp_imported.json'}
    return {'release':RELEASE,'wall_epoch':now,'model_epoch':t,'sources':out,'scope':'Cache freshness is not orbital accuracy; no live telemetry implied'}

# One generation cache. Atomic writers replace files; identity includes inode,
# size, nanosecond mtime and ctime, and the manifest. No time-based reuse.
_TRAFFIC_GENERATION_LOCK=RLock()
_TRAFFIC_GENERATION=None

def _traffic_generation_key():
    paths=[gp_data_file(),ROOT/'data/download_manifest.json',*(ROOT/'data'/name for name in TRAFFIC_FILES.values())]
    def fingerprint(p):
        try:
            st=p.stat();return (str(p),st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        except FileNotFoundError:return (str(p),None)
    return tuple(map(fingerprint,paths))

def traffic_snapshot():
    global _TRAFFIC_GENERATION
    with _TRAFFIC_GENERATION_LOCK:
        for attempt in range(3):
            key=_traffic_generation_key()
            if _TRAFFIC_GENERATION is not None and _TRAFFIC_GENERATION[0]==key:
                result=_TRAFFIC_GENERATION[1]
            else:
                result=_traffic_snapshot_uncached()
                if key!=_traffic_generation_key():continue
                _TRAFFIC_GENERATION=(key,result)
            cat,digest,path,meta=result
            # Protect cached metadata and membership from downstream modifications;
            # Satrec objects retain the existing GP_PROPAGATION_LOCK contract.
            return dict(cat),digest,path,{**meta,'sources':[dict(v) for v in meta['sources']],
                'missing_groups':list(meta['missing_groups']),'group_errors':[dict(v) for v in meta['group_errors']],
                'conflicting_ids':list(meta['conflicting_ids']),'membership':{n:list(v) for n,v in meta['membership'].items()}}
        raise ValueError('Каталог обновляется; повторите после завершения загрузки')

def _traffic_snapshot_uncached():
    import hashlib,json
    path=gp_data_file();base_raw=path.read_bytes() if path.is_file() else None
    try:base=_gp_cached(base_raw,'json' if path.suffix=='.json' else 'tle') if base_raw is not None else {}
    except ImportError as e:raise ValueError('Установите SGP4: python3 -m pip install sgp4==2.25') from e
    digest=hashlib.sha256(base_raw or b'').hexdigest();cat=dict(base);membership={n:['stations'] for n in cat};sources=[]
    manifest_path=ROOT/'data/download_manifest.json'
    manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    def source(k,f,raw,count):
        h=hashlib.sha256(raw).hexdigest();r=manifest.get(k,{})
        return {'group':k,'count':count,'sha256':h,'source':r.get('source') if r.get('sha256')==h else 'LOCAL_FILE_UNVERIFIED','retrieved':r.get('retrieved_utc') or r.get('retrieved_utc_date') if r.get('sha256')==h else None}
    if base_raw is not None:sources.append(source('stations' if path.suffix=='.json' else 'stations_latest_tle' if path.name=='stations_latest.tle' else 'stations_current_tle' if path.name=='stations_current.tle' else 'stations_tle',path,base_raw,len(base)))
    missing=[] if base_raw is not None else ['stations'];errors=[];conflicts={}
    for key,name in TRAFFIC_FILES.items():
        f=ROOT/'data'/name
        if not f.exists():missing.append(key);continue
        try:
            raw=f.read_bytes();rows=_traffic_rows(raw,'csv' if f.suffix=='.csv' else 'json');sources.append(source(key,f,raw,len(rows)))
            for n,(name,sat) in rows.items():
                membership.setdefault(n,[]).append(key)
                if n not in cat or gp_epoch(sat)>gp_epoch(cat[n][1])+1e-6:
                    cat[n]=(name,sat);conflicts.pop(n,None)
                elif abs(gp_epoch(sat)-gp_epoch(cat[n][1]))<=1e-6 and gp_signature(sat)!=gp_signature(cat[n][1]):
                    # No arbitrary selection of conflicting equally dated elements.
                    conflicts[n]=gp_epoch(sat)
        except Exception as e:errors.append({'group':key,'reason':str(e)})
    for n in set(conflicts):cat.pop(n,None)
    if 25544 not in cat:raise ValueError('Нет допустимых элементов МКС в доступных группах; проверьте источник или конфликт эпох')
    digest=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest() if len(sources)>1 or base_raw is None else digest
    return cat,digest,path,{'sources':sources,'missing_groups':missing,'group_errors':errors,'conflicting_ids':sorted(set(conflicts)),'membership':membership,'scope':'Public/imported GP union; not the complete surveillance population; imported provenance unverified'}

def traffic_state(t,ephemeris='approx',selected=25544):
    cat,digest,path,meta=traffic_snapshot();d=catalog_state(t,ephemeris,cat,selected);c=d['catalog']
    satcat,scmeta=satellite_metadata();c['satcat']=scmeta;c['satcat']['matched_gp']=len(set(cat)&set(satcat))
    for o in c['objects']:
        groups=meta['membership'].get(o['id'],[]);name=o['name'].upper()
        o['groups']=groups;o['class']='station' if o['id']==25544 or 'stations' in groups else 'starlink' if 'starlink' in groups or name.startswith('STARLINK') else 'debris' if any(k.startswith('debris_') for k in groups) or ' DEB' in name or ' R/B' in name else 'satellite'
        record=satcat.get(o['id']);o['classification_basis']='GP_GROUP_OR_NAME_HEURISTIC'
        if record:
            if o['id']==selected:o['satcat']=record
            o['classification_basis']='SATCAT_'+scmeta['status']
            if record['OBJECT_TYPE'] in ('DEB','R/B'):o['class']='debris'
            elif record['OBJECT_TYPE']=='PAY' and o['class']=='debris':o['class']='satellite'
    c['coverage']={'gp_total':len(cat),'positions':len(c['objects']),'unavailable':len(c['unavailable']),'conflicting_ids':len(meta['conflicting_ids']),'groups_loaded':len(meta['sources']),'groups_missing':len(meta['missing_groups']),'satcat_records':len(satcat),'satcat_matched':len(set(cat)&set(satcat)),'global_population_complete':False}
    # Keep every position in the catalog; add only a few real SGP4 ground tracks for readability.
    # The nearest independent nominal targets are not classified as collision hazards.
    nearest=sorted((o for o in c['objects'] if o['id']!=25544 and not o.get('coincident_with')),key=lambda o:(norm(sub(o['r'],d['iss']['r'])),o['id']))[:3]
    for o in nearest:
        o['track_role']='nearby'
        if 'track' not in o:
            name,sat=cat[o['id']];o['track']=gp_object(o['id'],name,sat,t,tracks=True)['track']
    from sgp4.api import accelerated
    c.update({k:v for k,v in meta.items() if k!='membership'});c.update({'sha256':digest,'source':'Union of local GP sources; see per-source manifest','format':'GP JSON / 3LE','backend':'C++' if accelerated else 'Python','comparison_available':False})
    old=gp_previous_file(path)
    if old is not None and selected in cat:
        try:
            prev=load_gp(old)
            if selected in prev:
                ea,eb=gp_epoch(prev[selected][1]),gp_epoch(cat[selected][1]);gap=GP_MAX_AGE_DAYS*86400;lo=max(ea,eb)-gap;hi=min(ea,eb)+gap
                if lo<=hi and gp_signature(prev[selected][1])!=gp_signature(cat[selected][1]):
                    c['comparison_window']={'start':lo,'stop':hi,'old_epoch':ea,'new_epoch':eb,'scope':'Same-UTC published estimate difference; not covariance or measurement'};c['comparison_available']=lo<=t<=hi
        except (ValueError,OSError,ImportError):pass
    return d

def _traffic_replay(api,seal):
    # Supply only distance observable and a local kinematic field with arbitrary
    # instantaneous acceleration. No desired derivative is supplied to Atlas.
    import sympy as sp
    axes=['x','y','z','u','v','w','ax','ay','az']
    field=dict(zip(axes,['u','v','w','ax','ay','az','0','0','0']))
    inp={'coordinates':axes,'evolution':field,'observable':'x**2+y**2+z**2','axis_id':'squared_relative_range'}
    result=api.derive_typed_coordinate_evolution(inp)
    if not result['exact_identity_verified']:raise ValueError('Atlas: derivative replay failed')
    terms=[{'coefficient':str(c),'powers':{k:n for k,n in zip(axes,p) if n}} for p,c in sp.Poly(result['derivative'],*[sp.Symbol(k) for k in axes],domain=sp.QQ).terms()]
    if any(set(q['powers'])-set(axes[:6]) for q in terms):raise ValueError('Derivative not evaluable from state')
    return {'status':'PASS_TRAFFIC_KINEMATIC_REPLAY','seal':seal['status'],'input':inp,'certificate':result,'terms':terms,'scope':'Instantaneous exact squared-distance derivative, arbitrary instantaneous relative velocity; not proof of global TCA or GP accuracy'}

@lru_cache(maxsize=1)
def traffic_certificate():
    z=atlas_worker_call({'task':'traffic_replay'},90)
    if z.get('status')!='PASS_TRAFFIC_KINEMATIC_REPLAY':raise ValueError('Atlas replay failed')
    return z

def _traffic_continuous_replay(api,seal):
    """Re-discover the supplied report's cubic coordinate relations from endpoint conditions."""
    import sympy as sp
    controls=sp.symbols('b0 b1 b2 b3'); inputs=sp.symbols('p0 p1 d0 d1'); u=sp.Symbol('s')
    weights=[sp.binomial(3,i)*u**i*(1-u)**(3-i) for i in range(4)]
    poly=sum(w*b for w,b in zip(weights,controls))
    premises={'equations':[str(sp.expand(expr)) for expr in (poly.subs(u,0)-inputs[0],poly.subs(u,1)-inputs[1],sp.diff(poly,u).subs(u,0)-inputs[2],sp.diff(poly,u).subs(u,1)-inputs[3])],
              'hidden_variables':[],'observable_variables':[str(x) for x in (*controls,*inputs)],'nonzero_assumptions':[]}
    research=api.run_universal_dynamics_research(question='Find exact relations between endpoint position/derivative and cubic Bernstein coordinates',specification={'kind':'exact_symbolic_algebraic','algebraic_model':premises},research_budget=16,persist=False)
    cert=research['exact_derivation'];replay=api.verify_exact_symbolic_laws(cert)
    if not replay['verified'] or not research['exact_replay']['verified']:raise ArithmeticError('Atlas continuous replay failed')
    rel=[sp.sympify(x['relation_zero']) for x in cert['derived_relations']]
    sol=sp.solve(rel,controls,dict=True)
    if len(sol)!=1 or set(sol[0])!=set(controls):raise ArithmeticError('Atlas controls not identified')
    matrix=[[str(sp.expand(sol[0][b]).coeff(x)) for x in inputs] for b in controls]
    for b,row in zip(controls,matrix):
        if sp.expand(sol[0][b]-sum(sp.Rational(c)*x for c,x in zip(row,inputs)))!=0:raise ArithmeticError('Nonlinear control mapping')
    # Independent algebraic reconstruction of the shifted Bernstein coordinate.
    shifted=sp.symbols('e0 e1 e2 e3');value,lower=sp.symbols('p L')
    model={'equations':[str(value-poly),*[str(e-b+lower) for e,b in zip(shifted,controls)]],
           'hidden_variables':[str(x) for x in controls],'observable_variables':[str(x) for x in (value,lower,*shifted,u)],'nonzero_assumptions':[]}
    bound_research=api.run_universal_dynamics_research(question='Find exact observable relation between a cubic Bernstein coordinate and shifted control coordinates',specification={'kind':'exact_symbolic_algebraic','algebraic_model':model},research_budget=16,persist=False)
    bound_replay=api.verify_exact_symbolic_laws(bound_research['exact_derivation'])
    if not bound_replay['verified'] or not bound_research['exact_replay']['verified']:raise ArithmeticError('Atlas shifted coordinate replay failed')
    # Independent verification of the known Bernstein convex-hull identity;
    # algebraic replay alone is not a positivity certificate.
    target=value-lower-sum(w*e for w,e in zip(weights,shifted))
    rels=[sp.sympify(x['relation_zero']) for x in bound_research['exact_derivation']['derived_relations']]
    if not rels or sp.groebner(rels,value,lower,*shifted,u).reduce(sp.expand(target))[1]!=0:raise ArithmeticError('Shifted coordinate identity absent')
    return {'status':'PASS_NATIVE_CUBIC_CONTROLS','seal':seal['status'],'premises':premises,'research':research,'replay':replay,'matrix':matrix,'shifted_premises':model,'shifted_research':bound_research,'shifted_replay':bound_replay}

@lru_cache(maxsize=1)
def traffic_continuous_certificate():
    z=atlas_worker_call({'task':'traffic_continuous_replay'},90)
    if z.get('status')!='PASS_NATIVE_CUBIC_CONTROLS':raise ValueError('Atlas continuous replay failed')
    return z


def _traffic_split(points,u):
    """Exact affine subdivision of a Bernstein segment (known representation identity)."""
    rows=[points]
    while len(rows[-1])>1:
        rows.append([tuple((1-u)*a+u*b for a,b in zip(x,y)) for x,y in zip(rows[-1],rows[-1][1:])])
    return [r[0] for r in rows],[r[-1] for r in reversed(rows)]


def _traffic_controls(plan,matrix):
    from fractions import Fraction as Q
    out=[]
    for a,b in zip(plan.exact_rows,plan.exact_rows[1:]):
        dt=b[0]-a[0]
        vals=[a[1:4],b[1:4],tuple(dt*x for x in a[4:7]),tuple(dt*x for x in b[4:7])]
        pts=[tuple(sum(c*v[j] for c,v in zip(row,vals)) for j in range(3)) for row in matrix]
        out.append((a[0],b[0],pts))
    return out


def _traffic_clip(segment,lo,hi):
    a,b,p=segment
    if not a<=lo<hi<=b:raise ArithmeticError('Invalid subinterval')
    if hi<b:p,_=_traffic_split(p,(hi-a)/(b-a));b=hi
    if lo>a:_,p=_traffic_split(p,(lo-a)/(b-a))
    return p


def traffic_continuous(t,horizon,catalog,gate_km,*,node_budget=4096,progress=None):
    """Same protected-object catalog semantics; exact nominal imported Hermite model only.
    Every unproved interval is retained. Budget bounds work, not the mathematical space.
    Never treats SGP4 samples, covariance or real positions as exact cubic trajectories.
    """
    from fractions import Fraction as Q
    import time
    if not all(m.isfinite(x) for x in (t,horizon,gate_km)) or not 60<=horizon<=7*86400 or not 0<gate_km<=1e6:raise ValueError('Недопустимый интервал/порог')
    if not isinstance(node_budget,int) or isinstance(node_budget,bool) or node_budget<0:raise ValueError('Недопустимый ресурс уточнения')
    if 25544 not in catalog or any(type(p) is not TrafficPlan for _,p in catalog.values()):raise ValueError('Требуются только импортированные кубические эфемериды')
    started=time.perf_counter();cert=traffic_continuous_certificate();matrix=[[Q(x) for x in row] for row in cert['matrix']]
    start=Q(float(t));stop=start+Q(float(horizon));gate2=Q(float(gate_km))**2
    primary=_traffic_controls(catalog[25544][1],matrix);pairs=[];excluded=0;nodes=0
    def iv(a,b,**kw):return {'start_exact':str(a),'stop_exact':str(b),**kw}
    for index,(n,(name,plan)) in enumerate(catalog.items()):
        if n==25544:continue
        if progress and index%32==0:progress(index,len(catalog))
        secondary=_traffic_controls(plan,matrix);i=j=0;clear=[];pending=[];uncovered=[];cursor=start;remaining=node_budget
        while i<len(primary) and j<len(secondary):
            a,b,p=primary[i];c,d,q=secondary[j];lo=max(a,c,start);hi=min(b,d,stop)
            if lo<hi:
                if lo>cursor:uncovered.append(iv(cursor,lo,reason='NO_COMMON_COVERAGE'))
                cursor=hi
                pp=_traffic_clip(primary[i],lo,hi);qq=_traffic_clip(secondary[j],lo,hi)
                rel=[tuple(x-y for x,y in zip(r,s)) for r,s in zip(pp,qq)]
                stack=[(lo,hi,rel)]
                while stack:
                    l,h,pts=stack.pop();nodes+=1
                    gaps=[max(Q(0),min(axis),-max(axis)) for axis in zip(*pts)];lower=sum(g*g for g in gaps)
                    if lower>gate2:clear.append(iv(l,h,lower_squared_km2=str(lower)));continue
                    left,right=_traffic_split(pts,Q(1,2));mid=(l+h)/2
                    # A sampled witness proves existence, not an isolated TCA or full proximity interval.
                    witnesses=[(z,sum(v*v for v in x)) for z,x in ((l,pts[0]),(mid,left[-1]),(h,pts[-1]))]
                    hit=next(((z,v) for z,v in witnesses if v<=gate2),None)
                    if hit is not None:pending.append(iv(l,h,reason='THRESHOLD_WITNESS',witness_time_exact=str(hit[0]),witness_squared_km2=str(hit[1])));continue
                    if remaining==0:pending.append(iv(l,h,reason='RESOURCE_OPEN',lower_squared_km2=str(lower)));continue
                    remaining-=1;stack.extend([(mid,h,right),(l,mid,left)])
            if b<=d:i+=1
            if d<=b:j+=1
            if cursor>=stop:break
        if cursor<stop:uncovered.append(iv(cursor,stop,reason='NO_COMMON_COVERAGE'))
        status='CERTIFIED_EXCLUDED' if clear and not pending and not uncovered else 'RETAINED'
        excluded+=status=='CERTIFIED_EXCLUDED'
        pairs.append({'id':n,'name':name,'status':status,'excluded_intervals':clear,'candidate_intervals':pending,'uncovered_intervals':uncovered})
    return {'status':'NOMINAL_CUBIC_CONTINUOUS_SCREEN','protected':25544,'catalog_count':len(catalog),'certified_excluded':excluded,'retained':len(pairs)-excluded,'pairs':pairs,'epoch':t,'horizon_s':horizon,'gate_km':gate_km,'gate_squared_km2':str(gate2),'nodes':nodes,'node_budget_per_pair':node_budget,'seconds':time.perf_counter()-started,'atlas':{'status':cert['status'],'digest':cert['replay']['digest'],'shifted_digest':cert['shifted_replay']['digest']},'clearance':False,'scope':'Exact rational model of imported binary64 Hermite knots; all uncovered and undecided intervals retained; no SGP4 approximation, physical uncertainty or TCA completeness certificate'}


def traffic_ephemerides(obj,gate_km,*,node_budget=4096,progress=None):
    """Offline import in the existing traffic route, no external GP required."""
    import hashlib,json
    if not isinstance(obj,dict) or obj.get('frame')!='TEME' or obj.get('units')!='km,km/s' or obj.get('protected')!=25544:raise ValueError('Контракт каталога эфемерид TEME')
    rows=obj.get('ephemerides');cat={}
    if not isinstance(rows,list) or len(rows)<2:raise ValueError('Требуется не менее двух эфемерид')
    for row in rows:
        n=row.get('id');name=row.get('name')
        if not isinstance(n,int) or isinstance(n,bool) or n<=0 or n in cat or not isinstance(name,str) or not name.strip():raise ValueError('Некорректный/повторный NORAD ID или имя')
        cat[n]=(name,TrafficPlan({'frame':'TEME','units':'km,km/s','protected':25544,'samples':row['samples']}))
    if 25544 not in cat:raise ValueError('Не найдена опорная эфемерида МКС')
    t,end=cat[25544][1].traffic_window
    z=traffic_continuous(t,end-t,cat,gate_km,node_budget=node_budget,progress=progress)
    z['sha256']=hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return z


def _traffic_sample(sat,ts):
    import numpy as np
    # Arrays use the same SGP4 implementation and time split as gp_propagate.
    if hasattr(sat,'sgp4_array'):
        j=2440587.5+np.floor(ts/86400);f=np.remainder(ts,86400)/86400
        with GP_PROPAGATION_LOCK:err,r,v=sat.sgp4_array(j,f)
        good=(err==0)&np.isfinite(r).all(axis=1)&np.isfinite(v).all(axis=1)
        return r,v,good
    r=np.zeros((len(ts),3));v=r.copy();good=np.ones(len(ts),dtype=bool)
    for i,t in enumerate(ts):
        try:r[i],v[i]=gp_propagate(sat,float(t),check_age=False)
        except ValueError:good[i]=False
    return r,v,good

def traffic_geometry(a,b,c,d,derivative):
    """Nominal simultaneous TEME states, not covariance or a probability.
    RTN components of inertial relative vectors, not rotating-frame velocity.
    Encounter basis is deterministic, orthogonal to relative velocity.
    """
    dr=sub(c,a);dv=sub(d,b);speed=norm(dv);distance=norm(dr)
    rt=None;plane=None
    angular=cross(a,b)
    if norm(a)>0 and norm(angular)>1e-12:
        radial=unit(a);normal=unit(angular);along=cross(normal,radial);basis=[radial,along,normal]
        rt={'position_km':[dot(dr,e) for e in basis],'velocity_km_s':[dot(dv,e) for e in basis]}
    if speed>1e-9:
        normal=unit(dv);seed=min(([1.,0.,0.],[0.,1.,0.],[0.,0.,1.]),key=lambda e:abs(dot(normal,e)))
        x=unit(cross(seed,normal));y=cross(normal,x)
        plane={'position_km':[dot(dr,x),dot(dr,y)],'longitudinal_km':dot(dr,normal),'basis_teme':[x,y,normal]}
    return {'frame':'TEME','relative_position_km':dr,'relative_velocity_km_s':dv,'range_rate_km_s':derivative/(2*distance) if distance>0 else None,'squared_range_rate_km2_s':derivative,'rtn':rt,'plane':plane,'scope':'Nominal simultaneous vectors only; no covariance, HBR, probability or global-minimum certificate'}

def traffic_screen(t,horizon=86400,catalog=None,gate_km=10.,step=60.,*,require_full=False,use_atlas=True,progress=None,planned_primary=None):
    """One protected ISS against every available object. All valid intervals
    sampled; all bracketed stationary minima refined. No proven bound on missed
    between-sample extrema; GP uncertainty/coverage never represented as safety."""
    import time,numpy as np
    if not all(m.isfinite(x) for x in (t,horizon,gate_km,step)) or not 60<=horizon<=7*86400 or not 0<gate_km<=1e6 or not 1<=step<=120:raise ValueError('Недопустимый горизонт, шаг или геометрический порог')
    started=time.perf_counter();cat=load_gp() if catalog is None else catalog;primary=planned_primary if planned_primary is not None else cat[25544][1];gp_propagate(primary,t,check_age=planned_primary is None)
    atlas=None;atlas_error=None
    if use_atlas:
        try:atlas=traffic_certificate()
        except Exception as e:atlas_error=str(e)
    terms=atlas['terms'] if atlas else None
    if terms:
        from fractions import Fraction
        axes=('x','y','z','u','v','w');compiled=[(float(Fraction(term['coefficient'])),[(axes.index(k),n) for k,n in term['powers'].items()]) for term in terms]
        def slope(r,v):
            a=np.concatenate((r,v),axis=-1);return sum(c * np.prod([a[...,k]**n for k,n in ps],axis=0) if ps else c for c,ps in compiled)
        def slope_scalar(r,v):
            a=r+v;return m.fsum(c*m.prod(a[k]**n for k,n in ps) for c,ps in compiled)
    else:
        def slope(r,v):return 2*np.sum(r*v,axis=-1)
        def slope_scalar(r,v):return 2*dot(r,v)
    stop=t+horizon;age=GP_MAX_AGE_DAYS*86400;primary_stop=min(stop,primary.traffic_window[1] if planned_primary is not None else gp_epoch(primary)+age)
    # Reuse a single primary grid for every pair; each pair appends its exact
    # coverage endpoints when not on the common grid.
    if primary_stop<=t:raise ValueError('Нет допустимого интервала защищаемого аппарата')
    base_ts=np.arange(t,primary_stop,step,dtype=float);base_ts=np.unique(np.append(base_ts,primary_stop));pr,pv,pg=_traffic_sample(primary,base_ts)
    events=[];clusters=[];excluded=[];partial=[];full=0;sample_count=0;refined=0;checked=0;coincident=[]
    primary_sig=gp_signature(primary)
    for j,(n,(name,sat)) in enumerate(cat.items()):
        if n==25544:continue
        if progress and j%32==0:progress(j,len(cat))
        if primary_sig is not None and primary_sig==gp_signature(sat):coincident.append(n);continue
        lo=max(t,gp_epoch(sat)-age);hi=min(primary_stop,gp_epoch(sat)+age)
        if hi<=lo or require_full and (lo>t+1e-5 or hi<stop-1e-5):excluded.append({'id':n,'reason':'Нет полного допустимого интервала GP' if require_full else 'Нет общей допустимой эпохи'});continue
        mask=(base_ts>=lo)&(base_ts<=hi);ts=base_ts[mask];r0=pr[mask];v0=pv[mask];g0=pg[mask]
        extras=[x for x in (lo,hi) if not len(ts) or np.min(np.abs(ts-x))>1e-6]
        if extras:
            et=np.array(extras);er,ev,eg=_traffic_sample(primary,et);ts=np.concatenate((ts,et));order=np.argsort(ts);ts=ts[order];r0=np.concatenate((r0,er))[order];v0=np.concatenate((v0,ev))[order];g0=np.concatenate((g0,eg))[order]
        r1,v1,g1=_traffic_sample(sat,ts);good=g0&g1;dr=r1-r0;dv=v1-v0;ds=np.linalg.norm(dr,axis=1);ds[~good]=np.inf;grad=slope(dr,dv);sample_count+=len(ts)
        if not good.any():excluded.append({'id':n,'reason':'SGP4 недоступен на интервале'});continue
        checked+=1
        if lo>t+1e-5 or hi<stop-1e-5 or not good.all():partial.append({'id':n,'start':lo,'stop':hi,'invalid_samples':int((~good).sum())})
        else:full+=1
        pair_full=lo<=t+1e-5 and hi>=stop-1e-5 and bool(good.all())
        refinement_failed=False
        # All sign-change intervals, plus sampled local minima (including
        # stationary plateaus). No distance-based exclusion before refinement.
        idx=np.flatnonzero(good[:-1]&good[1:]&(grad[:-1]<0)&(grad[1:]>=0));brackets={(int(i),int(i+1)) for i in idx}
        local=np.flatnonzero(good[1:-1]&(ds[1:-1]<=ds[:-2])&(ds[1:-1]<=ds[2:])&((ds[1:-1]<ds[:-2])|(ds[1:-1]<ds[2:])))+1
        for i in local:
            if good[i-1] and good[i+1] and not ((int(i-1),int(i)) in brackets or (int(i),int(i+1)) in brackets):brackets.add((int(i-1),int(i+1)))
        # Valid segment boundaries and every sampled minimum are candidates.
        candidates=[(float(ds[i]),float(ts[i])) for i in np.flatnonzero(good & (~np.r_[False,good[:-1]] | ~np.r_[good[1:],False]))]
        candidates.extend((float(ds[i]),float(ts[i])) for i in local)
        def evaluate(z):
            a,b=gp_propagate(primary,z,False);c,d=gp_propagate(sat,z,False);r=sub(c,a);v=sub(d,b);return norm(r),slope_scalar(r,v),a,c,norm(v)
        for i,k in sorted(brackets):
            l,h=float(ts[i]),float(ts[k]);refined+=1
            try:
                # Refine stationary bracket with certified derivative when
                # available; otherwise identical kinematic numerical derivative.
                if grad[i]<=0<=grad[k]:
                    for _ in range(22):
                        mid=(l+h)/2
                        if evaluate(mid)[1]<0:l=mid
                        else:h=mid
                else:
                    for _ in range(22):
                        x=l+(h-l)/3;y=h-(h-l)/3
                        if evaluate(x)[0]<=evaluate(y)[0]:h=y
                        else:l=x
                z=(l+h)/2;candidates.append((evaluate(z)[0],z))
            except ValueError:
                refinement_failed=True
        # Flat/degenerate pairs still have valid endpoint distances.
        candidates.sort(key=lambda x:x[0]);kept=[];pair_events=[]
        for distance,z in candidates:
            if distance>gate_km or any(abs(z-old)<max(step/2,1) for old in kept):continue
            try:
                distance,derivative,a,c,speed=evaluate(z)
                _,b=gp_propagate(primary,z,False);_,d=gp_propagate(sat,z,False)
                geometry=traffic_geometry(a,b,c,d,derivative)
                if distance>gate_km+1e-8:continue
                lon,lat,_=geodetic(to_fixed(a,z));olon,olat,_=geodetic(to_fixed(c,z));kept.append(z)
                pair_events.append({'id':n,'name':name,'tca':z,'distance_km':distance,'relative_speed_km_s':speed,'lon':lon,'lat':lat,'object_lon':olon,'object_lat':olat,'probability':None,'geometry':geometry,'kind':'NOMINAL_GEOMETRY','boundary':abs(z-lo)<1e-5 or abs(z-hi)<1e-5})
            except ValueError:refinement_failed=True
        if refinement_failed:
            existing=next((x for x in partial if x['id']==n),None)
            if existing is None:partial.append({'id':n,'start':lo,'stop':hi,'invalid_samples':0,'refinement_failed':True})
            else:existing['refinement_failed']=True
            if pair_full:full-=1
        events.extend(pair_events)
        # Presentation grouping only: successive below-gate samples are a
        # sampled proximity interval, not a proof of continuous closeness.
        # Preserve every refined candidate in events for export and replay.
        inside=good&(ds<=gate_km);beg=np.flatnonzero(inside&~np.r_[False,inside[:-1]]);end=np.flatnonzero(inside&~np.r_[inside[1:],False]);groups={}
        for e in pair_events:
            j=int(np.searchsorted(ts[beg],e['tca'],side='right')-1)
            if j>=0 and e['tca']<=ts[end[j]]+1e-5:key=('sampled',j);a,b=float(ts[beg[j]]),float(ts[end[j]])
            else:key=('isolated',e['tca']);a=b=e['tca']
            if key not in groups:groups[key]={**e,'sampled_start':a,'sampled_stop':b,'minima_count':1}
            else:
                c=groups[key];count=c['minima_count']+1
                if (e['distance_km'],e['tca'])<(c['distance_km'],c['tca']):groups[key]={**e,'sampled_start':a,'sampled_stop':b,'minima_count':count}
                else:c['minima_count']=count
        clusters.extend(groups.values())
    events.sort(key=lambda e:(e['tca'],e['distance_km'],e['id']));clusters.sort(key=lambda e:(e['sampled_start'],e['distance_km'],e['id']))
    return {'epoch':t,'horizon_s':horizon,'primary_stop':primary_stop,'protected':25544,'catalog_count':len(cat),'checked':checked,'full':full,'partial':partial,'excluded':excluded,'coincident':coincident,'coverage':{'independent_pairs':len(cat)-1-len(coincident),'full_sampled_pairs':full,'partial_pairs':len(partial),'unavailable_pairs':len(excluded),'coincident_records':len(coincident),'complete_sampled_horizon':len(cat)-1-len(coincident)>0 and full==len(cat)-1-len(coincident),'continuous_no_miss_certified':False},'events':events,'clusters':clusters,'gate_km':gate_km,'sample_step_s':step,'sample_count':sample_count,'refined_brackets':refined,'seconds':time.perf_counter()-started,'atlas':{'status':atlas['status'],'digest':atlas['certificate']['digest']} if atlas else {'status':'NOT_REPLAYED','detail':atlas_error},'scope':('Imported TEME plan vs SGP4; Hermite interpolation; ' if planned_primary is not None else 'Nominal sampled SGP4 geometry in TEME; ')+'no global-minimum or no-miss certificate, no Pc, no safety clearance; horizon clipped to each GP epoch policy'}



def traffic_import(rows):
    """Explicit local OMM import, not an authenticated provider claim."""
    import json,hashlib,os
    if isinstance(rows,dict) and set(rows)=={"rso_csv"}:
        import csv,io
        rows=list(csv.DictReader(io.StringIO(rows["rso_csv"].lstrip("\ufeff"))))
    cat=parse_gp(rows,require_iss=False)
    raw=json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode();path=ROOT/'data'/TRAFFIC_FILES['imported']
    manifest=ROOT/'data/download_manifest.json';items=json.loads(manifest.read_text()) if manifest.exists() else {}
    rec={'source':'OPERATOR_IMPORTED_OMM_UNVERIFIED','sha256':hashlib.sha256(raw).hexdigest(),'retrieved_utc':datetime.now(timezone.utc).isoformat(),'count':len(cat),'path':str(path.relative_to(ROOT))}
    tmp=path.with_suffix('.json.part');tmp.write_bytes(raw);os.replace(tmp,path);items['imported']=rec
    tmp=manifest.with_suffix('.json.part');tmp.write_text(json.dumps(items,ensure_ascii=False,indent=2));os.replace(tmp,manifest)
    return rec

class TrafficPlan:
    """Operator-supplied TEME trajectory; no propagation outside its knots.
    Hermite interpolation uses provided positions and velocities. This does not
    prove the path is dynamically achievable or provide a maneuver command."""
    def __init__(self,obj):
        import numpy as np
        from scipy.interpolate import CubicHermiteSpline
        if not isinstance(obj,dict) or obj.get('frame')!='TEME' or obj.get('units')!='km,km/s' or obj.get('protected')!=25544:raise ValueError('Требуется план МКС TEME, units km,km/s')
        rows=obj['samples'];a=np.asarray(rows,dtype=float)
        if a.ndim!=2 or a.shape[1]!=7 or not 2<=len(a)<=100000 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0) or np.any(np.diff(a[:,0])>120) or np.any(np.linalg.norm(a[:,1:4],axis=1)<R) or a[-1,0]-a[0,0]>7*86400:raise ValueError('План: отсчёты [UTC Unix,rx,ry,rz,vx,vy,vz], шаг <=120 с, срок <=7 суток')
        from fractions import Fraction as Q
        self.exact_rows=tuple(tuple(Q(float(x)) for x in row) for row in a)
        self.traffic_window=(float(a[0,0]),float(a[-1,0]));self.interp=CubicHermiteSpline(a[:,0]-a[0,0],a[:,1:4],a[:,4:7],extrapolate=False)
        self.jdsatepoch=2440587.5+m.floor(a[0,0]/86400);self.jdsatepochF=(a[0,0]%86400)/86400
    def sgp4(self,jd,fr):
        import numpy as np
        t=((jd-2440587.5)+fr)*86400;z=t-self.traffic_window[0];duration=self.traffic_window[1]-self.traffic_window[0]
        if z< -1e-5 or z>duration+1e-5:return 1,[0]*3,[0]*3
        z=max(0.,min(duration,z));return 0,self.interp(z).tolist(),self.interp(z,1).tolist()
    def sgp4_array(self,jd,fr):
        import numpy as np
        z=((jd-2440587.5)+fr)*86400-self.traffic_window[0];duration=self.traffic_window[1]-self.traffic_window[0];valid=(z>=-1e-5)&(z<=duration+1e-5);z=np.clip(z,0,duration)
        return (~valid).astype(int),self.interp(z),self.interp(z,1)

def traffic_plan_review(obj,catalog=None,gate_km=10.,step=60.,progress=None):
    import hashlib,json
    plan=TrafficPlan(obj);t,end=plan.traffic_window;cat=load_gp() if catalog is None else catalog
    baseline=traffic_screen(t,end-t,catalog=cat,gate_km=gate_km,step=step,progress=progress)
    revised=traffic_screen(t,end-t,catalog=cat,gate_km=gate_km,step=step,planned_primary=plan,progress=progress)
    return {'status':'GEOMETRIC_PLAN_REVIEW_ONLY','plan_sha256':hashlib.sha256(json.dumps(obj,sort_keys=True,allow_nan=False).encode()).hexdigest(),'baseline':baseline,'revised':revised,'pc':None,'clearance':False,'scope':'Same loaded catalog, supplied TEME trajectory with Hermite interpolation; not optimized or verified dynamically; no collision probability or flight clearance'}

def _traffic_rank(api,seal,req):
    from fractions import Fraction as Q
    costs=[Q(x) for x in req['costs']];n=len(costs)
    spec={'kind':'rational_linear_program','variables':['option_'+str(i) for i in range(n)],'objective':[str(x) for x in costs],'equalities':[[1]*n],'rhs':[1]}
    cert=api.derive_exact_nonnegative_optimization(spec);replay=api.verify_exact_nonnegative_optimization(cert)
    if cert['status']!='EXACT_OPTIMUM' or not replay['verified']:raise ValueError('Atlas: finite plan comparison replay failed')
    selected=[i for i,x in enumerate(cert['native_result']['certificate']['primal']) if Q(x)>0]
    return {'status':'PASS_FINITE_GEOMETRY_RANK','certificate':cert,'replay':replay,'support':selected,'costs':[str(x) for x in costs],'seal':seal['status']}

def traffic_rank(costs):
    z=atlas_worker_call({'task':'traffic_rank','costs':costs},90)
    if z.get('status')!='PASS_FINITE_GEOMETRY_RANK':raise ValueError('Atlas comparison failed')
    return z

def traffic_plan_set(obj,catalog=None,gate_km=10.,step=60.,progress=None):
    """Compare a finite set of supplied trajectories on exactly one catalog.
    Cost is explicitly the observed count of grouped geometric candidates,
    never collision risk. No selection if any run has incomplete coverage.
    """
    import hashlib,json
    plans=obj['plans']
    if not isinstance(plans,list) or len(plans)<2:raise ValueError('Требуется не менее двух альтернатив')
    parsed=[TrafficPlan(z) for z in plans];t,end=parsed[0].traffic_window
    if any(p.traffic_window!=(t,end) for p in parsed):raise ValueError('Все альтернативы должны иметь одинаковые эпохи')
    cat=load_gp() if catalog is None else catalog;n=len(cat);total=(len(plans)+1)*n
    def scan(i,plan=None):
        return traffic_screen(t,end-t,catalog=cat,gate_km=gate_km,step=step,planned_primary=plan,progress=(lambda done,_:progress(i*n+done,total)) if progress else None)
    baseline=scan(0);alternatives=[]
    for i,(raw,plan) in enumerate(zip(plans,parsed),1):
        result=scan(i,plan);alternatives.append({'index':i,'plan_sha256':hashlib.sha256(json.dumps(raw,sort_keys=True,allow_nan=False).encode()).hexdigest(),'result':result})
    runs=[baseline]+[x['result'] for x in alternatives]
    complete=all(z['full']==len(cat)-1 and not (z['partial'] or z['excluded'] or z['coincident']) and z['atlas']['status']=='PASS_TRAFFIC_KINEMATIC_REPLAY' for z in runs)
    ranking=None;reason=None
    if complete and len(cat)>1:
        try:ranking=traffic_rank([str(len(x['result']['clusters'])) for x in alternatives])
        except Exception as e:reason='Atlas: '+str(e)
    else:reason='Неполное покрытие, совпадающие элементы или отсутствующий replay: сравнение не ранжируется'
    return {'status':'FINITE_GEOMETRY_COMPARISON_ONLY','baseline':baseline,'alternatives':alternatives,'ranking':ranking,'ranking_unavailable':reason,'clearance':False,'pc':None,'scope':'Exact optimization of frozen counts of sampled proximity groups only; not a risk ranking, not proof of no missed events, not a maneuver recommendation or flight clearance'}

def environment_parse(k,raw):
    import json
    d=json.loads(raw)
    def finite(x):
        z=float(x)
        if not m.isfinite(z):raise ValueError('Nonfinite environment observation')
        return z
    def stamp(v):
        dt=datetime.fromisoformat(str(v).replace('Z','+00:00'));return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()
    if k=='kp':
        if not isinstance(d,list) or not d:raise ValueError('Kp list required')
        valid=[{'epoch':stamp(x['time_tag']),'kp':finite(x['kp_index'])} for x in d if x.get('kp_index') is not None and 0<=float(x['kp_index'])<=9]
        if not valid:raise ValueError('No valid Kp')
        return max(valid,key=lambda x:x['epoch'])
    if k=='protons':
        if not isinstance(d,list) or not d:raise ValueError('GOES proton list required')
        valid=[{'epoch':stamp(x['time_tag']),'flux':finite(x['flux']),'energy':str(x['energy']),'satellite':str(x.get('satellite','unknown'))} for x in d if x.get('energy') in ('>=10 MeV','>= 10 MeV','>10 MeV') and x.get('flux') is not None and float(x['flux'])>=0]
        if not valid:raise ValueError('No valid >=10 MeV observations')
        return max(valid,key=lambda x:x['epoch'])
    if k=='neo':
        fields=d['fields'];rows=d.get('data',[]);result=[]
        if not {'des','cd','dist','dist_min','dist_max','v_rel'}<=set(fields):raise ValueError('JPL CAD fields absent')
        for row in rows:
            x=dict(zip(fields,row));result.append({'designation':str(x['des']),'date_tdb':str(x['cd']),'distance_au':finite(x['dist']),'min_au':finite(x['dist_min']),'max_au':finite(x['dist_max']),'v_km_s':finite(x['v_rel'])})
        return {'count':len(result),'events':result,'version':d.get('signature',{}).get('version'),'scope':'Earth close approaches, not spacecraft conjunctions, calendar TDB'}
    raise ValueError('Unknown environment source')

def _launch_coord(value,limit):
    try:
        v=float(value)
        return v if m.isfinite(v) and abs(v)<=limit else None
    except (ValueError,TypeError):return None

def launch_schedule_parse(raw):
    """LL2 schedule metadata, not trajectory or flight telemetry."""
    import json
    from datetime import datetime
    z=json.loads(raw);rows=z.get('results')
    if not isinstance(rows,list):raise ValueError('LL2: missing results')
    out=[];seen=set()
    for r in rows:
        ident=str(r['id']);name=str(r['name']);stamp=datetime.fromisoformat(r['net'].replace('Z','+00:00'))
        if stamp.tzinfo is None:raise ValueError('LL2: UTC required')
        status=r.get('status') or {};pad=r.get('pad') or {};net=stamp.timestamp()
        if ident in seen:continue
        seen.add(ident);out.append({'id':ident,'name':name,'net':net,'status_id':int(status.get('id') or 0),'status':str(status.get('name') or 'Unknown'),'pad':str(pad.get('name') or 'Unknown'),'last_updated':r.get('last_updated'),'net_precision':r.get('net_precision'),'provider':str((r.get('launch_service_provider') or {}).get('name') or ''),'orbit':str(((r.get('mission') or {}).get('orbit') or {}).get('name') or ''),'lat':_launch_coord(pad.get('latitude'),90),'lon':_launch_coord(pad.get('longitude'),180)})
    return sorted(out,key=lambda r:r['net'])

def traffic_launches():
    import json,hashlib
    f=ROOT/'data/download_manifest.json';manifest=json.loads(f.read_text()) if f.exists() else {};events={};feeds={}
    for key in ('launches','launches_previous','launches_flight'):
        p=ROOT/'data'/f'{key}.json';m=manifest.get(key,{})
        if not p.exists():feeds[key]={'status':'UNAVAILABLE','count':0};continue
        try:
            raw=p.read_bytes();verified=m.get('sha256')==hashlib.sha256(raw).hexdigest();retrieved=m.get('retrieved_utc') if verified else None;rows=launch_schedule_parse(raw);payload=json.loads(raw)
            feeds[key]={'status':'CACHED' if verified else 'LOCAL_UNVERIFIED','count':len(rows),'retrieved':retrieved,'available_in_feed':payload.get('count'),'more_pages':bool(payload.get('next'))}
            for z in rows:
                z.update({'feed':key,'retrieved':retrieved});old=events.get(z['id'])
                if old is None or (z.get('last_updated') or '',retrieved or '')>(old.get('last_updated') or '',old.get('retrieved') or ''):events[z['id']]=z
        except Exception as e:feeds[key]={'status':'INVALID','count':0,'detail':str(e)}
    return {'events':sorted(events.values(),key=lambda z:z['net']),'feeds':feeds,'retrieved':manifest.get('launches',{}).get('retrieved_utc') if feeds.get('launches',{}).get('status')=='CACHED' else None,'status':'PARTIAL' if any(z['status']!='CACHED' for z in feeds.values()) else 'CACHED','source':'Launch Library 2; bounded recent/upcoming/in-flight pages; not telemetry'}

def traffic_environment():
    import json,time,hashlib
    data={};mf=ROOT/'data/download_manifest.json';manifest=json.loads(mf.read_text()) if mf.exists() else {}
    for key,name,ttl in [('kp','noaa_kp.json',1800),('protons','noaa_protons.json',1800),('neo','jpl_neo.json',86400*2)]:
        try:
            raw=(ROOT/'data'/name).read_bytes();r=manifest.get(key,{})
            if r.get('sha256')!=hashlib.sha256(raw).hexdigest():raise ValueError('Unverified file/manifest')
            z=environment_parse(key,raw);epoch=z.get('epoch',datetime.fromisoformat(r['retrieved_utc']).timestamp());age=time.time()-epoch
            data[key]={'status':'AVAILABLE' if -300<=age<=ttl else 'STALE','age_s':age,'data':z,'source':r['source'],'retrieved':r['retrieved_utc']}
        except Exception as e:data[key]={'status':'UNAVAILABLE','detail':str(e)}
    data['meteoroids']={'status':'UNAVAILABLE','source':'NASA MEM / ORDEM','detail':'Требуются модельные потоки для данной траектории и конструкция защиты; индивидуальные метеороиды не каталогизируются'}
    data['dose']={'status':'UNAVAILABLE','detail':'Поток GOES не является дозой экипажа; нужны модель переноса и защита'}
    return data



def traffic_pc_linear(req):
    """Finite-window 3D straight-line event, combined 6D Gaussian at t=0.
    Exact minimum per sample; statistical Clopper-Pearson interval only.
    Not Hall curvilinear Pc3D, no real risk/flight qualification."""
    import numpy as np
    from scipy.stats import beta
    from fractions import Fraction
    ids=req['ids'];t=float(req['epoch']);w=req['window_s'];r=float(req['hbr_m']);n=int(req.get('samples',100000));seed=int(req.get('seed',73));mu=np.asarray(req['relative_state_m'],dtype=float);C=np.asarray(req['covariance_si'],dtype=float)
    if req.get('frame') not in ('GCRF','EME2000','TEME') or not isinstance(ids,list) or len(ids)!=2 or len(set(ids))!=2 or 25544 not in ids or any(type(i)!=int or i<=0 for i in ids) or not m.isfinite(t) or not 0<r<=1000 or not 1000<=n<=1000000 or not 0<=seed<2**32 or mu.shape!=(6,) or C.shape!=(6,6) or not np.isfinite(mu).all() or not np.isfinite(C).all() or not np.allclose(C,C.T,rtol=1e-12,atol=1e-12):raise ValueError('Pc linear: требуется общий 6D SI вектор и ковариация')
    if not isinstance(w,list) or len(w)!=2 or not all(m.isfinite(float(x)) for x in w) or not -300<=float(w[0])<float(w[1])<=300:raise ValueError('Линейное окно относительно эпохи: [-300,+300] с')
    lo,hi=map(float,w);vals,vec=np.linalg.eigh((C+C.T)/2)
    if vals[0]<0:raise ValueError('Ковариация не PSD; автоматическое исправление запрещено')
    cert=traffic_certificate();axes=('x','y','z','u','v','w');terms=[(float(Fraction(term['coefficient'])),[(axes.index(k),power) for k,power in term['powers'].items()]) for term in cert['terms']]
    def slope(a,b):
        x=np.concatenate((a,b),axis=-1);return sum(c*np.prod([x[...,i]**p for i,p in ps],axis=0) if ps else c for c,ps in terms)
    rng=np.random.default_rng(seed);hits=0
    for start in range(0,n,20000):
        draw=mu+rng.standard_normal((min(n-start,20000),6))@(vec*np.sqrt(vals)).T;a,b=draw[:,:3],draw[:,3:];g=slope(a,b);den=slope(b,b);tau=np.full(len(draw),lo);np.divide(-g,den,out=tau,where=den>0);tau=np.clip(tau,lo,hi);q=a+b*tau[:,None];hits+=int((np.sum(q*q,axis=1)<=r*r).sum())
    interval=[0. if hits==0 else float(beta.ppf(.025,hits,n-hits+1)),1. if hits==n else float(beta.ppf(.975,hits+1,n-hits))]
    return {'status':'CONDITIONAL_LINEAR_3D_MC','ids':ids,'epoch':t,'window_s':[lo,hi],'hbr_m':r,'samples':n,'hits':hits,'pc_linear':hits/n,'ci95':interval,'seed':seed,'atlas_digest':cert['certificate']['digest'],'scope':'Linear relative motion, combined Gaussian 6D, exact continuous min of each straight line; CI is Monte Carlo sampling only; NOT curvilinear Pc3D Hall or operational risk'}


if __name__=='__main__':
    import sys,json
    if len(sys.argv)==3 and sys.argv[1]=='--atlas-worker':
        import os
        state_root=Path(os.environ.get('PHI_STATE_DIR') or (Path(os.environ.get('XDG_STATE_HOME') or Path.home()/'.local/state')/'phi-compiler')).expanduser().resolve()
        state_root.mkdir(parents=True,exist_ok=True)
        os.environ['PHI_STATE_DIR']=str(state_root)
        with runtime_lease(state_root,'Atlas / научная память RSO'):
            print(json.dumps(_atlas_worker(sys.argv[2]),ensure_ascii=False,allow_nan=False))
