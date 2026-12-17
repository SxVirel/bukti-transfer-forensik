import json
import sys

TOL = 1e-9


def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten(v, f"{prefix}{k}/"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(flatten(v, f"{prefix}{i}/"))
    else:
        out[prefix.rstrip("/")] = obj
    return out


def main(a_dir, b_dir):
    a = flatten(json.load(open(f"{a_dir}/metrics.json", encoding="utf-8")))
    b = flatten(json.load(open(f"{b_dir}/metrics.json", encoding="utf-8")))
    only_a = sorted(set(a) - set(b))
    only_b = sorted(set(b) - set(a))
    diffs = []
    for k in sorted(set(a) & set(b)):
        va, vb = a[k], b[k]
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            if abs(va - vb) > TOL:
                diffs.append((k, va, vb))
        elif va != vb:
            diffs.append((k, va, vb))
    print(f"keys: {len(a)} vs {len(b)}; only in {a_dir}: {len(only_a)}; only in {b_dir}: {len(only_b)}")
    print(f"differing values: {len(diffs)}")
    for k, va, vb in diffs[:60]:
        print(f"  {k}: {va} -> {vb}")
    if len(diffs) > 60:
        print(f"  ... {len(diffs) - 60} more")
    if diffs:
        big = max(abs(va - vb) for _, va, vb in diffs
                  if isinstance(va, (int, float)) and isinstance(vb, (int, float))) if any(
            isinstance(va, (int, float)) for _, va, _ in diffs) else None
        print(f"largest numeric difference: {big}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
