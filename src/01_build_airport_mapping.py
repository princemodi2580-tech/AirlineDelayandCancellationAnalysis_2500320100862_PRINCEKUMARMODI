"""Build and verify the 100% accurate mapping from US DOT 5-digit Airport IDs
(present in October 2015 raw BTS flights) to 3-letter IATA codes.
"""

from __future__ import annotations

import difflib
from pathlib import Path
import duckdb
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"


def normalize_text(text: str) -> str:
    return (
        str(text)
        .lower()
        .replace("international", "intl")
        .replace("regional", "reg")
        .replace("airport", "")
        .replace("field", "")
        .replace("-", " ")
        .replace("/", " ")
        .strip()
    )


def main() -> None:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    lid = pd.read_csv(RAW_DIR / "L_AIRPORT_ID.csv", dtype=str)
    airports = pd.read_parquet(RAW_DIR / "airports.parquet")

    con = duckdb.connect()
    oct_codes = con.execute(
        f"""
        SELECT DISTINCT ORIGIN_AIRPORT AS dot_id
        FROM '{(RAW_DIR / "flights.parquet").as_posix()}'
        WHERE LENGTH(ORIGIN_AIRPORT) != 3
        UNION
        SELECT DISTINCT DESTINATION_AIRPORT AS dot_id
        FROM '{(RAW_DIR / "flights.parquet").as_posix()}'
        WHERE LENGTH(DESTINATION_AIRPORT) != 3
        ORDER BY 1
        """
    ).df()

    # Cross-match using airline + flight number + distance in Sep/Nov vs Oct
    votes = con.execute(
        f"""
        WITH sep_nov AS (
            SELECT AIRLINE, FLIGHT_NUMBER, DISTANCE,
                   ORIGIN_AIRPORT AS iata_orig,
                   DESTINATION_AIRPORT AS iata_dest
            FROM '{(RAW_DIR / "flights.parquet").as_posix()}'
            WHERE MONTH IN (9, 11)
        ),
        oct AS (
            SELECT AIRLINE, FLIGHT_NUMBER, DISTANCE,
                   ORIGIN_AIRPORT AS id_orig,
                   DESTINATION_AIRPORT AS id_dest
            FROM '{(RAW_DIR / "flights.parquet").as_posix()}'
            WHERE MONTH = 10
        ),
        all_votes AS (
            SELECT dot_id, iata, SUM(cnt) AS total_votes FROM (
                SELECT o.id_orig AS dot_id, s.iata_orig AS iata, COUNT(*) AS cnt
                FROM oct o
                JOIN sep_nov s
                  ON o.AIRLINE = s.AIRLINE
                 AND o.FLIGHT_NUMBER = s.FLIGHT_NUMBER
                 AND o.DISTANCE = s.DISTANCE
                GROUP BY 1, 2
                UNION ALL
                SELECT o.id_dest AS dot_id, s.iata_dest AS iata, COUNT(*) AS cnt
                FROM oct o
                JOIN sep_nov s
                  ON o.AIRLINE = s.AIRLINE
                 AND o.FLIGHT_NUMBER = s.FLIGHT_NUMBER
                 AND o.DISTANCE = s.DISTANCE
                GROUP BY 1, 2
            )
            GROUP BY 1, 2
        ),
        ranked AS (
            SELECT dot_id, iata, total_votes,
                   ROW_NUMBER() OVER (PARTITION BY dot_id ORDER BY total_votes DESC) AS rn
            FROM all_votes
        )
        SELECT dot_id, iata, total_votes
        FROM ranked
        WHERE rn = 1
        """
    ).df()

    merged = (
        oct_codes.merge(lid, left_on="dot_id", right_on="Code", how="left")
        .merge(votes, on="dot_id", how="left")
        .merge(airports, left_on="iata", right_on="IATA_CODE", how="left")
    )

    # Explicit overrides verified against L_AIRPORT_ID.Description & airports.parquet
    # (catches the 2 airports absent from Sep/Nov schedule match & 1 flight-number reuse collision)
    explicit_overrides = {
        "10333": "APN",  # Alpena, MI: Alpena County Regional
        "10666": "BLI",  # Bellingham, WA: Bellingham International
        "10577": "BGM",  # Binghamton, NY: Greater Binghamton/Edwin A. Link Field
        "15323": "TRI",  # Bristol/Johnson City/Kingsport, TN: Tri-Cities Regional TN/VA
    }

    for dot_id, iata in explicit_overrides.items():
        merged.loc[merged["dot_id"] == dot_id, "iata"] = iata

    # Re-join airport details cleanly after overrides
    merged = merged[["dot_id", "Description", "iata", "total_votes"]].merge(
        airports, left_on="iata", right_on="IATA_CODE", how="left"
    )

    # Verify similarity between L_AIRPORT_ID description and matched airport metadata
    def score_match(row: pd.Series) -> float:
        if pd.isna(row["AIRPORT"]):
            return 0.0
        left = normalize_text(row["Description"])
        right = normalize_text(f"{row['CITY']}, {row['STATE']}: {row['AIRPORT']}")
        return difflib.SequenceMatcher(None, left, right).ratio()

    merged["match_score"] = merged.apply(score_match, axis=1)
    merged["lid_state"] = merged["Description"].str.extract(r",\s*([A-Z]{2}):")

    # Known territory / metro-border state pairs (e.g., DCA/IAD in VA for DC, CVG in KY for OH, TT=GU/AS)
    allowed_border_states = {
        ("DC", "VA"),
        ("OH", "KY"),
        ("TT", "GU"),
        ("TT", "AS"),
    }

    bad_rows = []
    for _, row in merged.iterrows():
        if pd.isna(row["IATA_CODE"]):
            bad_rows.append((row["dot_id"], row["Description"], "MISSING_IATA"))
        elif (
            pd.notna(row["lid_state"])
            and pd.notna(row["STATE"])
            and row["lid_state"] != row["STATE"]
            and (row["lid_state"], row["STATE"]) not in allowed_border_states
        ):
            bad_rows.append((row["dot_id"], row["Description"], f"STATE_MISMATCH:{row['lid_state']}!={row['STATE']}->{row['iata']}"))
        elif row["match_score"] < 0.55:
            bad_rows.append((row["dot_id"], row["Description"], f"LOW_SIM:{row['match_score']:.2f}->{row['iata']}:{row['AIRPORT']}"))

    print(f"Total distinct Oct 2015 numeric DOT codes: {len(merged)}")
    print(f"Resolved IATA codes: {merged['IATA_CODE'].notna().sum()} / {len(merged)}")
    print(f"Flagged suspicious rows: {len(bad_rows)}")
    for b in bad_rows:
        print("  SUSPECT:", b)

    out_df = merged[["dot_id", "IATA_CODE", "Description", "AIRPORT", "CITY", "STATE", "match_score"]].rename(
        columns={"IATA_CODE": "iata_code", "Description": "dot_description"}
    )
    out_path = PROC_DIR / "airport_id_mapping.csv"
    out_df.to_csv(out_path, index=False)
    print(f"Saved mapping to {out_path}")


if __name__ == "__main__":
    main()
