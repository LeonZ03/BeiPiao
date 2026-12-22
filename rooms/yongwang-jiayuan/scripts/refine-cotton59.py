"""Blender Lab MCP, yard58 -> cotton59. Bedroom only.
Use the approved layout, floral print and curtain transport maps. All dimensions
of cloth, the fabric response and the footprint of soft shade are estimates.
"""
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
for lib in ['exterior-authoring.py','yard-geometry.py']:
    if lib.startswith('yard'):
        N=data['nodes']
    exec(compile((HERE/lib).read_text('utf8'),lib,'exec'))
S=bpy.context.scene
assert S['web_revision']==data['revision']=='yard58'
assert Path(bpy.data.filepath).resolve()==SOURCE/'永旺家园-完整场景.blend'
assert S.unit_settings.scale_length==1
assert [N[i]['name'] for i in (871,872,873,877)]==['duvet-top','duvet-underside','duvet-stitched-edge','blender-duvet-tailored-side']
assert all(N[i]['parent']==863 for i in (871,872,873,877))
replacements={}
def update(ids,me):
    gid=N[ids[0]]['geometry']
    assert gid not in replacements
    assert {n['id'] for n in N if n.get('geometry')==gid}==set(ids)
    assert all(obs[i].data==me for i in ids)
    assert not me.validate()
    me.update()
    write_indexed(me,'cotton59-'+str(ids[0]))
    d=data['geometries'].pop()
    d['userData']['revision']='cotton59'
    d['id']=gid
    replacements[gid]=d
    geometry_changed.update(ids)
def replace(i,v,f,uv):
    me=mesh('Cotton59 '+N[i]['name'],v,f,uv,True)
    me.materials.append(mats[N[i]['material']])
    obs[i].data=me
    obs[i].material_slots[0].link='DATA'
    update([i],me)

def worldz(i,func):
    return func((obs[i].matrix_world@v.co).z for v in obs[i].data.vertices)
def lower_to(ids,height):
    i=ids[0];o=obs[i];m=o.matrix_world
    lo=worldz(i,min)
    assert -.0001<lo-height<.027 and len(ids)==o.data.users
    # Shape the foot against the horizontal tile plane. Leave the socket and
    # upper sections in place, also for the two inclined tubular legs.
    inv=m.inverted()
    for v in o.data.vertices:
        p=m@v.co
        if p.z<lo+.042:
            p.z=height if i in (882,884) else p.z-lo+height
            v.co=inv@p
    assert max(abs(worldz(j,min)-height) for j in ids)<.00001
    update(ids,o.data)
floor=worldz(2,max)
bed=worldz(869,max)
assert abs(floor-.011)<1e-5 and abs(bed-.54)<1e-5
for ids in [[781],list(range(864,868)),[882],[883],[884],[885],[1708]]:
    lower_to(ids,floor)

# Shaped quilt. Fold axes run from gathered edges, taper, bend and branch.
# Use material coordinates across the top for the existing floral repeat.
nx,nz=104,120
exp,sin,cos=math.exp,math.sin,math.cos
def clamp(x):return max(0.,min(1.,x))
def s(t):
    t=clamp(t)
    return t*t*(3-2*t)
def profile(u,v):
    x,z=1.306*(u-.5),1.504*(v-.5)-.215
    edge=min(.653-abs(x),.752-abs(z+.215))
    # A rounded inset, with a small amount of lateral slack at the hem.
    x-=math.copysign(.016,x)*s((abs(x)-.563)/.09)*s((abs(z+.215)-.68)/.072)
    z-=math.copysign(.017,z+.215)*s((abs(x)-.575)/.078)*s((abs(z+.215)-.66)/.092)
    x+=.004*sin(7*z+u*4)+.0025*sin(19*z+u*9)
    z+=.004*sin(10*x+v*6)+.002*sin(24*x+v*3)
    # Relaxed low tension and alternating ridges and pinches. Coordinates
    # are distances in metres from one end of each fold.
    def pleat(a,b,c,d,w,h,bend):
        l=math.hypot(c,d)
        t=((x-a)*c+(z-b)*d)/(l*l)
        if t<0 or t>1:return 0
        q=((z-b)*c-(x-a)*d)/l-bend*sin(math.pi*t)
        envelope=sin(math.pi*t)**1.25
        scale=w*(.53+.56*envelope)
        k=q/scale
        return h*envelope*(exp(-k*k)-.44*exp(-((k-1.44)/.84)**2))
    h=.054+.006*cos(x*6-z*3.3)+.005*sin(z*9+x*4.7)
    h+=pleat(-.72,-.64,.98,-.17,.067,.033,.085)
    h+=pleat(-.49,-1.,.63,.54,.065,.041,-.065)
    h+=pleat(-.16,-.71,.37,.42,.032,.017,.014)
    h+=pleat(.75,-.44,-.65,.56,.071,.047,.072)
    h+=pleat(.51,-.29,-.47,.12,.032,.021,.013)
    h+=pleat(.71,-.14,-.45,.54,.047,.029,-.035)
    h+=pleat(-.68,.31,.62,-.39,.084,.032,.033)
    h+=pleat(.29,.6,-.81,-.26,.071,.031,-.047)
    h+=pleat(.45,-1.03,.17,.51,.042,.023,.048)
    h+=.0025*sin(33*x+17*z+sin(14*z))+.00165*cos(42*z-8*x)
    h+=pleat(-.36,-1.,.44,.8,.04,.021,-.074)
    h+=pleat(.67,-.6,-.51,.2,.048,.027,-.016)
    rim=.017+.002*sin(13*x+6*z)+.0017*cos(x*24-z*17)
    loft=math.sqrt(max(0,1-(1-clamp(edge/.096))**2))
    h=rim+loft*max(.015,h-rim)-.0037*exp(-((edge-.024)/.008)**2)
    return (x,bed+h,z)
uv=[(i/nx,j/nz) for j in range(nz+1) for i in range(nx+1)]
top=[profile(*p) for p in uv]
W=nx+1
faces=[(i,i+W,i+W+1,i+1) for j in range(nz) for i in range(j*W,j*W+nx)]
# Clockwise as seen from below.
edge=[*range(nx),*(j*W+nx for j in range(nz)),*(nz*W+i for i in range(nx,0,-1)),*(j*W for j in range(nz,0,-1))]
outline=[top[i] for i in edge]
length=len(edge)
replace(871,top,faces,uv)
def oval_strip(rows,reverse=False):
    fs=[]
    for j in range(rows-1):
        for i in range(length):
            a=j*length+i;b=j*length+(i+1)%length
            f=(a,b,b+length,a+length)
            fs.append(f[::-1] if reverse else f)
    return fs
# Pressed underside with variable roll near the binding. The centre lies
# flat on the actual mattress. Keep coincident boundaries around all four sides.
base=[(x,bed+.003+.0009*sin(x*17+z*22),z) for x,y,z in outline]
bottom=[];lowerUV=[]
for r in (1,.97,.89):
    for x,y,z in base:
        bottom.append((x*r,bed+(y-bed)*clamp((r-.91)/.09)**2,(z+.215)*r-.215))
        lowerUV.append((.5+x*r/1.306,.5+(z+.215)*r/1.504))
bottom.append((0,bed,-.215));lowerUV.append((.5,.5))
lower=oval_strip(3)+[(2*length+i,2*length+(i+1)%length,3*length) for i in range(length)]
replace(872,bottom,lower,lowerUV)
band=[];bandUV=[];piping=[];pipingUV=[]
for i,(x,y,z) in enumerate(outline):
    t=(Vector(outline[(i+1)%length])-Vector(outline[i-1])).normalized()
    out=Vector((t.z,0,-t.x)).normalized()
    for j in range(3):
        p=Vector(base[i]).lerp(Vector(outline[i]),j/2)+out*(.002 if j==1 else 0)
        band.append(p);bandUV.append((i/length,j/2))
    for j in range(7):
        a=j*math.tau/7
        p=Vector(outline[i])+.0023*(out*cos(a)+Vector((0,sin(a),0)))
        piping.append(p);pipingUV.append((i/length,j/7))
seams=[(i*7+j,((i+1)%length)*7+j,((i+1)%length)*7+(j+1)%7,i*7+(j+1)%7) for i in range(length) for j in range(7)]
replace(873,piping,[f[::-1] for f in seams],pipingUV)
replace(877,[band[i*3+j] for j in range(3) for i in range(length)],oval_strip(3,True),[bandUV[i*3+j] for j in range(3) for i in range(length)])
# The pillow and its seam are one assembly. Settle the whole assembly.
gap=worldz(875,min)-bed
assert .012<gap<.022 and N[875]['parent']==N[876]['parent']==874
obs[874].location.z-=gap
N[874]['matrix'][13]-=gap
changed.add(874)
bpy.context.view_layer.update()
assert abs(worldz(875,min)-bed)<1e-5
assert max(p[2] for p in top)+.003<min(-(obs[875].matrix_world@v.co).y for v in obs[875].data.vertices)-.64

# The old desk surface ended 5-12 mm below the props. Keep the top, cloth
# and hanging hem together. Only extend the thickness of the wooden core.
def settle(nid,dz):
    o=obs[nid]
    assert N[nid]['parent']==878 and abs(N[nid]['matrix'][13]-o.location.z)<1e-5,nid
    o.location.z+=dz
    N[nid]['matrix'][13]+=dz
    changed.add(nid)
desk=obs[879]
for v in desk.data.vertices:
    v.co.z+=.00635 if v.co.z>0 else -.0035
update([879],desk.data)
settle(889,.00635)
# Rest the laptop's rubber feet on the cloth. Move its lid, sockets and
# connector as a unit. The power brick and the end at the wall stay fixed.
settle(1132,-.0050)
for nid in (1050,1064,1984,2000):
    settle(nid,-.0017)
settle(1069,.0024)
settle(1042,-.0025)
for nid in (1067,1068,2004):
    o=obs[nid]
    assert o.data.users==1
    for v in o.data.vertices:
        x,b,h=o.matrix_world@v.co
        if nid==1067:drop=.005*(1-s((x-1.145)/.076))
        elif nid==1068:drop=.0017*(1-s((x-1.26)/.07))
        else:drop=.0017*s((b+.71)/.093)
        v.co.z-=drop
    update([nid],o.data)
settle(886,.001)
settle(887,.001)
settle(1226,-.0025)
bpy.context.view_layer.update()
assert abs(worldz(1228,min)-worldz(886,max))<.0001
assert abs(worldz(1998,min)-worldz(890,max))<.0007

# Tile UV1 already spans the entire room, with v=1 at the window. Bake a
# single local contact field with a soft core and an indirect penumbra.
X=np.linspace(-1.4,1.4,640)[None,:]
Z=np.linspace(3.18,-1.8,1120)[:,None]
ao=np.ones((1120,640))
def contact(x,z,w,d,r,amount):
    dx=np.maximum(0,abs(X-x)-w/2)
    dz=np.maximum(0,abs(Z-z)-d/2)
    ao[:]*=1-amount*np.exp(-(dx*dx+dz*dz)/(r*r))
for x,z,w,d,r,a in [(-1.10,-1.135,.57,1.14,.12,.48),(-.6,.64,1.34,1.92,.26,.36),
                      (.48,-.99,.32,.31,.21,.22),(1.035,-.76,.56,.96,.19,.27),
                      (-1.10,-1.135,.57,1.14,.025,.79)]:
    contact(x,z,w,d,r,a)
ao*=1-.27*np.exp(-np.minimum(1.4-abs(X),Z+1.8)**2/.061**2)
feet=[]
for i in [*range(864,868),882,883,884,885,1283,1284,1285,1286]:
    o=obs[i]
    low=worldz(i,min)
    vv=[o.matrix_world@v.co for v in o.data.vertices if (o.matrix_world@v.co).z<low+.0031]
    x,y,_=np.mean(vv,axis=0)
    w=.071 if i<880 else .019
    contact(x,-y,w,w,.012,.84)
    contact(x,-y,w,w,.054,.42)
    feet.append((float(x),float(-y)))
aoId=texture('cotton59-contact',ao,color=False)
data['textures'][aoId].update(channel=1,wrapS=1001,wrapT=1001)
# Tiles and mortar share the same chart, without a second planar mesh.
r=np.random.default_rng(59004)
u,v=np.mgrid[:256,:256]/256*math.tau
grain=.95+.013*np.sin(4*v+np.cos(6*u))+.013*np.cos(u+2*v)+r.normal(0,.022,u.shape)
tileId=texture('cotton59-glaze',grain,color=False)
nap=.54+.112*np.sin(87*u+.6*np.sin(v*5))+.078*np.sin(111*v)+r.normal(0,.063,u.shape)
weaveId=texture('cotton59-linen',nap,(11,8),False)
vary=set()
def finish(i,color=None,**props):
    m=mats[i];d=data['materials'][i];vary.add(i)
    nodes=m.node_tree.nodes
    active=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    bs=active.inputs[0].links[0].from_node
    assert bs.type=='BSDF_PRINCIPLED',m.name
    if color is not None:
        d['colors']['color']=list(srgb(np.array(color)/255))
        bs.inputs['Base Color'].default_value=(*d['colors']['color'],1)
    for p,socket in [('roughness','Roughness'),('metalness','Metallic'),('sheen','Sheen Weight'),('clearcoat','Coat Weight'),('clearcoatRoughness','Coat Roughness')]:
        if p in props:bs.inputs[socket].default_value=props[p]
    d['props'].update(props)
    d['userData']['summerSurface']='cotton59'
    m['web_user_data']=json.dumps(d['userData'])
    m['cotton59_finish']=json.dumps(dict(color=d['colors']['color'],**props))
    return bs
def link(i,key,tid):
    m=mats[i];d=data['materials'][i]
    d['textures'][key]=tid
    ns=m.node_tree.nodes;ls=m.node_tree.links
    n=ns.new('ShaderNodeTexImage');n.image=images[tid];n.label=key;n['web_map']=key
    uv=ns.new('ShaderNodeUVMap');uv.uv_map='UV1' if key=='aoMap' else 'UVMap'
    mp=ns.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value=(*data['textures'][tid]['repeat'],1)
    ls.new(uv.outputs[0],mp.inputs[0]);ls.new(mp.outputs[0],n.inputs[0])
    bs=next(n for n in ns if n.type=='OUTPUT_MATERIAL' and n.is_active_output).inputs[0].links[0].from_node
    if key=='roughnessMap':
        mult=ns.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=d['props']['roughness']
        ls.new(n.outputs[0],mult.inputs[0]);ls.new(mult.outputs[0],bs.inputs['Roughness'])
    if key=='bumpMap':
        bump=ns.new('ShaderNodeBump');bump.inputs['Distance'].default_value=d['props']['bumpScale']
        ls.new(n.outputs[0],bump.inputs['Height']);ls.new(bump.outputs[0],bs.inputs['Normal'])
    if key=='aoMap':n.extension='EXTEND'
finish(1,(252,245,240),roughness=.37,clearcoat=.19,clearcoatRoughness=.28,aoMapIntensity=.88)
finish(198,(159,150,135),roughness=.86,aoMapIntensity=.88)
for i in (1,198):link(i,'aoMap',aoId)
link(1,'roughnessMap',tileId)
finish(3,(243,245,248),roughness=.91,bumpScale=.00025)
for i in (4,5):finish(i,(247,219,215),roughness=.87,bumpScale=.00028)
for i in (3,4,5):link(i,'bumpMap',weaveId)
finish(61,(252,247,240),roughness=.59)
finish(83,(187,155,120),roughness=.57)
for i in (84,86,200):
    bs=finish(i,roughness=.88,sheen=.24,sheenRoughness=.8)
    data['materials'][i]['colors']['sheenColor']=[.33,.295,.247]
    bs.inputs['Sheen Tint'].default_value=(.33,.295,.247,1)
finish(160,roughness=.9)
# A single second-UV map covers the two fixed book shelves, the cloth and
# the mattress. Only stationary objects contribute. Leave a generous gutter
# around every patch so the mipmaps don't bleed shadows into adjacent charts.
size=448
atlas=np.ones((size*2,size*2))
patches=[
    (890,(.69,1.365,-1.305,-.21),[
        (.879,-1.164,.049,.049,.012,.58),
        (1.009,-.865,.218,.316,.010,.55),
        (.98,-.454,.427,.276,.004,.38),
        (1.24,-.63,.072,.182,.009,.62),
        (1.23,-.89,.046,.089,.017,.7),
        (1.225,-.355,.042,.046,.015,.69)]),
    (886,(.813,1.35,-1.28,-.24),[
        (1.10,-.46,.092,.092,.034,.61),
        (.985,-1.16,.08,.115,.014,.76),
        (.965,-.98,.044,.13,.009,.62)]),
    (887,(1.,1.35,-1.28,-.24),[
        (1.175,-1.075,.117,.193,.01,.74),
        (1.155,-.89,.03,.03,.016,.72),
        (1.17,-.493,.053,.097,.021,.53)]),
    (869,(-1.36,.16,-.42,1.72),[
        (-.60,.425,1.258,1.467,.038,.64),
        (-.60,1.398,.535,.336,.049,.55)])]
for idx,(nid,bounds,shadows) in enumerate(patches):
    ix,iz=idx%2,idx//2
    x0,x1,z0,z1=bounds
    X=np.linspace(x0,x1,size)[None,:]
    Z=np.linspace(z0,z1,size)[:,None]
    ao=np.ones((size,size))
    for x,z,w,d,r,a in shadows:
        contact(x,z,w,d,r,a)
        contact(x+.003,z+.005,w,d,r*3.4,.16)
    if nid!=869:
        ao*=1-.16*np.exp(-((X-1.345)/.076)**2)
        ao*=1-.12*np.exp(-((Z+.26)/.061)**2)
    atlas[iz*size:(iz+1)*size,ix*size:(ix+1)*size]=ao
    obj=obs[nid]
    gid=N[nid]['geometry']
    assert obj.data.users==1 and sum(n.get('geometry')==gid for n in N)==1
    g=copy.deepcopy(data['geometries'][gid])
    assert 'uv1' not in g['attributes'] and len(obj.data.uv_layers)==1
    def uv(p):
        x,y,_=obj.matrix_world@p
        return ((ix+(x-x0)/(x1-x0))*.5,(iz+(-y-z0)/(z1-z0))*.5)
    layer=obj.data.uv_layers.new(name='UV1')
    for l in obj.data.loops:
        layer.data[l.index].uv=uv(obj.data.vertices[l.vertex_index].co)
    obj.data.uv_layers.active_index=0
    chart=np.array([uv(Vector(bp(v))) for v in read(g['attributes']['position'])])
    assert np.min(chart)>0 and np.max(chart)<1
    g['attributes']['uv1']=pack(chart,2)
    geometry_changed.add(nid)
    replacements[gid]=g
shelfId=texture('cotton59-objects',atlas,color=False)
data['textures'][shelfId].update(channel=1,wrapS=1001,wrapT=1001)
# The original painted finish is shared with moving parts. Only holders of
# the new charts receive these local contact shadows.
def variant(base,label):
    mid=len(data['materials'])
    desc=copy.deepcopy(data['materials'][base])
    desc['id']=mid
    data['materials'].append(desc)
    mats[mid]=mats[base].copy()
    mats[mid].name=label
    mats[mid]['web_material_id']=mid
    return mid
shelfMat=variant(0,'Cotton59 satin shelves')
bedMat=variant(0,'Cotton59 fitted mattress')
for nid in (886,887):set_material(nid,shelfMat)
set_material(869,bedMat)
finish(bedMat,(247,244,238),roughness=.89,clearcoat=0)
finish(shelfMat,(247,243,238),roughness=.48)
finish(88,roughness=.84)
for mid in (88,bedMat,shelfMat):
    data['materials'][mid]['userData']['upperContact']=True
    mats[mid]['web_user_data']=json.dumps(data['materials'][mid]['userData'])
    link(mid,'aoMap',shelfId)
# The existing room-wide light charts on the side walls run in opposite
# directions. Map fixed joinery and the switch base to the same coordinates.
for mid in (3,4):
    X=np.linspace(-1.8,3.18,896)[None,::(-1 if mid==3 else 1)]
    Z=np.linspace(0,2.65,512)[:,None]
    ao=np.ones((512,896))
    if mid==3:
        contact(-1.135,1.04,1.16,2.09,.102,.48)
        contact(.64,.326,2.,.50,.14,.40)
    else:
        contact(.86,1.12,.086,.086,.009,.36)
        contact(.86,1.116,.083,.085,.038,.16)
        for h,w in [(.738,.136),(1.205,.031),(1.645,.029)]:
            contact(-.76,h,.98,w,.065,.22)
    ao*=1-.18*np.exp(-((Z-2.59)/.072)**2)-.22*np.exp(-((Z-.083)/.064)**2)
    ao*=1-.17*np.exp(-((X+1.79)/.09)**2)
    wallId=texture('cotton59-wall-'+str(mid),ao,color=False)
    data['textures'][wallId].update(channel=1,wrapS=1001,wrapT=1001)
    link(mid,'aoMap',wallId)
assert not [im.name for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).exists()]
result=dict(protectedNodes=len(N)-len(geometry_changed|changed),geometry=sorted(geometry_changed),feet=feet,
            pillowDrop=gap,loft=max(p[1] for p in top)-bed,materials=sorted(vary))
data['statistics']['cotton59']=dict(parent='yard58',**result)
if not globals().get('preview_only'):
    details=copy.deepcopy(before['statistics']['exteriorRefinement'])
    report=save('cotton59',details,material_changes=vary,replacements=replacements)
    result.update(bytes=report['bytes'],triangles=data['statistics']['triangles'])
