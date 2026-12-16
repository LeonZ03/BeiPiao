"""moto53b -> moto54. Update only the two seat-panel UV fields, via Blender Lab MCP."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
exec(compile((HERE/'exterior-authoring.py').read_text('utf8'),
             str(HERE/'exterior-authoring.py'), 'exec'))
assert data['revision'] == bpy.context.scene.get('web_revision') == 'moto53b'
asset = SOURCE.parent/'motorcycle'
metadata = json.loads((asset/'gsx53-source.json').read_text('utf8'))
details = copy.deepcopy(before['statistics']['exteriorRefinement'])
bike = details['motorcycle53']
assert metadata['revision'] == 'gsx54' and bike['revision'] == 'gsx53'
assert all(bike[k] == v for k, v in metadata.items() if k not in ('revision', 'seatPanels'))
bike.update(metadata)
prior = set(bpy.data.materials) | set(bpy.data.images)
with bpy.data.libraries.load(str(asset/'GSX250R-courtyard.blend'), link=False) as (src, dst):
    dst.objects = ['GSX53_BakedVehicle']
vehicle = dst.objects[0]
src = vehicle.data
seat, = (i for i, mat in enumerate(src.materials) if mat.name.split('.')[0] == 'COL_R72_FactorySeat')
# Face order in the baked vehicle is preserved within each material batch.
# Match the target by local triangle corners, never by an approximate bbox.
def face_key(mesh, poly):
    return tuple(mesh.vertices[i].co[:] for i in poly.vertices)


lookup = {face_key(src, f): [src.uv_layers['UVMap'].data[i].uv[:] for i in f.loop_indices]
          for f in src.polygons if f.material_index == seat}
assert len(lookup) == sum(p['triangles'] for p in metadata['seatPanels'].values()) == 2238
bpy.data.objects.remove(vehicle,do_unlink=True)
bpy.data.meshes.remove(src)
ids = [n['id'] for n in data['nodes'] if n.get('parent') == 750]
assert len(ids) == 22
for nid in ids:
    obj = obs[nid]
    mesh = obj.data
    assert data['nodes'][nid]['userData']['motorcycle53']
    updates = {}
    for f in mesh.polygons:
        key = face_key(mesh, f)
        if key in lookup:
            updates.update(zip(f.loop_indices,lookup.pop(key)))
    if not updates:
        continue
    geom = data['geometries'][data['nodes'][nid]['geometry']]
    attrs = geom['attributes']
    desc = attrs['uv']
    assert attrs['uv1'] == desc and desc['type'] == 'Int16Array' and desc['normalized']
    indices = read(geom['index']).ravel()
    assert len(indices) == len(mesh.loops) and len(mesh.loops) == 3*len(mesh.polygons)
    # The parent export indexes complete loop attributes. Verify seam splits
    # and byte layout before re-exporting the UV channel at the same offset.
    uv = np.empty((len(mesh.loops),2),dtype='f')
    mesh.uv_layers['UVMap'].data.foreach_get('uv',uv.ravel())
    assert np.max(np.abs(uv-read(desc)[indices])) < .000016
    uv[list(updates)] = list(updates.values())
    assert np.isfinite(uv).all() and 0 <= uv.min() and uv.max() <= 1
    for layer in ['UVMap','UV1']:
        mesh.uv_layers[layer].data.foreach_set('uv',uv.ravel())
    mesh.update()
    exported = np.frombuffer(raw,dtype='<i2',count=desc['length'],offset=desc['offset']).reshape(-1,2)
    quantized = np.rint(uv.astype(float)*32767).astype('<i2')
    changed_loops = np.flatnonzero(np.any(exported[indices] != quantized, axis=1))
    assert set(changed_loops) == set(updates)
    exported[indices[changed_loops]] = quantized[changed_loops]
    assert np.array_equal(exported[indices],quantized)
    del exported
    geometry_changed.add(nid)
assert not lookup and len(geometry_changed) == 1
textures = data['materials'][data['nodes'][ids[0]]['material']]['textures']
assert set(textures) == {'map','metalnessMap'}
for tid in textures.values():
    entry = data['textures'][tid]
    filename = Path(entry['webPath']).name
    assert filename in ('gsx53-albedo.png','gsx53-metalness.png')
    entry['revision'] = 'moto54'
    shutil.copyfile(asset/'textures'/filename, OUT/filename)
for library in [bpy.data.materials, bpy.data.images]:
    for item in list(library):
        if item not in prior and not item.users:
            library.remove(item)
assert all(im.packed_file or Path(bpy.path.abspath(im.filepath)).exists()
           for im in bpy.data.images if im.source == 'FILE' and im.filepath)
assert len(raw) == before['statistics']['motorcycle53Delivery']['compactBytes']
assert data['nodes'] == before['nodes']
save('moto54',details,texture_changes=textures.values())
result = dict(revision='moto54', affectedBatches=sorted(geometry_changed), bytes=len(raw))
