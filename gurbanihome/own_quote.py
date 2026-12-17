#!/usr/bin/env python3
"""Turns the "create your own quote" inputs into the app's Quote JSON, base64 encoded, for the
render mode's -renderCustomQuote. Reads OWN_QUOTE (needed), OWN_PUNJABI, OWN_ENGLISH and
OWN_DETAILS from the environment and prints the base64 text."""
import base64
import json
import os
import sys


def field(name: str) -> str:
    return " ".join(os.environ.get(name, "").split())


quote = field("OWN_QUOTE")
if not quote:
    sys.exit('"Create your own quote" needs the Gurbani line in the first box.')

details = field("OWN_DETAILS")
q = {
    "id": 0,
    "gurmukhi": quote,
    "transliteration": "",
    "meaning_pa": field("OWN_PUNJABI"),
    "meaning_en": field("OWN_ENGLISH"),
    "meaning_pa_teeka": "",
    "source": "own",
    # The card's source line is the details exactly as typed.
    "scripture": details or None,
}
print(base64.b64encode(json.dumps(q, ensure_ascii=False).encode()).decode())
