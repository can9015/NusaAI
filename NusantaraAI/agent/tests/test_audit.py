import asyncio

import pytest

from nusantara_ai.skills import audit
from nusantara_ai.skills.audit.checks import check, redact
from nusantara_ai.skills.audit.sources import LocalSource, _SameHost, parse_github


class Model:
    def __init__(self, answer, reason="stop"):
        self.answer, self.last_metadata, self.sent = answer, {"done_reason": reason}, []

    async def chat(self, messages, **kwargs):
        self.sent.append(messages)
        return self.answer


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "proyek"
    (root / "node_modules").mkdir(parents=True)
    (root / "main.py").write_text("import os\ntry:\n    os.x\nexcept:\n    pass\n")
    (root / ".env").write_text("TOKEN=abc")
    (root / "node_modules" / "a.js").write_text("x")
    (tmp_path / "luar.py").write_text("x=1")
    return root


def test_local_source_stays_inside_and_skips_secrets(project):
    source = LocalSource(str(project))
    assert [p for p, _ in source.list()] == ["main.py"]
    for path in ("../luar.py", ".env", str(project.parent / "luar.py"), "node_modules/a.js"):
        with pytest.raises(ValueError):
            source.read(path)


def test_plan_review_and_fix_never_write(project):
    target = {"type": "local", "root": str(project)}
    assert audit.plan(target)["total"] == 1
    before = (project / "main.py").read_text()
    result = asyncio.run(audit.review_file(Model("Tidak ada temuan."), target, "main.py"))
    assert result["review"] == "" and result["checks"][0]["line"] == 4
    fixed = asyncio.run(audit.fix_file(Model("```python\nimport os\n```"), target, "main.py", "x"))
    assert "--- a/main.py" in fixed["patch"] and (project / "main.py").read_text() == before
    with pytest.raises(ValueError):
        asyncio.run(audit.fix_file(Model("```\nimport\n```", "length"), target, "main.py", "x"))


def test_checks_and_redaction():
    secret = 'password = "rahasiaSekali1"'
    assert "rahasiaSekali1" not in redact(secret)
    assert any("token" in f["message"] for f in check("a.py", secret))
    assert check("a.py", "def f(:\n")[0]["level"] == "Tinggi"
    assert check("a.py", "x = 1\n") == []


def test_github_url_and_redirect():
    assert parse_github("audit https://github.com/a/b/tree/feature/x-1 dong") == ("a", "b", "feature/x-1")
    assert parse_github("https://github.com/a/b.git") == ("a", "b", "")
    with pytest.raises(ValueError):
        _SameHost().redirect_request(None, None, 302, "", {}, "https://jahat.example/x")


def test_goal_role_status_and_full_listing(project):
    target = {"type": "local", "root": str(project)}
    model = Model("Peran: titik masuk aplikasi.\nTidak ada temuan.")
    result = asyncio.run(audit.review_file(model, target, "main.py", "cek bug dan alur"))
    assert result["role"] == "titik masuk aplikasi." and result["review"] == ""
    assert result["status"] == "Perlu perbaikan"  # ditentukan pemeriksaan pasti, bukan model
    asked = model.sent[0][1]["content"]
    assert "Tujuan pengguna: cek bug dan alur" in asked and "bug dan error; alur dan workflow" in asked
    for number in range(100):
        (project / f"m{number}.py").write_text("x = 1\n")
    assert len(audit.plan(target)["files"]) == 101
