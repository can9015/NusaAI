from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceLicense:
    name: str
    attribution: str
    notes: str


BLENDER_MANUAL_LICENSE = SourceLicense(
    name="CC BY-SA 4.0",
    attribution="The Blender 5.3 Manual by the Blender Documentation Team is licensed under CC-BY-SA v4.0.",
    notes=(
        "Attribute the Blender Documentation Team and link to the original page. "
        "The manual excludes logos, trademarks, icons, source code and Python scripts from CC BY-SA. "
        "Track code snippets separately and check their applicable licensing before redistribution."
    ),
)

BLENDER_DEVELOPER_DOCS_LICENSE = SourceLicense(
    name="CC BY-SA 4.0",
    attribution="The Blender Developer Documentation by the Blender Developer Documentation Team, used under CC-BY-SA v4.0.",
    notes=(
        "The developer documentation states that logos, trademarks, icons, source code and Python scripts are excluded from CC BY-SA. "
        "Keep attribution and the original URL with each source."
    ),
)

BLENDER_SOFTWARE_LICENSE = SourceLicense(
    name="GNU GPL (Blender software; exact component/version terms apply)",
    attribution="Blender Foundation",
    notes="The Blender software is GPL-licensed. This does not automatically mean all Blender website content has the same license.",
)
