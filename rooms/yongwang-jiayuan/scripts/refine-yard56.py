"""Yard seen from street height, incremental on moto54. Run via Blender Lab MCP.
The parked vehicle details are photo estimates, sharing one mesh per finish.
Coordinates here use the web X/up/Z convention of exterior-authoring.py.
"""
from pathlib import Path
HERE=Path(__file__).resolve().parent
exec(compile((HERE/'exterior-authoring.py').read_text('utf8'),'exterior-authoring.py','exec'))
import random
from math import sin, cos, pi, tau
from collections import defaultdict
from mathutils.bvhtree import BVHTree
assert before['revision']==bpy.context.scene['web_revision']=='moto54'
floor=-9.3825
road=-9.3965
rand=random.Random(56)
rng=np.random.default_rng(56)
def noise(k,n=512):
    u=np.arange(n)*k/n
    i=u.astype(int);j=(i+1)%k
    f=u-i;f=f*f*(3-2*f)
    a=rng.standard_normal((k,k));b=a[:,i]*(1-f)+a[:,j]*f
    return (b[i].T*(1-f)+b[j].T*f).T
mineral=noise(5)*.043+noise(14)*.031+noise(44)*.025+noise(113)*.024+noise(240)*.028
grain=noise(512)
stone=texture('yard56-stone',np.clip(.83+mineral+grain*.077-np.maximum(0,-grain-1.6)*.2,.2,1))
height=texture('yard56-relief',.5+mineral+grain*.12, color=False)
bark=noise(8)+.65*noise(17)+.35*noise(43)+.19*noise(90)+.11*grain
plane=np.array([[.25,.215,.17],[.43,.37,.29],[.59,.53,.42],[.71,.67,.56]])
barkmap=texture('yard56-bark',plane[np.digitize(bark,[-1.37,.15,1.14])]+(mineral*.54+grain*.045)[:,:,None])
def mat(name,col,r=.75,m=0,uv='',albedo=stone):
    maps={'map':albedo,'bumpMap':height} if uv else {}
    return material('Yard / '+name,238,col,r,maps,metalness=m,bumpScale=.0021 if uv=='render' else .0012,
                    side=2,metadata=dict(revision='yard56',yardSurface=uv or 'paint'))
paver=mat('jointed cement',(.83,.805,.77),.86,uv='paving')
lane=mat('aggregate cement',(.615,.613,.592),.93,uv='lane')
render=mat('lime cement render',(.88,.81,.713),.91,uv='render')
edging=mat('formed cement',(.69,.674,.634),.82,uv='edging')
earth=mat('soil',(.42,.339,.255),1,uv='soil')
wood=mat('mottled bark',(.98,.97,.94),.92,uv='bark',albedo=barkmap)
iron=mat('oxidized steel',(.274,.244,.213),.64,.43)
steel=mat('brushed alloy',(.655,.645,.605),.34,.71)
tyre=mat('rubber',(.105,.097,.089),.81)
enamel=mat('black bicycle lacquer',(.143,.158,.168),.33,.38)
glaze=mat('scooter pearl',(.89,.868,.79),.27,.16)
leather=mat('saddle',(.182,.153,.13),.57)
red=mat('reflectors',(.68,.104,.06),.29,.11)
pine=mat('painted steel',(.185,.229,.211),.54,.27,'edging')
door=mat('pressed steel',(.227,.234,.233),.55,.31,'edging')
glass=mat('distant glazing',(.215,.268,.299),.27,.35)
leaves=[mat('leaves '+str(k),c) for k,c in enumerate([(.21,.32,.119),(.34,.437,.18),(.462,.551,.234),(.54,.44,.239),(.715,.619,.352)])]
N=data['nodes']
def tag(i,**meta):
    changed.add(i)
    N[i]['userData'].update(meta)
    obs[i]['web_user_data']=json.dumps(N[i]['userData'])
def hide(i):
    changed.add(i);N[i]['visible']=False;obs[i].hide_render=True;obs[i].hide_set(True)
for i in (193,194):set_material(i,lane)
for i in (195,2044):set_material(i,paver)
for i in (250,251,351):set_material(i,render)
for i in (641,646,651):set_material(i,wood)
for i in (346,365):set_material(i,door)
for i in (196,197,*range(234,249)):
    set_material(i,earth if i in (234,239,244) else edging)
# Replace the raised joint strips and detached oval contact decals.
for i in (*range(198,234),*range(1947,1953)):hide(i)
exec(compile((HERE/'yard-geometry.py').read_text('utf8'),'yard-geometry.py','exec'))
# A shared detailed bike and step-through. Parking anchors remain independent.
bikes=(655,679,703);scooters=(727,735,742)
for i in bikes+scooters:
    o=obs[i]
    for n in N:
        if n['parent']==i:
            tag(n['id'],yardProxy=True)
            obs[n['id']].hide_render=True
    tag(i,dynamic=True)
    # Clear the annex corner and the tree guard with both wheels on paving.
    if i==655:o.location.x=-4.62
    if i==727:o.location.x=3.44
    o.location.z=floor if i in bikes+(727,) else road
    bpy.context.view_layer.update()
    N[i]['matrix']=flat(C.inverted()@o.matrix_local@C)
for x in (-.526,.526):
    a=(x,.334,0)
    rim(tyre,*a,.313,.021,k=56,n=10)
    rim(steel,*a,.289,.009,k=48)
    rim(enamel,*a,.352,.012,.43,.19,k=25)
    tube(steel,(x,.334,-.064),(x,.334,.064),.022,12)
    for i in range(32):
        angle=i*tau/32
        tube(steel,(x,.334,.032*(-1)**i),(x+.29*cos(angle),.334+.29*sin(angle),0),.00165,4,cap=False)
    for j in (-1,1):
        z=.046*j
        tube(steel,(x,.334,z),(x-.281,.545,.014*j),.0035,5)
        tube(steel,(x,.334,z),(x+.272,.556,.014*j),.0035,5)
        if x<0:
            tube(enamel,(x,.334,z),(-.13,.799,.014*j),.010)
            tube(enamel,(x,.334,z),(-.012,.298,.032*j),.012)
            tube(steel,(x,.335,z),(-.685,.728,.058*j),.006)
            tube(steel,(-.751,.728,.058*j),(-.17,.727,.058*j),.007)
        else:path(enamel,.013,(x,.334,z),(.494,.395,z),(.416,.671,j*.017))
for a,b,r in [((-.14,.79,0),(.37,.793,0),.016),((-.009,.295,0),(.404,.714,0),.018),
              ((-.009,.295,0),(-.142,.835,0),.017),((.414,.666,0),(.36,.854,0),.021)]:
    tube(enamel,a,b,r,12)
for x in (-.749,-.62,-.464,-.31,-.18):tube(steel,(x,.728,-.058),(x,.728,.058),.005)
tube(red,(-.762,.705,-.04),(-.762,.705,.04),.018)
tube(steel,(-.129,.781,0),(-.159,.888,0),.012)
quadric(leather,-.162,.881,0,.119,.039,.082)
path(steel,.012,(.36,.854,0),(.33,.957,0),(.399,.984,0))
path(steel,.012,*[(x,y,z) for x,y,z in ((.281,1.06,-.29),(.366,1.04,-.13),(.39,.98,-.07),(.39,.98,.07),(.366,1.04,.13),(.281,1.06,.29))])
for j in (-1,1):
    tube(tyre,(.326,1.05,.204*j),(.278,1.062,.30*j),.02,10)
    path(tyre,.003,(.328,1.042,.19*j),(.478,.992,.17*j),(.526,.861,.129*j),(.471,.74,.09*j),(.412,.677,.012*j))
    tube(steel,(-.012,.299,.069*j),(-.012+.108*j,.299-.109*j,.069*j),.009)
    slab(tyre,-.012+.108*j,.299-.109*j,.121*j,.07,.023,.099)
    tube(iron,(-.526,.334+.043*j,.054),(-.012,.299+.093*j,.054),.004)
rim(steel,-.012,.299,.056,.092,.008,k=28)
rim(iron,-.526,.334,.054,.043,.006,k=20)
for k in range(5):
    a=tau*k/5;tube(steel,(-.012,.299,.056),(-.012+.093*cos(a),.299+.093*sin(a),.056),.008)
tube(steel,(-.012,.299,-.077),(-.012,.299,.077),.024,12)
tube(iron,(-.08,.303,.03),(-.24,.004,.18),.009)
flush('bicycle',bikes,True,True)
# A narrow step-through frame. Wheels run along the local Z axis.
for z in (-.495,.495):
    rim(tyre,0,.212,z,.167,.045,k=36,n=10)
    rim(steel,0,.212,z,.122,.013,k=32)
    tube(iron,(0,.212,z-.05),(0,.212,z+.05),.072,16)
    for i in range(8):
        a=tau*i/8
        tube(steel,(0,.212,z),(.117*cos(a),.212+.117*sin(a),z),.009)
    rim(glaze,0,.212,z,.239,.031,.34,.49,24)
# Rotate wheel components as one about each axle before creating the chassis.
for v,f,s in batches.values():
    for i,(x,y,z) in enumerate(v):
        base=.495 if z>0 else -.495
        v[i]=(z-base,y,base-x)
for j in (-1,1):
    tube(steel,(.062*j,.207,-.495),(.062*j,.589,-.367),.021)
    tube(iron,(.066*j,.212,.495),(.066*j,.29,.122),.027)
    tube(iron,(.051*j,.25,.22),(.095*j,.006,.362),.012)
body(iron,[(0,.153,.022,.13,.315),(0,.19,.015,.17,.43),(0,.238,.015,.18,.46)])
slab(tyre,0,.232,-.083,.337,.028,.31)
body(glaze,[(0,.224,.223,.144,.14),(0,.314,.278,.189,.206),(0,.462,.336,.216,.309),(0,.568,.35,.202,.329),(0,.608,.302,.174,.273)])
body(leather,[(0,.598,.311,.156,.274),(0,.637,.307,.202,.324),(0,.704,.338,.197,.311),(0,.73,.339,.137,.267)])
body(glaze,[(0,.223,-.312,.14,.101),(0,.34,-.402,.171,.087),(0,.487,-.417,.203,.09),(0,.684,-.371,.182,.078),(0,.776,-.341,.11,.061)])
tube(iron,(0,.72,-.35),(0,.946,-.322),.045)
tube(tyre,(-.302,.962,-.314),(.302,.962,-.314),.018)
quadric(glaze,0,.947,-.353,.163,.103,.096)
quadric(steel,0,.955,-.422,.11,.068,.041)
quadric(red,0,.542,.657,.127,.03,.033)
for j in (-1,1):
    path(iron,.007,(.17*j,.956,-.32),(.232*j,1.11,-.358),(.276*j,1.135,-.36))
    quadric(tyre,.283*j,1.139,-.36,.076,.049,.019)
    quadric(steel,.283*j,1.139,-.349,.067,.041,.011)
    tube(steel,(.121*j,.512,.56),(.119*j,.735,.739),.013)
slab(iron,0,.736,.72,.33,.02,.242)
body(glaze,[(0,.748,.72,.16,.13),(0,.832,.72,.204,.173),(0,.928,.72,.212,.182),(0,.966,.72,.171,.144),(0,.983,.72,.107,.092)])
body(red,[(0,.853,.72,.215,.18),(0,.881,.72,.215,.18)])
flush('scooter',scooters,True,True)
# Concrete courses butt against the intact parking slab and GSX support.
def patch(x0,x1,z0,z1,y=floor,m=paver):slab(m,(x0+x1)/2,y-.049,(z0+z1)/2,x1-x0,.098,z1-z0)
patch(-12,18,-10.12,-9.525)
patch(-12,18,-3.4,-2.43,road,lane)
for a,b in [(-12,-.74),(.94,3.86),(5.54,5.75),(7.75,9.56),(11.24,18)]:patch(a,b,-7.775,-6.82)
# Finite top to the tree beds and curb (do not draw seams across their aprons).
for i in (234,239,244):
    x=N[i]['matrix'][12]
    patch(x-.76,x+.76,-7.963,-6.534,-9.342,earth)
flush('paving')
def door_trim(x,z,w,h):
    for sign in (-1,1):
        slab(iron,x+sign*(w*.5+.019),floor+h/2,z,.048,h+.04,.109)
    slab(iron,x,floor+h,z,w+.09,.052,.118)
    slab(edging,x,floor+.012,z+.046,w+.102,.024,.226)
    for y in (.27,1.179,h-.2):
        tube(iron,(x+w/2-.008,floor+y,z+.044),(x+w/2-.008,floor+y+.102,z+.044),.014)
    x-=w*.387
    slab(steel,x,floor+1.016,z+.041,.043,.147,.018)
    path(steel,.012,(x,floor+1.04,z+.05),(x,floor+1.04,z+.105),(x+.018,floor+1.04,z+.113),(x+.117,floor+1.04,z+.113))
    tube(iron,(x,floor+.987,z+.049),(x,floor+.987,z+.055),.011)
door_trim(7.48,-9.991,.97,2.2)
door_trim(-.2,-8.157,.94,2.156)
for a,b in [(1.3,6.937),(8.023,14.14)]:
    slab(edging,(a+b)*.5,floor+.141,-10.075,b-a,.284,.078)
for x,z in ((1.39,-9.98),(9.073,-9.985),(-3.439,-8.117)):
    high=3.265 if x<0 else 7.8
    path(edging,.047,(x,floor+.097,z+.179),(x,floor+.178,z+.036),(x,floor+.257,z),(x,floor+high,z),n=12)
    for dy in (.26,.73,2.84,high-.149):
        tube(iron,(x,floor+dy,z),(x,floor+dy+.031,z),.056,12)
        slab(iron,x,floor+dy+.017,z-.067,.028,.028,.141)
for x,w,z,y in [(2.6,1.2,-9.838,-7.22),(6.6,1.1,-9.838,-7.22),(10,.95,-9.838,-7.22),(13.2,1.14,-9.838,-7.22),(-1.72,.91,-8,-7.88)]:
    h=.588 if x>0 else .69
    for s in (-1,1):
        slab(iron,x,y+s*(h-.039),z,w-.032,.024,.025)
        slab(iron,x+s*(w/2-.034),y,z,.023,h*2,.025)
        for sy in (-1,1):slab(iron,x+s*(w/2-.034),y+sy*(h-.039),z-.109,.023,.023,.236)
for x in (6.448,8.521):
    tube(pine,(x,-7.79,-10.067),(x,-7.004,-9.185),.019)
slab(pine,7.484,-6.956,-9.599,2.283,.067,.941)
for x in np.arange(6.403,8.577,.118):slab(iron,x,-6.996,-9.595,.014,.015,.87)
flush('joinery',lod=True,occluder=True)
# Buttress roots, discrete bent fallen leaves, and the less regular edge of the beds.
def leaf(x,y,z,m,a,l,w,lift):
    u=Vector((cos(a),0,sin(a)));v=Vector((-sin(a),0,cos(a)))
    o=Vector((x,y,z));tip=Vector((0,lift,0))
    shape(m,[o,o+u*l*.45+v*w+tip,o+u*l*.48+tip*.42,o+u*l*.50-v*w+tip*.72,o+u*l+tip*.66],
        [(0,1,2),(0,2,3),(1,4,2),(2,4,3)])
for x in (.1,4.7,10.4):
    for k in range(10):
        a=k*tau/10+rand.uniform(-.19,.19)
        p=Vector((x,-9.341,-7.25));u=Vector((cos(a),0,sin(a)))
        b=p+u*rand.uniform(.233,.338)
        tube(wood,p+Vector((0,rand.uniform(.16,.34),0)),b,.097,9,.056)
        tube(wood,b,b+u*.298+Vector((0,-.016,.03)),.056,8,.011)
    for _ in range(135):
        u,v=rand.uniform(-.739,.739),rand.uniform(-.68,.68)
        leaf(x+u,-9.3415,-7.25+v,rand.choice(leaves),rand.random()*tau,rand.uniform(.035,.105),.018,rand.uniform(.007,.062))
for k in range(284):
    x=rand.uniform(-5,12);z=rand.choice((rand.uniform(-6.365,-3.58),rand.uniform(-9.66,-8.09)))
    leaf(x,(road if z>-6.5 else floor)+.001,z,rand.choice(leaves[3:]),rand.random()*tau,rand.uniform(.047,.108),.021,rand.uniform(.007,.023))
flush('verge',lod=True,occluder=True)
# Close the empty far end of the view. Secondary façades and foliage below
# the standing solar sight line are estimates; they do not cast room shadows.
for x in (-23,-15,-7,19):
    slab(render,x,-3.47,-14.479,7.975,12.092,6.244)
    slab(edging,x,2.579,-14.479,8,.152,6.52)
    for k in range(4):
        for dx in (-2.75,-.969,1.06,2.728):
            y=floor+1.72+k*2.884
            slab(glass,x+dx,y,-11.304,1.167,1.537,.134)
            slab(edging,x+dx,y-.786,-11.204,1.31,.071,.39)
            slab(edging,x+dx,y,-11.217,.037,1.537,.049)
            slab(edging,x+dx,y+.428,-11.216,1.17,.045,.051)
for x in (-28,25):
    slab(render,x,-2.01,-7,2,15.22,15.45)
    for k in range(5):
        for a in range(7):
            slab(glass,x-(1 if x>0 else -1),floor+1.77+k*2.84,-13.34+2.138*a,.085,1.315,1.145)
for x,z in [(-5.75,-7.19),(-9.46,-2.09),(-11.33,-8.45),(-16.04,-7.81),(-19.16,-3.11),(-22,-8.75),(15.6,-6.74),(19.03,-4.184)]:
    top=rand.uniform(-5.957,-5.18)
    tube(wood,(x,-9.5,z),(x+.121,top,z),.154,10,.093)
    for k in range(8):
        a=tau*k/8;cx=x+cos(a)*1.243;cz=z+sin(a)*1.108;cy=top+rand.uniform(.685,1.736)
        tube(wood,(x+.084,top-.548,z),(cx,cy,cz),.074,7,.019)
        for j in range(5):
            ox=cx+rand.random()-.456;oz=cz+rand.random()-.526;oy=cy+rand.random()*1.033
            quadric(rand.choice(leaves[:3]),ox,oy,oz,.817,.75,.88,7)
            for _ in range(12):
                leaf(ox+rand.uniform(-1.05,1.03),oy+rand.uniform(-.91,.832),oz+rand.uniform(-1.03,.96),
                     rand.choice(leaves[:3]),rand.random()*tau,.252,.102,.127)
flush('distance')
# Offline parking visibility. Orthographic footprint and contact channels share
# a single lookup with a filtered canopy gobo. No per-frame shadow-map redraw.
def shade_map():
    w,h=1536,768
    tx,ty=np.mgrid[0:h,0:w].astype(float)
    X=(ty+.5)*18/w-5.5
    Z=(tx+.5)*9/h-11.
    def blur(a,steps):
        for _ in range(steps):
            for k in (0,1):a=.5*a+.25*(np.roll(a,1,k)+np.roll(a,-1,k))
        return a
    # Project the crown clumps into the lane, retaining gaps for the open sky.
    shade=np.zeros((h,w))
    def oval(x,z,r,s,ang,l):
        cx=(x+5.5)*w/18;cz=(z+11)*h/9
        i=int(max(r,s)*w/18)+2
        if cx< -i or cx>w+i or cz< -i or cz>h+i:return
        a=np.s_[max(0,int(cz)-i):int(cz)+i+1,max(0,int(cx)-i):int(cx)+i+1]
        dx=X[a]-x;dz=Z[a]-z
        shade[a]+=l*((dx*cos(ang)+dz*sin(ang))**2/r**2+(-dx*sin(ang)+dz*cos(ang))**2/s**2<1)
    for tree in (640,645,650):
        inst=N[tree+4];points=read(inst['instanceMatrix']).reshape(-1,16)[:,12:15]
        rot=Matrix([N[tree]['matrix'][k::4] for k in range(4)])
        a=np.asarray(rot)
        pts=points@a[:3,:3].T+a[:3,3]
        for x,y,z in pts[rng.choice(len(pts),4850,replace=False)]:
            x-=.137*(y-floor);z-=.09*(y-floor)
            # Three to five neighbouring leaflets read together under the finite sun.
            oval(x,z,rand.uniform(.045,.138),rand.uniform(.021,.068),rand.random()*pi,.82)
    shade=blur(np.clip(shade,0,1),7)
    p=[];f=[]
    bpy.context.view_layer.update()
    for i in [*range(751,771),641,646,651,*shadow_nodes]:
        o=obs[i];me=o.data;me.calc_loop_triangles()
        M=C.inverted()@o.matrix_world
        base=len(p)
        p.extend([tuple(M@v.co) for v in me.vertices])
        f.extend([tuple(base+j for j in tri.vertices) for tri in me.loop_triangles])
    bvh=BVHTree.FromPolygons(p,f,all_triangles=True)
    cast=Vector((.49,1,.32)).normalized()
    vertical=Vector((0,1,0))
    shadow=np.zeros_like(shade)
    proximity=np.zeros_like(shade)
    for a,b in zip(*np.nonzero((Z<-6.226)|((Z<-2.46)&(X>-1.8)&(X<2.5)))):
        z=Z[a,b];x=X[a,b]
        start=(x,(floor if z< -6.77 else road)+.001,z)
        if bvh.ray_cast(start,cast,5)[0] is not None:shadow[a,b]=1.
        d=bvh.ray_cast(start,vertical,3)[3]
        if d is not None:proximity[a,b]=.22+.78*math.exp(-6*d)
    contact=blur(proximity,8)*.57+blur(proximity,74)*.62
    return texture('yard56-canopy-contact',np.stack([shade,blur(shadow,2),contact],2),color=False)
shade=shade_map()
images[shade].use_fake_user=True
data['textures'][shade].update(wrapS=1001,wrapT=1001,anisotropy=2)
# Restore the already approved solar aperture metadata dropped in an intervening
# revision. The three instance sets, their wind and room shadows are unchanged.
old=before['statistics']['exteriorRefinement']
trees=[dict(node=i,removedLeaves=k,remainingLeaves=N[i]['count']) for i,k in ((644,191),(649,12))]
leafCount=sum(N[i]['count'] for i in (644,649,654))
windows=len({n['userData']['exteriorWindowGlass'] for n in N if 'exteriorWindowGlass' in n['userData']})
assert (leafCount,windows)==(48209,43)
details=dict(parent='moto54',motorcycle53=old['motorcycle53'],windows=windows,leafCount=leafCount,
    solarOpening=dict(viewOrigin=[-.25,1.56,-2],direction=[.23709959134552766,.5197952579498106,-.8207293546575958],trees=trees),
    yard56=dict(shade=shade,firstNode=first,motorcycleMaterials=sorted({n['material'] for n in N if n['userData'].get('motorcycle53')}),
                parkingRoots=[*bikes,*scooters],bounds=[-5.5,-11,18,9]))
assert len(raw)<100*1024**2
assert all(N[i]==before['nodes'][i] for i in [644,649,654,*range(750,772)])
report=save('yard56',details)
result={k:report[k] for k in ('revision','changedNodes','bytes')}
result.update(extraBytes=len(raw)-before['geometries'][-1]['index']['offset'],nodes=len(N),maps=shade)
