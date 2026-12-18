# Privacy Filter CPU Karşılaştırma Raporu

**Tarih:** 17-18 Aralık 2026  
**Amaç:** Ekran paylaşımındaki hassas metinleri (isim, e-posta, telefon, IBAN, kart, şifre, API anahtarı, adres, tarih vb.) yakalamak için açık lisanslı iki metin modelini bu bilgisayarda CPU üzerinde karşılaştırmak.  
**Sonuç özeti:** Bu makinede ve bu test setinde **resmi OpenAI Privacy Filter (`openai/privacy-filter`, `opf` PyTorch, CPU, Viterbi)** daha isabetli, daha temiz aralıklar üretiyor ve daha hızlı. OpenMed çok dilli v2, daha ince bir etiket şeması sunsa da bu kurulumda aralıkları kelime parçalarına bölüyor ve yavaş kalıyor.

## Donanım ve ortam

| Bileşen | Değer |
|---|---|
| İşlemci | Intel Core i5-14500 (14 çekirdek / 20 iş parçacığı) |
| RAM | 15,7 GB |
| Ekran kartı | Intel UHD Graphics 770 (CUDA yok, CPU çıkarımı) |
| İşletim sistemi | Windows, Python 3.12.10 |
| Sanal ortam | `privacy-filter-lab/.venv` |
| Paketler | `torch 2.16.0+cpu`, `transformers 5.27.1`, `openmed 4.1.0`, `opf 0.1.0` (GitHub `openai/privacy-filter`), `numpy 2.5.5` |

**İndirilen model boyutları:** OpenMed v2 `model.safetensors` 2.669,5 MB (toplam depo 2.696 MB). OpenAI Privacy Filter checkpoint'i indirme 2,46 GB, açılmış hali 2,80 GB (`C:\Users\User\.opf\privacy_filter`). Bu klasörler ve `.venv` repoya dahil edilmedi.

> **Kapsam notu:** İlk planda OpenAI modelinin q4 ONNX sürümü de denenecekti; bunun yerine resmi `opf` paketinin PyTorch CPU + Viterbi yolu test edildi. ONNX q4 bu raporda **ölçülmedi**. Modeller yalnızca metin üzerinde test edildi; OCR ve gerçek ekran karesi işlem hattı denenmedi. Sonuçlar 11 kısa cümlelik küçük bir set olduğu için üretim doğruluğu iddiası değildir.

## Yöntem

- **Veri:** 7 Türkçe + 4 İngilizce kısa cümle; 2 tanesi temiz kontrol (hassas veri yok). Toplam 31 beklenen hassas öğe: isim, e-posta, telefon, IBAN, kart numarası, son kullanma tarihi, CVV, şifre, API anahtarı, IP, adres parçaları, tarih, saat, MRN vb.
- **Çalıştırma:** `test_openmed.py` OpenMed'in belgelenmiş `extract_pii(..., use_smart_merging=False, lang=tr|en)` çağrısını; `test_opf.py` resmi `OPF(device="cpu", output_mode="typed", decode_mode="viterbi")` çağrısını kullanır.
- **Ölçüt:** Bir beklenen metnin boşluk dışındaki **tüm karakterleri** modelin döndürdüğü aralıklarla kapsanıyorsa "yakalandı" sayılır (`summarize_results.py`). Parçalı ama uçtan uca kapsayan aralıklar da yakalanmış sayılır; buna karşın parçalılık ayrıca "alan sayısı" sütununda görülür.
- **Gecikme:** OpenMed ilk çalıştırmada her çağrı için 3 tekrar (medyan); `opf` için 2 tekrar (medyan). İlk çağrı/indirme süreleri medyana dahil değildir. OpenMed ayrıca paylaşımlı `ModelLoader` ile ayrı bir testte (`probe_openmed.py`, 4 cümle × 2 mod) ölçüldü.

## Sonuçlar

| Durum | OpenMed v2 (CPU) | OpenAI Privacy Filter / opf (CPU) |
|---|---|---|
| Yakalanan beklenen öğe | **26 / 31** | **28 / 31** |
| Medyan gecikme (kısa cümle) | 2.390,6 ms | **1.526,6 ms** |
| Gecikme aralığı | 2.191,9 - 3.448,2 ms | **670,8 - 1.800,9 ms** |
| Temiz kontrollerde yanlış alarm | 0 | 0 |
| İlk çağrı (indirme + yükleme dahil) | 171,3 sn (2,7 GB indirme + yükleme) | 167,8 sn (2,46 GB indirme + yükleme; ilk çağrı 6,95 sn) |
| Aralık kalitesi | Kelime parçalarına bölünmüş (ör. `Ay` + `şe`, `Y` + `ılmaz`) | Bütün aralıklar (ör. `Ayşe Yılmaz`, `sk-proj-…` tek parça) |

### Örnek bazında

| Örnek | Konu | OpenMed v2 | OpenAI opf | Not |
|---|---|---|---|---|
| TR1 | isim + e-posta + telefon | 3/3 · 2.395 ms · 8 alan | 3/3 · 1.605 ms · 3 alan | OpenMed parçalı: `FIRSTNAME: Ay`, `FIRSTNAME: şe`, `LASTNAME: Y`, `LASTNAME: ılmaz` |
| TR2 | IBAN + isim | 2/2 · 2.322 ms | 2/2 · 1.194 ms | OpenMed IBAN'ı parçalıyor; opf `account_number` olarak tek parça |
| TR3 | kullanıcı + şifre + IP | 2/3 · 2.321 ms | 2/3 · 1.230 ms | `admin` ikisinde de yok. opf'ta yanlış pozitif: `Sunucu girişi` → `private_person` |
| TR4 | tarih + saat + adres | 6/6 · 2.873 ms · 10 alan | 5/6 · 1.527 ms · 2 alan | `14:30` ikisinde de yok; opf adresi tek `private_address` olarak yakalıyor |
| TR5 | kart + son kullanma + CVV + isim | 2/4 · 3.448 ms | 4/4 · 1.560 ms | OpenMed `12/28` ve `Caner Aktan`ı kaçırdı (`an` parçası 0.51); opf `CVV 742`yi `private_address` olarak etiketledi ama maskeliyor |
| TR6 | API anahtarı | 0/1 · 2.904 ms | 1/1 · 1.801 ms | OpenMed anahtarı `sk`, `j-` ve `BITCOINADDRESS` parçalarına böldü; opf `secret` olarak tek parça yakaladı |
| TR7 | temiz kontrol (TR) | 0/0 · 2.375 ms · 0 alan | 0/0 · 772 ms · 0 alan | Yanlış alarm yok |
| EN1 | hasta kaydı | 4/5 · 2.492 ms | 5/5 · 1.682 ms | OpenMed `MRN 4872910`u kaçırdı; opf `account_number` olarak aldı |
| EN2 | şifre + api_key + host IP | 3/3 · 2.391 ms | 3/3 · 1.781 ms | OpenMed parçalı (`Tr0ub4dor&` + `3`); opf tek parça `secret` |
| EN3 | saat + adres + isim | 4/4 · 2.192 ms | 3/4 · 1.028 ms | opf `4:15 PM` saatini kaçırdı; adres ve isim tam |
| EN4 | temiz kontrol (EN) | 0/0 · 2.238 ms · 0 alan | 0/0 · 671 ms · 0 alan | Yanlış alarm yok |

### OpenMed paylaşımlı yükleyici gözlemi

`probe_openmed.py` ile model bir kez `ModelLoader` içine yüklenip aynı yükleyici tekrar kullanıldığında ısınma **36,1 sn**, sonraki dört kısa cümle çağrısı **4.603-4.922 ms** (smart merging kapalı) ve **4.527-4.783 ms** (açık) sürdü. Smart merging açık/kapalı aralıklar birebir aynı kaldı (parçalılık sürdü). Yani ilk çalıştırmadaki "her çağrıda yeniden yükleme" durumu ortadan kalksa bile bu kurulumda çağrı süresi 4,5 saniyenin altına inmedi; nedeni (bellek/ısı yönetimi ya da paket sürümü etkileşimi) ayrıca araştırılmadı. Ham çıktı: `probe_out.txt`.

## Yorum ve öneri

1. **Birincil öneri: resmi OpenAI Privacy Filter (`opf`, CPU).** Bu makinede kısa cümle başına ~0,7-1,8 sn ile çalıştı; aralıkları bütün verdiği için bulanıklaştırma kutusu çizmek kolay. Türkçe örneklerde isim, e-posta, telefon, IBAN, adres ve API anahtarını yakaladı; `secret` etiketi API anahtarı ve parolayı tek parça kapsadı. İngilizce ağırlıklı eğitilmiş olsa da bu küçük Türkçe sette OpenMed'den daha iyi sonuç verdi.
2. **OpenMed çok dilli v2 şimdilik ikinci sırada.** 54 ince etiket ve 16 dil kapsaması teoride cazip; ancak bu ortamda (OpenMed 4.1.0 + transformers 5.27.1) çıktılar kelime parçalarına bölünüyor, aynı parçaları birleştirmek için ek katman gerekiyor ve çağrılar daha yavaş. Daha yeni ONNX dönüşümü veya farklı sürümlerle tekrar denenebilir.
3. **İkisinin de kaçırdığı yapılar için kural katmanı şart:** `14:30` gibi yalın saatler ve `admin` gibi kullanıcı adları yakalanmadı. Saat, kullanıcı adı, TC kimlik no, IBAN, kart (Luhn), API anahtarı kalıpları için regex ön filtreleri eklenmeli; yanlış pozitif `Sunucu girişi` örneğinde olduğu gibi insan onayı veya satır bazlı maskeleme düşünülmeli.
4. **Ekran paylaşımı için mimari:** OCR (Tesseract/RapidOCR) → satır kutuları + metin → Privacy Filter → hassas aralıklara denk gelen kutuları bulanıklaştır. Bu hız 30 fps gerçek zamanlı değil; birkaç saniyede bir tarama, yalnızca değişen bölgeleri işleme veya GPU/ONNX hızlandırması gerekir.
5. **Sonraki adımlar:** (a) resmi `opf` için ONNX q4/fp32 CPU ölçümü, (b) OpenMed'in ONNX dışa aktarımıyla karşılaştırma, (c) gerçek ekran görüntüleriyle OCR + maskeleme prototipi ve uçtan uca gecikme ölçümü.

## Kaynaklar

- [OpenAI Privacy Filter (Hugging Face)](https://huggingface.co/openai/privacy-filter) · [GitHub](https://github.com/openai/privacy-filter) (Apache 2.0)
- [OpenMed/privacy-filter-multilingual-v2](https://huggingface.co/OpenMed/privacy-filter-multilingual-v2) (Apache 2.0)
- Önceki araştırma notu: [OpenAI Privacy Filter ONNX CPU notları](https://www.issoh.co.jp/tech/details/11905/)

## Dosyalar

- `test_openmed.py` · `test_opf.py` · `probe_openmed.py` · `summarize_results.py`
- `results_openmed.json` · `results_opf.json` · `probe_out.txt`
- Çalıştırma: `python test_opf.py`, `python test_openmed.py`, `python summarize_results.py` (sanal ortam ve model önbelleği bu repoda yoktur; ilk çalıştırmada modeller indirilir).
