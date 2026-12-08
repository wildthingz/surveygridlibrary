import sys
import argparse
import csv
import json
from surveygrid import DLSSystem, NTSSystem, UTMSystem, Result, convert_many


def run_file(args, parser):
    try:
        f = sys.stdin if args.file == "-" else open(args.file, newline="", encoding="utf-8-sig")
    except OSError as e:
        parser.error(str(e))
    with f:
        if args.column:
            reader = csv.DictReader(f)
            if args.column not in (reader.fieldnames or []):
                parser.error(f"column {args.column!r} not in CSV header {reader.fieldnames}")
            # blank cells stay as rows (with an error) so output lines up with the spreadsheet
            refs = (row[args.column] or "" for row in reader)
        else:
            refs = (line for line in f if line.strip())
        writer = None if args.json else csv.writer(sys.stdout, lineterminator="\n")
        if writer:
            writer.writerow(Result._fields)
        ok = True
        for r in convert_many(refs, args.system):
            ok = ok and r.error is None
            if writer:
                writer.writerow(r)
            else:
                print(json.dumps(r._asdict()))
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(
        description="Convert survey grid references to Lat/Long coordinates.",
        epilog="With --file, the exit code is 0 when every row converted and 1 if any row failed.")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dls", help="DLS string (e.g., '04-11-082-04W6')")
    group.add_argument("--nts", help="NTS string (e.g., 'C 26-F/93-K-11')")
    group.add_argument("--utm", help="UTM string (e.g., '10U 5459000 499000')")
    group.add_argument("--file", metavar="PATH",
                       help="Batch: one reference per line ('-' for stdin); output CSV "
                            "input,system,latitude,longitude,error (or JSON lines with --json)")

    parser.add_argument("--column", metavar="NAME", help="With --file: read a CSV and take references from this column")
    parser.add_argument("--system", choices=["dls", "nts", "utm"], help="With --file: force the system instead of detecting it per row")

    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()
    if args.file:
        sys.exit(run_file(args, parser))

    systems = {"dls": DLSSystem, "nts": NTSSystem, "utm": UTMSystem}
    key = next(k for k in systems if getattr(args, k) is not None)
    input_str = getattr(args, key)
    system_type = key.upper()

    try:
        system = systems[key]()
        system.parse(input_str)
        if not args.json:
            print(f"{system_type}: {input_str}")

        coord = system.to_latlong()

        if args.json:
            output = {
                "type": system_type,
                "input": input_str,
                "latitude": coord.latitude,
                "longitude": coord.longitude,
                "valid": coord.is_valid
            }
            print(json.dumps(output, indent=2))
        else:
            print(f"Coordinates: {coord.latitude}, {coord.longitude}")

    except ValueError as e:
        if args.json:
            print(json.dumps({"error": str(e)}))
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        if args.json:
            print(json.dumps({"error": f"Unexpected error: {str(e)}"}))
        else:
            print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()