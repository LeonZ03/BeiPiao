"""Geometry batches for incremental yard passes. Imported by the MCP scripts."""
# Mesh batches, indexed per corner normal. Keep each LOD in a separate batch.
batches=defaultdict(lambda:[[],[],[]])
def shape(m,verts,faces,smooth=False):
    v,f,s=batches[m];idx=len(v);v.extend(verts)
    f.extend(tuple(idx+a for a in face) for face in faces)
    s.extend([smooth]*len(faces))
def slab(m,x,y,z,w,h,d):
    shape(m,[(x+i*w/2,y+j*h/2,z+k*d/2) for k in (-1,1) for j in (-1,1) for i in (-1,1)],
          [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
def loft(m,rows,cap=True):
    n=len(rows[0]);idx=len(rows)-1
    shape(m,[p for row in rows for p in row],
          [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(idx) for i in range(n)],True)
    if cap:
        for r in (rows[0][::-1],rows[-1]):shape(m,r,[range(n)])
def tube(m,a,b,r,n=8,r2=None,cap=True):
    a,b=Vector(a),Vector(b);d=(b-a).normalized()
    u=d.orthogonal().normalized();v=d.cross(u)
    dirs=[u*cos(i*tau/n)+v*sin(i*tau/n) for i in range(n)]
    loft(m,[[p+q*rv for q in dirs] for p,rv in ((a,r),(b,r2 or r))],cap)
def path(m,r,*points,n=7):
    # Parallel transport along a cable. Rings meet without overlapping end caps.
    pts=list(map(Vector,points));rows=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=(t.orthogonal() if not i else u-t*t.dot(u)).normalized()
        v=t.cross(u)
        rows.append([p+r*(cos(a*tau/n)*u+sin(a*tau/n)*v) for a in range(n)])
    loft(m,rows)
def body(m,sections,n=20):
    loft(m,[[(x+w*cos(i*tau/n),y,z-d*sin(i*tau/n)) for i in range(n)] for x,y,z,w,d in sections])
def quadric(m,x,y,z,w,h,d,n=14):
    body(m,[(x,y+h*sin(a),z,w*cos(a),d*cos(a)) for a in (-1.48,-1.03,-.53,0,.53,1.03,1.48)],n)
def rim(m,x,y,z,R,r,length=1,offset=0,k=40,n=8):
    pts=[(x+R*cos(a),y+R*sin(a),z) for a in (offset+i*tau*length/k for i in range(k+1))]
    path(m,r,*pts,n=n) if length!=1 else loft(m,[[(x+(R+r*cos(b))*cos(a),y+(R+r*cos(b))*sin(a),z-r*sin(b)) for b in np.arange(n)*tau/n] for a in np.arange(k+1)*tau/k],False)
def write_indexed(me,name):
    me.calc_loop_triangles()
    pairs={};ids=[]
    for l in me.loops:
        k=(*me.vertices[l.vertex_index].co,*me.corner_normals[l.index].vector,*me.uv_layers.active.data[l.index].uv)
        ids.append(pairs.setdefault(k,len(pairs)))
    a=np.array(list(pairs),dtype=float)
    assert np.min(np.linalg.norm(a[:,3:6],axis=1))>.994,name
    attrs={'position':pack(a[:,[0,2,1]]*[1,1,-1],3),'normal':pack(a[:,[3,5,4]]*[1,1,-1],3),'uv':pack(a[:,6:8],2)}
    ids=np.array(ids)[[i for t in me.loop_triangles for i in t.loops]]
    triangles=a[ids.reshape(-1,3),:3];p,q,r=triangles.transpose(1,0,2)
    assert np.min(np.linalg.norm(np.cross(q-p,r-p),axis=1))>1e-11,name
    gid=len(data['geometries'])
    data['geometries'].append(dict(id=gid,attributes=attrs,index=pack(ids),groups=[],userData=dict(authoring='Blender',sourceType=name,revision='yard56')))
    return gid
first=len(N)
shadow_nodes=[]
def flush(label,parents=(192,),lod=False,occluder=False):
    for mid,(p,f,smooth) in batches.items():
        name=f'yard56-{label}-{mid}'
        me=mesh(name,p,f)
        assert not me.validate(),name
        for pol,soft in zip(me.polygons,smooth):pol.use_smooth=soft
        # metre-space planar UVs for new solids, including fine bevels
        for poly in me.polygons:
            axis=max(range(3),key=lambda i:abs(poly.normal[i]))
            ax=[i for i in range(3) if i!=axis]
            for li in poly.loop_indices:
                co=me.vertices[me.loops[li].vertex_index].co
                me.uv_layers.active.data[li].uv=(co[ax[0]],co[ax[1]])
        gid=write_indexed(me,name)
        for parent in parents:
            o=attach(me,name+'-'+str(parent),mid,parent)
            i=int(o['web_node_id']);geometry_changed.add(i)
            N[i].update(geometry=gid,castShadow=False)
            tag(i,revision='yard56',yardDetail=lod,noCollision=label not in ('paving','distance'),dynamic=lod)
            if occluder:shadow_nodes.append(i)
    batches.clear()
