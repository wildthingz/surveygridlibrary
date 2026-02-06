import sys
import argparse
from surveygrid import DLSSystem, NTSSystem, UTMSystem

def main():
    parser = argparse.ArgumentParser(description="Convert survey grid references to Lat/Long coordinates.")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dls", help="DLS string (e.g., '04-11-082-04W6')")
    group.add_argument("--nts", help="NTS string (e.g., 'C 26-F/93-K-11')")
    group.add_argument("--utm", help="UTM string (e.g., '10N 6280800 571842')")

    args = parser.parse_args()

    try:
        if args.dls:
            system = DLSSystem()
            system.parse(args.dls)
            print(f"DLS: {args.dls}")
        elif args.nts:
            system = NTSSystem()
            system.parse(args.nts)
            print(f"NTS: {args.nts}")
        elif args.utm:
            system = UTMSystem()
            system.parse(args.utm)
            print(f"UTM: {args.utm}")

        coord = system.to_latlong()
        print(f"Coordinates: {coord.latitude}, {coord.longitude}")

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()