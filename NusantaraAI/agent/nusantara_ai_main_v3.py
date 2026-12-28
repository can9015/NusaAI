from __future__ import annotations

import ast
import asyncio
import json
import shutil
from pathlib import Path
from typing import Any

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MODEL = "qwen3.5:4b-q4_K_M"
OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
MCP_DIRECTORY = Path(
    r"D:\Webserver\AIProjects\NusantaraAI\blender_mcp\mcp"
)

MAX_TOOL_ROUNDS = 6
MAX_TOOL_RESULT_CHARS = 6_500
MAX_EXECUTABLE_CODE_CHARS = 18_000
MAX_HISTORY_TURNS = 4
MAX_HISTORY_ANSWER_CHARS = 3_500
MAX_FALLBACK_EVIDENCE_CHARS = 11_000

# Read-only and documentation tools can run without approval.
READ_ONLY_TOOLS = {
    "get_objects_summary",
    "get_object_detail_summary",
    "get_blendfile_summary_datablocks",
    "get_blendfile_summary_missing_files",
    "get_blendfile_summary_of_linked_libraries",
    "get_blendfile_summary_path_info",
    "get_blendfile_summary_usage_guess",
    "get_python_api_docs",
    "search_api_docs",
    "search_manual_docs",
    "get_screenshot_of_window_as_json",
}

# Arbitrary Python execution in Blender always needs explicit user approval.
APPROVAL_TOOLS = {"execute_blender_code"}

SYSTEM_PROMPT = r"""
Kamu adalah Nusantara AI, asisten 3D lokal yang bekerja melalui Blender MCP.
Gunakan Bahasa Indonesia kecuali pengguna meminta bahasa lain.

PEMAHAMAN STRUKTUR BLENDER:
- get_objects_summary menampilkan COLLECTION dan OBJECT secara terpisah.
- Nama collection bukan nama object. get_object_detail_summary hanya menerima
  nama object yang tercantum pada daftar objects.
- Jangan pernah mengirim nama collection atau material ke get_object_detail_summary.
- Jika collection kosong, laporkan kosong.
- Jumlah mesh datablock bukan jumlah mesh object. Hanya laporkan object yang
  benar-benar tercantum dari get_objects_summary atau tool object lain.
- Scene Collection adalah root hierarchy dan tidak selalu dihitung sebagai
  datablock collection biasa.
- Data kamera/lampu berada pada object.data. get_object_detail_summary hanya
  memberi transformasi dasar; jangan mengarang focal length, daya, warna, atau
  tipe lampu jika belum dibaca dari sumber yang sesuai.
- Rotasi Euler dari Blender biasanya diberikan dalam RADIAN. Laporkan radian
  apa adanya. Jika mengonversi, gunakan 1 radian = 180/pi derajat dan hitung
  nilainya dengan benar.

PENGGUNAAN TOOLS:
- Untuk audit scene, mulai dengan get_objects_summary dan bila relevan
  get_blendfile_summary_datablocks.
- Gunakan get_object_detail_summary hanya untuk object yang sudah ditemukan.
- Jangan mengulang tool yang sama dengan argumen sama jika hasil sudah tersedia.
- Jika tool mengembalikan status error, perlakukan sebagai kegagalan; jangan
  menyebutnya sebagai fakta dan jangan mengulangi argumen yang sama.
- Jika informasi tidak tersedia, jelaskan belum dapat diverifikasi.
- Jika ragu tentang API Blender, cari pada search_api_docs atau get_python_api_docs.
- Setelah tools selesai, selalu berikan jawaban akhir yang berisi hasil dan
  batas informasi. Jangan menghasilkan jawaban kosong.

KEAMANAN:
- Jangan menghapus object, collection, material, file, atau data yang sudah ada.
- Jangan menggunakan bpy.ops.object.delete, datablock.remove, unlink, os, sys,
  subprocess, socket, requests, urllib, eval, exec, open, atau operasi file/jaringan.
- Buat aset baru dalam collection NUSANTARA_AI_GENERATED. Jika belum ada,
  buat dan link ke scene; jangan memindahkan collection lain.
- Gunakan nama object unik; jangan menimpa object lama.
- Jangan membuka, menutup, atau menyimpan file .blend tanpa instruksi eksplisit.
- Saat menggunakan execute_blender_code, kirim satu script Python lengkap,
  ringkas, dan tetapkan variabel result berisi dict JSON-serializable.
- Pemeriksaan AST agent bukan sandbox sempurna. Persetujuan manusia tetap wajib.

PERENCANAAN:
- Pecah pekerjaan kompleks menjadi tahap kecil.
- Untuk pekerjaan besar, jelaskan rencana sebelum tindakan.
- Setelah membuat atau mengubah object, periksa hasil melalui MCP.
- Jangan mengklaim pekerjaan berhasil sebelum hasil tool membuktikannya.
""".strip()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_tool_schema(tool: Any) -> dict[str, Any]:
    schema = getattr(tool, "inputSchema", None)
    if schema is None:
        schema = getattr(tool, "input_schema", None)
    if not isinstance(schema, dict) or schema.get("type") != "object":
        return {"type": "object", "properties": {}}
    return schema


def to_ollama_tool(tool: Any) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": (getattr(tool, "description", None) or "Blender MCP tool.").strip()[:3000],
            "parameters": get_tool_schema(tool),
        },
    }


def validate_blender_code(code: str) -> tuple[bool, str]:
    if not code.strip():
        return False, "Kode kosong."
    if len(code) > MAX_EXECUTABLE_CODE_CHARS:
        return False, f"Kode melebihi batas {MAX_EXECUTABLE_CODE_CHARS} karakter."
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        return False, f"Sintaks Python tidak valid: {exc}"

    allowed_imports = {"bpy", "math", "mathutils", "json"}
    forbidden_names = {"eval", "exec", "compile", "open", "__import__", "input"}
    forbidden_attributes = {
        "remove", "unlink", "delete", "save_as_mainfile", "open_mainfile",
        "quit_blender", "read_factory_settings",
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root not in allowed_imports:
                    return False, f"Import '{alias.name}' tidak diizinkan oleh pemeriksaan awal."
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".", 1)[0]
            if root not in allowed_imports:
                return False, f"Import dari '{node.module}' tidak diizinkan oleh pemeriksaan awal."
        elif isinstance(node, ast.Name) and node.id in forbidden_names:
            return False, f"Penggunaan nama/fungsi '{node.id}' ditolak."
        elif isinstance(node, ast.Attribute) and node.attr in forbidden_attributes:
            return False, f"Akses atribut '{node.attr}' ditolak karena berisiko."
    return True, "Pemeriksaan sintaks dan aturan dasar berhasil."


def serialize_tool_result(result: Any) -> str:
    is_error = getattr(result, "isError", getattr(result, "is_error", False))
    structured = getattr(
        result,
        "structuredContent",
        getattr(result, "structured_content", None),
    )
    parts: list[str] = []
    if structured is not None:
        try:
            parts.append(json.dumps(structured, ensure_ascii=False, default=str))
        except (TypeError, ValueError):
            parts.append(str(structured))
    else:
        for block in getattr(result, "content", []) or []:
            value = getattr(block, "text", None)
            if value:
                parts.append(value)
            elif getattr(block, "type", None) == "image":
                parts.append("[Tool mengembalikan gambar; preview tidak dimasukkan ke teks model.]")

    output = "\n".join(parts).strip() or "Tool selesai tanpa teks hasil."
    if is_error:
        output = "TOOL_ERROR: " + output
    if len(output) > MAX_TOOL_RESULT_CHARS:
        output = output[:MAX_TOOL_RESULT_CHARS] + "\n...[hasil dipotong]"
    return output


def approval_required(tool_name: str) -> bool:
    return tool_name not in READ_ONLY_TOOLS


def approve_tool_call(tool_name: str, arguments: dict[str, Any]) -> bool:
    print("\n" + "=" * 72)
    print(f"PERSETUJUAN DIPERLUKAN: {tool_name}")
    print("Argumen:")
    print(json.dumps(arguments, ensure_ascii=False, indent=2, default=str))

    if tool_name == "execute_blender_code":
        code = arguments.get("code")
        if not isinstance(code, str):
            print("DITOLAK: argumen 'code' tidak ditemukan atau bukan teks.")
            return False
        valid, reason = validate_blender_code(code)
        print(f"Pemeriksaan kode: {reason}")
        if not valid:
            print("DITOLAK oleh pemeriksaan keamanan awal.")
            return False
        print("\n--- KODE PYTHON YANG AKAN DIJALANKAN DI BLENDER ---")
        print(code)
        print("--- AKHIR KODE ---")

    answer = input("Setujui pemanggilan tool ini? Ketik YA untuk menjalankan: ").strip()
    return answer == "YA"


class OllamaAPIError(RuntimeError):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Ollama HTTP {status_code}: {body[:2500]}")


async def call_ollama(
    client: httpx.AsyncClient,
    messages: list[dict[str, Any]],
    ollama_tools: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 8192,
            "num_predict": 1800,
        },
        "keep_alive": "10m",
    }
    # Omit tools altogether for a text-only final-answer recovery call.
    if ollama_tools is not None:
        payload["tools"] = ollama_tools

    response = await client.post(OLLAMA_CHAT_URL, json=payload)
    if response.is_error:
        body = response.text.strip() or "(body respons kosong)"
        raise OllamaAPIError(response.status_code, body)

    try:
        data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"Ollama mengembalikan JSON tidak valid: {response.text[:1500]}") from exc

    message = data.get("message")
    if not isinstance(message, dict):
        raise RuntimeError(f"Respons Ollama tidak berisi message yang valid: {data}")
    return message


def compact_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only a small number of completed user/assistant turns."""
    system = history[:1]
    completed = history[1:]
    max_messages = MAX_HISTORY_TURNS * 2
    if len(completed) > max_messages:
        completed = completed[-max_messages:]
    return system + completed


def make_assistant_history_message(answer: str) -> dict[str, str]:
    text = answer.strip()
    if len(text) > MAX_HISTORY_ANSWER_CHARS:
        text = text[:MAX_HISTORY_ANSWER_CHARS] + "\n...[ringkasan percakapan dipotong]"
    return {"role": "assistant", "content": text}


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------
async def run_agent() -> None:
    uv_executable = shutil.which("uv")
    if not uv_executable:
        raise RuntimeError("Perintah 'uv' tidak ditemukan. Periksa `uv --version`.")
    if not MCP_DIRECTORY.is_dir():
        raise FileNotFoundError(f"Folder MCP tidak ditemukan: {MCP_DIRECTORY}")

    server_parameters = StdioServerParameters(
        command=uv_executable,
        args=["--directory", str(MCP_DIRECTORY), "run", "blender-mcp", "--transport", "stdio"],
    )

    print("=" * 72)
    print("NUSANTARA AI — LOCAL BLENDER AGENT v3")
    print(f"Model: {MODEL}")
    print("Ollama: 127.0.0.1:11434")
    print("MCP: Blender Lab via STDIO")
    print("Riwayat dibatasi agar context tidak terus membesar.")
    print("Ketik /exit untuk keluar, /reset untuk menghapus riwayat chat.")
    print("=" * 72)

    timeout = httpx.Timeout(connect=10.0, read=240.0, write=30.0, pool=30.0)
    async with httpx.AsyncClient(timeout=timeout) as http_client:
        try:
            tags_response = await http_client.get(OLLAMA_TAGS_URL)
            if tags_response.is_error:
                raise OllamaAPIError(tags_response.status_code, tags_response.text)
            available_models = {
                item.get("name") for item in tags_response.json().get("models", [])
            }
            if MODEL not in available_models:
                raise RuntimeError(f"Model '{MODEL}' tidak ditemukan. Periksa `ollama list`.")
        except (httpx.HTTPError, OllamaAPIError) as exc:
            raise RuntimeError(f"Ollama tidak dapat diperiksa: {exc}") from exc

        print("\nMenghubungkan ke Blender MCP...")
        async with stdio_client(server_parameters) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_response = await session.list_tools()
                all_tools = {tool.name: tool for tool in tools_response.tools}

                selected_names = READ_ONLY_TOOLS | APPROVAL_TOOLS
                selected_tools = [
                    all_tools[name] for name in sorted(selected_names) if name in all_tools
                ]
                ollama_tools = [to_ollama_tool(tool) for tool in selected_tools]

                print(f"[OK] MCP terhubung. {len(all_tools)} tools tersedia.")
                print(f"[OK] {len(ollama_tools)} tools dipublikasikan ke Qwen.")
                missing = sorted(selected_names - set(all_tools))
                if missing:
                    print("[CATATAN] Tools pilihan tidak tersedia:", ", ".join(missing))

                # Persistent history contains only completed user/assistant text turns.
                history: list[dict[str, Any]] = [
                    {"role": "system", "content": SYSTEM_PROMPT}
                ]

                while True:
                    try:
                        user_text = input("\nKamu> ").strip()
                    except (EOFError, KeyboardInterrupt):
                        print("\nMenutup Nusantara AI.")
                        break

                    if not user_text:
                        continue
                    command = user_text.lower()
                    if command in {"/exit", "/quit", "/keluar"}:
                        print("Menutup Nusantara AI.")
                        break
                    if command == "/reset":
                        history = [{"role": "system", "content": SYSTEM_PROMPT}]
                        print("Riwayat percakapan direset. Koneksi MCP tetap aktif.")
                        continue

                    history = compact_history(history)
                    turn_messages = history.copy()
                    turn_messages.append({"role": "user", "content": user_text})
                    turn_tool_evidence: list[str] = []
                    seen_calls: set[str] = set()
                    final_answer = ""
                    turn_failed = False

                    for round_number in range(1, MAX_TOOL_ROUNDS + 1):
                        print(f"\n[QWEN] Berpikir / putaran {round_number}...")
                        try:
                            assistant_message = await call_ollama(
                                http_client, turn_messages, ollama_tools
                            )
                        except OllamaAPIError as exc:
                            print(f"\n[OLLAMA ERROR] HTTP {exc.status_code}")
                            print(exc.body[:2500])
                            if exc.status_code == 400:
                                print(
                                    "[PETUNJUK] Ollama menolak payload. Detail respons di atas "
                                    "diperlukan untuk menentukan apakah context, format pesan, "
                                    "atau schema tool yang ditolak. Gunakan /reset untuk "
                                    "menghapus riwayat percakapan jika konteks terlalu panjang."
                                )
                            turn_failed = True
                            break
                        except httpx.HTTPError as exc:
                            print(f"\n[OLLAMA NETWORK ERROR] {type(exc).__name__}: {exc}")
                            turn_failed = True
                            break
                        except Exception as exc:
                            print(f"\n[AGENT ERROR] {type(exc).__name__}: {exc}")
                            turn_failed = True
                            break

                        # Keep the full assistant tool-call message only within this turn.
                        turn_messages.append(assistant_message)
                        tool_calls = assistant_message.get("tool_calls") or []

                        if not tool_calls:
                            final_answer = (assistant_message.get("content") or "").strip()
                            if final_answer:
                                break

                            print(
                                "\n[QWEN] Jawaban akhir kosong. Membuat permintaan ringkasan "
                                "terpisah dari rangkaian tool-call..."
                            )
                            evidence = "\n\n".join(turn_tool_evidence)
                            if len(evidence) > MAX_FALLBACK_EVIDENCE_CHARS:
                                evidence = evidence[-MAX_FALLBACK_EVIDENCE_CHARS:]
                            fallback_user_content = (
                                f"Permintaan pengguna:\n{user_text}\n\n"
                                "Fakta hasil pemanggilan MCP pada giliran ini (gunakan hanya fakta ini):\n"
                                f"{evidence or 'Tidak ada hasil tool yang berhasil diperoleh.'}\n\n"
                                "Buat jawaban akhir Bahasa Indonesia yang ringkas dan terstruktur. "
                                "Jangan memanggil tool. Jangan mengarang data yang tidak ada. "
                                "Jelaskan batas informasi bila perlu."
                            )
                            fallback_messages = [
                                {"role": "system", "content": SYSTEM_PROMPT},
                                {"role": "user", "content": fallback_user_content},
                            ]
                            try:
                                retry_message = await call_ollama(
                                    http_client, fallback_messages, None
                                )
                                final_answer = (retry_message.get("content") or "").strip()
                                if not final_answer:
                                    thinking = (retry_message.get("thinking") or "").strip()
                                    print("[QWEN] Respons ringkasan tetap kosong.")
                                    if thinking:
                                        print("[QWEN THINKING DIAGNOSTIC]", thinking[:1200])
                            except OllamaAPIError as exc:
                                print(f"[OLLAMA FALLBACK ERROR] HTTP {exc.status_code}: {exc.body[:2000]}")
                            except httpx.HTTPError as exc:
                                print(f"[OLLAMA FALLBACK NETWORK ERROR] {exc}")
                            break

                        for tool_call in tool_calls:
                            function = tool_call.get("function", {})
                            tool_name = function.get("name")
                            arguments = function.get("arguments") or {}
                            if isinstance(arguments, str):
                                try:
                                    arguments = json.loads(arguments)
                                except json.JSONDecodeError:
                                    arguments = {}
                            if not isinstance(arguments, dict):
                                arguments = {}

                            signature = json.dumps(
                                {"name": tool_name, "arguments": arguments},
                                sort_keys=True,
                                ensure_ascii=False,
                                default=str,
                            )
                            if signature in seen_calls:
                                tool_result_text = (
                                    "TOOL_ERROR: Pemanggilan tool dengan nama dan argumen yang sama "
                                    "sudah dilakukan pada giliran ini. Jangan ulangi; gunakan hasil sebelumnya."
                                )
                                print(tool_result_text)
                            else:
                                seen_calls.add(signature)
                                if not isinstance(tool_name, str) or tool_name not in all_tools:
                                    tool_result_text = f"TOOL_ERROR: Tool tidak dikenal: {tool_name}"
                                    print(tool_result_text)
                                elif tool_name not in selected_names:
                                    tool_result_text = f"TOOL_BLOCKED: {tool_name} belum diizinkan."
                                    print(tool_result_text)
                                elif approval_required(tool_name) and not approve_tool_call(tool_name, arguments):
                                    tool_result_text = "TOOL_NOT_EXECUTED: pengguna tidak menyetujui atau pemeriksaan menolak."
                                    print(tool_result_text)
                                else:
                                    if tool_name in READ_ONLY_TOOLS:
                                        print(f"[MCP READ] {tool_name}")
                                    try:
                                        mcp_result = await session.call_tool(
                                            tool_name,
                                            arguments=arguments,
                                        )
                                        tool_result_text = serialize_tool_result(mcp_result)
                                        print(f"[HASIL TOOL] {tool_name}:\n{tool_result_text[:1600]}")
                                    except Exception as exc:
                                        tool_result_text = f"TOOL_ERROR: {type(exc).__name__}: {exc}"
                                        print(tool_result_text)

                            turn_tool_evidence.append(f"TOOL {tool_name}:\n{tool_result_text}")
                            turn_messages.append({
                                "role": "tool",
                                "tool_name": str(tool_name),
                                "content": tool_result_text,
                            })
                    else:
                        final_answer = (
                            "Batas jumlah putaran tool tercapai. Sebagian hasil sudah diperoleh, "
                            "tetapi agent berhenti untuk mencegah rangkaian pemanggilan tanpa akhir. "
                            "Periksa hasil tool yang tercetak di atas."
                        )

                    if turn_failed:
                        print("\nNusantara AI: Giliran ini gagal diproses. Koneksi agent tetap berjalan.")
                        continue

                    if final_answer:
                        print("\nNusantara AI:")
                        print(final_answer)
                        history.append({"role": "user", "content": user_text})
                        history.append(make_assistant_history_message(final_answer))
                        history = compact_history(history)
                    else:
                        print("\nNusantara AI: Model belum menghasilkan jawaban akhir. Kamu dapat mencoba ulang atau /reset.")


if __name__ == "__main__":
    try:
        asyncio.run(run_agent())
    except KeyboardInterrupt:
        print("\nNusantara AI dihentikan.")
    except Exception as error:
        print(f"\nFATAL: {type(error).__name__}: {error}")
        raise
