"""Material semi realistis: warna bervariasi dan tonjolan halus dari noise."""

CODE = '''def mat(nama, rgb, kasar=0.8, skala=(6, 6, 1), tonjol=0.25):
    m = bpy.data.materials.new("ONO_" + nama)
    m.use_nodes = True
    nodes, sambung = m.node_tree.nodes, m.node_tree.links.new
    b = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = kasar
    koordinat, peta = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    noise, ramp = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB")
    bump = nodes.new("ShaderNodeBump")
    peta.inputs["Scale"].default_value = skala
    noise.inputs["Scale"].default_value = 1.5
    noise.inputs["Detail"].default_value = 6
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.65
    ramp.color_ramp.elements[0].color = (*(c * 0.6 for c in rgb), 1)
    ramp.color_ramp.elements[1].color = (*(min(c * 1.35, 1) for c in rgb), 1)
    bump.inputs["Strength"].default_value = tonjol
    sambung(koordinat.outputs["Object"], peta.inputs["Vector"])
    sambung(peta.outputs["Vector"], noise.inputs["Vector"])
    sambung(noise.outputs[0], ramp.inputs[0])
    sambung(ramp.outputs[0], b.inputs["Base Color"])
    sambung(noise.outputs[0], bump.inputs["Height"])
    sambung(bump.outputs[0], b.inputs["Normal"])
    m.diffuse_color = (*rgb, 1)
    return m
KAYU = mat("kayu", (0.23, 0.10, 0.04))
TUA = mat("kayu_tua", (0.07, 0.03, 0.015))
IJUK = mat("ijuk", (0.05, 0.04, 0.03), 0.95, (14, 14, 3), 0.6)
METAL = mat("atap_metal", (0.22, 0.04, 0.025), 0.45, (1, 1, 1), 0.05)
BATU = mat("batu", (0.22, 0.21, 0.19), 0.9, (5, 5, 5), 0.5)
'''
