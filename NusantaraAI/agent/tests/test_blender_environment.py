from nusantara_ai.skills.blender.studio.library import environment


def test_environment_requests_do_not_need_the_model():
    assert environment.plan("tambahkan cahaya")[1] == "cahaya siang"
    assert environment.plan("tambah 5 pohon kelapa")[1] == "kelapa 5"
    assert environment.plan("buat rumah panggung") is None
    assert not environment.wants_house("tambahkan rumput di sekitar rumah panggung")
    assert environment.wants_house("buat 1 rumah panggung dengan pohon")
    compile(environment.CODE, "env", "exec")
