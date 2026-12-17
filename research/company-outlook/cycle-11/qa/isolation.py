"""Re-submit independently validated baseline-only facts to the protected worker."""

from evidence import P, packed, table, json
import subprocess

flags = [
    "bwrap",
    "--clearenv",
    "--unshare-all",
    "--die-with-parent",
    "--ro-bind",
    "/usr",
    "/usr",
    "--symlink",
    "usr/lib",
    "/lib",
    "--symlink",
    "usr/lib64",
    "/lib64",
    "--ro-bind",
    str(P / "blind/method.py"),
    "/forecast.py",
    "--",
    "/usr/bin/python3",
    "-I",
    "-B",
    "-S",
]
probe = """import os,socket
assert sorted(os.listdir('/'))==['forecast.py','lib','lib64','usr']
assert all(k=='lo' for _,k in socket.if_nameindex())
print('restricted root directory, no external network interface')"""
print(subprocess.check_output(flags + ["-c", probe]).decode().strip())
for d in ["blind", "quarter"]:
    for name in sorted((P / d).glob("base-*.json.gz")):
        expected = packed(name)
        bare = [
            {
                k: r[k]
                for k in ["acc", "k", "sic", "filed", "values", "y", "form"]
                if k in r
            }
            for r in expected
        ]
        actual = json.loads(
            subprocess.check_output(
                flags + ["/forecast.py"], input=json.dumps(bare).encode()
            )
        )
        assert actual == expected
        print(d, name.name, len(expected))
