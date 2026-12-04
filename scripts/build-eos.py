#!/usr/bin/env python3
"""Build the optional CLI with the standard library; never installs/downloads tools."""
from pathlib import Path
import argparse
import zipapp

parser = argparse.ArgumentParser()
parser.add_argument("--output", required=True, type=Path)
args = parser.parse_args()
source = Path(__file__).resolve().parents[1] / "src"
if args.output.resolve().is_relative_to(source):
    parser.error("output must be outside src")
zipapp.create_archive(source, target=args.output, interpreter="/usr/bin/env python3",
                      main="eos.interfaces.cli:entrypoint", compressed=True,
                      filter=lambda path: "__pycache__" not in path.parts and path.suffix != ".pyc")
