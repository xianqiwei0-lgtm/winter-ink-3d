import bpy
scene = bpy.context.scene
print("COMP_BEFORE:", scene.compositing_node_group)
ng = bpy.data.node_groups.new("CompTree", "CompositorNodeTree")
scene.compositing_node_group = ng
print("COMP_AFTER:", scene.compositing_node_group.name)
for ntype in ['CompositorNodeRLayers', 'CompositorNodeComposite', 'CompositorNodeGlare', 'CompositorNodeLensdist', 'CompositorNodeColorBalance', 'NodeGroupOutput']:
    try:
        n = ng.nodes.new(ntype)
        print("NODE_OK:", ntype, [s.name for s in n.inputs], "->", [s.name for s in n.outputs])
    except Exception as e:
        print("NODE_ERR:", ntype, e)
print("IFACE:", hasattr(ng, 'interface'))
scene.render.engine = 'CYCLES'
print("SET_CYCLES_OK:", scene.render.engine)
scene.render.engine = 'BLENDER_EEVEE'
print("SET_EEVEE_OK:", scene.render.engine)
print("MEDIA_TYPES:", [i.identifier for i in scene.render.image_settings.bl_rna.properties['media_type'].enum_items] if 'media_type' in scene.render.image_settings.bl_rna.properties else 'NO_MEDIA_TYPE')
print("FFMPEG_ATTRS:", [a for a in dir(scene.render.ffmpeg) if not a.startswith('_')])
print("VIEW_TRANSFORMS:", [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items])
print("LOOKS:", [i.identifier for i in scene.view_settings.bl_rna.properties['look'].enum_items][:8])
