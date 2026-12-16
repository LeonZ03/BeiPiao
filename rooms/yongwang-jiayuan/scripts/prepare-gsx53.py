"""Prepare the user-supplied GSX for the courtyard. Official Blender Lab MCP only.

GSX53_INPUT names the supplied source. Output is a self-contained room asset.
Original projection shaders are baked before the bike is placed in the room.
"""
from pathlib import Path
import hashlib
import json
import os

import bpy

bpy.context.preferences.filepaths.save_version = 0
ROOT = Path(__file__).resolve().parents[3]
ASSET = ROOT / 'rooms/yongwang-jiayuan/assets/motorcycle'
INPUT = Path(os.environ['GSX53_INPUT'])
PROGRESS = ROOT / 'analysis/gsx53-progress.txt'
ASSET.mkdir(parents=True, exist_ok=True)
(ASSET / 'textures').mkdir(exist_ok=True)


def progress(message):
    PROGRESS.write_text(message, encoding='utf8')


if os.environ.get('GSX53_STAGE', 'freeze') == 'freeze':
    assert hashlib.sha256(INPUT.read_bytes()).hexdigest() == '4d2b0e7b29ad6ad4bdc3aea86100ff08b0c96cfa1a9c85ce7de88c7378fe5153'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.context.preferences.filepaths.save_version = 0
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    progress('Loading source datablocks')
    with bpy.data.libraries.load(str(INPUT), link=False) as (source, target):
        target.objects = [name for name in source.objects]
    objects = [obj for obj in target.objects if obj.type in {'MESH', 'CURVE','EMPTY'}]
    visible = [obj for obj in objects if obj.type != "EMPTY" and not obj.hide_render and not obj.name.startswith('Tool_')]
    for obj in objects:
        for modifier in obj.modifiers:
            # Keep source voxel sizes: coarsening a 2 mm panel can erase it.
            if modifier.type == 'SUBSURF':
                modifier.levels = min(modifier.levels, 2)
                modifier.render_levels = modifier.levels
        if obj.type == 'CURVE':
            obj.data.bevel_resolution = min(obj.data.bevel_resolution, 2)
        scene.collection.objects.link(obj)
    progress('Evaluating source surfaces and assembly modifiers')
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    frozen = []
    source_triangles = 0
    for index, obj in enumerate(visible):
        evaluated = obj.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=graph)
        mesh.calc_loop_triangles()
        source_triangles += len(mesh.loop_triangles)
        copy = bpy.data.objects.new(obj.name + '_courtyard', mesh)
        copy.matrix_world = evaluated.matrix_world.copy()
        if obj.name.startswith(('SideStand','R70_Stand','Tire_')):
            group = copy.vertex_groups.new(name=obj.name)
            group.add(list(range(len(mesh.vertices))), 1, 'REPLACE')
        frozen.append(copy)
        if index % 100 == 0:
            progress(f'Freezing {index}/{len(visible)} parts')
    bpy.data.batch_remove(ids=list(target.objects))
    for obj in frozen:
        scene.collection.objects.link(obj)
        obj.select_set(False)
    bpy.context.view_layer.update()

    # Dense tyre tessellation and sub-pixel mechanical surfaces dominate this
    # distant asset. Retain body silhouette and live-assembly results first.
    progress('Reducing dense tyres and mechanical tessellation')
    dense = []
    for obj in frozen:
        obj.data.calc_loop_triangles()
        count = len(obj.data.loop_triangles)
        target_count = 16000 if obj.name.startswith('Tire_') else 24000
        if count > target_count * 1.15:
            bpy.context.view_layer.objects.active = obj
            modifier = obj.modifiers.new('Courtyard surface budget', 'DECIMATE')
            modifier.ratio = target_count / count
            modifier.use_collapse_triangulate = True
            dense.append(obj)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    reduced = [(o,bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)) for o in dense]
    for o, mesh in reduced:
        o.modifiers.clear()
        o.data = mesh

    # One atlas preserves the source's projected livery, rim stripes and markings
    # without translating its large procedural shader graph into browser code.
    progress('Packing vehicle UV atlas')
    for obj in frozen:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in frozen if o.name.startswith('Tire_Rear'))
    bpy.ops.object.join()
    bike = bpy.context.object
    bike.name = 'GSX53_BakedVehicle'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    scene['gsx53_input'] = json.dumps(dict(sourceSha256=hashlib.sha256(INPUT.read_bytes()).hexdigest(), sourceFile=INPUT.name, sourceParts=len(visible), evaluatedTriangles=source_triangles, sourceRemeshPreserved=True))
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'analysis/gsx53-frozen.blend'))
    progress('Frozen geometry saved')
    result = json.loads(scene['gsx53_input'])
else:
    scene = bpy.context.scene
    bike = bpy.data.objects['GSX53_BakedVehicle']
    bpy.context.view_layer.objects.active = bike
    bike.select_set(True)
    # Final geometry budget before UV layout and baking.
    bike.data.calc_loop_triangles()
    if len(bike.data.loop_triangles) > 320000:
        modifier = bike.modifiers.new('Courtyard final triangle budget', 'DECIMATE')
        modifier.ratio = 320000 / len(bike.data.loop_triangles)
        modifier.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    exec(compile((Path(__file__).parent / 'park-gsx53.py').read_text('utf8'), 'park-gsx53.py', 'exec'))
    parking = park(bike)
    progress('Unwrapping deployed motorcycle')
    while bike.data.uv_layers:
        bike.data.uv_layers.remove(bike.data.uv_layers[0])
    # Give projected artwork its own uninterrupted region. The thousands of
    # metal fittings otherwise make the lettering illegible from the courtyard.
    import numpy as np
    me = bike.data
    me.uv_layers.new(name='UVMap')
    decals = {'COL_R73_Side','COL_R67_TailWordmark','COL_R67_Livery_trim',
              'COL_R67_NoseBlue','COL_R72_FactoryTank','COL_R67_EngineBadge'}
    # Unwrap the lettering in isolation. Packing alongside unselected UVs
    # can squeeze all side panels into a thin strip of unused atlas space.
    paint = [f for f in me.polygons if me.materials[f.material_index].name in decals]
    vertices = sorted({i for f in paint for i in f.vertices})
    remap = {i:j for j,i in enumerate(vertices)}
    sub = bpy.data.meshes.new('Paint UV layout')
    sub.from_pydata([me.vertices[i].co for i in vertices], [],
                    [[remap[i] for i in f.vertices] for f in paint])
    sub.update()
    tmp = bpy.data.objects.new('Paint UV layout',sub)
    scene.collection.objects.link(tmp)
    bike.select_set(False)
    bpy.context.view_layer.objects.active = tmp
    tmp.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.05,island_margin=.003,area_weight=.1)
    bpy.ops.object.mode_set(mode='OBJECT')
    dest = np.array([li for f in paint for li in f.loop_indices])
    artwork = np.empty((len(dest),2),dtype='f')
    sub.uv_layers.active.data.foreach_get('uv',artwork.ravel())
    assert min(np.ptp(artwork,axis=0)) > .9
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.meshes.remove(sub)
    bpy.context.view_layer.objects.active = bike
    bike.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.151917,island_margin=.0015,area_weight=.5)
    bpy.ops.object.mode_set(mode='OBJECT')
    coordinates = np.empty((len(me.loops),2),dtype='f')
    me.uv_layers.active.data.foreach_get('uv',coordinates.ravel())
    coordinates[:,1] = .495 * coordinates[:,1] + .002
    artwork[:,1] = .495 * artwork[:,1] + .503
    # Edit mode may reorder loops; resolve face indices again after unwrapping.
    dest = np.array([li for f in me.polygons if me.materials[f.material_index].name in decals
                     for li in f.loop_indices])
    coordinates[dest] = artwork
    me.uv_layers.active.data.foreach_set('uv',coordinates.ravel())
    me.update()
    assert me.uv_layers.active.name == 'UVMap'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 8
    scene.render.bake.margin = 3
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    materials = {material for material in bike.data.materials if material}
    atlas = bpy.data.images.new('GSX53_albedo', width=3072, height=3072, alpha=False)
    atlas.colorspace_settings.name = 'sRGB'
    for material in materials:
        node = material.node_tree.nodes.new('ShaderNodeTexImage')
        node.name = 'GSX53_BakeTarget'
        node.image = atlas
        material.node_tree.nodes.active = node
        bsdf = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
        output = next(node for node in material.node_tree.nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output)
        emission = material.node_tree.nodes.new('ShaderNodeEmission')
        socket = bsdf.inputs['Base Color']
        if socket.is_linked:
            material.node_tree.links.new(socket.links[0].from_socket, emission.inputs['Color'])
        else:
            emission.inputs['Color'].default_value = socket.default_value
        material.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
    progress('Baking projected colours and livery')
    bpy.ops.object.bake(type='EMIT')
    atlas.filepath_raw = str(ASSET / 'textures/gsx53-albedo.png')
    atlas.file_format = 'PNG'
    atlas.save()

    parameters = {}
    saved_links = []
    for material in materials:
        nodes = material.node_tree.nodes
        bsdf = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')
        output = next(node for node in nodes if node.type == 'OUTPUT_MATERIAL' and node.is_active_output)
        parameters[material.name] = dict(
            roughness=float(bsdf.inputs['Roughness'].default_value),
            metalness=float(bsdf.inputs['Metallic'].default_value),
            transmission=float(bsdf.inputs['Transmission Weight'].default_value),
            ior=float(bsdf.inputs['IOR'].default_value))
        saved_links.append((material, bsdf, output))

    progress('Baking livery metalness masks')
    metal = bpy.data.images.new('GSX53_metalness', width=2048, height=2048, alpha=False)
    metal.colorspace_settings.name = 'Non-Color'
    for material, bsdf, output in saved_links:
        nodes, links = material.node_tree.nodes, material.node_tree.links
        emission = nodes.new('ShaderNodeEmission')
        socket = bsdf.inputs['Metallic']
        if socket.is_linked:
            links.new(socket.links[0].from_socket, emission.inputs['Color'])
        else:
            value = socket.default_value
            emission.inputs['Color'].default_value = (value, value, value, 1)
        links.new(emission.outputs[0], output.inputs['Surface'])
        nodes['GSX53_BakeTarget'].image = metal
    bpy.ops.object.bake(type='EMIT')
    metal.filepath_raw = str(ASSET / 'textures/gsx53-metalness.png')
    metal.file_format = 'PNG'
    metal.save()

    for material, bsdf, output in saved_links:
        nodes = material.node_tree.nodes
        for node in list(nodes):
            if node not in {bsdf, output}:
                nodes.remove(node)
        links = material.node_tree.links
        links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
        bsdf.inputs['Metallic'].default_value = 1
        bsdf.inputs['Emission Color'].default_value = (0, 0, 0, 1)
        bsdf.inputs['Emission Strength'].default_value = 0
        bsdf.inputs['Transmission Weight'].default_value = 0
        for name, image, socket in [('Albedo', atlas, 'Base Color'), ('Metalness', metal, 'Metallic')]:
            node = nodes.new('ShaderNodeTexImage')
            node.name = name
            node.image = image
            links.new(node.outputs['Color'], bsdf.inputs[socket])
        material['gsx53_parameters'] = json.dumps(parameters[material.name])

    uv0 = bike.data.uv_layers['UVMap']
    uv1 = bike.data.uv_layers.new(name='UV1')
    for source, target in zip(uv0.data, uv1.data):
        target.uv = source.uv
    bike.data.uv_layers.active = bike.data.uv_layers['UVMap']
    for image in list(bpy.data.images):
        if image not in {atlas, metal}:
            bpy.data.images.remove(image)
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    bike.data.calc_loop_triangles()
    metadata = dict(**json.loads(scene['gsx53_input']), triangles=len(bike.data.loop_triangles), materials=len(materials), parking=parking, isolatedLivery=True, atlasSize=3072, metalnessSize=2048, revision='gsx53')
    scene['gsx53'] = json.dumps(metadata)
    bpy.data.orphans_purge(do_recursive=True)
    progress('Saving self-contained courtyard asset')
    for image in [atlas, metal]:
        image.filepath = '//textures/' + Path(image.filepath_raw).name
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSET / 'GSX250R-courtyard.blend'), relative_remap=False)
    (ASSET / 'gsx53-source.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf8')
    progress('Prepared')
    result = metadata
