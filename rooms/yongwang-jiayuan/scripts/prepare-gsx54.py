"""Bake the two r73 seat-side projections into spare moto53b atlas space.
Open GSX250R-courtyard.blend via Blender Lab MCP. GSX53_INPUT is read only.
"""
import hashlib
import json
import os
from pathlib import Path

import bpy
import numpy as np

ASSET = Path(__file__).resolve().parents[1] / 'assets/motorcycle'
SOURCE = Path(os.environ['GSX53_INPUT'])
scene = bpy.context.scene
meta = json.loads(scene['gsx53'])
assert meta['revision'] == 'gsx53' and meta['isolatedLivery']
assert meta == json.loads((ASSET / 'gsx53-source.json').read_text('utf8'))
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == meta['sourceSha256']
mesh = bpy.data.objects['GSX53_BakedVehicle'].data
slot = 'COL_R72_FactorySeat'
faces = [f for f in mesh.polygons if f.material_index == mesh.materials.find(slot)]
assert len(faces) == 2238 and len(mesh.polygons) == meta['triangles']
with bpy.data.libraries.load(str(SOURCE), link=False) as (src, dst):
    dst.materials = [slot]
nodes = dst.materials[0].node_tree.nodes
bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
# Preserve the source shader's YZ projection and distinct left/right stencils.
# Every triangle on the same side samples the same planar paint field, even
# along folds and returns. No auxiliary decal geometry or UV seam is needed.
origin = np.array([-.491, .599])
extent = np.array([.646, .201])
# Lower-left origin, 3072-grid. Leave gutters for bilinear/mip sampling.
patches = [('RightUZ', 1, (282, 1524, 918, 240)),
           ('LeftZUI', -1, (12, 2928, 1386, 138))]
pad = 9
uv = np.empty((len(mesh.loops), 2), dtype='f')
mesh.uv_layers['UVMap'].data.foreach_get('uv', uv.ravel())
old = uv.reshape(-1, 3, 2) * 3072
low, high = old.min(1), old.max(1)
inputs = {}
report = {}
for name, sign, rect in patches:
    base, size = np.array(rect[:2]), np.array(rect[2:])
    assert not np.any(((high >= base-4) & (low <= base+size+4)).all(1)), 'Occupied atlas area'
    group = [f for f in faces if f.center.x * sign > 0]
    ids = [li for f in group for li in f.loop_indices]
    xyz = np.array([mesh.vertices[mesh.loops[li].vertex_index].co[:] for li in ids])
    assert np.all(xyz[:, 0] * sign > 0)
    t = (xyz[:, 1:] - origin) / extent
    assert t.min() > 0 and t.max() < 1
    uv[ids] = (base + pad + (size-2*pad) * t) / 3072
    node = next(n for n in nodes if n.type == 'TEX_IMAGE' and n.image.name == 'INK_r72_'+name)
    assert node.extension == 'CLIP' and node.image.packed_file
    w, h = node.image.size
    pixels = np.empty((h, w, 4), dtype='f')
    node.image.pixels.foreach_get(pixels.ravel())
    combine = node.inputs['Vector'].links[0].from_node
    projection = []
    for i, axis in enumerate('YZ'):
        divide = combine.inputs[i].links[0].from_node
        subtract = divide.inputs[0].links[0].from_node
        assert divide.operation == 'DIVIDE' and subtract.operation == 'SUBTRACT'
        assert subtract.inputs[0].links[0].from_socket.name == axis
        projection.append((subtract.inputs[1].default_value, divide.inputs[1].default_value))
    inputs[name] = (np.pad(pixels[:, :, 3], 1), projection)
    report[name] = dict(triangles=len(group), source=[w,h], rect=list(rect),
                        pixelsPerMetre=np.rint((size-2*pad)/extent).astype(int).tolist())


def coverage(name, rect, scale):
    """Area-sample the original packed alpha, including its transparent border."""
    mask, projection = inputs[name]
    coords = []
    for i, (start, length) in enumerate(projection):
        n = rect[i+2]
        t = ((np.arange(round(n*scale)*4)+.5)/(scale*4)-pad)/(n-2*pad)
        z = (origin[i]+extent[i]*t-start)/length
        coords.append(np.clip(np.floor(z*(mask.shape[1-i]-2)).astype(int)+1, 0, mask.shape[1-i]-1))
    x, y = coords
    return mask[np.ix_(y,x)].reshape(len(y)//4,4,len(x)//4,4).mean(axis=(1,3))


for channel, socket, resolution in [('albedo', 'Base Color', 3072), ('metalness','Metallic',2048)]:
    atlas = bpy.data.images['GSX53_'+channel]
    assert tuple(atlas.size) == (resolution, resolution) and not atlas.is_float
    scale = resolution / 3072
    mix = bsdf.inputs[socket].links[0].from_node
    assert mix.type == 'MIX_RGB' and mix.blend_type == 'MIX'
    blue, ink = [np.array(x.default_value[:3]) for x in list(mix.inputs)[1:3]]
    rgba = np.empty((resolution,resolution,4),dtype='f')
    atlas.pixels.foreach_get(rgba.ravel())
    for name, _, rect in patches:
        x,y,w,h = [round(v*scale) for v in rect]
        alpha = coverage(name,rect,scale)
        color = blue + (ink-blue)*alpha[:,:,None]
        if channel == 'albedo':
            color = np.where(color <= .0031308, 12.92*color, 1.055*color**(1/2.4)-.055)
        rgba[y:y+h,x:x+w,:3] = color
        rgba[y:y+h,x:x+w,3] = 1
    atlas.pixels.foreach_set(rgba.ravel())
    atlas.update()
    filename = 'gsx53-'+channel+'.png'
    atlas.filepath_raw = str(ASSET/'textures'/filename)
    atlas.save()
    atlas.filepath = '//textures/'+filename

for key in ['UVMap','UV1']:
    mesh.uv_layers[key].data.foreach_set('uv', uv.ravel())
mesh.update()
bpy.data.materials.remove(dst.materials[0])
bpy.data.orphans_purge(do_recursive=True)
assert len([im for im in bpy.data.images if im.source=='FILE']) == 2
meta.update(revision='gsx54',seatPanels=report)
scene['gsx53'] = json.dumps(meta)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET/'GSX250R-courtyard.blend'),relative_remap=False)
(ASSET/'gsx53-source.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
result = report
