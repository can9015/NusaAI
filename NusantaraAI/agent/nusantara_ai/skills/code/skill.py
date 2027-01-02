"""General coding assistant; generated code is never executed."""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any


_INSTRUCTIONS = Path(__file__).with_name("instructions") / "SKILL.md"
_PYTHON_FENCE = re.compile(r"```python\s*\n(.*?)\n```", re.IGNORECASE | re.DOTALL)


def validate_python_fences(answer: str) -> dict[str, Any]:
    """Parse Python snippets for syntax only; this is not a sandbox or security audit."""
    checked = 0
    errors: list[dict[str, Any]] = []
    for index, match in enumerate(_PYTHON_FENCE.finditer(answer), 1):
        checked += 1
        try:
            ast.parse(match.group(1))
        except SyntaxError as exc:
            errors.append({
                "block": index,
                "line": exc.lineno,
                "offset": exc.offset,
                "message": exc.msg,
            })
    return {
        "checked_python_blocks": checked,
        "syntax_valid": not errors,
        "errors": errors,
        "scope": "python_syntax_only_not_security_or_runtime_validation",
    }


class CodeSkill:
    skill_id = "code"

    def system_prompt(self) -> str:
        return _INSTRUCTIONS.read_text(encoding="utf-8").strip()

    async def respond(
        self,
        model: Any,
        prompt: str,
        history: list[dict[str, str]],
    ) -> tuple[str, dict[str, Any]]:
        messages = [
            {"role": "system", "content": self.system_prompt()},
            {
                "role": "system",
                "content": (
                    "MODE CODE AKTIF: hasilkan kode yang diminta dan penjelasan integrasi. "
                    "Jangan menjalankan kode, jangan mengklaim pengujian, dan tandai asumsi versi/API."
                ),
            },
        ]
        messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        answer = await model.chat(messages)
        return answer, validate_python_fences(answer)
