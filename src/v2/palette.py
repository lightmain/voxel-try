import bpy

# sRGB, metalness, roughness
swatches = {
    'Carbon': ('302f35', .1, .65), 'Rubber': ('191920', 0, .78),
    'Canvas': ('544e51', 0, .93), 'Fold': ('38343c', 0, .9),
    'Webbing': ('332f35', 0, .8), 'Leather': ('645247', 0, .68),
    'Steel': ('77737a', .58, .39), 'Slate': ('525768', .42, .45),
    'Ivory': ('ded1c1', .28, .39), 'Sand': ('bba28c', .24, .52),
    'Ochre': ('ed991c', .04, .73), 'Gold': ('ffb623', .33, .4),
    'Glass': ('e98d13', .55, .14), 'Signal': ('c5471c', .23, .44),
    'Light': ('ffebac', 0, .32),
}
materials = {}
for name, (code, metal, rough) in swatches.items():
    mat = materials[name] = bpy.data.materials.new(name)
    rgb = [int(v) / 255 for v in bytes.fromhex(code)]
    mat.diffuse_color = [((c + .055) / 1.055)**2.4 for c in rgb] + [1]
    mat.use_nodes = True
    inputs = mat.node_tree.nodes.get('Principled BSDF').inputs
    inputs['Base Color'].default_value = mat.diffuse_color
    inputs['Metallic'].default_value = metal
    inputs['Roughness'].default_value = rough
    if name == 'Light':
        inputs['Emission Color'].default_value = (1, .63, .18, 1)
        inputs['Emission Strength'].default_value = 8
