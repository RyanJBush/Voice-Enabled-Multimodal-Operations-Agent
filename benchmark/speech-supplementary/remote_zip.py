"""Read selected members of a remote zip via HTTP range requests (no full download).

    python -I remote_zip.py list URL [SUBSTRING]
    python -I remote_zip.py get URL OUTDIR MEMBER [MEMBER ...]
"""
import io, os, struct, sys, urllib.request, zlib

def rng(url, start, end):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}", "User-Agent": "speech-eval/1.0"})
    with urllib.request.urlopen(req) as r:
        if r.status != 206:
            raise SystemExit(f"server ignored range request (HTTP {r.status})")
        return r.read()

def size(url):
    req = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "speech-eval/1.0"})
    with urllib.request.urlopen(req) as r:
        return int(r.headers["Content-Range"].split("/")[1])

def central_directory(url):
    total = size(url)
    tail = rng(url, max(0, total - 70000), total - 1)
    i = tail.rfind(b"PK\x05\x06")
    cd_size, cd_off = struct.unpack("<II", tail[i + 12:i + 20])
    count = struct.unpack("<H", tail[i + 10:i + 12])[0]
    if cd_off == 0xFFFFFFFF or count == 0xFFFF:  # zip64
        j = tail.rfind(b"PK\x06\x06")
        count, = struct.unpack("<Q", tail[j + 32:j + 40])
        cd_size, cd_off = struct.unpack("<QQ", tail[j + 40:j + 56])
    cd = rng(url, cd_off, cd_off + cd_size - 1)
    entries, p = {}, 0
    while p < len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        method, = struct.unpack("<H", cd[p + 10:p + 12])
        crc, csize, usize = struct.unpack("<III", cd[p + 16:p + 28])
        nlen, elen, clen = struct.unpack("<HHH", cd[p + 28:p + 34])
        off, = struct.unpack("<I", cd[p + 42:p + 46])
        name = cd[p + 46:p + 46 + nlen].decode("utf-8")
        extra = cd[p + 46 + nlen:p + 46 + nlen + elen]
        q = 0
        while q + 4 <= len(extra):
            hid, hlen = struct.unpack("<HH", extra[q:q + 4])
            if hid == 1:
                vals, k = extra[q + 4:q + 4 + hlen], 0
                if usize == 0xFFFFFFFF: usize, = struct.unpack("<Q", vals[k:k + 8]); k += 8
                if csize == 0xFFFFFFFF: csize, = struct.unpack("<Q", vals[k:k + 8]); k += 8
                if off == 0xFFFFFFFF: off, = struct.unpack("<Q", vals[k:k + 8]); k += 8
            q += 4 + hlen
        entries[name] = (method, crc, csize, usize, off)
        p += 46 + nlen + elen + clen
    return entries

def get(url, entries, name):
    method, crc, csize, usize, off = entries[name]
    hdr = rng(url, off, off + 29)
    nlen, elen = struct.unpack("<HH", hdr[26:30])
    start = off + 30 + nlen + elen
    data = rng(url, start, start + csize - 1) if csize else b""
    if method == 8:
        data = zlib.decompress(data, -15)
    elif method != 0:
        raise SystemExit(f"unsupported compression {method} for {name}")
    if zlib.crc32(data) & 0xFFFFFFFF != crc or len(data) != usize:
        raise SystemExit(f"CRC/size mismatch for {name}")
    return data

if __name__ == "__main__":
    cmd, url = sys.argv[1], sys.argv[2]
    entries = central_directory(url)
    if cmd == "list":
        sub = sys.argv[3] if len(sys.argv) > 3 else ""
        for n, e in entries.items():
            if sub in n:
                print(n, e[3])
    else:
        out = sys.argv[3]
        names = [n for a in sys.argv[4:] for n in (open(a[1:], encoding="utf-8").read().split() if a.startswith("@") else [a])]
        for name in names:
            dst = os.path.join(out, *name.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(get(url, entries, name))
            print("ok", name)
