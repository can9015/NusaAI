"""Meringkas riwayat lokal agar backend dapat mengingat chat lain. Chat yang dihapus otomatis terlupa."""
import datetime

MAX_CHATS, MAX_MESSAGES, MAX_CHARS = 100, 60, 700


def _content(message):
    made = [str(a.get("title", "")) + "." + str(a.get("format", "png")) for a in message.get("art") or []
            if not a.get("source")]
    attached = [str(f.get("name", "")) for f in message.get("files") or [] if not f.get("doc")]
    text = str(message.get("text", ""))[:MAX_CHARS]
    if made:
        text += f" [file dibuat: {', '.join(made)}]"
    if attached:
        text += f" [lampiran: {', '.join(attached)}]"
    return text


def _date(chat):
    try:
        return datetime.date.fromtimestamp(int(str(chat.get("id", ""))[1:]) / 1000).isoformat()
    except (ValueError, OverflowError, OSError):
        return ""


def build_archive(chats, history):
    """history = pesan chat yang sedang dibuka (tanpa pesan baru)."""
    first = history[0].get("content") if history else None
    archive = []
    # bagian awal chat ini yang tidak ikut dikirim sebagai riwayat
    if len(history) > 6:
        archive.append({"title": "Chat ini (bagian awal)", "messages": [
            {"role": m.get("role"), "content": str(m.get("content", ""))[:MAX_CHARS]}
            for m in history[:-6][-MAX_MESSAGES:]]})
    for chat in chats:
        messages = chat.get("messages") or []
        if not messages or (first is not None and messages[0].get("text") == first):
            continue  # chat yang sedang dibuka
        archive.append({"title": str(chat.get("title", ""))[:60], "date": _date(chat), "messages": [
            {"role": m.get("role"), "content": _content(m)} for m in messages[-MAX_MESSAGES:]]})
        if len(archive) >= MAX_CHATS:
            break
    return archive
