"""Explicit, optional scientific downloads. No fabricated fallbacks.
Downloads only public source URLs selected in TASK.md. Run from a networked machine.
"""
from pathlib import Path
import argparse,urllib.request,hashlib,json,struct,os,gzip,time
from urllib.parse import urlsplit
from urllib.error import HTTPError,URLError
ROOT=Path(__file__).resolve().parent
SOURCES={
 'stars':('https://raw.githubusercontent.com/astronexus/HYG-Database/main/hyg/CURRENT/hygdata_v41.csv','data/hyg_v41.csv','stars'),
 'milkyway':('https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/milkyway_2020_4k_gal_print.jpg','web/assets/milkyway.jpg','milkyway'),
 'earth':('https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-base/december/world.200412.3x21600x10800.jpg','data/earth_21600.jpg','earth'),
 'moon':('https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/lroc_color_poles_4k.tif','data/moon_lroc_4k.tif','moon'),
 'spk':('https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp','data/de440s.bsp','spk'),
 'lsk':('https://naif.jpl.nasa.gov/pub/naif/generic_kernels/lsk/naif0012.tls','data/naif0012.tls','lsk'),
 'pck':('https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/pck00011.tpc','data/pck00011.tpc','pck'),
 'cloud':('https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/bluemarble/images/cloud_combined_2048.jpg','web/assets/cloud.jpg','cloud'),
 'night':('https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144898/BlackMarble_2016_01deg.jpg','web/assets/night.jpg','night'),
 'stations':('https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=json','data/stations.json','gp'),
 'nasa_oem':('https://nasa-public-data.s3.amazonaws.com/iss-coords/current/ISS_OEM/ISS.OEM_J2K_EPH.txt','data/iss_nasa.oem','oem'),
 'soniks':('https://sonik.space/satellites/25544/','data/soniks_iss.tle','soniks'),
 'weather':('https://celestrak.org/spacedata/SW-Last5Years.csv','data/space_weather.csv','weather'),
 'tle':('https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE','data/iss.tle','tle'),
}
# GP CSV preferred by CelesTrak. Complete authorised catalogs may be imported
# separately as OMM JSON; the public groups are not a complete debris catalog.
for key,group in {'active':'active','starlink':'starlink','oneweb':'oneweb','debris_fengyun':'fengyun-1c-debris','debris_iridium':'iridium-33-debris','debris_cosmos':'cosmos-2251-debris','recent':'last-30-days','analyst':'analyst'}.items():
    SOURCES[key]=(f'https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=csv',f'data/gp_{key}.csv','gp_group')
SOURCES['geo_plus']=('https://celestrak.org/NORAD/elements/gp.php?SPECIAL=GPZ-PLUS&FORMAT=csv','data/gp_geo_plus.csv','gp_group')
SOURCES.update({
    'launches':('https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=50&ordering=net','data/launches.json','launches'),
    'launches_previous':('https://ll.thespacedevs.com/2.3.0/launches/previous/?limit=50&ordering=-net','data/launches_previous.json','launches'),
    'launches_flight':('https://ll.thespacedevs.com/2.3.0/launches/?status=6&limit=50','data/launches_flight.json','launches'),
    'satcat':('https://celestrak.org/pub/satcat.csv','data/satcat.csv','satcat'),
    'kp':('https://services.swpc.noaa.gov/json/planetary_k_index_1m.json','data/noaa_kp.json','environment'),
    'protons':('https://services.swpc.noaa.gov/json/goes/primary/integral-protons-7-day.json','data/noaa_protons.json','environment'),
    'neo':('https://ssd-api.jpl.nasa.gov/cad.api?date-min=now&date-max=%2B30&dist-max=0.05&body=Earth','data/jpl_neo.json','environment')})

def sky_catalog_rows(path):
    import csv,math
    rows=[];seen=set();count=0
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not {'id','ra','dec','mag'}.issubset(reader.fieldnames or []):raise ValueError('Invalid HYG columns')
        for row in reader:
            count+=1
            if row['id']=='0':continue # Sun
            ra,dec,mag=(float(row[k]) for k in ('ra','dec','mag'))
            if not all(map(math.isfinite,(ra,dec,mag))) or not (0<=ra<24 and -90<=dec<=90) or row['id'] in seen:raise ValueError('Invalid/duplicate HYG row')
            seen.add(row['id'])
            if -3<=mag<=6.5:rows.append([ra,dec,mag])
    if count<100000 or len(rows)<5000:raise ValueError('Incomplete HYG v4.1 catalogue')
    return rows

def valid_tle(rows):
    if len(rows)<2:raise ValueError('TLE missing lines')
    rows=rows[-2:]
    for i,line in enumerate(rows,1):
        if len(line)!=69 or not line.startswith(f'{i} 25544') or not line[-1].isdigit():raise ValueError('Not valid NORAD 25544 TLE')
        if (sum(int(c) if c.isdigit() else 1 if c=='-' else 0 for c in line[:-1])%10)!=int(line[-1]):raise ValueError('TLE checksum')
    return rows
def download(k):
    # Serialize CLI and HTTP writers on macOS/Linux. Never persist a request log.
    try:import fcntl
    except ImportError:return _download(k)
    lock=ROOT/'data'/'.download.lock';lock.parent.mkdir(exist_ok=True)
    with lock.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        return _download(k)

def source_period(k):
    return {'stations':7200,'tle':7200,'weather':10800,'soniks':7200,'nasa_oem':10800,'kp':600,'protons':600,'neo':86400,'launches':900,'launches_previous':900,'launches_flight':900,'satcat':43200}.get(k,7200 if SOURCES[k][2]=='gp_group' else None)

# Provider-level backoff survives restarts, using existing acquisition manifest.
# No automatic retries or redirects for CelesTrak (usage policy 2026-11-16).
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def provider_next_attempt(url,manifest):
    host=urlsplit(url).netloc
    return float(manifest.get('_provider_state',{}).get(host,{}).get('not_before',0))

def provider_failure(url,exc):
    return isinstance(exc,(URLError,TimeoutError,ConnectionError)) and (urlsplit(url).netloc=='celestrak.org' or not isinstance(exc,HTTPError) or exc.code in (403,429) or exc.code>=500)

def _download(k):
    # CelesTrak usage policy: GP 2 h, space weather 3 h; preserve last attempt across restarts.
    # This is rate-control state only, not a persistent event log.
    from datetime import datetime,timezone
    url,rel,kind=SOURCES[k];host=urlsplit(url).netloc
    f=ROOT/'data/download_manifest.json';items=json.loads(f.read_text()) if f.exists() else {}
    until=provider_next_attempt(url,items)
    if time.time()<until:raise ValueError(f'Пауза поставщика: повтор через {max(1,int(until-time.time()))} с; локальные данные сохранены')
    period=source_period(k)
    if period:
        f=ROOT/'data'/'download_manifest.json';items=json.loads(f.read_text()) if f.exists() else {}
        r=items.get(k,{})
        if r.get('last_attempt_utc'):
            elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(r['last_attempt_utc'])).total_seconds()
            if elapsed<period:raise ValueError(f'Пауза источника: повтор через {max(1,int(period-elapsed))} с; локальные данные сохранены')
        attempt_utc=datetime.now(timezone.utc).isoformat();r['last_attempt_utc']=attempt_utc;r['last_result']='ATTEMPTING';items[k]=r;f.parent.mkdir(exist_ok=True)
        stage=f.with_suffix('.json.part');stage.write_text(json.dumps(items,ensure_ascii=False,indent=2));os.replace(stage,f)
    url,rel,kind=SOURCES[k];p=ROOT/rel;p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.part');sha=hashlib.sha256();total=0
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'RSO MONITOR research resource acquisition','Accept-Encoding':'gzip'})
        opener=urllib.request.build_opener(_NoRedirect()).open if host=='celestrak.org' else urllib.request.urlopen
        with opener(req,timeout=60) as r,tmp.open('wb') as out:
            if r.status!=200:raise HTTPError(url,r.status,'Non-200 response',r.headers,None)
            encoding=r.headers.get('Content-Encoding','identity').strip().lower()
            if encoding not in ('identity','','gzip'):raise ValueError('Unsupported Content-Encoding: '+encoding)
            stream=gzip.GzipFile(fileobj=r) if encoding=='gzip' else r
            while True:
                x=stream.read(1024*1024)
                if not x:break
                total+=len(x)
                if total>250*1024*1024:raise ValueError('Resource exceeds 250 MiB acquisition limit')
                sha.update(x);out.write(x)
        with tmp.open('rb') as f:header=f.read(16)
        derived=None
        if kind in ('earth','moon'):
            from PIL import Image
            Image.MAX_IMAGE_PIXELS=250_000_000
            expected=(21600,10800) if kind=='earth' else (4096,2048)
            with Image.open(tmp) as img:
                if img.size!=expected or img.format!=('JPEG' if kind=='earth' else 'TIFF'):raise ValueError(f'Unexpected image {img.size} {img.format}, expected {expected}')
                img.verify()
            outp=ROOT/'web'/'assets'/f'{kind}.jpg';outtmp=outp.with_suffix('.jpg.part')
            with Image.open(tmp) as img:
                # Preserve source bytes separately. Browser derivative keeps the geographic mapping;
                # no upsampling, no baked fake surface detail.
                img=img.convert('RGB');img.thumbnail((8192,4096),Image.Resampling.LANCZOS);img.save(outtmp,format='JPEG',quality=96,subsampling=0)
                dims=list(img.size)
            derived={'path':str(outp.relative_to(ROOT)),'dimensions':dims,'sha256':hashlib.sha256(outtmp.read_bytes()).hexdigest()}
        if kind=='stars':
            rows=sky_catalog_rows(tmp)
            outp=ROOT/'web/assets/stars.json';outtmp=outp.with_suffix('.json.part')
            outtmp.write_text(json.dumps(rows,separators=(',',':'),allow_nan=False))
            derived={'path':str(outp.relative_to(ROOT)),'count':len(rows),'sha256':hashlib.sha256(outtmp.read_bytes()).hexdigest(),'license':'CC BY-SA 4.0','credit':'HYG v4.1, David Nash / Astronomy Nexus; filtered to V<=6.5; J2000; numeric fields only'}
        if kind=='milkyway':
            from PIL import Image
            with Image.open(tmp) as img:
                if img.format!='JPEG' or img.size!=(1024,512):raise ValueError('Expected NASA galactic JPEG 1024x512')
                img.verify()
        if kind in ('night','cloud'):
            from PIL import Image
            with Image.open(tmp) as img:
                if img.format!='JPEG' or img.size!=((3600,1800) if kind=='night' else (2048,1024)):raise ValueError(f'Unexpected global layer {img.size} {img.format}')
                img.verify()
        if kind=='spk' and (not header.startswith(b'DAF/SPK') or total<10_000_000):raise ValueError('Not DE440s SPK candidate')
        if kind=='lsk' and not header.startswith(b'KPL/LSK'):raise ValueError('Not LSK')
        if kind=='pck' and not header.startswith(b'KPL/PCK'):raise ValueError('Not PCK')
        if kind=='soniks':
            import core
            tmp.write_bytes(core.soniks_tle(tmp.read_bytes()));total=tmp.stat().st_size;sha=hashlib.sha256(tmp.read_bytes())
        if kind=='oem':
            import core
            core.nasa_oem_parse(tmp.read_bytes())
        if kind=='weather':
            import core
            rows=core.weather_rows(tmp.read_bytes())
            if len(rows)<365 or not ({'F10.7_OBS','F10.7_OBS_CENTER81','AP_AVG','F10.7_DATA_TYPE'}|{'AP'+str(i) for i in range(1,9)}).issubset(next(iter(rows.values()))):raise ValueError('Invalid space weather CSV')
        if kind=='gp':
            import core
            core.parse_gp(json.loads(tmp.read_text()))
        if kind=='gp_group':
            import core
            core._traffic_rows(tmp.read_bytes(),'csv')
        if kind=='satcat':
            import core
            core.satcat_rows(tmp.read_bytes())
        if kind=='launches':
            import core
            core.launch_schedule_parse(tmp.read_bytes())
        if kind=='environment':
            import core
            core.environment_parse(k,tmp.read_bytes())
        if kind=='tle':valid_tle([x.strip() for x in tmp.read_text().splitlines() if x.strip()])
        if kind=='gp' and p.exists() and p.read_bytes()!=tmp.read_bytes():
            # Keep one preceding source generation for before/after comparison.
            prev=p.with_name('stations_previous.json');stage=prev.with_suffix('.json.part');stage.write_bytes(p.read_bytes());os.replace(stage,prev)
        os.replace(tmp,p)
        if derived:os.replace(outtmp,outp)
        record={'asset':k,'source':url,'path':rel,'retrieved_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'bytes':total,'sha256':sha.hexdigest(),'status':'downloaded; scientific qualification pending'}
        if period:record['last_attempt_utc']=attempt_utc
        record['last_result']='DOWNLOADED'
        if derived:record['derived']=derived
        f=ROOT/'data'/'download_manifest.json';f.parent.mkdir(exist_ok=True);items=json.loads(f.read_text()) if f.exists() else {};items[k]=record;stage=f.with_suffix('.json.part');stage.write_text(json.dumps(items,ensure_ascii=False,indent=2));os.replace(stage,f);print(json.dumps(record,ensure_ascii=False))
    except Exception as exc:
        if period or provider_failure(url,exc):
            f=ROOT/'data'/'download_manifest.json';items=json.loads(f.read_text()) if f.exists() else {};r=items.get(k,{});r.update({'last_result':'UNAVAILABLE','last_error':str(exc)[:500]});items[k]=r
            if provider_failure(url,exc):
                # Conservative minimum after transport/HTTP failures; never retry inside this request.
                wait=900
                if isinstance(exc,HTTPError):
                    try:wait=max(wait,int(exc.headers.get('Retry-After','0')))
                    except (TypeError,ValueError,AttributeError):pass
                items.setdefault('_provider_state',{})[host]={'not_before':time.time()+wait,'reason':str(exc)[:500]}
            stage=f.with_suffix('.json.part');stage.write_text(json.dumps(items,ensure_ascii=False,indent=2));os.replace(stage,f)
        tmp.unlink(missing_ok=True)
        if 'outtmp' in locals():outtmp.unlink(missing_ok=True)
        raise
def download_batch(keys):
    """One acquisition contract for CLI and HTTP; failures do not invent data.
    A bad resource must not suppress all other resources from its provider.
    Network failures and provider throttling do stop the current provider batch.
    """
    from urllib.parse import urlsplit
    from urllib.error import HTTPError,URLError
    import socket
    outcomes=[];blocked_hosts=set()
    for k in keys:
        host=urlsplit(SOURCES[k][0]).netloc
        if host in blocked_hosts:
            outcomes.append({'source':k,'status':'NOT_ATTEMPTED','detail':'Поставщик недоступен/ограничил запросы; остальные источники сохранены'});continue
        try:
            download(k);outcomes.append({'source':k,'status':'DOWNLOADED'})
        except Exception as e:
            msg=str(e);rate_limited=msg.startswith(('Пауза источника','Пауза поставщика'))
            if msg.startswith('Пауза поставщика'):blocked_hosts.add(host)
            if rate_limited:
                # Presence alone is not validation. Compare exact cached bytes with
                # the retained provider receipt; do not call a stale cache fresh.
                path=ROOT/SOURCES[k][1];manifest=ROOT/'data/download_manifest.json';verified=False
                try:
                    records=json.loads(manifest.read_text());record=records.get(k,{})
                    if k=='stations' and not path.is_file():
                        path=next((ROOT/'data'/name for name in ('stations_latest.tle','stations_current.tle','stations.tle') if (ROOT/'data'/name).is_file()),ROOT/'data/stations.tle');record=records.get('stations_latest_tle' if path.name=='stations_latest.tle' else 'stations_current_tle' if path.name=='stations_current.tle' else 'stations_tle',{})
                    verified=path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==record.get('sha256')
                except (OSError,ValueError,TypeError):pass
                status='CACHE_RATE_LIMIT' if verified else 'RATE_LIMIT_NO_VALID_CACHE'
            else:
                status='UNAVAILABLE'
                # CelesTrak: stop on any non-200; other providers stop on
                # throttling, server or transport errors. Local validation failures stay local.
                if provider_failure(SOURCES[k][0],e) or isinstance(e,socket.gaierror):blocked_hosts.add(host)
            outcomes.append({'source':k,'status':status,'detail':msg})
    return {'outcomes':outcomes,'requested':list(keys),'complete':len(outcomes)==len(keys) and all(z['status'] in ('DOWNLOADED','CACHE_RATE_LIMIT') for z in outcomes)}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('assets',nargs='+',choices=[*SOURCES,'catalog','launch_registry']);args=ap.parse_args()
    groups={'catalog':['stations',*[k for k,v in SOURCES.items() if v[2]=='gp_group'],'satcat'],'launch_registry':['launches','launches_previous','launches_flight']}
    keys=list(dict.fromkeys(k for arg in args.assets for k in groups.get(arg,[arg])))
    # R71: the explicit maintenance CLI shares the server's data ownership boundary.
    # The server itself uses download_batch under its existing GP_UPDATE_LOCK.
    import core
    try:
        with core.runtime_lease(ROOT/'data','RSO / обновление источников'):
            report=download_batch(keys)
    except (OSError,ValueError) as e:raise SystemExit(str(e))
    print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(not report['complete'])
