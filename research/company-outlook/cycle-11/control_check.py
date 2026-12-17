from blind.method import assign, finite, sign, unique
import csv
from pathlib import Path


def points(x, w, s):
    return round(min(w, max(0, w / 2 + w / 2 * x / s)), 1)


def event_flag(amount, sales):
    return finite(amount) and abs(amount) > 0.05 * sales


if __name__ == "__main__":
    out = []
    for r in csv.DictReader(open("controls.csv")):
        a, b, c, d, e, f = [
            float(r[k]) if r[k] else None
            for k in [
                "prior",
                "current",
                "owner",
                "consolidated",
                "transaction",
                "debt",
            ]
        ]
        company = dict(prior=a, sales=b, ni=c, group=d)
        peer = dict(prior=1e6, sales=1e6, ni=50000, group=50000)
        z = {
            key: assign(company, [peer, peer], key) or ""
            for key in ["base", "partial", "strict"]
        }
        z.update(review=int(event_flag(e, b)), debt_points=points(-100 * f / b, 2, 30))
        assert all(
            (float(r[k]) == v if k == "debt_points" else str(v) == r[k])
            for k, v in z.items()
        ), (r, z)
        out.append(dict(id=r["id"], **z))
    assert len(out) == 3528
    for bad in (0, -1, None, True, float("nan"), float("inf")):
        assert assign(dict(company, prior=bad), [peer, peer]) is None
    assert (
        unique([1, 2]) == unique([True]) == None
        and sign(1, 0.6) == "neutral"
        and sign(-2, -0.5) == "neutral"
    )
    assert not assign(company, [])
    import io

    f = io.StringIO()
    w = csv.DictWriter(f, out[0])
    w.writeheader()
    w.writerows(out)
    p = Path("controls-results.csv")
    if p.exists():
        assert p.read_bytes() == f.getvalue().encode()
    else:
        p.write_bytes(f.getvalue().encode())
    print(len(out), "controls")
