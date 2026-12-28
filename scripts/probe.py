import bpy
print("BLENDER:", bpy.app.version_string)
scene = bpy.context.scene
print("DEFAULT_ENGINE:", scene.render.engine)
engines = [e.identifier for e in scene.render.bl_rna.properties['engine'].enum_items]
print("ENGINES:", engines)
prefs = bpy.context.preferences.addons['cycles'].preferences
for t in ['OPTIX', 'CUDA', 'HIP', 'NONE']:
    try:
        prefs.compute_device_type = t
        prefs.get_devices()
        devs = [(d.name, d.type, d.use) for d in prefs.devices]
        if devs:
            print(f"CYCLES_{t}:", devs)
    except Exception as e:
        print(f"CYCLES_{t}_ERR:", e)
print("FILE_FORMATS:", [i.identifier for i in scene.render.image_settings.bl_rna.properties['file_format'].enum_items])
print("HAS_COMP_TREE:", hasattr(scene, 'compositing_node_group'), hasattr(scene, 'node_tree'), hasattr(scene, 'use_nodes'))
print("EEVEE_ATTRS:", [a for a in dir(scene.eevee) if 'blur' in a.lower() or 'sample' in a.lower() or 'ray' in a.lower() or 'bloom' in a.lower() or 'volum' in a.lower()])
print("COLOR_MGMT:", [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items])
