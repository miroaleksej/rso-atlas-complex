"""Independent LWO2/LWS static geometry importer for NASA ISS Hi-Res (2011).
Converts polygon geometry and original COLR materials. Image-map/procedural layers
are deliberately not claimed; import modern textured GLB for final visuals.
Requires numpy, trimesh. Input: zip containing original Objects and Scenes tree.
"""
import zipfile,struct,re,sys,math,json
from pathlib import Path
import numpy as np

def chunks(d,p=0,w=4):
    while p+4+w<=len(d):
        tag=d[p:p+4]; n=int.from_bytes(d[p+4:p+4+w],'big');a=p+4+w;b=a+n
        if b>len(d):raise ValueError('truncated chunk')
        yield tag,d[a:b];p=b+n%2

def s0(d,p=0):
    q=d.index(0,p);return d[p:q].decode('latin1'),q+1+(q-p+1)%2

def vx(d,p):
    n=4 if d[p]==255 else 2;return int.from_bytes(d[p:p+n],'big')&0xffffff,p+n

def parse(d):
    assert d[8:12]==b'LWO2'; layers={};tags=[];materials={};layer=None
    for k,b in chunks(d,12):
        if k==b'TAGS':
            i=0
            while i<len(b):s,i=s0(b,i);tags.append(s)
        elif k==b'LAYR':
            idx=int.from_bytes(b[:2],'big');layer={'p':[],'poly':[],'tags':{}};layers[idx]=layer
        elif k==b'PNTS':layer['p']=np.frombuffer(b,dtype='>f4').astype(float).reshape(-1,3)
        elif k==b'POLS' and b[:4]==b'FACE':
            i=4
            while i<len(b):
                n=int.from_bytes(b[i:i+2],'big')&1023;i+=2;face=[]
                for _ in range(n):j,i=vx(b,i);face.append(j)
                layer['poly'].append(face)
        elif k==b'PTAG' and b[:4]==b'SURF':
            i=4
            while i<len(b):j,i=vx(b,i);layer['tags'][j]=int.from_bytes(b[i:i+2],'big');i+=2
        elif k==b'SURF':
            name,i=s0(b);parent,i=s0(b,i);f=dict(chunks(b,i,2));rgb=struct.unpack_from('>fff',f[b'COLR']) if b'COLR' in f else (.6,.6,.6)
            # COLR is author-defined color, not measured optical properties.
            materials[name]=np.uint8(np.clip([*rgb,1],0,1)*255)
    return layers,tags,materials

def rot(axis,a):
    c,s=math.cos(a),math.sin(a);M=np.eye(4)
    i,j={'x':(1,2),'y':(2,0),'z':(0,1)}[axis];M[i,i]=M[j,j]=c;M[i,j]=-s;M[j,i]=s;return M

def trans(v):M=np.eye(4);M[:3,3]=v;return M

def convert(src,out):
    import trimesh
    z=zipfile.ZipFile(src);ls=next(x for x in z.namelist() if x.endswith('ISS complete_2011.lws'));root=ls.split('Scenes/')[0];names={n.lower():n for n in z.namelist()};text=z.read(ls).decode('latin1');nodes={}
    blocks=re.split(r'(?m)^(?=AddNullObject |LoadObjectLayer |AddLight |AddCamera )',text)
    for block in blocks:
        lines=block.splitlines();h=lines[0] if lines else ''
        if h.startswith('LoadObjectLayer '):_,idx,id,path=h.split(' ',3);name=Path(path).stem;idx=int(idx)-1
        elif h.startswith('AddNullObject '):_,id,name=h.split(' ',2);path=None;idx=None
        else:continue
        vals=[0,0,0,0,0,0,1,1,1]
        for c,v in re.findall(r'(?m)^Channel (\d+)\s*\n\{ Envelope\s*\n\s*\d+\s*\n\s*Key ([^\s]+)',block):
            if int(c)<9:vals[int(c)]=float(v)
        pp=re.search(r'(?m)^PivotPosition (.*)',block);pivot=list(map(float,pp.group(1).split())) if pp else [0]*3
        par=re.search(r'(?m)^ParentItem (\w+)',block);parent=par.group(1) if par else None
        pos=np.array(vals[:3]);h,p,r=vals[3:6];M=trans(pos)@rot('y',h)@rot('x',p)@rot('z',r)@np.diag([*vals[6:9],1])@trans(-np.array(pivot))
        nodes[id]=(M,parent,path,idx,name,bool(re.search(r'(?m)^ObjectDissolve 1\s*$',block)))
    def world(id):
        if id=='10000002':return np.eye(4)
        M,p,*_=nodes[id];return world(p)@M if p in nodes else M
    scene=trimesh.Scene();cache={};stats=[];flip=np.diag([-1,1,1,1]);scale=np.diag([.0254,.0254,.0254,1])
    for id,(M,p,path,idx,name,hidden) in nodes.items():
        if not path or hidden:continue
        if path not in cache:cache[path]=parse(z.read(names[(root+path).lower()]))
        layers,tags,materials=cache[path]
        if idx not in layers:raise ValueError((path,idx))
        layer=layers[idx];pts=layer['p'];groups={}
        for j,face in enumerate(layer['poly']):
            tag=layer['tags'].get(j,0);groups.setdefault(tag,[]).extend([[face[0],face[k+1],face[k]] for k in range(1,len(face)-1)])
        transform=scale@flip@world(id)
        count=0
        for tag,faces in groups.items():
            if not faces:continue
            f=np.array(faces);used,inv=np.unique(f,return_inverse=True);rgb=materials.get(tags[tag],np.array([170,170,170,255],dtype=np.uint8)) if tag<len(tags) else np.array([170,170,170,255],dtype=np.uint8)
            mesh=trimesh.Trimesh(vertices=pts[used],faces=inv.reshape(-1,3),process=False,visual=trimesh.visual.ColorVisuals(vertex_colors=np.tile(rgb,(len(used),1))))
            mesh.apply_transform(transform);scene.add_geometry(mesh,node_name=id+'__'+name+'__'+str(tag),geom_name=id+'__'+str(tag));count+=len(faces)
        stats.append({'id':id,'name':name,'layer':idx+1,'triangles':count})
    # Center only the model's geometric presentation origin; physical station reference requires engineering definition.
    center=scene.bounds.mean(axis=0);bounds=scene.extents.tolist();scene.apply_transform(trans(-center));Path(out).write_bytes(scene.export(file_type='glb'))
    meta={'source':'NASA ISS Hi-Res, source scene 2011; static geometry, COLR only','scale_m_per_source_unit':.0254,'bounds_m':bounds,'parts':stats,'geometry':'fan triangulation; no procedural texture reconstruction; not visually qualified'}
    Path(out).with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(len(stats),bounds,sum(x['triangles'] for x in stats))

# R53: recover ordinary source accessors without touching their geometry/UV values.
# Draco decoding is an explicit optional offline import; never fake missing attributes.
import hashlib,copy,io,os,tempfile
R53_ROOT=Path(__file__).resolve().parent
R53_SOURCE=R53_ROOT/'sources/ISS_INTERIOR_SOURCE.glb'
R53_ASSET=R53_ROOT/'web/assets/iss_interior_r53.glb'
R53_SOURCE_SHA='c4d1d8c20808f67caa84abd5fa5519e5da2b75b568b37a17dfe9844f1cc0260f'

def glb_read(path):
    b=Path(path).read_bytes()
    if len(b)<28: raise ValueError('truncated GLB')
    magic,version,total,n,kind=struct.unpack_from('<5I',b)
    if (magic,version,total,kind)!=(0x46546c67,2,len(b),0x4e4f534a) or n%4 or 28+n>len(b): raise ValueError('invalid GLB header')
    doc=json.loads(b[20:20+n]);size,kind=struct.unpack_from('<2I',b,20+n)
    if kind!=0x004e4942 or 28+n+size!=len(b) or len(doc['buffers'])!=1 or doc['buffers'][0].get('uri'): raise ValueError('expected one embedded GLB buffer')
    return doc,b[28+n:]

def glb_view(doc,b,i):
    v=doc['bufferViews'][i];off=v.get('byteOffset',0);size=v['byteLength']
    if v.get('buffer',0)!=0 or off<0 or size<0 or off+size>len(b): raise ValueError('invalid bufferView')
    return b[off:off+size]

_R53_DTYPES={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
_R53_DIMS={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def glb_accessor(doc,b,i):
    a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt=np.dtype(_R53_DTYPES[a['componentType']]);d=_R53_DIMS[a['type']]
    if 'sparse' in a: raise ValueError('sparse accessor not supported in this source importer')
    return np.ndarray((a['count'],d),dtype=dt,buffer=glb_view(doc,b,a['bufferView']),offset=a.get('byteOffset',0),strides=(v.get('byteStride',d*dt.itemsize),dt.itemsize)).copy()

def glb_triangle_count(indices,mode):
    i=np.asarray(indices).ravel()
    if mode==4:
        if len(i)%3: raise ValueError('triangle index count')
        a=i.reshape(-1,3)
    elif mode==5:
        a=np.stack([i[:-2],i[1:-1],i[2:]],axis=1)
    else: raise ValueError('unsupported primitive mode')
    return int(np.count_nonzero((a[:,0]!=a[:,1])&(a[:,0]!=a[:,2])&(a[:,1]!=a[:,2])))

def _r53_quat_matrix(q):
    x,y,z,w=np.asarray(q,dtype=float);n=x*x+y*y+z*z+w*w
    if n<=0:raise ValueError('zero quaternion')
    return np.array([[1-2*(y*y+z*z)/n,2*(x*y-z*w)/n,2*(x*z+y*w)/n],[2*(x*y+z*w)/n,1-2*(x*x+z*z)/n,2*(y*z-x*w)/n],[2*(x*z-y*w)/n,2*(y*z+x*w)/n,1-2*(x*x+y*y)/n]])

def _r53_world(doc):
    out={}
    def walk(i,parent):
        n=doc['nodes'][i];A=np.eye(4)
        if 'matrix'in n:A=np.asarray(n['matrix']).reshape(4,4).T
        else:
            A[:3,:3]=_r53_quat_matrix(n.get('rotation',[0,0,0,1]))@np.diag(n.get('scale',[1,1,1]));A[:3,3]=n.get('translation',[0,0,0])
        out[i]=parent@A
        for c in n.get('children',[]):walk(c,out[i])
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i,np.eye(4))
    return out

def equipment_part_bindings(exterior_path=None):
    """Reproducible anchors in the supplied exterior GLB, NOT ISSACS metrology."""
    path=Path(exterior_path or R53_ROOT/'web/assets/iss.glb');doc,b=glb_read(path);world=_r53_world(doc);out={}
    for key,i,token,source in [('zvezda_interior',22,'Zvezda','module_zvezda'),('destiny_interior',97,'Destiny','module_destiny')]:
        n=doc['nodes'][i]
        if token not in n['name']:raise ValueError('exterior module identity changed')
        M=world[i];v=np.concatenate([glb_accessor(doc,b,p['attributes']['POSITION'])@M[:3,:3].T+M[:3,3] for p in doc['meshes'][n['mesh']]['primitives']])
        lo=v.min(0);hi=v.max(0)
        out[key]={'part_id':f'iss-n{i:03d}','node':i,'name':n['name'],'bounds_min':lo.tolist(),'bounds_max':hi.tolist(),'center':((lo+hi)/2).tolist(),'resource_prefix':source}
    return {'status':'MODEL_PART_ANCHOR_ONLY','frame':'original exterior GLB world coordinates, not ISSACS','source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bindings':out}

def interior_registration(source,b,exterior_path=None):
    # Hypothesis only: anonymous interior mesh clusters, never mounting-plane metrology.
    ext,_=glb_read(exterior_path or R53_ROOT/'web/assets/iss.glb');world=_r53_world(ext);src_world=_r53_world(source)
    def bbox(v):return (v.min(0)+v.max(0))/2
    vertices=[]
    for i,m in enumerate(source['meshes']):
        p=next(p for p in m['primitives'] if 'KHR_draco_mesh_compression' not in p.get('extensions',{}));a=glb_accessor(source,b,p['attributes']['POSITION']);M=src_world[i];vertices.append(a@M[:3,:3].T+M[:3,3])
    def ext_center(i):
        v=[]
        for p in ext['meshes'][ext['nodes'][i]['mesh']]['primitives']:
            a=ext['accessors'][p['attributes']['POSITION']];lo=a['min'];hi=a['max'];v.extend((np.array([[x,y,z,1] for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]])@world[i].T)[:,:3])
        return bbox(np.asarray(v))
    # These four associations are deliberately labelled with question marks.
    q=vertices[2];q=q[q[:,0]>8]
    pairs=[('Quest?',1,99,bbox(vertices[1])),('Kibo?',3,94,bbox(vertices[3])),('Tranquility?',5,110,bbox(vertices[5])),('Columbus?',2,84,bbox(q))]
    X=np.array([p[3] for p in pairs]);Y=np.array([ext_center(p[2]) for p in pairs]);R=np.array([[-1,0,0],[0,0,1],[0,1,0]],float)
    Z=X@R.T;Z0=Z-Z.mean(0);Y0=Y-Y.mean(0);scale=np.sum(Z0*Y0)/np.sum(Z0**2);t=Y.mean(0)-scale*Z.mean(0);res=np.linalg.norm(scale*Z+t-Y,axis=1)
    if scale<=0 or np.linalg.det(R)<=0:raise ValueError('registration handedness/scale')
    v=np.concatenate(vertices);h1=v[(abs(v[:,0])<2)&(v[:,1]>23)&(v[:,1]<30)];h2=v[(abs(v[:,0])<2)&(v[:,1]>-24)&(v[:,1]<-18)]
    extra=[('Harmony?',bbox(h1),ext_center(95)),('Unity?',bbox(h2),ext_center(112))];extra_res=[float(np.linalg.norm(scale*(R@p)+t-y)) for _,p,y in extra]
    return {'status':'HYPOTHESIS_ONLY_NOT_METROLOGY','basis':'anonymous source groups; candidate matches by topology; bounding-box centers, not hatch landmarks','scale_m_per_source_unit':float(scale),'rotation_row_major':R.tolist(),'translation_m':t.tolist(),'rms_m':float(np.sqrt(np.mean(res**2))),'max_m':float(max(res)),'fit_pairs':[{'label':p[0],'source_mesh':p[1],'exterior_node':p[2],'source':p[3].tolist(),'target':Y[i].tolist(),'residual_m':float(res[i])}for i,p in enumerate(pairs)],'heldout_pairs':[{'label':n,'source':p.tolist(),'target':y.tolist(),'residual_m':err}for (n,p,y),err in zip(extra,extra_res)],'heldout_max_m':max(extra_res),'source_bounds':{'min':v.min(0).tolist(),'max':v.max(0).tolist()}}

def _r53_atomic(path,data):
    path=Path(path);fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def prepare_interior(full=False,texture_size=2048,write=True):
    from PIL import Image
    raw=R53_SOURCE.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if sha!=R53_SOURCE_SHA:raise ValueError('original interior SHA-256 mismatch; source preserved')
    doc,b=glb_read(R53_SOURCE);out=copy.deepcopy(doc)
    if full:
        try:import DracoPy
        except ImportError as e:raise RuntimeError('DracoPy is unavailable. Use --setup-interior; original and fallback remain intact.') from e
    # Append only selected source data; compression buffers are not in the derived GLB.
    new=bytearray();views=[];accessors=[];view_map={};acc_map={};stats=[];image_stats=[]
    def put(data,view):
        v=copy.deepcopy(view);v.pop('extensions',None);new.extend(b'\0'*(-len(new)%4));v.update(buffer=0,byteOffset=len(new),byteLength=len(data));new.extend(data);views.append(v);return len(views)-1
    def source_view(i):
        if i not in view_map:view_map[i]=put(glb_view(doc,b,i),doc['bufferViews'][i])
        return view_map[i]
    def source_accessor(i):
        if i not in acc_map:
            a=copy.deepcopy(doc['accessors'][i]);a['bufferView']=source_view(a['bufferView']);accessors.append(a);acc_map[i]=len(accessors)-1
        return acc_map[i]
    def decoded_accessor(i,values,target):
        a=copy.deepcopy(doc['accessors'][i]);dt=np.dtype(_R53_DTYPES[a['componentType']]);d=_R53_DIMS[a['type']];v=np.asarray(values)
        if v.size!=a['count']*d or not np.isfinite(v).all():raise ValueError('decoded attribute count or finite-value failure')
        v=v.reshape(a['count'],d)
        if np.issubdtype(dt,np.integer) and (np.any(v<np.iinfo(dt).min) or np.any(v>np.iinfo(dt).max) or np.any(v!=np.floor(v))):raise ValueError('decoded integer range')
        v=np.ascontiguousarray(v,dtype=dt);a.pop('byteOffset',None);a['bufferView']=put(v.tobytes(),{'target':target})
        if 'min'in a:a['min']=v.min(0).tolist()
        if 'max'in a:a['max']=v.max(0).tolist()
        accessors.append(a);return len(accessors)-1,v
    for mi,m in enumerate(doc['meshes']):
        newp=[];st={'mesh':mi,'raw_triangles':0,'draco_declared_triangles':0,'decoded_triangles':0,'raw_vertices':0,'decoded_vertices':0}
        for p in m['primitives']:
            dr=p.get('extensions',{}).get('KHR_draco_mesh_compression');q=copy.deepcopy(p);a=p['attributes'];mode=p.get('mode',4)
            if dr:
                st['draco_declared_triangles']+=doc['accessors'][p['indices']]['count']//3
                if not full:continue
                mesh=DracoPy.decode(glb_view(doc,b,dr['bufferView']))
                q.pop('extensions',None);q['attributes']={};idx=np.asarray(mesh.faces).ravel()
                for name,i in a.items():
                    # glTF unique-ID mapping, not guessed ordinal or semantic.
                    attr=mesh.get_attribute_by_unique_id(dr['attributes'][name]);vals=attr['data'];ai,v=decoded_accessor(i,vals,34962);q['attributes'][name]=ai
                    if name=='POSITION':pos=v
                q['indices'],ix=decoded_accessor(p['indices'],idx,34963)
                if ix.min()<0 or ix.max()>=len(pos):raise ValueError('decoded triangle index outside mesh')
                st['decoded_triangles']+=glb_triangle_count(ix,mode);st['decoded_vertices']+=len(pos)
            else:
                q['attributes']={k:source_accessor(i) for k,i in a.items()};q['indices']=source_accessor(p['indices']);pos=glb_accessor(doc,b,a['POSITION']);ix=glb_accessor(doc,b,p['indices']);uv=glb_accessor(doc,b,a['TEXCOORD_0'])
                if not np.isfinite(pos).all() or not np.isfinite(uv).all() or ix.min()<0 or ix.max()>=len(pos):raise ValueError('invalid original raw primitive')
                st['raw_triangles']+=glb_triangle_count(ix,mode);st['raw_vertices']+=len(pos)
            newp.append(q)
        out['meshes'][mi]['primitives']=newp;stats.append(st)
    for im0,im in zip(doc['images'],out['images']):
        image=glb_view(doc,b,im0['bufferView']);original=image
        with Image.open(io.BytesIO(image)) as img:
            sz=list(img.size)
            if max(sz)>texture_size:
                img=img.convert('RGB');img.thumbnail((texture_size,texture_size),Image.Resampling.LANCZOS);buf=io.BytesIO();img.save(buf,format='WEBP',quality=90,method=2);image=buf.getvalue();im['mimeType']='image/webp';newsz=list(img.size)
            else:newsz=sz
        im['bufferView']=put(image,{})
        image_stats.append({'source_sha256':hashlib.sha256(original).hexdigest(),'display_sha256':hashlib.sha256(image).hexdigest(),'source_px':sz,'display_px':newsz})
    out['accessors']=accessors;out['bufferViews']=views;new.extend(b'\0'*(-len(new)%4));out['buffers']=[{'byteLength':len(new)}]
    out.pop('extensionsRequired',None);out.pop('extensionsUsed',None)
    # glTF 2.0 requires explicit EXT_texture_webp for WebP-only textures.
    webp=False
    for tex in out['textures']:
        idx=tex.get('source')
        if idx is not None and out['images'][idx]['mimeType']=='image/webp':
            tex.pop('source');tex.setdefault('extensions',{})['EXT_texture_webp']={'source':idx};webp=True
    if webp:
        out['extensionsUsed']=['EXT_texture_webp'];out['extensionsRequired']=['EXT_texture_webp']
    info={'source_sha256':sha,'mode':'FULL_DECODED' if full else 'RAW_SUBSET','source_primitives':sum(len(m['primitives']) for m in doc['meshes']),'display_primitives':sum(len(m['primitives']) for m in out['meshes']),'groups':len(stats),'raw_triangles':sum(s['raw_triangles'] for s in stats),'draco_declared_triangles':sum(s['draco_declared_triangles'] for s in stats),'decoded_triangles':sum(s['decoded_triangles'] for s in stats),'raw_vertices':sum(s['raw_vertices'] for s in stats),'decoded_vertices':sum(s['decoded_vertices'] for s in stats),'groups_stats':stats,'images':image_stats,'registration':interior_registration(doc,b),'units':'Native source units; only candidate similarity to exterior GLB metres; not physical metrology'}
    out['asset']['generator']='RSO R54 source GLB importer';out['asset']['extras']={'rsoInterior':info}
    j=json.dumps(out,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4);payload=struct.pack('<5I',0x46546c67,2,12+8+len(j)+8+len(new),len(j),0x4e4f534a)+j+struct.pack('<2I',len(new),0x004e4942)+new
    # In-memory raw geometry and UV roundtrip verification before replacing the output.
    for m0,m1 in zip(doc['meshes'],out['meshes']):
        originals=[p for p in m0['primitives'] if not p.get('extensions',{}).get('KHR_draco_mesh_compression')]
        derived=[m1['primitives'][i] for i,p in enumerate(m0['primitives']) if not p.get('extensions',{}).get('KHR_draco_mesh_compression')] if full else m1['primitives']
        for p,q in zip(originals,derived):
            for k,i in p['attributes'].items():
                if not np.array_equal(glb_accessor(doc,b,i),glb_accessor(out,new,q['attributes'][k])):raise ValueError('raw attribute changed: '+k)
            if not np.array_equal(glb_accessor(doc,b,p['indices']),glb_accessor(out,new,q['indices'])) or p.get('mode',4)!=q.get('mode',4):raise ValueError('raw indices or topology changed')
    if write:
        info['display_sha256']=hashlib.sha256(payload).hexdigest()
        meta_path=R53_ROOT/'web/assets/iss.json';manifest_path=R53_ROOT/'docs/ASSET_MANIFEST.json'
        meta=json.loads(meta_path.read_text());meta['interiorScan']=info;meta['equipmentBindings']=equipment_part_bindings()
        manifest=json.loads(manifest_path.read_text());manifest=[x for x in manifest if x.get('id') not in ('iss_interior_r53_source','iss_interior_r53_display')]
        for key,p,scope,size,digest in [('iss_interior_r53_source',R53_SOURCE,'Original user GLB; all 8 Draco and 8 raw primitives; 5 original 8192 textures preserved',len(raw),sha),('iss_interior_r53_display',R53_ASSET,info['mode']+'; original raw positions, normals, tangents, UV, indices exact; source-derived textures; candidate registration only',len(payload),info['display_sha256'])]:
            manifest.append({'id':key,'path':str(p.relative_to(R53_ROOT)),'source':'User-provided 7753b422ca8046b4ae783d44b2bd6cfc(3).glb','scope':scope,'bytes':size,'sha256':digest,'status':'local bytes verified'})
        updates=[(R53_ASSET,payload),(meta_path,json.dumps(meta,ensure_ascii=False,indent=2).encode()),(manifest_path,json.dumps(manifest,ensure_ascii=False,indent=2).encode())]
        old={p:p.read_bytes() if p.exists() else None for p,_ in updates};done=[]
        try:
            for p,data in updates:
                _r53_atomic(p,data);done.append(p)
        except Exception:
            for p in reversed(done):
                if old[p] is None:p.unlink(missing_ok=True)
                else:_r53_atomic(p,old[p])
            raise
    return info

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1] in ('--prepare-interior','--decode-interior'):
        import argparse
        parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['prepare','decode']);parser.add_argument('--texture-size',type=int,choices=[1024,2048,4096,8192],default=2048)
        args=parser.parse_args(['decode' if sys.argv[1]=='--decode-interior' else 'prepare',*sys.argv[2:]])
        try:
            info=prepare_interior(full=args.mode=='decode',texture_size=args.texture_size)
            print(json.dumps({k:v for k,v in info.items() if k not in ('groups_stats','images','registration')},ensure_ascii=False,indent=2))
        except Exception as exc:
            print('Interior import failed:',exc,file=sys.stderr);sys.exit(1)
    else:convert(sys.argv[1],sys.argv[2])
