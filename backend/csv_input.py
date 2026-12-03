"""Parse a bounded CSV and validate it with the training schema."""

import csv
from io import StringIO

import pandas as pd

from ml.data import FEATURES, METADATA, clean_features

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_UPLOAD_ROWS = 5000


def parse_csv(payload: bytes) -> pd.DataFrame:
    """Check the exact shape before inference, including lines with missing fields."""
    try:
        reader = csv.reader(StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        headers = [field.strip() for field in next(reader, [])]
        if not headers or len(set(headers)) != len(headers):
            raise ValueError("CSV needs a header with unique column names.")
        extras = set(headers) - set(FEATURES) - set(METADATA)
        if extras:
            raise ValueError(f"Unexpected columns: {', '.join(sorted(extras))}")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(headers):
                raise ValueError(f"CSV line {reader.line_num} has the wrong number of fields.")
            if len(rows) >= MAX_UPLOAD_ROWS:
                raise ValueError(f"Upload at most {MAX_UPLOAD_ROWS:,} records per file.")
            rows.append(row)
    except UnicodeDecodeError as error:
        raise ValueError("Save the CSV as UTF-8.") from error
    except csv.Error as error:
        raise ValueError(f"Malformed CSV: {error}") from error
    return clean_features(pd.DataFrame(rows, columns=headers))
