# Capacity and recovery measurements

**17/12/2026 UTC · Local synthetic workload.** A 100,000-record read took 16.01 seconds with cold statistics and 0.53 seconds with unchanged statistics. The largest response expanded to 212.3 MiB. A cold refresh, concurrent memory use and restore capacity are the main risks. A release needs an operator-approved budget and a representative staging rehearsal.

## Measurements

The [load test](../../tests/benchmark_outlook_monitor.py) accumulated five annual origins per issuer across 11 sectors and 77 industries. Eight issuers share each pair of peers. Timed registration and grading cover only the new records at each step. Each evaluation called the application evaluator, recorded normalized synthetic target and peer disclosures and checked the expected direction. Provider network time and raw statement parsing are outside this measurement. Results are single local measurements, without percentile or uptime guarantees.

| Total | Added | Registration s | Grading s | Grades/s | Storage MiB | Peak RSS GiB | Gzip / expanded MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10,000 | 10,000 | 5.39 | 21.07 | 475 | 95.7 | 0.77 | 3.1 / 29.6 |
| 50,000 | 40,000 | 24.64 | 95.51 | 419 | 477.7 | 1.97 | 7.9 / 110.5 |
| 100,000 | 50,000 | 24.14 | 93.25 | 536 | 955.2 | 3.76 | 13.9 / 212.3 |

Storage covers the temporary portfolio store and associated files at each checkpoint, approximately 10 kB per issued and evaluated record. More peers, retries, long rationales and conflicts can increase that figure. Peak Linux RSS is cumulative for the Python process, including the test client, decompression and response checks. It excludes Chromium and does not isolate server memory.

| Total | Cold / warm API s | Three simultaneous warm GETs, s | Browser open / drill, ms | Review / retry, ms | Reopen to response, s |
| ---: | ---: | --- | ---: | ---: | ---: |
| 10,000 | 2.511 / 0.130 | 0.220, 0.227, 0.223 | 131 / 60 | 1.6 / 1.1 | 2.46 |
| 50,000 | 8.419 / 0.292 | 0.493, 0.508, 0.524 | 296 / 97 | 1.1 / 0.7 | 8.21 |
| 100,000 | 16.013 / 0.530 | 0.900, 0.943, 0.924 | 510 / 118 | 0.8 / 0.5 | 15.37 |

- Authenticated in-process API calls include response decompression. All three simultaneous reads reproduced the response bytes. Each size checked every grade, the cumulative gate numerator and denominator, all shadow pairs and no promotion.
- Browser open uses the actual 1,440 px English page with the produced response served over loopback using gzip. It spans fetch, decoding, rendering and the next animation frame. The drill opens the first 16 live rows. Server computation was measured separately. Neither TLS, remote transfer nor production authentication latency is represented.
- Review times cover the scheduled callback on a warm snapshot and its immediate retry. A fresh store instance in the same interpreter returned one daily review. The [independent replay](qa.md) also checked 93 simulated days. These checks do not establish unattended availability. Monitor scheduler delays, authorization changes, interrupted scans and single-owner startup.
- The host used Linux, 16 available CPUs, temporary memory-backed storage, Python 3.14.4, NumPy 2.5.4 and Chrome 159. Other tests shared the host. The capacity workload injected normalized reports and clean registrations. Subsequent annual input-marker corrections were verified by regression tests and do not exercise provider parsing in this workload.

## Changes and limits

An earlier 10,000-record fixture with smaller evidence and direct terminal writes isolated dashboard costs. Before optimization the first GET took 4.14 s, a repeat 3.40 s, concurrent reads 8.01–8.98 s and a review 3.31 s. With the same smaller workload after optimization the corresponding measurements were 1.66 s, 0.075 s, 0.109–0.114 s and 0.0014 s. Use the larger, full evaluation workload above for sizing.

- Journal and card mutations invalidate cached statistics. Snapshot reuse is per store, observes time boundaries and clock reversal, and leaves authorization, daily history and signed archive checks active. Review retrieval is indexed. Card deletion, late observations and restored content require fresh results.
- Large directional resamples combine only clusters with equivalent per-origin counts and sums. This preserves the sampling law. Individual seeded draws can differ from an unpooled simulation. The exposed studies and required test thresholds remain fixed. See [independent numerical checks](financial.md).
- Above 500 shadow rows the wire response references live records by index and frozen direction. The browser reconstructs the shadow and limits suggestions and displayed rows. The complete underlying live response remains large. Test representative low-memory devices before rollout. Frequent new grades can make cold behavior routine.

## Recovery

The [separate drill](../../tests/benchmark_outlook_recovery.py) used 100,000 synthetic registrations and 66,666 hits. A first compact fixture occupied 500,064,256 bytes and failed the intended over-limit precondition. A second fixture with fuller statements occupied **848,007,168 bytes**. An opaque, quiescent snapshot took 0.21 s. Restoring to a fresh temporary volume took 0.19 s and reopening through the first authenticated API response another 16.11 s, **16.30 s total**. The entire response matched byte for byte. This measures local copying with no live writers. It excludes remote retrieval, integrity review, infrastructure startup and operator reconciliation.

The web importer caps expanded backups at 512 MiB. Use the [offline recovery procedure](runbook.md#4-monitoring-incident-response-and-recovery) for large volumes. A separate small full-backup test exercised the web path and reauthentication. The signed archive survived independent Python process restart, interrupted writes, replay and restoration with an empty inbox. The [startup drill](../../tests/benchmark_outlook_restart.py) used two new Python processes against the same disposable installation. Both entered and exited the FastAPI lifespan, executed the real startup review, enforced login and retained one daily review and one miss. The test disabled external connections and unrelated FX refresh. It passed in 7.91 seconds including setup and both lifespans. A full production host failover remains untested.

## Reproduction

Run only through the isolated pytest configuration in a disposable test environment with adequate temporary storage. The three explicit benchmark files are outside automatic test collection.

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q -s tests/benchmark_outlook_monitor.py
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q -s tests/benchmark_outlook_recovery.py
./.venv/bin/python -m pytest -q tests/benchmark_outlook_restart.py
```

[Machine-readable measurements and suite totals](verification.json) · [Decision and coverage](README.md)
