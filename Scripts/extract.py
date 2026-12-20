"""Single-file extraction worker. Run as a separate process for each NetCDF."""

import ctypes as c
import datetime as dt
import h5py
import numpy as np
import cftime
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O to enable data checks")
import argparse

parser = argparse.ArgumentParser(
    description="Extract one annual NEX-GDDP-CMIP6 v2.0 tas file."
)
parser.add_argument("source", type=Path)
parser.add_argument(
    "--output", type=Path, default=Path(__file__).resolve().parents[1] / "Results"
)
args = parser.parse_args()
path = args.source
args.output.mkdir(parents=True, exist_ok=True)
out = args.output / path.with_suffix(".csv").name
f = h5py.File(path)
v = f["tas"]
t = f["time"]


def attr(x, k):
    a = x.attrs[k]
    return a.decode() if isinstance(a, bytes) else str(a)


dates = [
    d.strftime("%Y-%m-%d")
    for d in cftime.num2date(t[:], attr(t, "units"), attr(t, "calendar"))
]
year = int(path.stem.split("_")[-2])
expected = [
    str(dt.date(year, 1, 1) + dt.timedelta(days=i))
    for i in range((dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days)
]
if attr(t, "calendar") in ("365_day", "noleap"):
    expected = [d for d in expected if not d.endswith("02-29")]
print("CAL", path.name, attr(t, "calendar"), len(t))
assert dates == expected, (path, len(dates), dates[:1], dates[-1:])
a, b = np.loadtxt(Path(__file__).with_name("grid_points.csv"), delimiter=",").T
lat, lon = f["lat"][:], (f["lon"][:] + 180) % 360 - 180
i, j = np.abs(lat[:, None] - a).argmin(0), np.abs(lon[:, None] - b).argmin(0)
assert (
    len(a) == 98
    and np.array_equal(lat[i], a)
    and np.array_equal(lon[j], b)
    and attr(v, "units") == "K"
)
assert (
    v.chunks == (1, *v.shape[1:])
    and list(v._filters) == ["shuffle", "gzip"]
    and v.dtype == "<f4"
)
# Each chunk holds one global day. Inflate it, then undo the HDF5 byte
# shuffle only at the 98 selected offsets to recover little-endian floats.
lib = c.CDLL("libdeflate.so.0")
lib.libdeflate_alloc_decompressor.restype = c.c_void_p
dec = c.c_void_p(lib.libdeflate_alloc_decompressor())
assert dec.value
buf = np.empty((4, len(lat) * len(lon)), dtype="u1")
idx = i * len(lon) + j
z = np.empty((len(t), 98), dtype="<f4")
for k in range(len(t)):
    mask, data = v.id.read_direct_chunk((k, 0, 0))
    assert (
        mask == 0
        and lib.libdeflate_zlib_decompress(
            dec,
            data,
            c.c_size_t(len(data)),
            c.c_void_p(buf.ctypes.data),
            c.c_size_t(buf.size),
            None,
        )
        == 0
    )
    z[k] = buf[:, idx].T.copy().view("<f4").ravel()
lib.libdeflate_free_decompressor.restype = None
lib.libdeflate_free_decompressor(dec)
# Compare three days with the standard HDF5 reader.
for k in (0, len(t) // 2, len(t) - 1):
    assert np.array_equal(z[k], v[k][i, j], equal_nan=True)
z[z == v.fillvalue] = np.nan
assert np.nanmin(z) > 150 and np.nanmax(z) < 360
f.close()
with out.with_suffix(".tmp").open("w", newline="") as w:
    print("lat,lon,date,tas", file=w)
    for y, x, row in zip(a, b, z.T):
        for day, val in zip(dates, row):
            print(y, x, day, str(val) if val == val else "", sep=",", file=w)
r = np.array(
    [
        float(q.split(",")[3]) if q.split(",")[3].strip() else np.nan
        for q in out.with_suffix(".tmp").read_text().splitlines()[1:]
    ],
    dtype="f4",
)
assert np.array_equal(r, z.T.ravel(), equal_nan=True)
out.with_suffix(".tmp").replace(out)
print("OK", out.name, len(dates), np.isnan(z).sum())
