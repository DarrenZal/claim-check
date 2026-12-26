import argparse
import json
import os
import signal
import sys
import threading
if sys.version_info < (3, 11):
    sys.exit("Please use Python 3.11 or newer to run claim-check.")
from . import models, run, server

parser = argparse.ArgumentParser(description="Check a claim against abstracts in PubMed.")
parser.add_argument("claim", nargs="?")
parser.add_argument("--serve", action="store_true")
parser.add_argument("--port", type=int, default=8157)
parser.add_argument("--model", default=models.model)
args = parser.parse_args()
models.model = args.model
if args.serve:
    server.serve(args.port)
elif args.claim:
    def interrupt(*_):
        models.stop.set()
        os.write(2, b"Check stopped.\n")
        # Model processes poll every 0.2 s. A blocked HTTP read cannot poll.
        deadline = threading.Timer(.75, os._exit, args=(130,))
        deadline.daemon = True
        deadline.start()

    previous = signal.signal(signal.SIGINT, interrupt)
    try:
        result = run.execute(args.claim, lambda k, v: print(k, v, file=sys.stderr))
    finally:
        signal.signal(signal.SIGINT, previous)
    if models.stop.is_set():
        sys.exit(130)
    if result["status"] == "failed":
        sys.exit(result["message"])
    for row in result.get("studies", []):
        row["link"] = "https://pubmed.ncbi.nlm.nih.gov/" + row["pmid"] + "/"
        if row["people"] is None:
            row["people"] = "total not confirmed"
    print(json.dumps(result, ensure_ascii=False, indent=2))
else:
    parser.error("Give a claim or --serve.")
