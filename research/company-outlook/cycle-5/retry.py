"""Resume interrupted public downloads. A response without an issuer ID is unavailable."""
from unittest.mock import patch

from sample import CACHE, archives, members, prior

fetch = prior.roster.fetch


def checked_fetch(client, key, url):
    try:
        return fetch(client, key, url)
    except (KeyError, TypeError) as exc:
        print("Incomplete Company Facts response", key, flush=True)
        raise ValueError("missing issuer identity") from exc


if __name__ == "__main__":
    cohort, _ = members()
    keys = {r["cik"] for r in cohort}
    missing = sorted(keys - archives().keys())
    print("Remaining", len(missing), missing[:2], flush=True)
    with patch.object(prior.collect, "CACHE", CACHE), patch.multiple(prior.roster, CACHE=CACHE, fetch=checked_fetch):
        prior.roster.download(missing)
    print("Remaining after retries", sorted(keys - archives().keys()))
