"""İki JSON sonucunu aynı ölçütle özetler: bir beklenen metnin tüm boşluk-dışı
karakterleri modelin döndürdüğü aralıklarla kapsanıyorsa 'yakalandı' sayılır."""
import json, os, statistics

LAB = os.path.dirname(os.path.abspath(__file__))

# TR4 için adres parçaları ayrı ölçülür (model 'No:' ekini ayrı etiketlemediği için).
EXPECTED_OVERRIDE = {
    "TR4": ["18 Aralık 2026", "14:30", "Atatürk Caddesi", "12", "Kadıköy", "İstanbul"],
}


def covered(text, exp, spans):
    start = text.find(exp)
    if start == -1:
        return False
    spans = [(s["start"], s["end"]) for s in spans if s.get("start") is not None]
    for i, ch in enumerate(exp):
        if ch.isspace():
            continue
        if not any(a <= start + i < b for a, b in spans):
            return False
    return True


def load(name):
    p = os.path.join(LAB, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


for fname, title in (("results_openmed.json", "OpenMed privacy-filter-multilingual-v2 (CPU)"),
                     ("results_opf.json", "OpenAI Privacy Filter / opf (CPU, Viterbi)")):
    r = load(fname)
    if not r:
        print("YOK:", fname)
        continue
    print("=" * 78)
    print(title)
    print("=" * 78)
    ok_sum = tot_sum = clean_fp = 0
    times = []
    for c in r["cases"]:
        if "error" in c:
            print(c["id"], "HATA:", c["error"][:120])
            continue
        expected = EXPECTED_OVERRIDE.get(c["id"], c["expected"])
        spans = c["entities"]
        cov = [e for e in expected if covered(c["text"], e, spans)]
        miss = [e for e in expected if e not in cov]
        ok_sum += len(cov)
        tot_sum += len(expected)
        times.append(c["median_ms"])
        if not expected:
            clean_fp += len(spans)
        extra = c.get("unexpected", [])
        print(f"{c['id']:4s} {c['lang']} | ort {c['median_ms']:7.1f} ms | alan sayısı {len(spans):2d} | kapsanan {len(cov)}/{len(expected)} | eksik: {', '.join(miss) or '-'}"
              + (f" | ekstra: {[(u['label'], u['text']) for u in extra]}" if extra else ""))
    print("-" * 78)
    print(f"TOPLAM kapsanan: {ok_sum}/{tot_sum} | medyan süre: {statistics.median(times):.1f} ms | aralık: {min(times):.1f}-{max(times):.1f} ms | temiz kontrollerde yanlış alarm: {clean_fp}")
