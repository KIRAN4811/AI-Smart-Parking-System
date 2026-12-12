"""
Database Reader Module for Synthetic Parking Dataset Generator
Reads calibrated parking slot coordinates directly from SQLite database.
"""

import sqlite3
import os
from typing import List, Dict, Any
from dataset_generator.config import DATABASE_PATH


def fetch_calibrated_slots(db_path: str = DATABASE_PATH) -> List[Dict[str, Any]]:
    """
    Connects to SQLite database and retrieves all calibrated parking slot records.
    Returns a list of dictionaries containing slot_number, x_coordinate, y_coordinate, width, height.
    """
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database file missing at: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    query = """
    SELECT slot_number, x_coordinate, y_coordinate, width, height, status
    FROM parking_slots
    ORDER BY slot_number ASC
    """
    
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    slots = []
    for row in rows:
        slots.append({
            "slot_number": str(row[0]).zfill(2),
            "x_coordinate": float(row[1]),
            "y_coordinate": float(row[2]),
            "width": float(row[3]),
            "height": float(row[4]),
            "status": row[5]
        })

    return slots


if __name__ == "__main__":
    slots = fetch_calibrated_slots()
    print(f"Successfully loaded {len(slots)} calibrated slots from SQLite database.")
    for s in slots[:5]:
        print(f"  Slot {s['slot_number']}: x={s['x_coordinate']}%, y={s['y_coordinate']}%, w={s['width']}%, h={s['height']}%")
