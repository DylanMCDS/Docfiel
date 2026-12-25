import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.parse_args()
