#!/usr/bin/env python3
"""Generate asset CSV seed data from a JSON configuration."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
import string
from pathlib import Path
from typing import Any, Dict, List


ASSET_COLUMNS = [
    "code",
    "type",
    "device_code",
    "operator_first",
    "operator_last",
    "status",
    "location_code",
    "acquisition_date",
    "exp_disposal_date",
    "next_service",
    "geo_fence_id",
    "dc_code",
    "created_by",
    "created_date",
    "modified_by",
    "modified_date",
    "request_id",
    "time_active",
    "last_updated",
    "latitude",
    "longitude",
    "speed",
    "type_id",
    "parent_asset_id",
    "temperature_threshold",
    "temperature_uom",
    "shop_id",
    "cost_ct_code",
    "dept_code",
    "activ_code",
    "is_tire",
    "make",
    "model",
    "model_year",
    "description",
    "division_code",
    "company_unit",
    "warranty_in_service",
    "out_of_service",
    "dist_ctr",
    "asset_group",
    "tracking_asset",
    "battery_percent",
    "deleted",
    "latest_temperature",
]


class ConfigError(ValueError):
    """Raised when configuration is invalid."""


def random_string(length: int, alphabet: str = string.ascii_uppercase + string.digits) -> str:
    return "".join(random.choice(alphabet) for _ in range(length))


def random_datetime(start: str, end: str, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    start_dt = dt.datetime.fromisoformat(start)
    end_dt = dt.datetime.fromisoformat(end)
    if end_dt <= start_dt:
        raise ConfigError("datetime_range end must be after start")
    delta_seconds = int((end_dt - start_dt).total_seconds())
    chosen = start_dt + dt.timedelta(seconds=random.randint(0, delta_seconds))
    return chosen.strftime(fmt)


def apply_generator(spec: Dict[str, Any], index: int, row: Dict[str, Any]) -> Any:
    kind = spec.get("type", "fixed")

    if kind == "fixed":
        return spec.get("value")

    if kind == "sequence":
        start = int(spec.get("start", 1))
        step = int(spec.get("step", 1))
        fmt = spec.get("format")
        value = start + (index * step)
        return fmt.format(value=value, seq=value, index=index + 1) if fmt else value

    if kind == "choice":
        values = spec.get("values", [])
        if not values:
            raise ConfigError("choice generator requires non-empty 'values'")
        weights = spec.get("weights")
        if weights:
            return random.choices(values, weights=weights, k=1)[0]
        return random.choice(values)

    if kind == "random_int":
        return random.randint(int(spec["min"]), int(spec["max"]))

    if kind == "random_float":
        min_val = float(spec["min"])
        max_val = float(spec["max"])
        precision = int(spec.get("precision", 2))
        return round(random.uniform(min_val, max_val), precision)

    if kind == "random_string":
        length = int(spec.get("length", 8))
        alphabet = spec.get("alphabet", string.ascii_uppercase + string.digits)
        return random_string(length, alphabet=alphabet)

    if kind == "datetime_range":
        return random_datetime(spec["start"], spec["end"], fmt=spec.get("format", "%Y-%m-%d %H:%M:%S"))

    if kind == "template":
        template = spec["template"]
        ctx = {
            "index": index + 1,
            "seq": index + 1,
            "rand4": random_string(4),
            "rand6": random_string(6),
            **row,
        }
        return template.format(**ctx)

    raise ConfigError(f"Unsupported generator type: {kind}")


def build_rows(config: Dict[str, Any]) -> List[Dict[str, Any]]:
    count = int(config.get("count", 0))
    if count <= 0:
        raise ConfigError("count must be > 0")

    fields = config.get("fields", {})
    if not fields:
        raise ConfigError("config.fields is required")

    rows: List[Dict[str, Any]] = []
    for index in range(count):
        row: Dict[str, Any] = {}

        # Generate requested fields (ordered as provided in config)
        for field_name, spec in fields.items():
            row[field_name] = apply_generator(spec, index, row)

        # Fill any missing standard asset columns with configured default/null
        default_missing = config.get("default_missing", "")
        for col in ASSET_COLUMNS:
            row.setdefault(col, default_missing)

        rows.append(row)

    return rows


def write_csv(rows: List[Dict[str, Any]], output_file: Path, delimiter: str = ",") -> None:
    if not rows:
        raise ConfigError("No rows to write")

    fieldnames = ASSET_COLUMNS.copy()
    extra_fields = [name for name in rows[0].keys() if name not in fieldnames]
    fieldnames.extend(extra_fields)

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)


def load_config(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate asset data CSV from JSON config")
    parser.add_argument("--config", required=True, type=Path, help="Path to JSON config")
    parser.add_argument("--output", type=Path, help="Optional output CSV override")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)

    config = load_config(args.config)
    rows = build_rows(config)

    output_file = args.output or Path(config.get("output_file", "output/assets_generated.csv"))
    delimiter = config.get("delimiter", ",")
    write_csv(rows, output_file=output_file, delimiter=delimiter)
    print(f"Generated {len(rows)} assets -> {output_file}")


if __name__ == "__main__":
    main()
