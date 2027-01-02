from nusantara_ai.skills.blender.studio.library import actions, environment


def test_delete_and_animation_are_recognised():
    assert actions.plan("hapus pohon kelapa")[1] == "hapus kelapa"
    assert actions.plan("hapus file itu") is None
    assert environment.plan("animasikan motor")[1] == "animasi motor"
    assert environment.plan("tambah lampu jalan")[1] == "tiang 3"
    assert environment.plan("animasikan dan kamera keliling")[1] == "animasi isi scene, kamera keliling"
    assert environment.plan("putar kamera")[1] == "kamera keliling"
    assert environment.plan("tambah 2 sapi")[1] == "sapi 2"
    for request in ("hapus semua", "animasikan"):
        compile(actions.plan(request)[0], "aksi", "exec")
