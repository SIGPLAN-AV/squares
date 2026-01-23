#!/usr/bin/env python3
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


# Constant configuration (edit these)
INPUT_JSON = "confero.json"
OUTPUT_JSON = "schedule.json"
TIMEZONE = "Australia/Sydney"


@dataclass(frozen=True)
class ItemInfo:
    title: str
    url: str

def http_get_text(url: str) -> str:
    with urllib.request.urlopen(url) as resp:
        return resp.read().decode("utf-8", errors="replace")

def parse_room_from_location(location: str) -> str:
    if not location:
        return "Unknown"
    if "|" in location:
        return location.split("|")[-1].strip() or "Unknown"
    return location.strip() or "Unknown"


def make_iso(day_yyyy_mm_dd: str, time_hh_mm: str, tz: str) -> str:
    dt = datetime.strptime(f"{day_yyyy_mm_dd} {time_hh_mm}", "%Y-%m-%d %H:%M")
    dt = dt.replace(tzinfo=ZoneInfo(tz))
    return dt.isoformat(timespec="seconds")


def parse_time_range(time_range: str) -> tuple[str, str] | None:
    #"17:15 - 18:15"
    if not time_range:
        return None
    parts = [p.strip() for p in time_range.split("-")]
    if len(parts) != 2:
        return None
    start, end = parts[0], parts[1]
    if not start or not end:
        return None
    return start, end


def build_item_lut(items: list[dict]) -> dict[str, ItemInfo]:
    lut: dict[str, ItemInfo] = {}
    for it in items:
        if not isinstance(it, dict):
            continue

        key = (it.get("Key") or "").strip()
        if not key:
            continue

        title = (it.get("Title") or "")
        url = (it.get("URL") or "").strip()
        authors = (it.get("PersonsString") or "").strip()
        if not title or not url:
            continue

        lut[key] = ItemInfo(
            title=title if not authors else title + " - " + authors,
            url=url
        )
    return lut

def sessions_to_rooms_map(data: dict, tz: str) -> dict:
    items = data.get("Items")
    sessions = data.get("Sessions")
    if not isinstance(items, list) or not isinstance(sessions, list):
        raise ValueError("Input JSON must contain top-level arrays 'Items' and 'Sessions'.")

    item_lut = build_item_lut(items)

    rooms_map: dict[str, list[dict]] = {}

    for sess in sessions:
        if not isinstance(sess, dict):
            continue

        day = (sess.get("Day") or "").strip()  # YYYY-MM-DD
        location = (sess.get("Location") or "").strip()
        room = parse_room_from_location(location)

        if not sess.get("Items"):
            continue
        item_slots = sess.get("ItemSlots")
        if isinstance(item_slots, list) and item_slots:
            for slot in item_slots:
                if not isinstance(slot, dict):
                    continue
                item_key = (slot.get("Item") or "").strip()
                if not item_key or item_key not in item_lut:
                    continue

                start_hhmm, end_hhmm = parse_time_range((slot.get("Time") or "").strip())

                info = item_lut[item_key]
                rooms_map.setdefault(room, []).append(
                    {
                        "title": info.title,
                        "start": make_iso(day, start_hhmm, tz),
                        "end": make_iso(day, end_hhmm, tz),
                        "url": info.url,
                    }
                )

    for room, entries in rooms_map.items():
        entries.sort(key=lambda x: x["start"])

    return rooms_map


if __name__ == "__main__":
    data = json.loads(http_get_text(INPUT_JSON))

    rooms_map = sessions_to_rooms_map(data, TIMEZONE)

    out_path = Path(OUTPUT_JSON)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(rooms_map, f, ensure_ascii=False, indent=2)

