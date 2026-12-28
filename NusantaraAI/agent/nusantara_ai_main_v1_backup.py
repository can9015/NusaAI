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
MCP_DIRECTORY = Path(
    r"D:\Webserver\AIProjects\NusantaraAI\blender_mcp\mcp"
)

MAX_TOOL_ROUNDS = 8
MAX_TOOL_RESULT_CHARS = 14_000
MAX_EXECUTABLE_CODE_CHARS = 18_000

# These are read-only or documentation tools. They can run without approval.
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

# This tool can execute arbitrary Python inside Blender. It is exposed, but
# every invocation requires explicit approval and passes a conservative AST check.
APPROVAL_TOOLS = {"execute_blender_code"}

SYSTEM_PROMPT = r"""
Kamu adalah Nusantara AI, asisten 3D lokal yang bekerja melalui Blender MCP.
Gunakan Bahasa Indonesia kecuali pengguna meminta bahasa lain.

PEMAHAMAN STRUKTUR BLENDER:
- get_objects_summary menampilkan hierarki COLLECTION dan daftar OBJECT secara terpisah.
- Nama pada properti `name` sebuah collection adalah nama COLLECTION, bukan nama OBJECT.
- get_object_detail_summary hanya menerima nama OBJECT yang benar-benar tercantum di
  daftar `objects` dari get_objects_summary. Jangan pernah mengirim nama collection
  seperti "Collection" atau "AI_QWEN_TEST" ke get_object_detail_summary.
- Jika sebuah collection kosong, laporkan bahwa collection tersebut kosong.
- Jumlah datablock pada get_blendfile_summary_datablocks bukan jumlah object yang
  terlihat di scene. Jumlah mesh datablock tidak membuktikan ada mesh object.
  Jangan menyimpulkan mesh tersembunyi atau objek tersembunyi tanpa bukti dari tool.
- Object CAMERA dan LIGHT adalah object; data kamera/lampunya terpisah pada object.data.
  get_object_detail_summary memberikan ringkasan transformasi, bukan selalu seluruh
  pengaturan optik atau pencahayaan.

PENGGUNAAN TOOLS:
- Untuk audit scene, mulai dengan get_objects_summary dan, bila relevan,
  get_blendfile_summary_datablocks.
- Gunakan get_object_detail_summary hanya untuk nama object yang sudah ditemukan.
- Jangan mengulang pemanggilan tool dengan nama dan argumen yang sama jika hasilnya
  sudah tersedia dalam percakapan, kecuali ada alasan baru yang jelas.
- Jika tool mengembalikan status error, perlakukan sebagai kegagalan. Jangan gunakan
  hasil error sebagai fakta dan jangan mengulang argumen yang sama.
- Jika informasi tidak tersedia dari tool, katakan bahwa informasi tersebut belum
  diperiksa. Jangan mengarang nilai.
- Jika ragu tentang nama atau parameter Blender Python API, gunakan search_api_docs
  atau get_python_api_docs. Jangan mengarang nama operator, properti, atau parameter.
- Nilai rotasi Euler dari Blender umumnya diberikan dalam RADIAN. Laporkan sebagai
  radian kecuali melakukan konversi yang benar ke derajat. Jangan menempelkan simbol
  derajat pada angka radian.
- Setelah menggunakan tools, selalu berikan jawaban akhir berbahasa Indonesia yang
  menjelaskan hasil dan batas informasi yang berhasil diperoleh. Jangan mengembalikan
  jawaban akhir kosong.

KEAMANAN DAN KETAHANAN DATA:
- Jangan menghapus objek, collection, material, file, atau data yang sudah ada.
- Jangan menggunakan bpy.ops.object.delete, datablock.remove, unlink, os, sys,
  subprocess, socket, requests, urllib, eval, exec, open, atau operasi file/jaringan.
- Buat aset baru di collection bernama NUSANTARA_AI_GENERATED. Jika collection
  belum ada, buat dan link ke scene. Jangan memindahkan atau mengubah collection lain.
- Gunakan nama objek unik; jangan menimpa objek lama.
- Jangan menyimpan, membuka, atau menutup file .blend tanpa instruksi eksplisit.
- Saat memakai execute_blender_code, kirim satu script Python lengkap dan ringkas.
- Script harus menetapkan variabel `result` berisi dict JSON-serializable agar
  hasil eksekusi bisa diperiksa.
- Hindari menjalankan operasi yang tidak diminta pengguna.
- Persetujuan pengguna tetap diperlukan untuk execute_blender_code. Jangan menganggap
  pemeriksaan AST sebagai sandbox keamanan sempurna.

PERENCANAAN:
- Untuk pekerjaan kompleks, pecah menjadi beberapa tahap kecil.
- Jelaskan rencana singkat sebelum tindakan yang besar.
- Jangan membuat seluruh bangunan sekaligus sebelum struktur utama diperiksa.
- Perhatikan skala meter, dimensi, lokasi, orientasi, dan nama objek.
- Setelah membuat atau mengubah objek, lakukan pemeriksaan menggunakan tool baca
  scene atau hasil validasi yang dikembalikan script.
""".strip()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def get_tool_schema(tool: Any) -> dict[str, Any]:
    """Read MCP 1.x input schema, with fallback for SDK naming differences."""
    schema = getattr(tool, "inputSchema", None)
    if schema is None:
        schema = getattr(tool, "input_schema", None)
    if not isinstance(schema, dict):
        schema = {"type": "object", "properties": {}}
    if schema.get("type") != "object":
        # Ollama function tools require an object schema at the root.
        schema = {"type": "object", "properties": {}}
    return schema


def to_ollama_tool(tool: Any) -> dict[str, Any]:
    schema = get_tool_schema(tool)
    description = (getattr(tool, "description", None) or "Blender MCP tool.").strip()
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": description[:4000],
            "parameters": schema,
        },
    }


def validate_blender_code(code: str) -> tuple[bool, str]:
    """Conservative static checks before asking permission to execute Blender Python."""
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
        "remove",
        "unlink",
        "delete",
        "save_as_mainfile",
        "open_mainfile",
        "quit_blender",
        "read_factory_settings",
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_name = alias.name.split(".", 1)[0]
                if root_name not in allowed_imports:
                    return False, f"Import '{alias.name}' tidak diizinkan oleh pemeriksaan awal."

        elif isinstance(node, ast.ImportFrom):
            root_name = (node.module or "").split(".", 1)[0]
            if root_name not in allowed_imports:
                return False, f"Import dari '{node.module}' tidak diizinkan oleh pemeriksaan awal."

        elif isinstance(node, ast.Name) and node.id in forbidden_names:
            return False, f"Penggunaan nama/fungsi '{node.id}' ditolak."

        elif isinstance(node, ast.Attribute) and node.attr in forbidden_attributes:
            return False, f"Akses atribut '{node.attr}' ditolak karena berisiko mengubah/menghapus data."

    return True, "Pemeriksaan sintaks dan aturan dasar berhasil."


def serialize_tool_result(result: Any) -> str:
    """Convert MCP result into compact text without duplicating structured and text content."""
    is_error = getattr(result, "isError", getattr(result, "is_error", False))
    parts: list[str] = []

    structured = getattr(
        result,
        "structuredContent",
        getattr(result, "structured_content", None),
    )

    # Prefer structuredContent when available. Some MCP servers return the same
    # payload both as structuredContent and as a text block; appending both wastes
    # context tokens and can confuse a small local model.
    if structured is not None:
        try:
            parts.append(json.dumps(structured, ensure_ascii=False, default=str))
        except (TypeError, ValueError):
            parts.append(str(structured))
    else:
        for block in getattr(result, "content", []) or []:
            text_value = getattr(block, "text", None)
            if text_value:
                parts.append(text_value)
            elif getattr(block, "type", None) == "image":
                parts.append(
                    "[Tool mengembalikan gambar; preview gambar belum diteruskan ke model pada versi agent ini.]"
                )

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


async def call_ollama(
    client: httpx.AsyncClient,
    messages: list[dict[str, Any]],
    ollama_tools: list[dict[str, Any]],
) -> dict[str, Any]:
    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": ollama_tools,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_ctx": 8192,
            "num_predict": 1400,
        },
        "keep_alive": "10m",
    }
    response = await client.post(OLLAMA_CHAT_URL, json=payload)
    response.raise_for_status()
    data = response.json()
    message = data.get("message")
    if not isinstance(message, dict):
        raise RuntimeError(f"Respons Ollama tidak berisi message yang valid: {data}")
    return message


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------
async def run_agent() -> None:
    uv_executable = shutil.which("uv")
    if not uv_executable:
        raise RuntimeError(
            "Perintah 'uv' tidak ditemukan. Tutup dan buka kembali PowerShell, "
            "lalu periksa `uv --version`."
        )
    if not MCP_DIRECTORY.is_dir():
        raise FileNotFoundError(f"Folder MCP tidak ditemukan: {MCP_DIRECTORY}")

    server_parameters = StdioServerParameters(
        command=uv_executable,
        args=[
            "--directory",
            str(MCP_DIRECTORY),
            "run",
            "blender-mcp",
            "--transport",
            "stdio",
        ],
    )

    print("=" * 72)
    print("NUSANTARA AI — LOCAL BLENDER AGENT")
    print(f"Model: {MODEL}")
    print("Ollama: 127.0.0.1:11434")
    print("MCP: Blender Lab via STDIO")
    print("Ketik /exit untuk keluar, /reset untuk memulai percakapan baru.")
    print("=" * 72)

    async with httpx.AsyncClient(timeout=httpx.Timeout(240.0)) as http_client:
        # Check Ollama before launching MCP process.
        try:
            tags_response = await http_client.get("http://127.0.0.1:11434/api/tags")
            tags_response.raise_for_status()
            available_models = {
                item.get("name") for item in tags_response.json().get("models", [])
            }
            if MODEL not in available_models:
                raise RuntimeError(
                    f"Model '{MODEL}' tidak ditemukan di Ollama. Jalankan `ollama list`."
                )
        except httpx.HTTPError as exc:
            raise RuntimeError(f"Ollama tidak dapat dihubungi: {exc}") from exc

        print("\nMenghubungkan ke Blender MCP...")
        async with stdio_client(server_parameters) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_response = await session.list_tools()
                all_tools = {tool.name: tool for tool in tools_response.tools}

                selected_names = READ_ONLY_TOOLS | APPROVAL_TOOLS
                selected_tools = [
                    all_tools[name]
                    for name in sorted(selected_names)
                    if name in all_tools
                ]
                ollama_tools = [to_ollama_tool(tool) for tool in selected_tools]

                print(f"[OK] MCP terhubung. {len(all_tools)} tools tersedia.")
                print(f"[OK] {len(ollama_tools)} tools dipublikasikan ke Qwen pada tahap awal.")
                missing = sorted(selected_names - set(all_tools))
                if missing:
                    print("[CATATAN] Tools pilihan yang tidak tersedia:", ", ".join(missing))

                messages: list[dict[str, Any]] = [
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
                    if user_text.lower() in {"/exit", "/quit", "/keluar"}:
                        print("Menutup Nusantara AI.")
                        break
                    if user_text.lower() == "/reset":
                        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                        print("Percakapan direset. Koneksi MCP tetap aktif.")
                        continue

                    messages.append({"role": "user", "content": user_text})

                    for round_number in range(1, MAX_TOOL_ROUNDS + 1):
                        print(f"\n[QWEN] Berpikir / putaran {round_number}...")
                        assistant_message = await call_ollama(
                            http_client, messages, ollama_tools
                        )
                        messages.append(assistant_message)

                        tool_calls = assistant_message.get("tool_calls") or []
                        if not tool_calls:
                            answer = assistant_message.get("content", "").strip()

                            # Qwen 3.5 4B can occasionally finish a tool cycle with
                            # empty content. Ask once for a text-only final answer,
                            # with tools disabled so it cannot start another loop.
                            if not answer:
                                print(
                                    "\n[QWEN] Jawaban akhir kosong; meminta ringkasan "
                                    "sekali lagi tanpa pemanggilan tools..."
                                )
                                messages.append({
                                    "role": "user",
                                    "content": (
                                        "Berikan jawaban akhir sekarang dalam Bahasa Indonesia "
                                        "berdasarkan hasil tools yang sudah tersedia di percakapan. "
                                        "Jangan memanggil tools lagi. Jika informasi tidak cukup, "
                                        "jelaskan batas informasinya secara jujur."
                                    ),
                                })
                                retry_message = await call_ollama(
                                    http_client, messages, []
                                )
                                messages.append(retry_message)
                                answer = retry_message.get("content", "").strip()

                            print("\nNusantara AI:")
                            print(answer or "Model tetap tidak mengembalikan teks jawaban.")
                            break

                        for tool_call in tool_calls:
                            function = tool_call.get("function", {})
                            tool_name = function.get("name")
                            arguments = function.get("arguments") or {}

                            if not isinstance(tool_name, str) or tool_name not in all_tools:
                                tool_result_text = f"TOOL_ERROR: Tool tidak dikenal: {tool_name}"
                                messages.append({
                                    "role": "tool",
                                    "tool_name": str(tool_name),
                                    "content": tool_result_text,
                                })
                                print(tool_result_text)
                                continue

                            if tool_name not in selected_names:
                                tool_result_text = (
                                    f"TOOL_BLOCKED: {tool_name} belum diizinkan pada tahap awal agent."
                                )
                                messages.append({
                                    "role": "tool",
                                    "tool_name": tool_name,
                                    "content": tool_result_text,
                                })
                                print(tool_result_text)
                                continue

                            if not isinstance(arguments, dict):
                                arguments = {}

                            if approval_required(tool_name):
                                if not approve_tool_call(tool_name, arguments):
                                    tool_result_text = (
                                        "TOOL_NOT_EXECUTED: pengguna tidak menyetujui atau "
                                        "pemeriksaan keamanan menolak pemanggilan ini."
                                    )
                                    messages.append({
                                        "role": "tool",
                                        "tool_name": tool_name,
                                        "content": tool_result_text,
                                    })
                                    continue
                            else:
                                print(f"[MCP READ] {tool_name}")

                            try:
                                mcp_result = await session.call_tool(
                                    tool_name,
                                    arguments=arguments,
                                )
                                tool_result_text = serialize_tool_result(mcp_result)
                                print(f"[HASIL TOOL] {tool_name}:\n{tool_result_text[:1800]}")
                            except Exception as exc:
                                tool_result_text = (
                                    f"TOOL_ERROR: {type(exc).__name__}: {exc}"
                                )
                                print(tool_result_text)

                            messages.append({
                                "role": "tool",
                                "tool_name": tool_name,
                                "content": tool_result_text,
                            })
                    else:
                        print(
                            "\nBatas putaran tool tercapai. "
                            "Periksa hasil terakhir sebelum melanjutkan."
                        )


if __name__ == "__main__":
    try:
        asyncio.run(run_agent())
    except KeyboardInterrupt:
        print("\nNusantara AI dihentikan.")
    except Exception as error:
        print(f"\nFATAL: {type(error).__name__}: {error}")
        raise
