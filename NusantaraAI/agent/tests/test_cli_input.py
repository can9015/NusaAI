import unittest

from nusantara_ai.cli import read_multiline_prompt


class MultilinePromptTests(unittest.TestCase):
    def _reader(self, values):
        iterator = iter(values)
        return lambda _prompt: next(iterator)

    def test_single_line_prompt(self):
        result = read_multiline_prompt(self._reader(["Jelaskan mesh Blender"]))
        self.assertEqual(result, "Jelaskan mesh Blender")

    def test_triple_quote_delimited_prompt(self):
        result = read_multiline_prompt(self._reader([
            '"""',
            "Saya ingin membuat desa 3D.",
            "Jelaskan struktur collection dan asset modular.",
            '"""',
        ]), output_fn=lambda _message: None)
        self.assertEqual(
            result,
            "Saya ingin membuat desa 3D.\nJelaskan struktur collection dan asset modular.",
        )

    def test_backslash_continuation(self):
        result = read_multiline_prompt(self._reader([
            "Analisis struktur scene Blender \\",
            "dan jelaskan hubungan collection.",
        ]))
        self.assertEqual(
            result,
            "Analisis struktur scene Blender\ndan jelaskan hubungan collection.",
        )

    def test_slash_command_stays_single_line(self):
        reader = self._reader(["/status", "this line must not be consumed"])
        self.assertEqual(read_multiline_prompt(reader), "/status")
        self.assertEqual(reader("unused"), "this line must not be consumed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
