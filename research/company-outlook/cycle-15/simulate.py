"""Design stress, no empirical grades. Each trial draws a new hypothetical study."""
import numpy as np
from planning import Z, keep

TRIALS = 5000
SEED = 150215
SCENARIOS = [
    # name, panels (origins), sectors, per-axis shock in signed units, retention, copies
    ("independent", 3, 8, 0, (1, 1), 1),
    ("retained80", 3, 8, 0, (.80, .80), 1),
    ("reused_twice", 3, 8, 0, (1, 1), 2),
    ("shared", 3, 8, 1, (1, 1), 1),
    ("shared_more_origins", 9, 8, 1, (1, 1), 1),
    ("shared_retained80", 3, 8, 1, (.8, .8), 1),
    ("selective", 3, 8, 0, (.90, .70), 1),
]


def experiment(kind, delta, n, scenario, rng):
    label, years, sectors, shocks, (rw, rl), copies = scenario
    # Each issuer belongs to one year and sector. Copies reuse the entire issuer outcome.
    scale, p, shock = (20, 1, .05) if kind == 'eps' else (100, 81 / 201, .03)
    shock *= shocks
    gap = delta / scale
    assert abs(gap) + shock * 2 <= p
    m = n // copies
    shape = (TRIALS, years, sectors)
    pop = np.full(years * sectors, m // (years * sectors), dtype=int)
    pop[:m % len(pop)] += 1
    pop = pop.reshape(years, sectors)
    origin = rng.choice([-shock, shock], (TRIALS, years, 1))
    industry = rng.choice([-shock, shock], (TRIALS, 1, sectors))
    mean = gap + origin + industry
    pr_win = (p + mean) / 2
    uncertain = rng.binomial(pop, p, size=shape)
    wins = rng.binomial(uncertain, pr_win / p)
    losses = uncertain - wins
    ties = pop - uncertain
    observed_w = rng.binomial(wins, rw)
    observed_l = rng.binomial(losses, rl)
    observed_t = rng.binomial(ties, (rw + rl) / 2)
    observed = observed_w + observed_l + observed_t
    support = observed.sum(axis=(1, 2))
    assert (support > 0).all() and (observed <= pop).all()
    gain = (observed_w - observed_l).sum(axis=(1, 2)) / support
    full = (wins - losses).sum(axis=(1, 2)) / m
    # Var(sum | observed membership) under a zero effect and non-informative dropout.
    # For the selective track compute the misleading independence result only.
    naive = Z * np.sqrt(p / (support * copies))
    axis = (observed.sum(axis=1)**2).sum(axis=1) + (observed.sum(axis=2)**2).sum(axis=1)
    variance = (p - 2 * shock**2) * support + shock**2 * axis
    corrected = Z * np.sqrt(variance) / support
    assert np.all(corrected + 1e-12 >= naive)
    if label == 'independent':
        assert np.array_equal(full, gain) and np.allclose(corrected, naive)
    # A tie/missing outcome never becomes an observed win. Worst-case sensitivity
    # treats every missing comparison as a loss. This is deliberately conservative.
    worst = ((observed_w - observed_l).sum(axis=(1, 2)) - (m - support)) / m
    assert np.all(worst <= full + 1e-12)
    show = lambda f: round(float(np.mean(f)), 6)
    return dict(method=kind, scenario=label, trials=TRIALS, true_gain=delta,
                attempted_rows=m*copies, issuer_groups=m, origins=years, sectors=sectors,
                per_axis_shock=round(shock * scale, 5), retain_win=rw, retain_loss=rl,
                mean_graded_groups=show(support), full_gain=show(scale * full),
                observed_gain=show(scale * gain), worst_gain=show(scale * worst),
                observed_sd=round(float(np.std(scale * gain, ddof=1)), 6),
                naive_positive=show(gain > naive),
                design_positive=show(gain > corrected) if rw == rl else '',
                design_and_3pp=show((gain > corrected) & (gain >= .03))
                if kind == "q1" and rw == rl else '')


def main():
    rng = np.random.default_rng(SEED)
    rows = []
    for method, sizes, gains in [('q1', (500, 4254, 5318), (0, 3, 5)),
                                 ('eps', (500, 951, 1189), (0, 2))]:
        for n in sizes:
            for d in gains:
                for scenario in SCENARIOS:
                    rows.append(experiment(method, d, n, scenario, rng))
    keep("simulations.csv", rows)
    print(len(rows), "designs", sum(r["trials"] for r in rows), "synthetic studies")


if __name__ == "__main__":
    assert __debug__
    main()
