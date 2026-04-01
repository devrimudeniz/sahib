# Sahibinden.com Gelişmiş Scraper

Windows üzerinde çalıştırılabilen, manuel giriş ile cookie kaydedebilen ve birden fazla araç taraması yapabilen gelişmiş sahibinden.com scraper.

## Özellikler

- ✅ **Manuel Giriş Desteği**: Tarayıcı açılır, manuel olarak sahibinden.com'a giriş yaparsınız, cookies otomatik kaydedilir
- ✅ **Çoklu Tarama**: Birden fazla araç/ilan aramasını aynı anda yapılandırabilirsiniz
- ✅ **Cookie Yönetimi**: Giriş yaptıktan sonra cookie'ler kaydedilir, sonraki taramalarda tekrar giriş gerekmez
- ✅ **Gelişmiş Filtreleme**: Yıl, motor hacmi, vites, fiyat aralığı gibi filtreler
- ✅ **SQLite Veritabanı**: Tüm ilanlar veritabanına kaydedilir, tekrarlayan ilanlar atlanır
- ✅ **JSON Export**: İlanları JSON formatında dışa aktarabilirsiniz
- ✅ **Detaylı Loglama**: İşlemleri takip edebileceğiniz detaylı log sistemi
- ✅ **Sayfa Sınırı Kontrolü**: Her arama için maksimum sayfa sayısı belirlenebilir

## Kurulum

### 1. Python Gereksinimleri

Python 3.8 veya üzeri sürüm yüklü olmalıdır.

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 3. Ayarları Yapılandırın

`.env.example` dosyasını `.env` olarak kopyalayın ve düzenleyin:

```bash
copy .env.example .env
```

## Kullanım

### İlk Çalıştırma - Cookie Kaydetme

1. Programı çalıştırın:
```bash
python main.py
```

2. Tarayıcı açılacak ve sahibinden.com'a yönlendirilecek
3. Manuel olarak siteye giriş yapın (e-posta/şifre)
4. Giriş yaptıktan sonra terminal'e `giris tamam` yazıp Enter'a basın
5. Cookie'ler otomatik olarak kaydedilecek

### Araç Taraması Yapılandırma

`config/searches.json` dosyasını düzenleyerek taramak istediğiniz araçları ekleyin:

```json
{
  "searches": [
    {
      "name": "Clio 2016-2018",
      "query": "Renault Clio",
      "filters": {
        "year_min": "2016",
        "year_max": "2018",
        "engine": "1.5",
        "transmission": "Manuel"
      },
      "max_pages": 10
    },
    {
      "name": "Focus Dizel Otomatik",
      "query": "Ford Focus",
      "filters": {
        "year_min": "2015",
        "year_max": "2020",
        "engine": "1.6",
        "transmission": "Otomatik"
      },
      "max_pages": 5
    }
  ]
}
```

### Taramayı Başlatma

Tüm yapılandırmış aramaları çalıştırmak için:

```bash
python main.py --scan
```

Belirli bir arama yapmak için:

```bash
python main.py --search "Renault Clio" --year-min 2016 --year-max 2018
```

## Çıktı Dosyaları

- `data/sahibinden.db`: SQLite veritabanı
- `data/cookies.json`: Kaydedilmiş cookie'ler
- `data/export_YYYYMMDD_HHMMSS.json`: JSON export dosyası
- `logs/scraper.log`: Detaylı log dosyası

## Önemli Notlar

⚠️ **İlk çalıştırmada** mutlaka manuel giriş yapmanız gerekmektedir  
⚠️ Cookie'ler 7 gün geçerlidir, sonrasında tekrar giriş yapmanız gerekebilir  
⚠️ Çok hızlı tarama yapmamanız önerilir (site politikaları gereği)  

## Örnek Kullanım Senaryoları

### Senaryo 1: Tek Araç Modeli Tarama
```bash
python main.py --search "Honda Civic" --year-min 2018 --year-max 2022 --transmission "Otomatik"
```

### Senaryo 2: Tüm Yapılandırmış Aramaları Çalıştırma
```bash
python main.py --scan
```

### Senaryo 3: JSON Export
```bash
python main.py --export
```

## Sorun Giderme

### Cookie Bulunamadı Hatası
- `data/cookies.json` dosyasının varlığını kontrol edin
- İlk çalıştırmada manuel giriş yaptığınızdan emin olun

### Tarama Sonucu Bulunamadı
- Filtrelerinizi genişletin
- Arama teriminizi kontrol edin

## Lisans

MIT License

## Katkıda Bulunma

Issue açarak veya PR göndererek katkıda bulunabilirsiniz.
