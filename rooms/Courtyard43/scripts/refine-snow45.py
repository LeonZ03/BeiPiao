"""interior44 -> interior45, through Blender Lab MCP on the complete scene.
Dimensions and ageing of the visible courtyard are photo estimates. The roof
parapet, steelwork and fittings use existing surfaces as their datums.
"""
from pathlib import Path
import hashlib, json, math, random
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOM = HERE.parent
ROOT = ROOM.parents[1]
OUT = ROOT / 'room-site/dist/assets/rooms/Courtyard43/interior'
S, D = bpy.context.scene, bpy.data
src = ROOM / 'assets/full-room/Courtyard43-interior.blend'
assert Path(D.filepath).resolve() == src
parent = json.loads((OUT/'scene.json').read_text('utf8'))
assert S['web_revision'] == parent['revision'] == 'courtyard43-interior44'
assert S.unit_settings.scale_length == 1
bpy.context.preferences.filepaths.save_version = 0
rng, gen = random.Random(4345), np.random.default_rng(4345)
col = D.collections['C43_ZWinter']
root = D.objects['C43_ZWinter']
bars = D.objects['C43_Window_Exterior_SafetyBars']
def signature():
    return {o.name:(o.data,tuple(o.matrix_world.translation),tuple(s.material for s in o.material_slots))
            for o in S.objects if o.type=='MESH' and o!=bars and o.parent!=root}
other = signature()
def get(key):
    o = D.objects['C43_ZWinter_'+key]
    assert o.parent==root and o.data.users==1 and o.matrix_world.is_identity
    return o
def material(name, rgb, rough=.8, metal=0, fill=.06):
    m = D.materials.new('C43_ZWinter_'+name)
    m.use_nodes = True
    m['web_userData'] = json.dumps(dict(winterExterior=True))
    finish(m,rgb,rough,metal,fill)
    return m
def shader(m):
    return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def finish(m,rgb,rough,metal,fill):
    bs = shader(m)
    c = (*(pow(v/255,2.2) for v in rgb),1)
    for k,v in [('Base Color',c),('Roughness',rough),('Metallic',metal),('Emission Color',c),('Emission Strength',fill)]:
        bs.inputs[k].default_value=v
def pixels(name,arr,linear=False):
    h,w=arr.shape[:2]
    im=D.images.new('snow45-'+name,width=w,height=h,alpha=False)
    im.colorspace_settings.name='Non-Color' if linear else 'sRGB'
    rgba=np.ones((h,w,4),dtype='f')
    rgba[:,:,:3]=np.clip(arr[...,None] if arr.ndim==2 else arr,0,1)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw='//textures/snow45-'+name+'.png'
    im.file_format='PNG'
    im.save()
    return im
def image_node(m,im,role,secondary=False):
    tree=m.node_tree
    n=tree.nodes.new('ShaderNodeTexImage')
    n.image=im
    n.extension='EXTEND' if secondary or role=='glass' else 'REPEAT'
    uv=tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map='UV1' if secondary else 'UVMap'
    tree.links.new(uv.outputs[0],n.inputs[0])
    if role=='aoMap':
        n['web_map']=role
    elif role=='relief':
        bump=tree.nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.0018
        tree.links.new(n.outputs[0],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],shader(m).inputs['Normal'])
    else:
        tree.links.new(n.outputs[0],shader(m).inputs['Base Color'])
def noise(h,w,a,b):
    # Periodic, smoothly interpolated lattice, including the final texel.
    r=gen.normal(0,1,(a,b))
    def interp(target,count):
        x=np.arange(target)*count/target
        i=x.astype(int)
        q=x-i
        return i,(i+1)%count,q*q*(3-2*q)
    i,j,t=interp(w,b)
    u,v,f=interp(h,a)
    r=r[:,i]*(1-t)+r[:,j]*t
    return r[u]*(1-f[:,None])+r[v]*f[:,None]
def coords(v):
    return v.x,v.z,-v.y
def uvmap(me,func,second=False):
    layer=me.uv_layers.new(name='UV1' if second else 'UVMap') if second or not me.uv_layers else me.uv_layers[0]
    uv=layer.data
    for l in me.loops:
        uv[l.index].uv=func(*coords(me.vertices[l.vertex_index].co))
    me.uv_layers.active_index=0
def bounded(m,x,y,w,h,fall):
    # Compact smooth shadow of a rectangle including its penumbra.
    r=np.hypot(np.maximum(abs(m[0]-x)-w,0),np.maximum(abs(m[1]-y)-h,0))
    return np.exp(-r*r/fall**2)
def grid(bounds,h,w):
    x0,x1,y0,y1=bounds
    return np.linspace(x0,x1,w)[None,:],np.linspace(y0,y1,h)[:,None]
def chart(o,bounds,plane):
    x0,x1,y0,y1=bounds
    def uv(x,y,z):
        a,b=plane(x,y,z)
        return ((a-x0)/(x1-x0),(b-y0)/(y1-y0))
    uvmap(o.data,uv,True)

# Keep the actual cage and its welded junctions. The rail elsewhere in the
# room shares the original material, so replace this one material slot only.
assert bars.data.users==1
bars.data.materials[0]=material('Graphite_Enamel',(60,66,73),.68,.12,.03)
steel=get('Canopy_metal').data.materials[0]
rubber=get('ParkedBikes_dark').data.materials[0]
snow=get('CanopySnow_snow').data.materials[0]
bark=get('Trees_bark').data.materials[0]
trim=get('MainApartment_trim').data.materials[0]
finish(steel,(112,119,119),.65,.26,.08)
finish(trim,(212,215,210),.53,.07,.14)
finish(bark,(83,73,66),.9,0,.045)
finish(snow,(228,237,252),.92,0,.245)
finish(rubber,(38,42,47),.89,0,.04)
chalk=material('Chalked_Conduit',(187,182,169),.73,.08)
nickel=material('Dull_Nickel',(171,174,168),.48,.32)
rime=noise(256,256,42,42)*.09+noise(256,256,165,165)*.17
image_node(snow,pixels('rime',.5+rime,True),'relief')
granules=pixels('powder',np.array([.89,.922,.96])+rime[:,:,None]*.19)
image_node(snow,granules,'map')

# Web-space details collected into one mesh per surface type. The meshes use
# indexed rings, with caps only at the ends of a path.
class Batch:
    def __init__(self):
        self.v=[]; self.f=[]
    def path(self,points,r,sides=6,caps=True):
        pts=list(map(Vector,points))
        start=len(self.v)
        up=None
        for i,p in enumerate(pts):
            d=(pts[min(len(pts)-1,i+1)]-pts[max(0,i-1)]).normalized()
            if up is None:
                up=d.cross(Vector((0,1,0) if abs(d.y)<.9 else (1,0,0)))
            up=(up-d*up.dot(d)).normalized()
            v=d.cross(up)
            radius=r[i] if isinstance(r,(list,tuple)) else r
            for j in range(sides):
                a=math.tau*j/sides
                self.v.append(tuple(p+radius*(up*math.cos(a)+v*math.sin(a))))
            if i:
                b=start+(i-1)*sides
                for j in range(sides):
                    l=b+j;k=b+(j+1)%sides
                    self.f.append((l,k,k+sides,l+sides))
        if caps:
            self.f.extend([tuple(reversed(range(start,start+sides))),tuple(range(len(self.v)-sides,len(self.v)))])
    def save(self,name,m,smooth=True):
        full='C43_ZWinter_'+name
        me=D.meshes.new(full+'_45')
        me.from_pydata([(x,-z,y) for x,y,z in self.v],[],self.f)
        me.update()
        assert not me.validate() and min(p.area for p in me.polygons)>1e-12,full
        if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
        uvmap(me,lambda x,y,z:(x*1.8+z*.4,z*1.8+y))
        me.materials.append(m)
        if full in D.objects:
            o=get(name);o.data=me
        else:
            o=D.objects.new(full,me);col.objects.link(o);o.parent=root
            o['web_userData']=json.dumps(dict(winterExterior=True,noCollision=True,noShadow=True,layer=name))
        return o

# Window glass carries a shared 4 x 4 atlas of muted reflected sky, dim
# interiors, sheer panels and occasional blinds. A pane uses one entire cell.
h,w=128,192
Y,X=np.mgrid[:h,:w]/np.array([h-1,w-1])[:,None,None]
atlas=np.empty((4*h,4*w,3))
for k in range(16):
    tint=np.array([(57,73,83),(115,129,134),(37,45,53),(92,98,105)][k%4])
    a=(tint[None,None,:]+(Y-.5)[:,:,None]*[17,20,26])
    for j in range(5):
        u=(X>rng.random())&(Y<rng.uniform(.2,.95))
        a[u]+=rng.uniform(-10,7)
    for side,edge in [(X,rng.uniform(-.25,.45)),(1-X,rng.uniform(-.15,.45))]:
        if k in (0,6,11,15):edge=.56
        if k in (4,8,12):edge+=.19
        light=.9+.10*np.cos(side*101+np.cos(side*37)+Y*.95)+.035*np.sin(side*243)
        take=(side<edge+.018*np.sin(Y*5+k))&(Y<.975)
        a[take]=light[take,None]*np.array([(210,204,184),(164,171,174),(218,215,201),(182,190,179)][k%4])
    if k in (1,13):
        a[Y>.5]=np.repeat((140+12*np.cos(Y[Y>.5]*145))[:,None],3,axis=1)
    # Muted reflections cross the inner curtains. Glazing in the real
    # courtyard varies with the cloth behind it and the upper transom.
    a+=np.maximum(0,Y-.46)[:,:,None]*[13,17,24]
    a*=np.where(X>.56+.07*np.sin(k),.93,1.)[:,:,None]
    shade=1-.42*np.exp(-((1-Y)/.115)**2)-.14*np.exp(-(np.minimum(X,1-X)/.046)**2)
    atlas[k//4*h:(k//4+1)*h,k%4*w:(k%4+1)*w]=a*shade[:,:,None]/255
glass=pixels('panes',atlas)
for i in range(4):
    m=get('MainApartment_glass'+str(i)).data.materials[0]
    finish(m,(88,95,105),.47+.04*i,.045,.045)
    m['web_props']=json.dumps({'envMapIntensity':.26,'specularIntensity':.47})
    image_node(m,glass,'glass')

# Match the wall maps to the real openings, sill courses and condensers.
# web local (along wall, up, out) -> world. Derive every unit from the mesh.
wallgrain=noise(512,512,13,13)*.011+noise(512,512,68,68)*.015+noise(512,512,360,360)*.026
relief=pixels('stucco',.49+wallgrain*6,True)
vents,pipes,cords=Batch(),Batch(),Batch()

def blocks(me):
    # Connected parts are retained as whole pieces, including the fan blades.
    groups={i:[i] for i in range(len(me.vertices))}
    for e in me.edges:
        i,j=e.vertices
        a,b=groups[i],groups[j]
        if a is b:continue
        if len(a)<len(b):a,b=b,a
        a.extend(b)
        for k in b:groups[k]=a
    return [v for i,v in groups.items() if v[0]==i]
windows=units=0
for prefix,key,axis,origin,bounds,rgb in [
    ('MainApartment','MainApartment_plaster','front',-20,(-14.2,5.4,-3.12,13.08),(192,170,161)),
    ('LeftWing','LeftWing_cream','left',-8.8,(-16.4,-1.4,-3.12,3.88),(184,173,155)),
    ('RightDetails','RightBlock_rightwall','right',15,(-30,-6,-3.15,18.36),(193,171,165)),
    ('YellowGap','YellowGap_yellow','front',-35,(8.6,13.9,-3.12,4.68),(200,184,143)),
    ('FarTower','FarTower_rightwall','front',-32,(15.6,20.4,-3.12,24.88),(164,144,139))]:
    def world(u,y,t):
        if axis=='front':return u,y,origin+t
        return origin+t*(1 if axis=='left' else -1),y,u
    def local(v):
        x,y,z=coords(v)
        return (x,y,z-origin) if axis=='front' else (z,y,(x-origin)*(1 if axis=='left' else -1))
    def plane(x,y,z):return (x if axis=='front' else z,y)
    wall=get(key)
    m=material('Roughcast_'+prefix,rgb,.88,0,.09)
    wall.data.materials[0]=m
    H,W={'MainApartment':(768,960),'LeftWing':(320,640),'RightDetails':(576,640)}.get(prefix,(256,192))
    A,B=grid(bounds,H,W)
    plaster=1+noise(H,W,8,12)*.032+noise(H,W,22,54)*.035+noise(H,W,72,148)*.052+gen.normal(0,.053,(H,W))
    ao=np.ones_like(plaster)
    for i in range(4):
        me=get(prefix+'_glass'+str(i)).data
        uv=me.uv_layers[0].data
        for start in range(0,len(me.vertices),8):
            p=np.array([local(me.vertices[j].co) for j in range(start,start+8)])
            u,b,t=p.min(axis=0);du,db,_=np.ptp(p,axis=0)
            k=4*rng.randrange(4)+i
            if prefix=='MainApartment':
                k=(k+int(round((u+14)*.83))%3)%16
            for li in range(3*start,3*start+24):
                a,y,_=p[me.loops[li].vertex_index-start]
                uv[li].uv=((k%4+.03+.94*(a-u)/du)/4,(k//4+.03+.94*(y-b)/db)/4)
            windows+=1
            # The wet edge starts at the underside of this actual sill.
            drop=b-.155-B
            streak=np.clip(1+noise(1,W,1,max(20,W//3))*.65,.18,2)
            lip=(np.abs(A-u-du/2)<du/2+.09)
            plaster-=np.where((drop>0)&lip,.165*streak*np.exp(-abs(drop)/.41),0)
            ao-=.50*bounded((A,B),u+du/2,b-.162,du*.5+.036,.02,.12)
            ao-=.20*bounded((A,B),u+du/2,b+db*.5,du*.5+.04,db*.5,.077)
    me=get(prefix+'_trim').data
    mount=[]
    for start in range(0,len(me.vertices),8):
        vs=[me.vertices[j] for j in range(start,start+8)]
        p=np.array([local(v.co) for v in vs])
        a,y,t=p.mean(axis=0)
        w,h,d=np.ptp(p,axis=0)
        if .76<w<.80 and .47<h<.5:
            units+=1
            delta=rng.uniform(-.51,.22) if prefix=='MainApartment' else 0.
            scale=rng.choice([.87,.95,1.,1.035])
            mount.append((a,y,t,delta,scale))
            a+=delta
            # Mild variation in casing and placement, using a common transform
            # for the fan, snow cap and steel brackets below.
            ao-=.70*bounded((A,B),a,y-.10,.39,.23,.19)
            if y<-.55 or y>13.5:continue
            side=1 if rng.random()>.5 else -1
            pipes.path([world(a+side*u*scale,y+v,depth) for u,v,depth in
                    [(.36,0,t),(.46,0,t),(.51,.06,.11),(.51,.31,.056),(.55,.4,.042),(.61,.43,-.01)]],.024,5)
            for sign in (-1,1):
                vents.path([world(a+sign*.30*scale,y-.27,t+.115),world(a+sign*.30*scale,y-.488,-.01)],.018,4)
            for l in (-.105,-.035,.035,.105):
                reach=math.sqrt(.176**2-l*l)
                vents.path([world(a+(-.12+q*reach)*scale,y+l,t+.194) for q in (-1,1)],.009,4,False)
        elif h<.05 and w>1:
            # Tall panes alternate with high transoms.
            offset=rng.choice([-.17,0,.10,.21,.30])
            if prefix=='MainApartment' and round((a+14)/2.74+y)%3==0:
                offset=.364
            for v in vs:v.co.z+=offset
        elif w<.04 and 1.2<h<1.5:
            offset=rng.choice([-.13,-.09,-.025,.11,.14]) if prefix!='RightDetails' else 0
            for v in vs:
                if axis=='front':v.co.x+=offset
                else:v.co.y-=offset
    me.update()
    for suffix in ('trim','dark','metal','snow'):
        body=get(prefix+'_'+suffix).data
        for ids in blocks(body):
            vlist=[body.vertices[i] for i in ids]
            center=np.mean([local(v.co) for v in vlist],axis=0)
            for a,y,t,du,scale in mount:
                if abs(center[0]-a)<.34 and abs(center[1]-y)<.304 and abs(center[2]-t)<.2:
                    for v in vlist:
                        u,b,d=local(v.co)
                        x_,y_,z_=world(a+du+(u-a)*scale,b,d)
                        v.co=(x_,-z_,y_)
                    break
        body.update()
    # A subtle local falloff beside blind corners and a stronger occlusion
    # beneath each sill. The building outlines stay fixed in world space.
    ao-=.22*np.exp(-((A-bounds[0])/.78)**2)
    chart(wall,bounds,plane)
    uvmap(wall.data,lambda x,y,z:((plane(x,y,z)[0]+.24)/3,y/3))
    image_node(m,pixels(prefix+'-wall',plaster[:,:,None]*np.array(rgb)/255),'wall',True)
    image_node(m,relief,'relief')
    image_node(m,pixels(prefix+'-shade',np.clip(ao,.25,1),True),'aoMap',True)
    # Subtle occlusion in cloudy sky and snow bounce on the courtyard side.
    m['web_props']=json.dumps({'aoMapIntensity':1.})
assert windows==123 and units>50,(windows,units)
vents.save('Vents45',nickel)
pipes.save('LineSets45',chalk)

# Two distinct roof edges. Keep the foundations fixed. Expose the shaded
# fascia under the rear cap and tuck the tops of its existing clerestories in.
lift=.49
base=get('LowRoof_concrete').data
for v in base.vertices:
    if v.co.z>-.55:v.co.z+=lift
base.update()
for suffix in ('dark','metal'):
    me=get('LowRoof_'+suffix).data
    for v in me.vertices:
        if -1.55<v.co.z<-.74:
            v.co.z+=lift+.13
        elif -.73<v.co.z<-.54:
            v.co.z+=lift
        elif -.53<v.co.z<-.49:
            v.co.z+=lift-.06
    me.update()
for lane in range(2):
    # Thin slack lines between the opposing walls above the flat roof.
    cords.path([(-8.82+23.84*i/22,1.63+lane*.13-.37*math.sin(i*math.pi/22)+.015*i,
                -13.88-lane*.036-1.27*i/22+.17*math.sin(i*math.pi/22)) for i in range(23)],.012,5)
cords.save('Utility45',rubber)
for name,up in [('LowRoofSnow_snow',lift),('CorrugatedRoofSnow_snow',0)]:
    me=get(name).data
    front=min(v.co.y for v in me.vertices)
    for i,v in enumerate(me.vertices):
        x,vz,y=v.co
        top=i<len(me.vertices)//2
        edge=vz-front<.001
        if edge:
            v.co.y-=.017+.01*math.sin(3.9*x)+rng.uniform(-.004,.004)
        v.co.z+=up
        if top:
            if not up:v.co.z-=.019*math.cos(x*math.tau/.19)
            v.co.z+=.013*math.cos(3.1*x+vz)+rng.uniform(-.005,.005)-.023*edge
        elif edge:v.co.z-=rng.uniform(.001,.011)
    me.update()
# The ledge has a dark weather strip, lighter render below and a cable
# shadow. Reuse the real fascia instead of painting a strip across the view.
fascia=get('LowRoof_concrete')
cement=material('Roof_Render',(158,154,149),.86,0,.09)
fascia.data.materials[0]=cement
U,V=grid((-11.1,11.3,-1.08,.16),128,1024)
value=(1+.043*noise(128,1024,5,135)+gen.normal(0,.061,(128,1024)))
value-=.24*np.exp(-((V+.075)/.064)**2)+.0001*U
value-=np.where(V>-.046,.27+.11*noise(128,1024,9,87),0)
chart(fascia,(-11.1,11.3,-1.08,.16),lambda x,y,z:(x,y))
image_node(cement,pixels('roof',value[:,:,None]*[.686,.674,.662]),'wall',True)
# Crown each beam with a packed ridge flattened underneath. The grid cells
# remain geometry openings. Avoid duplicating any submerged flat snow plane.
drifts=Batch()
for indices in blocks(get('CanopySnow_snow').data):
    old=get('CanopySnow_snow').data
    q=np.array([coords(old.vertices[i].co) for i in indices])
    axis=int(np.argmax(np.ptp(q,axis=0)))
    a=q.mean(axis=0)
    n=round(np.ptp(q[:,axis])/.143)
    first=len(drifts.v)
    for i,d in enumerate(np.linspace(q[:,axis].min(),q[:,axis].max(),n+1)):
        a[axis]=d
        r=.044+.003*math.sin(d*7)+rng.uniform(-.002,.002)
        for j in range(9):
            ang=j*math.tau/9
            p=a.copy()
            p[2-axis]+=r*math.cos(ang)*(1 if axis==2 else -1)
            p[1]+=.005+.034*math.sin(ang)+.004*math.sin(d*5+ang)+rng.uniform(-.001,.001)
            drifts.v.append(tuple(p))
            if i:
                k=first+(i-1)*9
                l=k+j;b=k+(j+1)%9
                drifts.f.append((l,b,b+9,l+9))
    drifts.f.extend([tuple(reversed(range(first,first+9))),tuple(range(first+n*9,first+n*9+9))])
drifts.save('CanopySnow_snow',snow)

# Keep the original rooted branches. Extend the outermost forks, with a
# generous taper and unequal lengths; branch-tip shading comes from normals.
wood=Batch()
me=get('Trees_bark').data
assert len(me.vertices)==335*14
for i in range(0,len(me.vertices),14):
    vs=[me.vertices[k] for k in range(i,i+14)]
    a,b=[sum((Vector(coords(v.co)) for v in ring),Vector())/7 for ring in (vs[:7],vs[7:])]
    radius=(Vector(coords(vs[-1].co))-b).length
    if radius>.011:continue
    d=(b-a).normalized()
    for j in (-1,1):
        branch=(d+Vector((j*rng.uniform(.35,1.15),.08,rng.uniform(-.75,.75)))).normalized()
        length=rng.uniform(.32,.82)
        elbow=b+branch*length*.49
        tip=b+branch*length+Vector((.06,.14,.01))
        wood.path([b,elbow,tip],[.011,.007,.002],4,False)
        side=Vector((-j*rng.uniform(.07,.27),rng.uniform(.12,.39),rng.uniform(-.18,.18)))
        wood.path([elbow,elbow+side+branch*.11],[.006,.0018],3,False)
        if j==1:
            wood.path([tip,tip+side*.67],[.003,.0015],3,False)
wood.save('BranchTips45',bark)

# The six existing scooters retain their wheel centres. Match the tyre
# contact patches to the interpolated surface instead of a nominal plane.
from mathutils.bvhtree import BVHTree
ground=get('GroundSnow_snow')
bvh=BVHTree.FromObject(ground,bpy.context.evaluated_depsgraph_get())
vehicles=get('ParkedBikes_vehicle')
centres=[]
for ids in blocks(vehicles.data):
    x,_,z=np.mean([coords(vehicles.data.vertices[i].co) for i in ids],axis=0)
    centres.append((x,z))
assert len(centres)==6
def rise(x,z):return bvh.ray_cast((x,-z,0),(0,0,-1))[0].z
# Stagger the same six vehicles within the existing parking bays. Some
# handlebars are now visible from eye level, as in the reference. Leave
# clearance between the rear tyres and the low roof, even on oblique views.
parked=[(x,[-5.41,-5.13,-5.51,-5.37,-5.02,-5.46][i]) for i,(x,z) in enumerate(centres)]
for key in ['dark','metal','vehicle','seat','snow']:
    ob=get('ParkedBikes_'+key)
    for v in ob.data.vertices:
        x,y,z=coords(v.co)
        a,b=min(centres,key=lambda p:abs(p[0]-x))
        dz=parked[centres.index((a,b))][1]-b
        v.co.y-=dz
        blend=(z-b)/1.1+.5
        b+=dz
        v.co.z+=rise(a,b-.55)*(1-blend)+rise(a,b+.55)*blend+3.085
    ob.data.update()
centres=parked
spokes,tyres,paint=Batch(),Batch(),Batch()
bounds=(-7,7,-9,-1.2)
X,Z=grid(bounds,320,512)
shade=.92-.46*np.exp(-((Z+8.15)/1.16)**2)-.19*np.exp(-((Z+1.3)/.66)**2)
shade=shade+0*X
for i,(x,z) in enumerate(centres):
    y=rise(x,z)
    shade-=.40*np.exp(-((X-x)/.45)**2-((Z-z)/1.04)**2)
    for h in [-.55,.55]:
        a=rise(x,z+h)+.25
        shade-=.44*np.exp(-((X-x)/.14)**2-((Z-z-h)/.27)**2)
        def rim(angle,r=.17):return (x,a+r*math.cos(angle),z+h+r*math.sin(angle))
        spokes.path([rim(j*math.tau/16) for j in range(17)],.014,5,False)
        for j in range(5):spokes.path([(x,a,z+h),rim(j*math.tau/5)],.008,4,False)
        paint.path([rim(j*.21,.262) for j in range(-6,7)],.035,6)
    for s in [-1,1]:
        spokes.path([(x+s*.067,y+.25,z+.55),(x+s*.063,y+.59,z+.5),(x,y+.68,z+.5)],.016)
        tyres.path([(x+s*.19,y+1.01,z+.47),(x+s*.325,y+1.017,z+.48)],.027)
        paint.path([(x+s*.06,y+.25,z-.55),(x+s*.149,y+.61,z-.33),(x+s*.13,y+.605,z+.025)],.019)
        spokes.path([(x+s*.13,y+.62,z-.35),(x+s*.17,y+.79,z-.48),(x+s*.17,y+.8,z-.64),(x,y+.8,z-.64)],.015)
    paint.path([(x,y+.38,z+.1),(x,y+.34,z+.425),(x,y+.79,z+.5),(x,y+.94,z+.47)],[.085,.10,.089,.042],8)
    spokes.path([(x,y+.965,z+.525),(x,y+.965,z+.605)],.075,10)
    if i%2:
        tyres.path([(x,y+.75,z-.473),(x,y+.93,z-.53),(x,y+1.03,z-.55)],[.07,.122,.09],8)
spokes.save('ParkedBikes_details45',nickel)
tyres.save('ParkedBikes_grips45',rubber)
paint.save('ParkedBikes_fender45',material('Enamel',(77,88,94),.36,.19))
# Diffuse courtyard shade is local to the ground under the mesh. Its UV
# stops at the parking bay, with no effect on roofs, interior or snowfall.
groundMat=material('SnowUnderCanopy',(220,226,230),.96,0,.045)
ground.data.materials[0]=groundMat
chart(ground,bounds,lambda x,y,z:(x,z))
image_node(groundMat,pixels('parking',np.clip(shade,.14,1),True),'aoMap',True)
image_node(groundMat,pixels('packing',np.clip(.43+shade*.53,.33,1)),'powder',True)
bpy.context.view_layer.update()
assert other==signature()
assert not [i.name for i in D.images if i.source=='FILE' and i.filepath and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()]
S['parent_web_revision']=S['web_revision']
S['web_revision']='courtyard43-interior45'
S['snow45']=json.dumps(dict(parent=parent['revision'],windows=windows,units=units,protected=len(other),heightEstimate=lift))
result=dict(revision=S['web_revision'],windows=windows,units=units,protected=len(other))
if not globals().get('preview_only'):
    component=ROOM/'assets/winter-exterior/Courtyard43-winter-exterior.blend'
    D.libraries.write(str(component),{col},path_remap='RELATIVE',fake_user=True,compress=True)
    components=json.loads(S['components'])
    for item in components:
        if item['component']=='winter-exterior':item['sha256']=hashlib.sha256(component.read_bytes()).hexdigest()
    S['components']=json.dumps(components)
    ex=HERE/'export-interior.py'
    ns={'__file__':str(ex),'__name__':'snow45'}
    exec(compile(ex.read_text('utf8'),str(ex),'exec'),ns)
    report=ns['export_interior']()
    result.update(statistics=report['statistics'],compressed=(OUT/'geometry.bin.gz').stat().st_size)
    bpy.ops.wm.save_as_mainfile(filepath=str(src),compress=True)
