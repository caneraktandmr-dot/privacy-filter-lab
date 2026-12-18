import os, sys, time, json
LAB = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("HF_HOME", os.path.join(LAB, "hf-cache"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
from openmed import extract_pii, OpenMedConfig, ModelLoader

MODEL = "OpenMed/privacy-filter-multilingual-v2"
config = OpenMedConfig(device="cpu", cache_dir=os.path.join(LAB, "hf-cache"), log_level="ERROR")
loader = ModelLoader(config)
texts = {
    "TR1": ("tr", "Müşteri: Ayşe Yılmaz, e-posta ayse.yilmaz@ornek.com, telefon 0532 418 72 90."),
    "TR5": ("tr", "Kart numarası 4111 1111 1111 1111, son kullanma 12/28, CVV 742. Alıcı: Caner Aktan."),
    "TR4": ("tr", "Toplantı 18 Aralık 2026 saat 14:30. Adres: Atatürk Caddesi No: 12, Kadıköy, İstanbul."),
    "EN1": ("en", "Patient Sarah Johnson (DOB 03/15/1985), MRN 4872910, phone 415-555-0123, email sarah.johnson@example.com."),
}
t0 = time.perf_counter()
extract_pii("Hello world.", model_name=MODEL, confidence_threshold=0.5, config=config, use_smart_merging=False, lang="en", loader=loader)
print("warmup (shared loader):", round((time.perf_counter()-t0)*1000), "ms", flush=True)
for smart in (False, True):
    print("=== use_smart_merging =", smart, flush=True)
    for cid, (lang, text) in texts.items():
        t = time.perf_counter()
        res = extract_pii(text, model_name=MODEL, confidence_threshold=0.5, config=config, use_smart_merging=smart, lang=lang, loader=loader)
        dt = (time.perf_counter()-t)*1000
        print(f"[{cid}] {dt:.0f} ms -> " + " | ".join(f"{getattr(e,'label',None)}:{getattr(e,'text','')!r}({getattr(e,'confidence',0):.2f})" for e in res.entities), flush=True)
