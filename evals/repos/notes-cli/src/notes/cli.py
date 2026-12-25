import argparse
import os


def main():
    parser = argparse.ArgumentParser(prog="notes")
    parser.add_argument("text", nargs="?")
    parser.add_argument("--tag", help="label of the note")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--limit", type=int, default=20)
    options = parser.parse_args()
    print(os.environ.get("NOTES_DIR"), options)
