import sys
import argparse
import json
from surveygrid import DLSSystem, NTSSystem, UTMSystem

def main():
    parser = argparse.ArgumentParser(description="Convert survey grid references to Lat/Long coordinates.")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dls", help="DLS string (e.g., '04-11-082-04W6')")
    group.add_argument("--nts", help="NTS string (e.g., 'C 26-F/93-K-11')")
    group.add_argument("--utm", help="UTM string (e.g., '10N 6280800 571842')")

    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    system_type = ""
    input_str = ""

    try:
        if args.dls:
            system = DLSSystem()
            system.parse(args.dls)
            system_type = "DLS"
            input_str = args.dls
            if not args.json:
                print(f"DLS: {args.dls}")
        elif args.nts:
            system = NTSSystem()
            system.parse(args.nts)
            system_type = "NTS"
            input_str = args.nts
            if not args.json:
                print(f"NTS: {args.nts}")
        elif args.utm:
            system = UTMSystem()
            system.parse(args.utm)
            system_type = "UTM"
            input_str = args.utm
            if not args.json:
                print(f"UTM: {args.utm}")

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