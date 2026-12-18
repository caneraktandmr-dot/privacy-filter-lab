"""Resmi OpenAI Privacy Filter (opf, PyTorch, CPU) testi.
Aynı Türkçe/İngilizce örneklerle isabet ve gecikme ölçer. İlk çağrı checkpoint'i indirir."""
import os, sys, json, time, statistics, traceback

LAB = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(LAB, "hf-cache")
CKPT = os.path.join(LAB, "opf-checkpoint")
os.environ.setdefault("HF_HOME", CACHE)
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
sys.path.insert(0, LAB)

from test_openmed import CASES, norm  # aynı test seti

REPEATS = 2


def covered_expected(text, exp, spans):
    start = text.find(exp)
    if start == -1:
        return False
    for i, ch in enumerate(exp):
        if ch.isspace():
            continue
        if not any(s <= start + i < e for s, e in spans):
            return False
    return True


def main():
    out = {"model": "openai/privacy-filter (opf, PyTorch)", "device": "cpu", "decode_mode": "viterbi",
           "repeats": REPEATS, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "load_ms": None, "first_call_ms": None, "cases": []}
    try:
        from opf._api import OPF
    except Exception:
        traceback.print_exc()
        return 2
    print("OPF yükleniyor (ilk seferde resmi checkpoint indirilir)...", flush=True)
    t0 = time.perf_counter()
    model = OPF(device="cpu", output_mode="typed", decode_mode="viterbi", trim_whitespace=True)

    def run(text):
        t = time.perf_counter()
        res = model.redact(text)
        dt = (time.perf_counter() - t) * 1000.0
        spans = []
        for s in res.detected_spans:
            spans.append({"label": s.label, "start": int(s.start), "end": int(s.end), "text": s.text,
                          "placeholder": getattr(s, "placeholder", None)})
        return spans, dt, res

    try:
        w_spans, w_dt, w_res = run("Hello world.")
        out["load_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        out["first_call_ms"] = round(w_dt, 1)
        print(f"yükleme + ilk çağrı: {out['load_ms']} ms (ilk çağrı {out['first_call_ms']} ms)", flush=True)
    except Exception:
        traceback.print_exc()
        out["error"] = traceback.format_exc()
        with open(os.path.join(LAB, "results_opf.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        return 1

    for c in CASES:
        try:
            times = []
            spans = []
            for _ in range(REPEATS):
                spans, dt, res = run(c["text"])
                times.append(dt)
            intervals = [(s["start"], s["end"]) for s in spans]
            covered, missed = [], []
            for exp in c["expected"]:
                ok = covered_expected(c["text"], exp, intervals)
                (covered if ok else missed).append(exp)
            expected_norms = [norm(exp) for exp in c["expected"]]
            unexpected = []
            for s in spans:
                st = norm(s["text"])
                if not expected_norms:
                    unexpected.append({"label": s["label"], "text": s["text"]})
                elif not any(st in en or en in st for en in expected_norms):
                    unexpected.append({"label": s["label"], "text": s["text"]})
            rec = {"id": c["id"], "lang": c["lang"], "topic": c["topic"], "text": c["text"],
                   "expected": c["expected"], "covered": covered, "missed": missed,
                   "entities": spans, "unexpected": unexpected,
                   "median_ms": round(statistics.median(times), 1), "min_ms": round(min(times), 1), "max_ms": round(max(times), 1),
                   "redacted_example": getattr(res, "redacted_text", None)}
            out["cases"].append(rec)
            print(f"[{c['id']}] ort {rec['median_ms']} ms | kapsanan {len(covered)}/{len(c['expected'])} | eksik: {missed} | ekstra: {[(u['label'], u['text']) for u in unexpected]}", flush=True)
            for s in spans:
                print(f"      {s['label']}: {s['text']!r}", flush=True)
        except Exception:
            traceback.print_exc()
            out["cases"].append({"id": c["id"], "error": traceback.format_exc()})
        with open(os.path.join(LAB, "results_opf.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
    print("bitti -> results_opf.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
