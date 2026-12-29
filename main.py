#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "PREDICTED.json")
    dst = "/output/PREDICTED.json"
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    print("copied %s -> %s" % (src, dst))


if __name__ == "__main__":
    main()
