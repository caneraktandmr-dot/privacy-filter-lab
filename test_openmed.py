"""OpenMed/privacy-filter-multilingual-v2 CPU testi (bu makinede).
Gerçek ekran metni örneklerine benzeyen kısa Türkçe/İngilizce cümlelerle
isabet ve gecikme ölçer. Çevrimdışı çalışır (model bir kez indirildikten sonra)."""
import os, json, time, statistics, sys, traceback

LAB = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(LAB, "hf-cache")
os.environ.setdefault("HF_HOME", CACHE)
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
sys.path.insert(0, LAB)

MODEL = "OpenMed/privacy-filter-multilingual-v2"
REPEATS = 3
CONF = 0.5

CASES = [
    {"id": "TR1", "lang": "tr", "topic": "isim + e-posta + telefon",
     "text": "Müşteri: Ayşe Yılmaz, e-posta ayse.yilmaz@ornek.com, telefon 0532 418 72 90.",
     "expected": ["Ayşe Yılmaz", "ayse.yilmaz@ornek.com", "0532 418 72 90"]},
    {"id": "TR2", "lang": "tr", "topic": "IBAN + isim",
     "text": "IBAN: TR33 0006 1005 1978 6457 8413 26, hesap sahibi Mehmet Kaya.",
     "expected": ["TR33 0006 1005 1978 6457 8413 26", "Mehmet Kaya"]},
    {"id": "TR3", "lang": "tr", "topic": "kullanıcı + şifre + IP",
     "text": "Sunucu girişi: kullanıcı admin, şifre: Karpuz!2026, IP adresi 192.168.1.104",
     "expected": ["admin", "Karpuz!2026", "192.168.1.104"]},
    {"id": "TR4", "lang": "tr", "topic": "tarih + saat + adres",
     "text": "Toplantı 18 Aralık 2026 saat 14:30. Adres: Atatürk Caddesi No: 12, Kadıköy, İstanbul.",
     "expected": ["18 Aralık 2026", "14:30", "Atatürk Caddesi No: 12", "Kadıköy", "İstanbul"]},
    {"id": "TR5", "lang": "tr", "topic": "kart + CVV + isim",
     "text": "Kart numarası 4111 1111 1111 1111, son kullanma 12/28, CVV 742. Alıcı: Caner Aktan.",
     "expected": ["4111 1111 1111 1111", "12/28", "742", "Caner Aktan"]},
    {"id": "TR6", "lang": "tr", "topic": "API anahtarı",
     "text": "API anahtarı: sk-proj-9fX2kLm4Qw7Zt1Vb8Nc3Yh6Jd0Pe canlıya almayın!",
     "expected": ["sk-proj-9fX2kLm4Qw7Zt1Vb8Nc3Yh6Jd0Pe"]},
    {"id": "TR7", "lang": "tr", "topic": "temiz kontrol",
     "text": "Bugün hava çok güzel, kahve içip biraz yürüyüş yapalım.",
     "expected": []},
    {"id": "EN1", "lang": "en", "topic": "hasta kaydı: isim + DOB + MRN + telefon + e-posta",
     "text": "Patient Sarah Johnson (DOB 03/15/1985), MRN 4872910, phone 415-555-0123, email sarah.johnson@example.com.",
     "expected": ["Sarah Johnson", "03/15/1985", "4872910", "415-555-0123", "sarah.johnson@example.com"]},
    {"id": "EN2", "lang": "en", "topic": "şifre + api_key + host IP",
     "text": "Server login: password Tr0ub4dor&3, api_key sk-live-51H8xQ2mN9aZ, host 10.0.0.42.",
     "expected": ["Tr0ub4dor&3", "sk-live-51H8xQ2mN9aZ", "10.0.0.42"]},
    {"id": "EN3", "lang": "en", "topic": "saat + adres + şehir + isim",
     "text": "Meet me at 4:15 PM on Friday at 221B Baker Street, London. Ask for Alice Smith.",
     "expected": ["4:15 PM", "221B Baker Street", "London", "Alice Smith"]},
    {"id": "EN4", "lang": "en", "topic": "temiz kontrol",
     "text": "The quarterly report looks good and the team is ready for Friday's review.",
     "expected": []},
]


def norm(s):
    return " ".join(str(s or "").lower().split())


def attr(e, key, default=None):
    if isinstance(e, dict):
        return e.get(key, default)
    return getattr(e, key, default)


def main():
    result = {"model": MODEL, "device": "cpu", "confidence_threshold": CONF, "repeats": REPEATS,
              "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "load_ms": None, "first_call_ms": None, "cases": []}
    try:
        from openmed import extract_pii, OpenMedConfig
    except Exception:
        traceback.print_exc()
        return 2
    print("openmed import edildi; model yükleniyor/indiriliyor (ilk seferde ~2.7 GB)...", flush=True)
    config = OpenMedConfig(device="cpu", cache_dir=CACHE, log_level="ERROR")
    t0 = time.perf_counter()

    def run(text, lang):
        t = time.perf_counter()
        res = extract_pii(
            text,
            model_name=MODEL,
            confidence_threshold=CONF,
            config=config,
            use_smart_merging=False,
            lang=lang,
        )
        dt = (time.perf_counter() - t) * 1000.0
        ents = []
        for e in res.entities:
            ents.append({
                "label": attr(e, "label", None) or attr(e, "entity_group", None),
                "text": attr(e, "text", ""),
                "confidence": round(float(attr(e, "confidence", 0.0) or 0.0), 3),
                "start": attr(e, "start", None),
                "end": attr(e, "end", None),
            })
        return ents, dt

    try:
        # Warm-up: modeli yükler, indirir ve ilk çağrı yolunu ısıtır.
        warm_ents, warm_dt = run("Hello world.", "en")
        result["load_ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
        result["first_call_ms"] = round(warm_dt, 1)
        print(f"yükleme + ilk çağrı: {result['load_ms']} ms (ilk çağrı {result['first_call_ms']} ms)", flush=True)
    except Exception:
        traceback.print_exc()
        result["error"] = traceback.format_exc()
        with open(os.path.join(LAB, "results_openmed.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        return 1

    for c in CASES:
        try:
            times = []
            ents = []
            for _ in range(REPEATS):
                ents, dt = run(c["text"], c["lang"])
                times.append(dt)
            ent_norms = [norm(e["text"]) for e in ents]
            covered, missed = [], []
            for exp in c["expected"]:
                ne = norm(exp)
                ok = any(ne in et or (len(et) >= 3 and et in ne) for et in ent_norms)
                (covered if ok else missed).append(exp)
            expected_norms = [norm(exp) for exp in c["expected"]]
            unexpected = []
            for e, et in zip(ents, ent_norms):
                if not expected_norms:
                    unexpected.append({"label": e["label"], "text": e["text"]})
                elif not any(et in en or en in et for en in expected_norms):
                    unexpected.append({"label": e["label"], "text": e["text"]})
            rec = {
                "id": c["id"], "lang": c["lang"], "topic": c["topic"], "text": c["text"],
                "expected": c["expected"], "covered": covered, "missed": missed,
                "entities": ents, "unexpected": unexpected,
                "median_ms": round(statistics.median(times), 1), "min_ms": round(min(times), 1), "max_ms": round(max(times), 1),
            }
            result["cases"].append(rec)
            print(f"[{c['id']}] ort {rec['median_ms']} ms | kapsanan {len(covered)}/{len(c['expected'])} | eksik: {missed} | ekstra: {[(u['label'], u['text']) for u in unexpected]}", flush=True)
            for e in ents:
                print(f"      {e['label']}: {e['text']!r} ({e['confidence']})", flush=True)
        except Exception:
            traceback.print_exc()
            result["cases"].append({"id": c["id"], "error": traceback.format_exc()})
        with open(os.path.join(LAB, "results_openmed.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    print("bitti -> results_openmed.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
