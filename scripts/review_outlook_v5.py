"""Human administrator only. Run offline on two trusted Accounts Manager ZIP copies.
Use python3 -I -B -S review_outlook_v5.py EARLIER.zip LATER.zip on a protected Linux
review host with private, adequately sized /dev/shm and encrypted or disabled swap.
Reads the ZIPs, hashes opaque members, and opens only disposable standalone portfolio
snapshots read-only. Outputs fixed statuses only. No live paths, restore or clearance.
Missing IDs leave prior fields unverified. The surviving_* labels then refer only
to the intersection. Missing columns leave groups unverified. *_available_*
reports individual fields in those groups, with graded_* restricted to known
prior grades when both original classification columns exist.
Journal sequence and origin checks establish structural
links only. Compare historical events, timestamps and payloads to trusted records.
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import resource
import shutil
import sqlite3
import stat
import sys
import tempfile
import zipfile
from contextlib import closing

MB = 1024 * 1024
DB = 'data/local-portfolio.sqlite3'
OUT = {'incident': 'HUMAN REVIEW REQUIRED', 'archive_check': 'INCOMPLETE'}
STAGE = 'inputs'


def require(condition):
    if not condition:
        raise ValueError


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def read_backup(path, dest):
    global STAGE
    STAGE = 'archive access'
    require(path.is_absolute() and path.resolve(strict=True) == path)
    meta = path.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and 0 < meta.st_size <= 256 * MB)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_NONBLOCK), 'rb') as f:
        require(os.path.samestat(meta, os.fstat(f.fileno())))
        STAGE = 'ZIP structure'
        with zipfile.ZipFile(f) as z:
            files = z.infolist()
            require(1 <= len(files) <= 10000 and sum(i.file_size for i in files) <= 512 * MB)
            names = {i.filename for i in files}
            require(len(names) == len(files) and {'manifest.json', DB, 'portfolio-data.json'} <= names)
            for i in files:
                name = i.filename
                p = PurePosixPath(name)
                require(i.orig_filename == name and not i.is_dir() and not i.flag_bits & 1)
                require(stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG))
                require(not p.is_absolute() and '..' not in p.parts and p.as_posix() == name and '\\' not in name)
                require(name in {'manifest.json', 'portfolio-data.json', 'RESTORE.md', 'config.yaml'}
                        or name.startswith(('data/', 'certs/')) and not name.startswith('data/backups/'))
                require(not name.startswith(DB + '-'))
                require(i.compress_type in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED))
            STAGE = 'manifest'
            require(z.getinfo('manifest.json').file_size <= MB)
            manifest = json.loads(z.read('manifest.json').decode('utf-8'), object_pairs_hook=unique)
            require(manifest['kind'] == 'portfolio-analyzer-full-backup' and type(manifest['version']) is int
                    and manifest['version'] == 1 and isinstance(manifest['files'], list))
            when = dt.datetime.fromisoformat(manifest['created_at'].replace('Z', '+00:00'))
            require(when.utcoffset() == dt.timedelta(0))
            declared = unique([(e["path"], e) for e in manifest["files"]])
            require(set(declared) == names - {'manifest.json'})
            STAGE = 'member integrity'
            digests = {}
            for name, item in declared.items():
                require(type(item['size_bytes']) is int and item['size_bytes'] == z.getinfo(name).file_size)
                with z.open(name) as content:
                    h = hashlib.sha256()
                    count = 0
                    for chunk in iter(lambda: content.read(MB), b''):
                        count += len(chunk)
                        h.update(chunk)
                    require(count == item['size_bytes'] and h.hexdigest() == item['sha256'])
                    digests[name] = h.digest()
            STAGE = 'private scratch space'
            size = z.getinfo(DB).file_size
            require(size > 0 and shutil.disk_usage(dest.parent).free > size + 8 * MB)
            with z.open(DB) as src, dest.open('xb') as output:
                shutil.copyfileobj(src, output, MB)
            dest.chmod(0o400)
            with dest.open('rb') as copy:
                require(hashlib.file_digest(copy, 'sha256').digest() == digests[DB])
        latest = os.fstat(f.fileno())
        for check in (latest, path.lstat()):
            require(os.path.samestat(meta, check) and meta.st_size == check.st_size
                    and meta.st_mtime_ns == check.st_mtime_ns and meta.st_ctime_ns == check.st_ctime_ns)
        return when, digests


def verify(db, side):
    global STAGE
    STAGE = side + ' portfolio checks'
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA query_only=ON')
    db.execute('PRAGMA temp_store=MEMORY')
    require(db.execute('PRAGMA trusted_schema').fetchone() == (0,))
    require(db.execute('PRAGMA query_only').fetchone() == (1,))
    require(db.execute('PRAGMA temp_store').fetchone() == (2,))
    require(db.execute('PRAGMA integrity_check').fetchall() == [('ok',)])
    require(db.execute('PRAGMA foreign_key_check').fetchone() is None)
    OUT[side + '_portfolio_integrity_and_foreign_keys'] = 'PASS'
    return {r[1] for r in db.execute('PRAGMA main.table_list') if r[2] == 'table'}


CARD = 'company_report_predictions'
FIELDS = {
    'registration_fields': ('symbol', 'model_version', 'created_at', 'recorded_at', 'horizon_date',
                            'score', 'direction', 'baseline', 'confidence', 'thesis'),
    'outcomes': ('actual_direction', 'actual', 'accuracy_score', 'evaluation', 'evaluated_at'),
    'check_times': ('checked_at',),
    'card_details': ('company_name', 'industry', 'label', 'mermaid'),
}
FIELDS['graded_outcomes'] = FIELDS['outcomes'] + FIELDS['check_times']
SCHEMA = 'select type,name,tbl_name,sql from sqlite_schema order by type,name'
AUDIT = 'select seq,forecast,event,observed,payload from outlook_audit order by seq'


def columns(db, table):
    return {row[1] for row in db.execute(f'pragma main.table_info({table})')}


def ids(db):
    found = set()
    for key, in db.execute('select id from company_report_predictions'):
        require(isinstance(key, str) and key.strip() and key not in found)
        found.add(key)
    return found


def graded(direction, score):
    # V5 overwrites the latest evaluation, including misses scored zero.
    if direction in ('positive', 'neutral', 'negative') or score is not None:
        return True
    require(direction in ('pending', 'inconclusive'))
    return False


def compare_cards(a, b, prior, now):
    OUT['prior_forecast_ids'] = ('EMPTY' if not prior else 'PRESENT' if prior <= now else 'MISSING')
    OUT['additional_forecast_ids'] = 'YES' if now - prior else 'NO'
    shared = prior & now
    original = columns(a, CARD)
    available = original & columns(b, CARD)
    can_classify = {'actual_direction', 'accuracy_score'} <= original
    # Keep the whole-population fields unverified even if all survivors match.
    prefix = 'prior_' if prior <= now else 'surviving_'
    if prior - now:
        OUT['missing_graded_forecasts'] = 'UNVERIFIED'
        if can_classify:
            lost_grade = any(graded(direction, score) for key, direction, score in a.execute(
                'select id,actual_direction,accuracy_score from company_report_predictions') if key not in now)
            OUT['missing_graded_forecasts'] = 'YES' if lost_grade else 'NO'
    for group, fields in FIELDS.items():
        label = prefix + group
        OUT[label] = 'UNVERIFIED'
        graded_only = group == 'graded_outcomes'
        if not shared or (graded_only and not can_classify):
            continue
        # A missing field must not hide a changed score in the same group.
        common = [field for field in fields if field in available]
        partial = len(common) != len(fields)
        detail = prefix + ('graded_' if graded_only else '') + 'available_'
        if partial:
            OUT.update({detail + field: 'UNVERIFIED' for field in fields})
        if not common:
            continue
        projection = 'select id,' + ','.join(common)
        ordering = ' from company_report_predictions order by id collate binary'
        # Classify only from the earlier snapshot, even if the later one
        # dropped either field or changed a previous zero to a passing grade.
        earlier = projection + (',actual_direction,accuracy_score' if graded_only else '')
        later = (row for row in b.execute(projection + ordering) if row[0] in shared)
        changed = set()
        compared = False
        for old in a.execute(earlier + ordering):
            if old[0] not in shared:
                continue
            new = next(later, None)
            require(new is not None and new[0] == old[0])
            if graded_only and not graded(old[-2], old[-1]):
                continue
            compared = True
            changed.update(field for i, field in enumerate(common, 1) if old[i] != new[i])
        require(next(later, None) is None)
        unchanged = 'MATCH' if compared else 'NO PRIOR GRADES'
        if partial:
            for field in common:
                OUT[detail + field] = 'DIFFERENCE' if field in changed else unchanged
        else:
            OUT[label] = 'DIFFERENCE' if changed else unchanged


def inspect_audit(db, side, cards):
    # Check each snapshot on its own, including a journal first seen after v5.
    OUT[side + '_audit_sequence'] = OUT[side + '_card_origins'] = 'UNVERIFIED'
    OUT[side + '_event_origins'] = 'UNVERIFIED'
    if not {'seq', 'forecast', 'event', 'observed', 'payload'} <= columns(db, 'outlook_audit'):
        return False
    origins = set()
    count = 0
    orphaned = gap = False
    query = 'select seq,forecast,event from outlook_audit order by seq'
    for count, (seq, key, event) in enumerate(db.execute(query), 1):
        if type(seq) is not int or seq != count:
            gap = True
        if event in ('existing', 'register', 'import'):
            origins.add(key)
        elif event != 'review' and key not in origins:
            orphaned = True
    OUT[side + '_audit_sequence'] = 'GAP' if gap else 'CONTIGUOUS' if count else 'EMPTY'
    OUT[side + '_event_origins'] = 'MISSING' if orphaned else 'PRESENT' if count else 'EMPTY'
    if cards is not None:
        OUT[side + '_card_origins'] = 'MISSING' if cards - origins else 'PRESENT' if cards else 'EMPTY'
    return not gap


def compare(a, b, earlier, later_tables):
    global STAGE
    STAGE = 'forecast comparison'
    left, right = 'outlook_audit' in earlier, 'outlook_audit' in later_tables
    OUT['audit_table_presence'] = ('BOTH' if left and right else 'EARLIER ONLY' if left
                                   else 'LATER ONLY' if right else 'NEITHER')
    OUT['schema'] = 'MATCH' if list(a.execute(SCHEMA)) == list(b.execute(SCHEMA)) else 'DIFFERENCE'
    OUT['prior_forecast_ids'] = OUT['prior_audit_prefix'] = 'UNVERIFIED'
    OUT.update({'prior_' + label: 'UNVERIFIED' for label in FIELDS})
    prior = ids(a) if CARD in earlier and 'id' in columns(a, CARD) else None
    now = ids(b) if CARD in later_tables and 'id' in columns(b, CARD) else None
    if prior is not None and now is not None:
        compare_cards(a, b, prior, now)
    STAGE = 'audit comparison'
    valid_left = not left or inspect_audit(a, 'earlier', prior)
    valid_right = not right or inspect_audit(b, 'later', now)
    require(valid_left and valid_right)
    if left and right:
        later = iter(b.execute(AUDIT))
        seen = False
        for row in a.execute(AUDIT):
            if next(later, None) != row:
                OUT['prior_audit_prefix'] = 'DIFFERENCE'
                break
            seen = True
        else:
            OUT['prior_audit_prefix'] = 'MATCH' if seen else 'EMPTY'
            OUT['additional_audit_events'] = 'YES' if next(later, None) is not None else 'NO'


def review(paths):
    global STAGE
    require(sqlite3.sqlite_version_info >= (3, 37, 0))
    require(len(paths) == 2 and not paths[0].samefile(paths[1]))
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    STAGE = 'private scratch space'
    require(any(line.split()[1:3] == ['/dev/shm','tmpfs'] for line in Path('/proc/mounts').read_text().splitlines()))
    with tempfile.TemporaryDirectory(prefix='offline-review-', dir='/dev/shm') as tmp:
        files = [Path(tmp)/x for x in ('earlier', 'later')]
        (t1, old), (t2, new) = [read_backup(p, f) for p, f in zip(paths, files)]
        STAGE = 'archive order'
        require(t1 < t2)
        OUT['archive_check'] = 'BOTH MATCH THEIR MANIFESTS'
        OUT['all_payload_bytes'] = 'MATCH' if old == new else 'DIFFERENCE'
        OUT['portfolio_bytes'] = 'MATCH' if old[DB] == new[DB] else 'DIFFERENCE'
        OUT['configuration_bytes'] = ('UNVERIFIED' if 'config.yaml' not in old.keys() & new.keys()
                                      else 'MATCH' if old['config.yaml'] == new['config.yaml'] else 'DIFFERENCE')
        OUT['archive_member_names'] = 'MATCH' if old.keys() == new.keys() else 'DIFFERENCE'
        STAGE = 'read-only connections'
        def open_snapshot(p):
            return closing(sqlite3.connect(p.as_uri() + '?mode=ro&immutable=1', uri=True))
        with open_snapshot(files[0]) as a, open_snapshot(files[1]) as b:
            compare(a, b, verify(a,'earlier'), verify(b,'later'))
        STAGE = 'scratch cleanup'
    OUT['execution'] = 'COMPLETE'
    return 1 if any(v in ('MISSING','UNVERIFIED','DIFFERENCE','EMPTY','YES') for v in OUT.values()) else 0


if __name__ == '__main__':
    try:
        code = review([Path.cwd() / v for v in sys.argv[1:]])
    except (Exception, KeyboardInterrupt):
        OUT.update(execution='STOPPED', check=STAGE)
        code = 2
    print(json.dumps(OUT, indent=2))
    sys.exit(code)
