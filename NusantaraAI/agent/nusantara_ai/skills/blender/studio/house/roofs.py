"""Tiga model atap: limas, pelana, dan tumpang (dua tingkat)."""

CODE = '''def limas(nama, a, b, z, bahan, tinggi=3.4):
    r = max(b-a, 0.5)
    v = [(-a,-b,z), (a,-b,z), (a,b,z), (-a,b,z), (0,-r,z+tinggi), (0,r,z+tinggi)]
    mesh(nama+"_atap", v, [(0,1,4), (1,2,5,4), (2,3,5), (3,0,4,5), (0,3,2,1)], bahan)
    box(nama+"_bubungan", (0, 0, z+tinggi), (0.18, 2*r+0.2, 0.16), TUA)
def pelana(nama, a, b, z, bahan, tinggi=3.6):
    v = [(-a,-b,z), (a,-b,z), (a,b,z), (-a,b,z), (0,-b,z+tinggi), (0,b,z+tinggi)]
    mesh(nama+"_atap", v, [(1,2,5,4), (3,0,4,5), (0,3,2,1)], bahan)
    mesh(nama+"_tebeng", v, [(0,1,4), (2,3,5)], KAYU)
    box(nama+"_bubungan", (0, 0, z+tinggi), (0.18, 2*b+0.3, 0.16), TUA)
def tumpang(nama, a, b, z, bahan):
    v = [(-a,-b,z), (a,-b,z), (a,b,z), (-a,b,z)]
    v += [(x*0.55, y*0.6, z+1.6) for x, y, _ in v]
    mesh(nama+"_atap_bawah", v, [(0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (0,3,2,1), (4,5,6,7)], bahan)
    box(nama+"_leher", (0, 0, z+1.9), (a*1.05, b*1.15, 0.7), KAYU)
    limas(nama+"_atas", a*0.65, b*0.7, z+2.2, bahan, 2.4)
'''
