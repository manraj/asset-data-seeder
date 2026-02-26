## Asset Data Seeder

This repository includes a configurable Python script to generate `asset` table CSV seed data.

### Files
- `generate_assets.py`: script to generate CSV rows from JSON config.
- `config/asset_generator.sample.json`: sample configuration.

### Usage
```bash
python3 generate_assets.py --config config/asset_generator.sample.json
```

Or override output file:
```bash
python3 generate_assets.py --config config/asset_generator.sample.json --output output/my_assets.csv
```

### Configuration format
Top-level keys:
- `count` (int): number of assets.
- `output_file` (string): output CSV path.
- `delimiter` (string): CSV delimiter.
- `default_missing` (string): value used for fields not explicitly generated.
- `fields` (object): per-column generator definitions.

Supported generator types per field:
- `fixed`: constant value.
  - Example: `{ "type": "fixed", "value": "DC01" }`
- `sequence`: incrementing number with optional format.
  - Example: `{ "type": "sequence", "start": 1000, "step": 1, "format": "AST-{value:06d}" }`
- `choice`: choose random item from list (optional `weights`).
  - Example: `{ "type": "choice", "values": ["ACTIVE", "INACTIVE"] }`
- `random_int`: random integer between `min` and `max`.
- `random_float`: random float between `min` and `max` with optional `precision`.
- `random_string`: random string with `length` and optional `alphabet`.
- `datetime_range`: random datetime between `start` and `end` (ISO input), with `format` output.
- `template`: Python format string using placeholders from row context.
  - Built-ins: `{seq}`, `{index}`, `{rand4}`, `{rand6}`
  - Can reference previously generated fields in the same row.

### Notes for your tenant use case
- Keep `dc_code` as a `fixed` generator to force one tenant code.
- Keep `code` and `device_code` formats as templates (or sequence with format).
- Ensure `device_code + dc_code` remains unique to satisfy your table constraint.
