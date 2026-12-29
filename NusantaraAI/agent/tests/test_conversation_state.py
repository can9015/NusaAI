import tempfile
import unittest
from pathlib import Path

from nusantara_ai.conversation_state import ConversationStateStore


class ConversationStateTests(unittest.TestCase):
    def test_requirements_and_history_survive_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "conversation.sqlite3"
            first = ConversationStateStore(db, "p1", "thread1")
            first.append_exchange(
                "Rumah berukuran 10 x 12 meter. Jangan ubah ukuran rumah.",
                "Ukuran dicatat; scene belum berubah.",
                "planning",
            )
            reopened = ConversationStateStore(db, "p1", "thread1")
            context = reopened.build_requirements_context()
            self.assertIn("10 x 12 meter", context)
            self.assertIn("Jangan ubah ukuran rumah.", context)
            self.assertEqual(reopened.stats()["exchanges"], 1)

    def test_relevant_older_exchange_is_retrieved(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            store.append_exchange("Buat rumah kepala desa ukuran 10 x 12 meter.", "Spesifikasi dicatat.")
            store.append_exchange("Jelaskan perbedaan mesh dan curve.", "Mesh dan curve berbeda.")
            messages = store.build_messages("ubah ukuran rumah kepala desa tadi")
            self.assertTrue(any("rumah kepala desa" in item["content"] for item in messages))

    def test_assistant_text_is_not_promoted_to_user_requirements(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            store.append_exchange("Jelaskan konsep material Blender.", "Gunakan warna merah pada object.")
            self.assertNotIn("Gunakan warna merah", store.build_requirements_context())

    def test_conceptual_question_is_not_saved_as_requirement(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            store.append_exchange("Jelaskan konsep material Blender.", "Material mengatur tampilan surface.")
            self.assertEqual(store.build_requirements_context(), "")

    def test_non_requirement_prefix_filter_handles_questions_and_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            for prompt in (
                "Jelaskan konsep material Blender.",
                "Tolong jelaskan mengapa material digunakan.",
                "Tampilkan daftar object dan lokasi scene.",
                "Diskusi umum Blender nomor 1 tentang mesh dan material.",
            ):
                store.append_exchange(prompt, "Jawaban konseptual.")
            self.assertEqual(store.build_requirements_context(), "")

    def test_material_instruction_is_saved_as_requirement(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            store.append_exchange("Gunakan material kayu untuk atap rumah.", "Dicatat.")
            self.assertIn("material kayu", store.build_requirements_context())

    def test_conversation_threads_are_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "state.sqlite3"
            first = ConversationStateStore(db, "p1", "thread1")
            second = ConversationStateStore(db, "p1", "thread2")
            first.append_exchange("Jangan ubah ukuran rumah.", "Dicatat.")
            self.assertEqual(second.build_requirements_context(), "")

    def test_new_thread_does_not_delete_previous_thread(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            store.append_exchange("Jangan ubah ukuran rumah.", "Dicatat.")
            old_id = store.conversation_id
            new_id = store.start_new_conversation()
            self.assertNotEqual(old_id, new_id)
            self.assertEqual(store.build_requirements_context(), "")
            store.conversation_id = old_id
            self.assertIn("Jangan ubah ukuran rumah.", store.build_requirements_context())

    def test_active_thread_survives_store_reopen(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "state.sqlite3"
            first = ConversationStateStore(db, "p1", "thread1")
            first.append_exchange("Jangan ubah ukuran rumah.", "Dicatat.")
            active_id = first.start_new_conversation()
            reopened = ConversationStateStore(db, "p1", "thread1")
            self.assertEqual(reopened.conversation_id, active_id)
            self.assertEqual(reopened.build_requirements_context(), "")

    def test_relevant_requirement_survives_long_conversation(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "long.sqlite3", "p1", "thread1")
            store.append_exchange(
                "Rumah kepala desa berukuran 10 x 12 meter. Jangan ubah ukuran rumah.",
                "Spesifikasi dicatat.",
            )
            for index in range(35):
                store.append_exchange(
                    f"Diskusi umum Blender nomor {index} tentang mesh dan material.",
                    "Penjelasan konseptual yang tidak mengubah spesifikasi.",
                )
            messages = store.build_messages("ubah atap rumah kepala desa tadi")
            requirements = store.build_requirements_context("ubah atap rumah kepala desa tadi")
            self.assertTrue(any("Rumah kepala desa" in item["content"] for item in messages))
            self.assertIn("Jangan ubah ukuran rumah.", requirements)

    def test_context_obeys_message_and_character_budgets(self):
        with tempfile.TemporaryDirectory() as temp:
            store = ConversationStateStore(Path(temp) / "state.sqlite3", "p1", "thread1")
            for index in range(12):
                store.append_exchange(f"Prompt rumah {index} dengan dimensi 10 meter.", "Jawaban " + "x" * 500)
            messages = store.build_messages("rumah dimensi", max_messages=6, max_chars=1800)
            self.assertLessEqual(len(messages), 6)
            self.assertLessEqual(sum(len(item["content"]) for item in messages), 1800)


if __name__ == "__main__":
    unittest.main(verbosity=2)
