Set these constants as needed:
  - INPUT_JSON
  - OUTPUT_JSON
  - TIMEZONE

Usage:
  python3 generate_schedule_info_json.py

Output (default ./schedule.json):
```json
{
  "Room Name": [
    {
      "title": "<title - authors>",
      "start": "YYYY-MM-DDTHH:MM:SS±HH:MM",
      "end": "YYYY-MM-DDTHH:MM:SS±HH:MM",
      "url": "<url>"
    }
  ]
}
```
