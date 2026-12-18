# privacy-filter-lab

Ekran paylaşımındaki hassas metni yakalamak için iki açık PII modelinin bu bilgisayarda (Intel i5-14500, 15,7 GB RAM, CPU) yapılmış kısa karşılaştırma testi.

- **Ayrıntılı rapor:** [RAPOR.md](RAPOR.md)
- **Modeller:** `openai/privacy-filter` (resmi `opf` PyTorch, CPU, Viterbi) ve `OpenMed/privacy-filter-multilingual-v2` (OpenMed 4.1.0, CPU)
- **Özet:** OpenAI Privacy Filter 28/31 beklenen öğeyi yakaladı, medyan 1,53 sn; OpenMed v2 26/31, medyan 2,39 sn ve aralıkları parçalı. Ayrıntı ve uyarılar raporda.

## Yeniden çalıştırma (isteğe bağlı)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -U "openmed[hf]"
.\.venv\Scripts\python.exe -m pip install -e .\openai-privacy-filter   # git clone https://github.com/openai/privacy-filter.git
$env:HF_HOME = "$PWD\hf-cache"
.\.venv\Scripts\python.exe .\test_opf.py
.\.venv\Scripts\python.exe .\test_openmed.py
.\.venv\Scripts\python.exe .\summarize_results.py
```

Modeller ilk çalıştırmada indirilir: OpenMed v2 yaklaşık 2,7 GB, resmi OpenAI Privacy Filter checkpoint'i yaklaşık 2,46 GB indirme / 2,8 GB disk. `.venv`, `hf-cache` ve model checkpoint'leri bu repoya dahil değildir.

> Yalnızca metin testidir; OCR veya gerçek ekran kaydı denenmedi. Modeller yanılabilir; kritik kullanımda kural katmanı ve insan kontrolü gerekir.
