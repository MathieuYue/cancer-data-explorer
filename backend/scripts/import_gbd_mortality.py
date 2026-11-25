"""Stage IHME GBD 2023 Results Tool CSVs and report or import mortality."""
import argparse
import csv
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys
from tempfile import TemporaryFile

from dotenv import load_dotenv
import psycopg2


FIELDS = ("location_id", "location_name", "cause_id", "cause_name",
          "year", "sex_name", "age_name", "measure_name", "metric_name", "val")
SLICES = {
    ("Both", "All ages", "Rate"),
    ("Both", "All ages", "Number"),
    ("Both", "50-69 years", "Rate"),
    ("Male", "50-69 years", "Rate"),
    ("Female", "50-69 years", "Rate"),
}


def read_mapping(path, target):
    if path is None:
        return {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not {"ihme_id", target} <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: expected ihme_id and {target} columns")
        mapping = {}
        for row in reader:
            key = int(row["ihme_id"])
            if key in mapping:
                raise ValueError(f"{path}:{reader.line_num}: duplicate IHME ID {key}")
            mapping[key] = row[target].strip()
        if len(set(mapping.values())) != len(mapping):
            raise ValueError(f"{path}: multiple IHME IDs map to the same {target}")
        return mapping


def stage(cursor, paths, locations, causes):
    cursor.execute("""
        CREATE TEMP TABLE gbd_stage (
            iso3_code CHAR(3), type_id INT, year INT, sex TEXT, age_group TEXT,
            measure TEXT, metric TEXT, value NUMERIC,
            PRIMARY KEY (iso3_code, type_id, year, sex, age_group, measure, metric)
        ) ON COMMIT DROP
    """)
    cursor.execute("SELECT iso3_code, country_name FROM Country")
    countries = dict(cursor.fetchall())
    cursor.execute("SELECT type_id, cancer_name FROM CancerType")
    types = dict(cursor.fetchall())
    if set(locations.values()) - countries.keys() or set(causes.values()) - types.keys():
        raise ValueError("The crosswalk references IDs missing from Country or CancerType")

    # Only use an exact name match when it identifies a single database row.
    country_names = {}
    for code, name in countries.items():
        label = name.strip().casefold()
        country_names[label] = code if label not in country_names else None
    type_names = {name.strip().casefold(): key for key, name in types.items()}
    unmatched = set()
    with TemporaryFile(mode="w+", encoding="utf-8", newline="") as staged:
        writer = csv.writer(staged)
        for path in paths:
            with path.open(encoding="utf-8-sig", newline="") as source:
                reader = csv.DictReader(source)
                missing = set(FIELDS) - set(reader.fieldnames or ())
                if missing:
                    raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
                for row in reader:
                    try:
                        location_id, cause_id = int(row["location_id"]), int(row["cause_id"])
                        location, cause = row["location_name"].strip(), row["cause_name"].strip()
                        code = locations.get(location_id, country_names.get(location.casefold()))
                        key = causes.get(cause_id, type_names.get(cause.casefold()))
                        year, value = int(row["year"]), Decimal(row["val"])
                        sex = row["sex_name"].strip()
                        if sex == "Both sexes":
                            sex = "Both"
                        age = row["age_name"].strip().replace("–", "-")
                        metric = row["metric_name"].strip()
                        if (row["measure_name"].strip() != "Deaths"
                                or (sex, age, metric) not in SLICES or not 1990 <= year <= 2023
                                or not value.is_finite() or value < 0):
                            raise ValueError("unexpected mortality slice, year, or value")
                    except (ValueError, TypeError, AttributeError, InvalidOperation) as error:
                        raise ValueError(f"{path}:{reader.line_num}: {error}") from error
                    if code is None:
                        unmatched.add(("location", location_id, location))
                    if key is None:
                        unmatched.add(("cause", cause_id, cause))
                    if code is not None and key is not None:
                        writer.writerow((code, key, year, sex, age, "Deaths", metric, value))
        staged.seek(0)
        cursor.copy_expert("COPY gbd_stage FROM STDIN WITH (FORMAT CSV)", staged)
    for kind, key, name in sorted(unmatched):
        print(f"Unmapped {kind} {key}: {name}", file=sys.stderr)
    return not unmatched


def report(cursor):
    cursor.execute("""
        SELECT age_group, sex, metric, count(*) AS rows, count(DISTINCT iso3_code),
               count(DISTINCT type_id), min(year), max(year)
        FROM gbd_stage GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
    """)
    for age, sex, metric, rows, countries, types, first, last in cursor:
        print(f"{age} / {sex} / {metric}: {rows:,} staged rows, "
              f"{countries} locations, {types} causes, {first}–{last}")

    cursor.execute("""
        SELECT c.iso3_code, c.country_name, count(*) FILTER (WHERE s.year IS NULL)
        FROM Country c CROSS JOIN CancerType t CROSS JOIN generate_series(1990, 2023) AS y(year)
        LEFT JOIN gbd_stage s ON s.iso3_code = c.iso3_code AND s.type_id = t.type_id
            AND s.year = y.year AND s.sex = 'Both' AND s.age_group = 'All ages'
            AND s.measure = 'Deaths' AND s.metric = 'Rate'
        GROUP BY c.iso3_code, c.country_name
        HAVING count(*) FILTER (WHERE s.year IS NULL) > 0
        ORDER BY c.iso3_code
    """)
    print("All-ages, both-sexes rate coverage against app countries × causes × years "
          "(includes combinations that may be inapplicable):")
    gaps = cursor.fetchall()
    if not gaps:
        print("  No gaps in the staged export.")
    for code, name, missing in gaps:
        print(f"  {code} {name}: {missing:,} missing")


def upsert(cursor):
    # The schema has no sequence for stat_id. Serialize ID allocation with table writes.
    cursor.execute("LOCK TABLE CancerStatistic IN SHARE ROW EXCLUSIVE MODE")
    cursor.execute("""
        INSERT INTO CancerStatistic (stat_id, iso3_code, type_id, year, sex, age_group,
                                     measure, metric, value)
        SELECT (SELECT COALESCE(max(stat_id), 0) FROM CancerStatistic) + row_number() OVER (),
               iso3_code, type_id, year, sex, age_group, measure, metric, value
        FROM gbd_stage
        ON CONFLICT (iso3_code, type_id, year, sex, age_group, measure, metric)
        DO UPDATE SET value = EXCLUDED.value
        WHERE CancerStatistic.value IS DISTINCT FROM EXCLUDED.value
    """)
    return cursor.rowcount


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="+", type=Path, help="Extracted IHME CSV exports")
    parser.add_argument("--locations", type=Path, help="CSV with ihme_id,iso3_code")
    parser.add_argument("--causes", type=Path, help="CSV with ihme_id,type_id")
    parser.add_argument("--apply", action="store_true", help="Write to CancerStatistic")
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    try:
        locations = read_mapping(args.locations, "iso3_code")
        causes = {key: int(value) for key, value in read_mapping(args.causes, "type_id").items()}
        with psycopg2.connect(
            host=os.environ["DB_HOST"], port=os.getenv("DB_PORT", "5432"),
            dbname=os.environ["DB_NAME"], user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], sslmode=os.getenv("DB_SSLMODE", "require"),
            connect_timeout=5,
        ) as connection, connection.cursor() as cursor:
            mapped = stage(cursor, args.csv, locations, causes)
            cursor.execute("SELECT count(*) FROM gbd_stage")
            count = cursor.fetchone()[0]
            report(cursor)
            if not mapped or count == 0:
                raise ValueError("Resolve unmapped IDs and provide at least one eligible row")
            if args.apply:
                changed = upsert(cursor)
        if args.apply:
            print(f"Committed {changed:,} inserted or updated mortality rows.")
        else:
            print(f"Validated {count:,} staged rows. Use --apply to import.")
    except (OSError, KeyError, ValueError, psycopg2.Error) as error:
        parser.exit(1, f"Import failed: {error}\n")


if __name__ == "__main__":
    main()
