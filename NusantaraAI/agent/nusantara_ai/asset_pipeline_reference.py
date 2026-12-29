from __future__ import annotations

BLENDER_GLTF_MANUAL_URL = "https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html"
FLUTTER_SCENE_ASSET_GUIDE_URL = "https://fscene.dev/guides/assets-and-loading/"
FLUTTER_SCENE_BUILD_HOOK_URL = "https://pub.dev/documentation/flutter_scene/latest/build_hooks/buildScenes.html"
FLUTTER_SCENE_PACKAGE_URL = "https://pub.dev/packages/flutter_scene"

_RUNTIME_MARKERS = ("flutter scene", "flutter_scene", "glb", "gltf")
_PIPELINE_MARKERS = (
    "pipeline", "modular", "zoning", "asset", "aset", "export", "import",
    "collision", "collider", "material", "topology", "draw call",
    "instancing", "lod", "retopology",
)


def is_asset_pipeline_question(prompt: str) -> bool:
    lowered = prompt.casefold()
    has_runtime = any(term in lowered for term in _RUNTIME_MARKERS)
    topic_count = sum(1 for term in _PIPELINE_MARKERS if term in lowered)
    return has_runtime and topic_count >= 2


def build_asset_pipeline_reference(prompt: str) -> str:
    """Build a concise evidence sheet only for the project's Blender-to-runtime asset questions."""
    if not is_asset_pipeline_question(prompt):
        return ""

    return f"""=== EVIDENCE KHUSUS PIPELINE ASET NUSANTARA ===
Ruang lingkup: Blender 5.3 untuk authoring, Flutter Scene package 0.25.1 sebagai target proyek yang sudah dikonfigurasi. Detail runtime yang sensitif terhadap versi harus diverifikasi terhadap dependency yang benar-benar terkunci.

FAKTA BLENDER 5.3 / glTF 2.0:
- Export glTF mendukung mesh, material glTF-compatible (termasuk Principled BSDF), tekstur, kamera/lampu jika dipilih, animasi/skin, serta custom properties sebagai extras jika opsi yang sesuai diaktifkan.
- Quads dan n-gons ditriangulasi saat export. UV seams dan flat-shaded edges dapat menambah vertex pada data ekspor. Curve/non-mesh tidak dipertahankan sebagai curve; konversikan ke mesh bila runtime membutuhkan polygon mesh.
- Opsi GPU Instances mengekspor EXT_mesh_gpu_instancing. Ini bukan automatic batching dan tidak menjamin satu draw call. Batasan mencakup instance berupa mesh, tanpa children, memiliki parent bersama, serta berbagi mesh data; material variation tidak otomatis dikelola oleh extension.
- Full Collection Hierarchy adalah opsi eksplisit yang mengekspor Collection sebagai empty hierarchy nodes. Object yang termasuk lebih dari satu Collection hanya diekspor sekali pada Collection pertama yang ditemukan.
- Custom properties dapat menjadi glTF extras jika diaktifkan; extras bukan Collider/RigidBody standar.
- Material glTF core mengikuti workflow PBR yang kompatibel. Jangan menganggap seluruh node graph Blender bebas akan diekspor identik.
- import_pack_images dan merge_vertices adalah opsi glTF IMPORT, bukan parameter bpy.ops.export_scene.gltf.
- collection.objects.link(object) menambahkan Object ke Collection. parent_collection.children.link(child_collection) menautkan child Collection ke parent Collection.

FAKTA FLUTTER SCENE:
- Dokumentasi Assets and Loading menjelaskan pemuatan GLB langsung melalui Node.fromGlbAsset / Node.fromGlbBytes.
- Untuk aset yang dikemas bersama aplikasi, build hook buildScenes mengonversi sumber .glb menjadi .fsceneb; hasilnya dimuat melalui loadScene menggunakan source path. Dokumentasi menyebut preprocessing saat build menghindari parsing glTF berulang pada setiap runtime load.
- Jalur Node.fromGlbAsset yang mem-parsing GLB secara runtime dan jalur build-time .fsceneb yang dimuat dengan loadScene adalah dua mode berbeda. Pilih berdasarkan aset statis aplikasi atau aset yang baru tersedia saat runtime.
- Flutter Scene memiliki subsystem physics, tetapi GLB mesh/extras saja bukan bukti bahwa Collider atau RigidBody sudah dikonfigurasi. Runtime harus membuat/memasang komponen physics yang sesuai.
- Jangan menyimpulkan bahwa EXT_mesh_gpu_instancing dari Blender otomatis menjadi InstancedMesh di Flutter Scene 0.25.1 tanpa bukti import/runtime versi tersebut.
- Jangan mengklaim pergantian LOD runtime tersedia otomatis. Authoring varian LOD, serialisasi/export varian, dan pemilihan varian oleh runtime adalah persoalan terpisah.

ATURAN PRODUKSI:
- Grid 1 meter, ukuran modul, dan pivot di tengah/basis bukan standar universal. Tetapkan unit scale, grid increment, toleransi snap, sumbu, anchor/pivot dan snap points menurut keluarga aset, lalu uji sambungan modul.
- Simpan source low-poly. Duplikasikan untuk high-poly sculpt; sculpt dapat mengubah topology. Retopology bila diperlukan, kemudian bake detail yang diperlukan ke low-poly.
- Polygon/triangle/vertex count berbeda dari draw calls. Draw calls dipengaruhi submissions, mesh primitives/submeshes, material/pass, batching dan instancing. Profilkan pada runtime target.
- Collision sebaiknya memakai bentuk sederhana/low-poly yang sesuai kebutuhan gameplay. Tetapkan konvensi nama/metadata jika membantu, tetapi jelaskan bahwa komponen collider dibuat dan dipasang oleh runtime.
- Blender Collection mengatur hierarki dan organisasi; bukan sistem batching, instancing, atau LOD runtime dengan sendirinya.

SUMBER:
- Blender 5.3 glTF 2.0 Manual: {BLENDER_GLTF_MANUAL_URL}
- Flutter Scene Assets and Loading: {FLUTTER_SCENE_ASSET_GUIDE_URL}
- Flutter Scene buildScenes API: {FLUTTER_SCENE_BUILD_HOOK_URL}
- Flutter Scene package/version history: {FLUTTER_SCENE_PACKAGE_URL}
=== AKHIR EVIDENCE PIPELINE ASET ==="""