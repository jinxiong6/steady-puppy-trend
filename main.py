#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json to /output/PREDICTED.json when run by the
grader sandbox; with --tick, run one live bot tick instead."""
import os
import shutil
import sys

if "--tick" in sys.argv:
    import bot
    sys.exit(bot.main())

os.makedirs("/output", exist_ok=True)
shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json"),
                "/output/PREDICTED.json")
print("copied PREDICTED.json to /output/PREDICTED.json")
