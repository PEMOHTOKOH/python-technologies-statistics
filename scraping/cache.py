"""Cache of vacancy descriptions: a vacancy page is downloaded only once."""

import json
from pathlib import Path


class DescriptionsCache:
    def __init__(self, path: Path, enabled: bool = True) -> None:
        self._path = path
        self._enabled = enabled
        self._data: dict[str, str] = {}
        if enabled and path.exists():
            self._data = json.loads(path.read_text(encoding="utf-8"))

    def get(self, vacancy_id: int) -> str | None:
        if not self._enabled:
            return None
        return self._data.get(str(vacancy_id))

    def set(self, vacancy_id: int, description: str) -> None:
        if description:
            self._data[str(vacancy_id)] = description

    def save(self) -> None:
        if not self._enabled:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    def __len__(self) -> int:
        return len(self._data)
