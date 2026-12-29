from __future__ import annotations

import re


CODE_NEGATION_CUES = (
    "jangan kode",
    "jangan berikan kode",
    "jangan buat kode",
    "tanpa kode",
    "tidak perlu kode",
    "tidak usah kode",
    "bukan kode",
)

CODE_REQUEST_CUES = (
    "contoh kode",
    "tuliskan kode",
    "buat kode",
    "kode python",
    "script python",
    "skrip python",
    "contoh script",
    "contoh skrip",
    "implementasi python",
    "implementasikan dengan python",
    "bpy code",
)

PYTHON_BLOCK_RE = re.compile(
    r"```(?:python|py)\s*\n.*?```",
    flags=re.IGNORECASE | re.DOTALL,
)


TRAILING_LIST_MARKER_RE = re.compile(r"(?:^|\n)\s*(?:[-*]|\d+[.)])\s*$")
TRAILING_CLAUSE_RE = re.compile(
    r"\b(?:yang|dan|atau|dengan|untuk|karena|seperti|menjadi|adalah|"
    r"berupa|menggunakan|melalui|terdiri|termasuk|akan|dapat|bisa|serta|"
    r"pada|dalam|sebagai|guna|agar|template)\s*$",
    re.IGNORECASE,
)


def is_obviously_incomplete(answer: str) -> bool:
    """Detect clearly unfinished Markdown markers and common dangling clauses."""
    value = answer.rstrip()
    if not value:
        return False
    if TRAILING_LIST_MARKER_RE.search(value):
        return True
    last_line = value.splitlines()[-1].strip()
    if not last_line:
        return False
    # Closed code blocks and Markdown table rows are valid structural endings.
    if last_line.endswith("```") or last_line.endswith("|"):
        return False
    # A heading cannot be the final content of a completed answer.
    if re.match(r"^#{1,6}\s+.+$", last_line):
        return True
    # A normal prose/list line without terminal punctuation may be cut off.
    if not re.search(r"[.!?…:;)]$", last_line):
        return bool(TRAILING_CLAUSE_RE.search(last_line)) or len(last_line) < 50
    return False


LIVE_SCENE_CONTEXT_RE = re.compile(
    r"\b(?:scene.{0,40}\b(?:saat ini|sekarang|aktif)\b|"
    r"(?:saat ini|sekarang|currently|at present).{0,40}\bscene\b|active scene)\b",
    re.IGNORECASE,
)
LIVE_SCENE_ASSERTION_RE = re.compile(
    r"\b(?:memiliki|berisi|memuat|terdapat|ada|contains?|has|includes?)\b"
    r".{0,90}\b(?:object|objek|cube|camera|light|collection|material)\b",
    re.IGNORECASE,
)


def _is_unverified_live_scene_line(line: str) -> bool:
    lowered = line.casefold()
    has_scene = re.search(r"\bscene\b", lowered) is not None
    has_current_marker = LIVE_SCENE_CONTEXT_RE.search(line) is not None
    has_entity = re.search(
        r"\b(?:object|objek|cube|camera|light|collection|material)\b",
        lowered,
    ) is not None
    has_state_verb = LIVE_SCENE_ASSERTION_RE.search(line) is not None
    return has_scene and has_current_marker and has_entity and has_state_verb


def strip_unverified_scene_state_claims(
    answer: str, *, live_facts_read: bool
) -> tuple[str, int]:
    """Remove only explicit current-scene inventory claims without same-turn MCP evidence."""
    if live_facts_read:
        return answer, 0
    lines: list[str] = []
    removed = 0
    for line in answer.splitlines():
        if not _is_unverified_live_scene_line(line):
            lines.append(line)
            continue
        # Remove the unsupported inventory sentence without inserting an
        # internal guard marker into the user-facing explanation.
        sentences = re.split(r"(?<=[.!?])\s+", line.strip())
        kept: list[str] = []
        for sentence in sentences:
            if _is_unverified_live_scene_line(sentence):
                removed += 1
            elif sentence:
                kept.append(sentence)
        if kept:
            lines.append(" ".join(kept))
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip("\n")
    return cleaned, removed


def remove_trailing_incomplete_marker(answer: str) -> str:
    """Remove only a dangling final list marker before requesting continuation."""
    return TRAILING_LIST_MARKER_RE.sub("", answer.rstrip()).rstrip()


COLLECTION_LINK_PSEUDONYMS = (
    (
        re.compile(r"\bCollection\s*Objects\s*\.\s*link\s*\(\s*\)", re.IGNORECASE),
        "`collection.objects.link(object)`",
    ),
    (
        re.compile(r"\bCollection\s*\.\s*children\s*\.\s*link\s*\(\s*\)", re.IGNORECASE),
        "`collection.children.link(child_collection)`",
    ),
)


def normalize_known_api_pseudonyms(answer: str) -> tuple[str, int]:
    """Correct only the two known malformed Collection link labels."""
    cleaned = answer
    replaced = 0
    for pattern, canonical in COLLECTION_LINK_PSEUDONYMS:
        cleaned, count = pattern.subn(canonical, cleaned)
        replaced += count
    return cleaned, replaced


def strip_unrequested_python_blocks(prompt: str, answer: str) -> tuple[str, int]:
    """Remove Python examples unless the user explicitly asked for code.

    This is a presentation guard, not a code/API validator. Requested code still
    passes through the separate static Evidence Validator.
    """
    blocks = PYTHON_BLOCK_RE.findall(answer)
    if not blocks:
        return answer, 0
    lowered = prompt.casefold()
    has_negative_request = any(cue in lowered for cue in CODE_NEGATION_CUES)
    has_positive_request = any(cue in lowered for cue in CODE_REQUEST_CUES)
    if has_positive_request and not has_negative_request:
        return answer, 0

    cleaned, count = PYTHON_BLOCK_RE.subn(
        "[Contoh Python dihilangkan: pengguna belum meminta kode; API dan tipe data perlu diverifikasi sebelum diberikan.]",
        answer,
    )
    return cleaned, count



def normalize_asset_pipeline_claims(answer: str) -> tuple[str, int]:
    """Correct a few recurring, objectively false asset-pipeline claims.

    This is a narrow response guard, not a proof that the rest of an answer is correct.
    """
    corrected = answer
    changed_total = 0
    rules = (
        (
            re.compile(
                r"[^.!?\n]*(?:automatic batching|batching otomatis)[^.!?\n]*"
                r"(?:glb|gltf|ekspor|export)[^.!?\n]*[.!?]?",
                re.IGNORECASE,
            ),
            "Ekspor GLB/glTF bukan automatic batching dan tidak menjamin satu draw call. "
            "Blender 5.3 memiliki opsi GPU Instances untuk EXT_mesh_gpu_instancing pada objek yang memenuhi syarat; "
            "fitur itu adalah jalur instancing, bukan batching draw-call. Ukur hasilnya di runtime target.",
        ),
        (
            re.compile(
                r"[^.!?\n]*(?:Blender[^.!?\n]*LOD Groups|LOD Groups[^.!?\n]*Blender)"
                r"[^.!?\n]*[.!?]?",
                re.IGNORECASE,
            ),
            "Jangan mengasumsikan Blender memiliki LOD Groups bawaan atau menjalankan pergantian LOD runtime. "
            "Siapkan varian mesh LOD secara eksplisit; pemilihan dan pergantiannya harus ditangani sistem "
            "runtime atau add-on yang dipilih dan diuji.",
        ),
        (
            re.compile(
                r"[^.!?\n]*(?:sculpting|sculpt)[^.!?\n]*"
                r"(?:tidak mengubah|tidak merubah|does not change)[^.!?\n]*topolog(?:i|y)[^.!?\n]*[.!?]?",
                re.IGNORECASE,
            ),
            "Sculpting dapat mengubah geometri dan topology. Pertahankan source low-poly, kerjakan high-poly pada "
            "duplikat, lakukan retopology bila diperlukan, lalu bake detail ke aset produksi.",
        ),
        (
            re.compile(
                r"[^.!?\n]*instancing[^.!?\n]*(?:satu|one)\s+(?:buah\s+)?draw call[^.!?\n]*[.!?]?",
                re.IGNORECASE,
            ),
            "Instancing dapat mengurangi overhead untuk banyak object serupa, tetapi tidak menjamin satu draw call. "
            "Jumlah aktual bergantung pada material, submesh, pass, transparansi, dan implementasi renderer.",
        ),
        (
            re.compile(
                r"[^.!?\n]*collision[^.!?\n]*(?:dikenali oleh engine|engine[^.!?\n]*(?:mengenali|recognizes|recognises)|"
                r"otomatis menjadi collider|automatically becomes a collider)[^.!?\n]*[.!?]?",
                re.IGNORECASE,
            ),
            "Mesh atau metadata collision di GLB tidak otomatis menjadi Collider/RigidBody aktif. "
            "Geometri collision perlu dipetakan dan dipasang ke komponen physics oleh implementasi runtime yang diuji.",
        ),
    )
    for pattern, replacement in rules:
        corrected, count = pattern.subn(replacement, corrected)
        changed_total += count

    # Correct the exact wrong target-type pattern: linking a Collection to a Scene
    # through collection.objects.link(object). Object-to-Collection links remain untouched.
    lines = corrected.splitlines()
    for index, line in enumerate(lines):
        is_collection_to_scene = (
            re.search(r"\b(?:menautkan|menghubungkan|menambahkan)\b.{0,35}\bcollections?\b", line, re.IGNORECASE)
            and re.search(r"\b(?:ke|into|to)\b.{0,30}\bscene\b", line, re.IGNORECASE)
            and "collection.objects.link(object)" in line
        )
        if is_collection_to_scene:
            lines[index] = line.replace(
                "collection.objects.link(object)",
                "scene.collection.children.link(child_collection)",
            )
            changed_total += 1
    return "\n".join(lines), changed_total


def _normalize_overlap_line(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip()).casefold()
    return re.sub(r"[^\w]+", " ", value, flags=re.UNICODE).strip()


def merge_continuation(previous: str, continuation: str, *, max_overlap_lines: int = 48) -> str:
    """Append a model continuation without duplicating an exact heading/paragraph prefix."""
    previous = previous.rstrip()
    continuation = continuation.lstrip()
    if not previous:
        return continuation
    if not continuation:
        return previous

    previous_lines = previous.splitlines()
    continuation_lines = continuation.splitlines()
    limit = min(max_overlap_lines, len(previous_lines), len(continuation_lines))
    for size in range(limit, 0, -1):
        left = [_normalize_overlap_line(line) for line in previous_lines[-size:]]
        right = [_normalize_overlap_line(line) for line in continuation_lines[:size]]
        if any(left) and left == right:
            remainder = "\n".join(continuation_lines[size:]).lstrip()
            return previous if not remainder else previous + "\n" + remainder

    # A repeated section heading can recur even when the previous generation
    # stopped in the middle of the following sentence. Drop only that heading.
    first_content = next(
        (index for index, line in enumerate(continuation_lines) if line.strip()),
        None,
    )
    if first_content is not None:
        first_line = continuation_lines[first_content].strip()
        if re.match(r"^#{1,6}\s+.+$", first_line):
            heading = _normalize_overlap_line(first_line)
            recent_headings = {
                _normalize_overlap_line(line.strip())
                for line in previous_lines[-max_overlap_lines:]
                if re.match(r"^#{1,6}\s+.+$", line.strip())
            }
            if heading in recent_headings:
                del continuation_lines[first_content]
                continuation = "\n".join(continuation_lines).lstrip()
                if not continuation:
                    return previous
                return previous + "\n" + continuation

    return previous + "\n" + continuation


def deduplicate_repeated_sections(answer: str) -> tuple[str, int]:
    """Remove repeated numbered headings and duplicate opening paragraphs.

    Continuation generations can replay a section header and its first paragraph.
    Only numbered Markdown headings are deduplicated; non-numbered headings and
    new content following a replayed heading are preserved.
    """
    blocks = re.split(r"\n[ \t]*\n", answer.strip())
    if not blocks or not answer.strip():
        return answer, 0

    seen_section_numbers: set[str] = set()
    seen_content: set[str] = set()
    output: list[str] = []
    replaying_duplicate_section = False
    removed = 0

    for block in blocks:
        value = block.strip()
        if not value:
            continue
        heading = re.fullmatch(r"#{1,6}\s+(\d+)\s*[.)-]\s*.+", value)
        if heading:
            section_number = heading.group(1)
            if section_number in seen_section_numbers:
                removed += 1
                replaying_duplicate_section = True
                continue
            seen_section_numbers.add(section_number)
            replaying_duplicate_section = False
            output.append(value)
            continue

        normalized = re.sub(r"\s+", " ", value).casefold()
        if replaying_duplicate_section and normalized in seen_content:
            removed += 1
            continue

        replaying_duplicate_section = False
        output.append(value)
        if len(normalized) >= 24:
            seen_content.add(normalized)

    return "\n\n".join(output), removed


CJK_SCRIPT_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+")


def strip_unrequested_cjk_text(prompt: str, answer: str) -> tuple[str, int]:
    """Remove accidental CJK script fragments unless the user requested that script."""
    if CJK_SCRIPT_RE.search(prompt):
        return answer, 0
    cleaned, count = CJK_SCRIPT_RE.subn("", answer)
    if count:
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        cleaned = re.sub(r" +([,.;:!?])", r"\1", cleaned)
        cleaned = re.sub(r" *\n *", "\n", cleaned)
    return cleaned, count


def strip_misassigned_gltf_import_options(answer: str) -> tuple[str, int]:
    """Hold paragraphs that present import-only glTF options as exporter arguments."""
    parts = re.split(r"(\n[ \t]*\n)", answer)
    removed = 0
    for index, part in enumerate(parts):
        lowered = part.casefold()
        has_export_operator = "bpy.ops.export_scene.gltf" in lowered or "export_scene.gltf" in lowered
        has_import_only_option = "import_pack_images" in lowered or "merge_vertices" in lowered
        explicitly_correct = bool(re.search(
            r"\b(?:opsi|parameter)\s+(?:impor|import)\b|"
            r"\b(?:impor|import).{0,50}\b(?:bukan|not)\b.{0,50}\b(?:opsi|parameter)\b.{0,20}\b(?:ekspor|export)\b|"
            r"\b(?:bukan|not)\b.{0,50}\b(?:opsi|parameter)\b.{0,20}\b(?:ekspor|export)\b",
            lowered,
        ))
        if has_export_operator and has_import_only_option and not explicitly_correct:
            parts[index] = (
                "Catatan teknis: import_pack_images dan merge_vertices adalah parameter impor glTF, "
                "bukan parameter ekspor. Opsi ekspor harus diperiksa pada signature "
                "bpy.ops.export_scene.gltf untuk versi Blender yang digunakan."
            )
            removed += 1
    return "".join(parts), removed

