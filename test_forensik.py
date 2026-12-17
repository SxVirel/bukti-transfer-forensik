import io
import math
import sys
import traceback

import numpy as np
from PIL import Image


def test_rupiah_format():
    from receipt import rupiah
    assert rupiah(1250000) == "Rp1.250.000"
    assert rupiah(0) == "Rp0"
    assert rupiah(50000000) == "Rp50.000.000"


def test_render_is_deterministic_and_phone_sized():
    from receipt import make_receipt, render
    a = render(make_receipt(7))
    b = render(make_receipt(7))
    assert a.size == (1080, 2340)
    assert a.tobytes() == b.tobytes()
    assert render(make_receipt(8)).tobytes() != a.tobytes()


def test_edits_change_pixels_only_inside_edit_zones():
    from receipt import EDIT_ZONES, apply_edit, make_receipt, render
    rec = make_receipt(3)
    base = np.asarray(render(rec), int)
    inside = np.zeros(base.shape[:2], bool)
    for x0, y0, x1, y1 in EDIT_ZONES.values():
        inside[y0:y1, x0:x1] = True
    for edit in ("E1", "E2", "E3", "E4"):
        img, meta = apply_edit(rec, edit, seed=3, source_rec=make_receipt(10003))
        diff = (np.abs(base - np.asarray(img, int)).sum(axis=2) > 0)
        assert diff.any(), edit
        assert not (diff & ~inside).any(), edit
        assert meta["new_nominal"] != rec["nominal"], edit


def test_e4_precise_edit_uses_same_font_position_and_size():
    from receipt import apply_edit, make_receipt
    _img, meta = apply_edit(make_receipt(4), "E4", seed=4)
    assert meta["family"] == "segoe"
    assert all(j == (0, 0, 1.0) for j in meta["jitter"].values())


def test_fake_amounts_share_genuine_amount_range():
    from receipt import apply_edit, make_receipt
    lo, hi = 10_000, 1_999_500
    assert all(lo <= make_receipt(i)["nominal"] <= hi for i in range(300))
    for edit in ("E1", "E3", "E4"):
        for seed in range(40):
            _img, meta = apply_edit(make_receipt(seed), edit, seed=seed)
            assert lo <= meta["new_nominal"] <= hi, (edit, seed, meta["new_nominal"])


def test_font_dir_follows_environment():
    import os
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    out = subprocess.run([sys.executable, "-c", "import receipt; print(receipt.FONT_DIR)"],
                         cwd=here, env={**os.environ, "FONT_DIR": "/fonts/", "PYTHONPATH": here},
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "/fonts/", out


def test_jpeg_quality_estimate_matches_saved_quality():
    from methods import estimate_jpeg_quality
    img = Image.new("RGB", (64, 64), (120, 130, 140))
    for q in (50, 75, 90, 95):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q)
        assert estimate_jpeg_quality(Image.open(io.BytesIO(buf.getvalue()))) == q


def test_c1_resizes_long_side_and_strips_editor_tag():
    from channels import attacker_save, channel_c1
    img = Image.new("RGB", (1080, 2340), "white")
    out = Image.open(io.BytesIO(channel_c1(attacker_save(img, careless=True))))
    assert out.format == "JPEG"
    assert max(out.size) == 1600
    assert 0x0131 not in out.getexif()


def test_c2_returns_chat_sized_jpeg():
    from channels import channel_c1, channel_c2, genuine_save
    img = Image.new("RGB", (1080, 2340), "white")
    out = Image.open(io.BytesIO(channel_c2(channel_c1(genuine_save(img)))))
    assert out.format == "JPEG" and max(out.size) == 1600


def test_m2_flags_careless_edit_only_before_chat():
    from channels import attacker_save, channel_c1, genuine_save
    from methods import m2_score
    img = Image.new("RGB", (1080, 2340), "white")
    careless = attacker_save(img, careless=True)
    assert m2_score(genuine_save(img)) == 0
    assert m2_score(careless) == 2
    assert m2_score(attacker_save(img, careless=False)) == 0
    assert m2_score(channel_c1(careless)) == 0


def test_ela_differs_on_patch_with_other_compression_history():
    from channels import jpeg_roundtrip
    from methods import ela_text_mean
    from receipt import EDIT_ZONES, make_receipt, render
    base = render(make_receipt(11))
    box = EDIT_ZONES["nominal_besar"]
    pasted = base.copy()
    pasted.paste(jpeg_roundtrip(base, 75).crop(box), box[:2])
    a = ela_text_mean(base, box)
    b = ela_text_mean(pasted, box)
    assert abs(math.log(b / a)) > 0.2, (a, b)


def test_m3_scores_other_font_above_all_genuine():
    from methods import FLOORS_M3, fit_profile, m3_features, profile_score
    from receipt import apply_edit, make_receipt, render
    genuine = [m3_features(render(make_receipt(i))) for i in range(100, 130)]
    mu, sd = fit_profile(genuine, FLOORS_M3)
    worst_genuine = max(profile_score(f, mu, sd) for f in genuine)
    for seed in (1, 2, 3):
        fake, meta = apply_edit(make_receipt(200 + seed), "E3", seed=seed)
        assert meta["family"] != "segoe"
        assert profile_score(m3_features(fake), mu, sd) > worst_genuine, seed


def test_profile_score_uses_floor_for_constant_features():
    from methods import fit_profile, profile_score
    mu, sd = fit_profile([[1.0, 5.0], [1.0, 6.0], [1.0, 7.0]], np.array([0.5, 0.01]))
    assert sd[0] == 0.5
    assert math.isclose(profile_score([2.0, 6.0], mu, sd), 2.0)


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
