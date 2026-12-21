"""join43 to interior44, via Blender Lab MCP. Run bake-north44.py first.
All offsets are in metres. The shell, hinges and desk footprint stay fixed.
"""
from pathlib import Path
import json, hashlib, math
import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
BAKE=False
exec(compile((HERE/'bake-north44.py').read_text('utf8'),'bake-north44.py','exec'))
D=bpy.data
assert Path(D.filepath).name=='Courtyard43-interior.blend'
assert all((TEX/f'north44-{k}.png').is_file() for k in PLANES)
bpy.context.preferences.filepaths.save_version=0
def obj(s):return D.objects['C43_'+s]
def geometry(o):
    digest=hashlib.sha256(repr((tuple(o.matrix_world),o.parent,o.get('c43_interaction'))).encode())
    if o.type=='MESH':
        v=np.empty(3*len(o.data.vertices),'f')
        o.data.vertices.foreach_get('co',v);digest.update(v.tobytes())
    return digest.hexdigest()
before={o.name:geometry(o) for o in SCENE.objects}
def smooth(a):
    b=np.clip(a,0,1)
    return b*b*(3-2*b)
def sq(v):return np.exp(-v*v)
def alter(name,fn):
    ob=obj(name);me=ob.data
    assert me.users==1 and not me.shape_keys
    a=np.array([(ob.matrix_world@v.co)[:] for v in me.vertices])
    x,y,h=fn(a[:,0],-a[:,1],a[:,2])
    inv=ob.matrix_world.inverted()
    for vertex,point in zip(me.vertices,np.stack((x,-y,h),axis=-1)):
        vertex.co=inv@Vector(point)
    me.update()

def quilt(x,z,h):
    # A broad ridge from the pulled foot corner, plus diverging side creases.
    # Replace the previous height profile, keeping registered print UVs.
    u=(x+1.389)/1.788;v=(z-1.323)/1.397
    dist=np.minimum(np.minimum(u,1-u)*1.788,np.minimum(v,1-v)*1.397)
    edge=smooth(dist/.11)
    b=np.clip(np.sin(np.pi*u)*np.sin(np.pi*v),0,1)
    q=v-.13-.53*u-.064*np.sin(4.4*u+.1)
    radial=.092*sq(q/.090)-.031*sq((q-.108)/.052)
    radial+=.035*sq((q+.141)/.048)*sq((u-.65)/.30)
    radial*=sq((u-.56)/.41)
    collapse=(.052*sq((v-.79+.30*u+.026*np.sin(u*9))/.071)
              -.021*sq((v-.71+.30*u)/.045))*sq((u-.24)/.26)
    folds=np.zeros_like(h)
    for cx,cz,angle,radius,width,amount,bend in [
        (.83,.39,.71,.245,.025,.024,.55),(.88,.32,.39,.16,.018,.014,.48),
        (.74,.57,.89,.24,.031,.029,-.6),(.57,.62,1.18,.18,.026,.017,.27),
        (.36,.36,-.86,.22,.022,.016,.8),(.30,.29,-.50,.16,.021,.022,.9),
        (.44,.84,.22,.25,.032,.025,-.7),(.28,.78,.38,.135,.022,.014,.8),
        (.12,.42,1.19,.16,.033,.020,.53),(.66,.14,-.7,.18,.028,.019,-.42),
        (.93,.82,-.65,.145,.026,.024,-.35),(.067,.14,.62,.118,.015,.011,.65),
        (.64,.49,.69,.21,.017,.012,-.5),(.86,.12,1.21,.12,.016,.012,-.44)]:
        c=math.cos(angle);s=math.sin(angle)
        a=(u-cx)*c+(v-cz)*s
        d=(-(u-cx)*s+(v-cz)*c+bend*a*a)/width
        folds+=amount*sq(a/radius)*(sq(d)-.55*sq((d+1.36)/.85))
    # Rounded compressed seam fading to a shallow undercut at the foot.
    rim=.011*sq((dist-.031)/.017)-.005*sq((dist-.063)/.013)
    gather=.003*(np.sin(z*54+x*17)+.48*np.sin(x*74+z*13))*sq((dist-.044)/.076)
    top=.584+.019*smooth(dist/.045)+.043*b**.59+rim+gather
    top+=(radial+collapse+folds)*(.23+.77*edge)
    underside=.55765+.003*(1-edge)+.24*np.maximum(0,radial-.021)*edge
    lift=.008*(np.cos(z*11+.5)+.42*np.sin(x*19))*sq((1-u)/.03)
    x=x-.010*sq((1-u)/.045)*np.cos(12*v)+.006*sq(u/.07)*np.sin(z*14)
    z=z+.006*np.cos(x*12+z)*sq(np.minimum(v,1-v)/.06)
    top+=lift
    if len(h)==2400: # seam centre lies on the outer fabric wall
        new=top-.005+(h-.573)
    else:
        new=np.where(np.arange(len(h))<len(h)//2,top,underside)
        assert (top-underside).min()>.009 and min(x)>-1.41 and max(x)<.419
    return x,z,new
for n in ['FloralDuvet','FloralDuvetSewnHem']:alter(n,quilt)

def pillow(x,z,h):
    u=(x+1.703)/.213;v=(z-2.03)/.328
    weight=smooth((h-.558)/.056)
    # Fan small pinch folds away from sewn corners into the lower-tension middle.
    ridges=np.zeros_like(h)
    for side in (-1,1):
        for k in range(5):
            axis=v+.75-k*.348+side*.17*(1-abs(u))+.03*np.sin(8*u+k)
            ridges+=sq((u-side*.77)/.26)*(.006*sq(axis/.042)-.004*sq((axis+.042)/.033))
        ridges+=.006*sq((v-side*.82)/.16)*np.sin(24*u+v*4)
    return x+.003*weight*np.sin(z*43)*u,z+.002*weight*v*np.sin(22*x),h+weight*(ridges+
        .017*sq((u-.22)/.49)*sq((v+.2)/.83)-.009*sq((u+.19)/.36)*sq(v/.43)+.006*u*v)
for name in ['CottonPillow','PillowPipedSeam']:alter(name,pillow)

# Lower cloth settles under its own weight. The header, rod, centre overlap,
# side seams and supported hem height remain unchanged in both shapes.
for side in ('Left','Right'):
    me=obj('Curtain_'+side).data
    assert me.users==1
    for key in me.shape_keys.key_blocks:
        for idx,p in enumerate(key.data):
            row,col=divmod(idx%(65*121),121)
            u=col/120;v=row/64
            fade=math.sin(math.pi*u)**2*min(1,max(0,(v-.15)/.58))
            p.co.y-=fade*(.005*math.sin(20*u+v*4)+.002*math.cos(52*u-2*v))
            p.co.x+=.0038*fade*math.sin(12*u+4*v)
    for v,p in zip(me.vertices,me.shape_keys.key_blocks['Basis'].data):v.co=p.co
    me.update()

# Restrained, repeatable microstructure. The colour and normal fields share
# annual ring coordinates; changing the viewing angle reveals the same grain.
rng=np.random.default_rng(4401)
def noise(h,w,a,b):
    grid=rng.uniform(-1,1,(a,b))
    x=np.arange(w)*b/w;y=np.arange(h)*a/h
    u=x.astype(int);v=y.astype(int)
    x=smooth(x-u);y=smooth(y-v)[:,None]
    f=grid[:,u]*(1-x)+grid[:,(u+1)%b]*x
    return f[v]*(1-y)+f[(v+1)%a]*y

def tex(mat,name,uv='UVMap',scale=1,color=False):
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    n=nodes.new('ShaderNodeTexImage')
    path=TEX/(name+'.png')
    im=D.images.load(str(path),check_existing=True)
    im.filepath=bpy.path.relpath(str(path))
    im.colorspace_settings.name='sRGB' if color else 'Non-Color'
    n.image=im
    coord=nodes.new('ShaderNodeUVMap');coord.uv_map=uv
    f=coord.outputs[0]
    if scale!=1:
        mapping=nodes.new('ShaderNodeMapping')
        mapping.inputs['Scale'].default_value=(scale,scale,1)
        link(f,mapping.inputs['Vector']);f=mapping.outputs[0]
    link(f,n.inputs['Vector'])
    return n
def props(m,**cfg):
    prior=json.loads(m.get('web_props','{}'))
    prior.update(cfg)
    m['web_props']=json.dumps(prior)
def shader(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def socket(m,n,role):
    m.node_tree.links.new(n.outputs['Color'],shader(m).inputs[role])
def rough(m,name,scale):
    socket(m,tex(m,name,scale=scale),'Roughness')
    props(m,roughness=1.)
def paint(m,base):
    shader(m).inputs['Base Color'].default_value=(*base,1)
    props(m,color=list(base))
def relief(m,name,scale,distance):
    n=tex(m,name,scale=scale)
    b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Distance'].default_value=distance
    link=m.node_tree.links.new
    link(n.outputs['Color'],b.inputs['Height']);link(b.outputs['Normal'],shader(m).inputs['Normal'])

for kind,base,depth in [('paint',.49,.071),('plaster',.86,.065),('linen',.88,.057)]:
    h=w=384
    field=noise(h,w,30,31)*.35+noise(h,w,100,108)*.36+noise(h,w,h,w)*.65
    if kind=='linen':
        field+=noise(h,w,h,6)*.36+noise(h,w,10,w)*.39
    save_linear('north44-'+kind,base+depth*field)
save_linear('north44-roll',.5+field*.22+noise(h,w,16,18)*.11)
for m in list(D.materials):
    if not m.users or not m.use_nodes:continue
    name=m.name
    if name=='C43_Warm_white_plaster' or ('Wall_' in name and 'contact_material' in name):
        rough(m,'north44-plaster',7)
        relief(m,'north44-roll',6,.00038)
        props(m,color=[.977,.95,.913],specularIntensity=.23)
    elif any(k in name for k in ('WarmWhiteLaminate_07','Counter_Ivory_Paint','Chair18_WhiteShell','Counter_Blue_Inset')):
        rough(m,'north44-paint',4)
        if 'Blue_Inset' in name:paint(m,(.076,.238,.268))
        if 'WarmWhite' in name:paint(m,(.65,.604,.527))
        if 'Chair18' in name:paint(m,(.754,.764,.72))
    elif 'MatteHeavyCloth24' in name:
        # A broad, dry grazing highlight; the curtains are still opaque.
        props(m,roughness=.97,specularIntensity=.155,envMapIntensity=.29,
              color=[.8,.78,.755],sheen=.075,sheenColor=[.28,.26,.24])
        shader(m).inputs['Sheen Weight'].default_value=.075
        shader(m).inputs['Sheen Tint'].default_value=(.28,.26,.24,1)
    elif any(k in name for k in ('Textile_PlainCotton','Textile_FloralCotton','Chair15_BlackThinSeat')):
        rough(m,'north44-linen',5)
        props(m,sheen=.16,sheenColor=[.68,.65,.57],specularIntensity=.26)
        shader(m).inputs['Sheen Weight'].default_value=.16
        if 'Floral' in name:props(m,color=[.957,.948,.927])
    elif 'Counter_Recess_Backing' in name:
        paint(m,(.108,.093,.079))
floor=obj('Floor_RedBrown_Boards').data.materials[0]
w,h=512,1024
y,x=np.mgrid[0:h,0:w];x=x/w;y=y/h
bend=.022*noise(h,w,3,8)+.007*noise(h,w,8,10)+.012*np.sin(2*math.pi*(y+x*2))
grain=x+bend+.0013*noise(h,w,16,24)
ring=np.sin(math.tau*(grain*32+.56*noise(h,w,4,20)))
pore=noise(h,w,26,320)
fiber=noise(h,w,92,384)
streak=.038*noise(h,w,5,40)+.026*noise(h,w,3,9)+.016*ring+.012*fiber+.018*pore
rgb=np.array([.47,.283,.194])[None,None,:]+streak[:,:,None]*np.array([1,.91,.74])
save_linear('north44-walnut',rgb)
save_linear('north44-satin',.355-.36*streak+.042*pore+.038*fiber)
dx,dy=np.gradient(.022*ring+.04*fiber+.037*pore)
save_linear('north44-pores',np.stack([.5-dy,.5-dx,np.sqrt(np.maximum(0,.25-dy**2-dx**2))+.5],axis=-1))
socket(floor,tex(floor,'north44-walnut',color=True),'Base Color')
rough(floor,'north44-satin',1)
normal=next(n for n in floor.node_tree.nodes if n.type=='NORMAL_MAP')
floor.node_tree.links.new(tex(floor,'north44-pores').outputs['Color'],normal.inputs['Color'])
normal.inputs['Strength'].default_value=.65
props(floor,clearcoat=.052,clearcoatRoughness=.36,specularIntensity=.63)
floor_obj=obj('Floor_RedBrown_Boards')
# Board grain runs with the long side. Different planks start at different points.
me=floor_obj.data
a=np.array([(floor_obj.matrix_world@v.co)[:] for v in me.vertices])
uv=me.uv_layers.active
import bmesh
bm=bmesh.new();bm.from_mesh(me)
bm.verts.ensure_lookup_table()
chart=np.zeros((len(a),2))
for v in bm.verts:
    if v.tag:continue
    stack=[v];v.tag=True;ids=[]
    while stack:
        b=stack.pop();ids.append(b.index)
        for e in b.link_edges:
            c=e.other_vert(b)
            if not c.tag:c.tag=True;stack.append(c)
    pl=a[ids,:2]
    axis=int(np.argmax(np.ptp(pl,axis=0)))
    chart[ids,0]=pl[:,1-axis]/.49+rng.random()
    chart[ids,1]=pl[:,axis]/1.64+rng.random()
bm.free()
for l in me.loops:uv.data[l.index].uv=chart[l.vertex_index]

for key,(i,j,lo,hi,bt,tp,z,side) in PLANES.items():
    objs=[obj(key)]
    if key=='Wall_Entry_Left':objs.extend([obj('Wall_Entry_Header'),obj('Wall_Entry_Right')])
    old=objs[0].data.materials[0]
    m=old.copy()
    m.name=old.name+'_North44_'+key
    for o in objs:
        assert o.data.users==1
        o.data.materials[0]=m
        me=o.data
        uv1=me.uv_layers.get('UV1') or me.uv_layers.new(name='UV1')
        me.uv_layers.active_index=0
        for l in me.loops:
            v=o.matrix_world@me.vertices[l.vertex_index].co
            uv1.data[l.index].uv=((v[i]-lo)/(hi-lo),(v[j]-bt)/(tp-bt))
    for n in list(m.node_tree.nodes):
        if n.get('web_map') in ('aoMap','lightMap'):m.node_tree.nodes.remove(n)
    for role in ('aoMap','lightMap'):
        n=tex(m,'north44-'+key,'UV1');n.extension='EXTEND';n['web_map']=role;n.label=role
    user=json.loads(m.get('web_userData','{}'))
    user['northBake']=key
    m['web_userData']=json.dumps(user)
    props(m,aoMapIntensity=.81,lightMapIntensity=1.)
bpy.context.view_layer.update()
changed=[o.name for o in SCENE.objects if before[o.name]!=geometry(o)]
assert set(changed)<=set('C43_'+s for s in ['FloralDuvet','FloralDuvetSewnHem','CottonPillow','PillowPipedSeam','Curtain_Left','Curtain_Right'])
assert len(changed)>=4
assert not [im.name for im in D.images if im.source=='FILE' and im.filepath and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).is_file()]
SCENE['parent_web_revision']=SCENE['web_revision']
SCENE['web_revision']='courtyard43-interior44'
SCENE['north44']=json.dumps(dict(geometry=changed,unchanged=len(before)-len(changed),bakes=list(PLANES)))
ex=HERE/'export-interior.py';ns={'__file__':str(ex)}
exec(compile(ex.read_text('utf8'),str(ex),'exec'),ns)
report=ns['export_interior']()
bpy.ops.wm.save_as_mainfile(filepath=D.filepath,compress=True)
result=dict(revision=SCENE['web_revision'],statistics=report['statistics'],targets=changed,charts=len(PLANES))
