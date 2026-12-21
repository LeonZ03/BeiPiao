"""Blender Lab MCP. Bake split-aperture diffuse response in the complete join43 room.
R = near visibility. G/B = reflected daylight from left/right openings.
Scene axes in metres. Lighting and textile profiles are estimates, not surveys.
"""
import bpy, math, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOM = Path(__file__).resolve().parents[1]
TEX = ROOM/'assets/full-room/textures'
SCENE = bpy.context.scene
assert SCENE.get('web_revision') == 'courtyard43-join43'
# (axes, extent of chart, plane, facing sign). The interior surfaces of
# bevels use the same projection. Outside faces do not need their own charts.
PLANES = {
    'Floor_RedBrown_Boards': (0,1,-2.025,2.225,-2.85,0,0,1),
    'Ceiling_Main': (0,1,-2.145,2.345,-2.97,.12,2.75,-1),
    'Wall_Left': (1,2,-2.85,0,0,2.75,-2.025,1),
    'Wall_Right': (1,2,-2.85,0,0,2.75,2.225,-1),
    'Wall_Balcony_Pier_Left': (0,2,-2.025,-.65,0,2.75,0,-1),
    'Wall_Balcony_Pier_Right': (0,2,1.38,2.225,0,2.75,0,-1),
    'Wall_Entry_Left': (0,2,-2.025,2.225,0,2.75,-2.85,1),
    'BedHeadboard': (1,2,-2.8,-1.26,.33,1.11,-1.93,1),
    'DeskTop': (0,1,-2,-.7,-.58,-.03,.74,1),
    'Radiator_Cap_Front': (0,1,.255,1.425,-.28,.12,1.013,1),
    'FloralDuvet': (0,1,-1.4,.414,-2.74,-1.30,.637,1),
}

def save_linear(name, rgb):
    path=TEX/(name+'.png')
    h,w=rgb.shape[:2]
    img=bpy.data.images.new(name,width=w,height=h,alpha=False,float_buffer=False)
    img.colorspace_settings.name='Non-Color'
    rgba=np.ones((h,w,4),'f')
    rgba[:,:,:3]=np.clip(rgb if rgb.ndim==3 else rgb[:,:,None],0,1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw=str(path)
    img.file_format='PNG'
    img.save()
    bpy.data.images.remove(img)

def occluders():
    # Exclude movable doors, cloth and transparent materials. A fixed shadow
    # cannot travel with an articulated leaf. The variable aperture is below.
    vertices=[];faces=[]
    dg=bpy.context.evaluated_depsgraph_get()
    for o in SCENE.objects:
        if o.type!='MESH' or o.hide_render or o.data.shape_keys:continue
        if any(s in o.name for s in ('Curtain','Window','Door','Mirror','Glass','ZWinter','ZCorridor','WardrobeFar','WardrobeNear','FloralDuvet','Laptop','DuvetSewnHem','B35_Outer','B35_Old')):continue
        parent=o
        while parent and not parent.get('c43_interaction'):parent=parent.parent
        if parent:continue
        bb=[o.matrix_world@Vector(v) for v in o.bound_box]
        if min(p.y for p in bb)>.15 or max(p.y for p in bb)<-3:continue
        eo=o.evaluated_get(dg)
        me=eo.data
        start=len(vertices)
        vertices.extend([eo.matrix_world@v.co for v in me.vertices])
        faces.extend([tuple(start+i for i in f.vertices) for f in me.polygons])
    return BVHTree.FromPolygons(vertices,faces)

def bake(tree,key,spec):
    i,j,lo,hi,bt,tp,z,side=spec
    k=3-i-j
    normal=Vector((0,0,0));normal[k]=side
    res=76 if key.startswith('Floor') or key in ('DeskTop','Radiator_Cap_Front') else 46
    w,h=max(40,round((hi-lo)*res)),max(40,round((tp-bt)*res))
    values=np.zeros((h,w,3),dtype='f')
    # Cosine-weighted hemisphere gather and two rectangular emitters.
    # The low snow sill is visible only through the full-height left opening.
    dirs=[]
    for r in range(28):
        a=r*2.39996323;rad=math.sqrt((r+.5)/28)
        d=normal*math.sqrt(1-rad*rad)
        d[i]=math.cos(a)*rad;d[j]=math.sin(a)*rad
        dirs.append(d)
    ports=[]
    for left in (True,False):
        samples=[]
        for r in range(16):
            x=(r+.5)/16;h0=((r*7)%16+.5)/16
            samples.append(Vector((-.58+x*.83 if left else .28+x*.97, .055, (.39+h0*1.95) if left else (1.045+h0*1.29))))
        ports.append(samples)
    ray=tree.ray_cast
    for y in range(h):
        p=Vector((0,0,0));p[k]=z+side*.004;p[j]=bt+(y+.5)*(tp-bt)/h
        for x in range(w):
            p[i]=lo+(x+.5)*(hi-lo)/w
            near=gather=0.
            for d in dirs:
                hit,n,idx,t=ray(p,d,3.9)
                if t is None:continue
                near+=max(0,1-t/.68)**2
                # Single diffuse return from a surface facing the opening.
                if n.dot(d)>0:n.negate()
                f=max(.0,n.y)*.68+.32
                gather+=f/(1+.6*(hit.y**2+(hit.z-1.5)**2))
            values[y,x,0]=max(.09,1-1.04*near/28)
            for port,samples in enumerate(ports):
                energy=0.
                for target in samples:
                    d=target-p;length=d.length;d.normalize()
                    cos=side*d[k]
                    if cos<=0 or ray(p,d,length-.005)[0] is not None:continue
                    energy+=cos*max(0,d.y)**.4/(.56+length**2)
                v=energy/16
                values[y,x,1+port]=.034+gather*.70/28+.88*(1-math.exp(-3.9*v))
    # Limited spatial filtering suppresses the deterministic sampling pattern.
    for pass_id in range(7):
        a=np.pad(values,((1,1),(1,1),(0,0)),mode='edge')
        blurred=(4*values+a[2:,1:-1]+a[:-2,1:-1]+a[1:-1,2:]+a[1:-1,:-2])/8
        if pass_id>=2:blurred[:,:,0]=values[:,:,0]
        values=blurred
    save_linear('north44-'+key,values)
    return [w,h,values.mean((0,1)).round(3).tolist()]

if globals().get('BAKE',True):
    tree=occluders()
    result={k:bake(tree,k,p) for k,p in PLANES.items() if not globals().get('ONLY') or k in ONLY}
