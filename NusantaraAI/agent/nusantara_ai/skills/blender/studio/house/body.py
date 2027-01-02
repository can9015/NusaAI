"""Tiang, lantai, dinding, jendela, serambi, dan tangga."""

CODE = '''def rumah_panggung(nama, w, d, kolong, atap, bahan):
    t, y0, serambi = 2.8, -d/2, 1.8
    z, yw = kolong + 0.16, y0 + serambi
    nx, ny = int(w // 2.5) + 1, int(d // 2.5) + 1
    for i in range(nx):
        for j in range(ny):
            x, y = -w/2 + 0.2 + i*(w-0.4)/(nx-1), y0 + 0.2 + j*(d-0.4)/(ny-1)
            box(nama+"_umpak", (x, y, 0.15), (0.5, 0.5, 0.3), BATU)
            box(nama+"_tiang", (x, y, (kolong+0.3)/2), (0.24, 0.24, kolong-0.3), KAYU)
    box(nama+"_lantai", (0, 0, kolong+0.08), (w+0.2, d+0.2, 0.16), KAYU)
    box(nama+"_dinding", (0, yw+(d-serambi)/2, z+t/2), (w-0.2, d-serambi, t), KAYU)
    for i in range(1, int((w-0.2)/0.3)):
        box(nama+"_papan", (-(w-0.2)/2+i*0.3, yw-0.012, z+t/2), (0.025, 0.02, t), TUA)
    box(nama+"_pintu", (0, yw-0.05, z+1.1), (1.3, 0.08, 2.2), TUA)
    for s in (-1, 1):
        box(nama+"_jendela", (s*(w/4+0.15), yw-0.05, z+1.45), (1.0, 0.08, 1.3), TUA)
        for j in range(2):
            box(nama+"_jendela", (s*(w/2-0.08), yw+(j+0.5)*(d-serambi)/2, z+1.45), (0.08, 1.0, 1.3), TUA)
        for x in (s*(w/2-0.15), s*0.9):
            box(nama+"_tiang_serambi", (x, y0+0.15, z+t/2), (0.17, 0.17, t), TUA)
        a, b = s*0.9, s*(w/2-0.15)
        box(nama+"_pegangan", ((a+b)/2, y0+0.15, z+0.9), (abs(b-a), 0.09, 0.09), TUA)
        for i in range(int(abs(b-a)/0.22)):
            box(nama+"_jeruji", (a+s*0.22*i, y0+0.15, z+0.45), (0.06, 0.06, 0.9), KAYU)
    n = math.ceil(z/0.2)
    for i in range(n-1):
        box(nama+"_tangga", (0, y0-(n-1-i)*0.28+0.04, (i+1)*z/n-0.04), (1.6, 0.3, 0.08), KAYU)
    atap(nama, w/2+0.7, d/2+0.7, z+t+0.1, bahan)
'''
