import csv
import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))


def test_verdict_flags_only_scores_above_threshold():
    from demo import verdict
    thr = {"M1": 1.0, "M2": 0.0, "M3": 3.0}
    assert verdict({"M1": 1.0, "M2": 0.0, "M3": 3.0}, thr) == []
    assert verdict({"M1": 1.5, "M2": 2.0, "M3": 0.5}, thr) == ["M1", "M2"]
    assert verdict({"M1": 0.1, "M2": 0.0, "M3": 9.0}, thr) == ["M3"]


def test_demo_reproduces_experiment_scores_and_thresholds():
    from demo import DEMO_FILES, calibrate, score_file
    data_dir, res_dir = os.path.join(HERE, "data"), os.path.join(HERE, "results")
    with open(os.path.join(res_dir, "metrics.json"), encoding="utf-8") as fh:
        expected_thr = json.load(fh)["ambang_utama"]
    with open(os.path.join(res_dir, "scores.csv"), encoding="utf-8") as fh:
        expected = {(r["rid"], r["kanal"]): r for r in csv.DictReader(fh)}
    with tempfile.TemporaryDirectory() as tmp:
        cache = os.path.join(tmp, "kalibrasi.json")
        calib = calibrate(data_dir, cache)
        assert os.path.exists(cache)
        assert calibrate(data_dir, cache)["C1"]["thr"] == calib["C1"]["thr"]
    for ch in ("C0", "C1"):
        for m in ("M1", "M2", "M3"):
            assert abs(calib[ch]["thr"][m] - expected_thr[ch][m]) < 1e-9, (ch, m)
    for stem, _label in DEMO_FILES:
        rid = str(int(stem.split("_")[1]))
        for ch in ("C0", "C1"):
            got = score_file(data_dir, stem, ch, calib)
            row = expected[(rid, ch)]
            for m in ("M1", "M2", "M3"):
                assert abs(got[m] - float(row[m])) < 1e-3, (stem, ch, m, got[m], row[m])


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS", name)
        except Exception as exc:
            failed += 1
            print("FAIL", name, type(exc).__name__, exc)
            traceback.print_exc(limit=2)
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
