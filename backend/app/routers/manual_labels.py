from __future__ import annotations

from typing import Any, Iterable


def display_label(predicted: str | None, manual: str | None) -> str | None:
    return manual or predicted


class ManualLabelStore:
    def __init__(self) -> None:
        self._data: dict[str, dict[int, str]] = {}

    def get(self, receipt_id: str) -> dict[int, str]:
        return dict(self._data.get(receipt_id, {}))

    def set(self, receipt_id: str, item_index: int, code: str | None) -> None:
        labels = self._data.setdefault(receipt_id, {})
        if code is None:
            labels.pop(item_index, None)
        else:
            labels[item_index] = code
        if not labels:
            self._data.pop(receipt_id, None)

    def clear(self, receipt_id: str) -> None:
        self._data.pop(receipt_id, None)

    def receipt_ids(self) -> list[str]:
        return list(self._data)

    def clear_all(self) -> None:
        self._data.clear()

    def export_raw(self) -> dict[str, dict[str, str]]:
        return {
            rid: {str(idx): code for idx, code in labels.items()}
            for rid, labels in self._data.items()
            if labels
        }

    def load_raw(self, raw: dict[str, dict[str, str]] | None) -> None:
        self._data.clear()
        if not isinstance(raw, dict):
            return
        for rid, labels in raw.items():
            if not isinstance(labels, dict):
                continue
            parsed: dict[int, str] = {}
            for idx_str, code in labels.items():
                try:
                    parsed[int(idx_str)] = str(code)
                except (TypeError, ValueError):
                    continue
            if parsed:
                self._data[str(rid)] = parsed


def item_name(item: dict[str, Any]) -> str:
    return str(item.get("name") or "")


def with_display_categories(
    items: Iterable[dict[str, Any]], labels: dict[int, str]
) -> list[dict[str, Any]]:
    return [
        {
            **item,
            "category": display_label(item.get("category"), labels.get(index)),
        }
        for index, item in enumerate(items)
    ]
