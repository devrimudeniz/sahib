"""
Sahibinden.com Gelişmiş Scraper - Ana Program
Windows üzerinde çalıştırılabilir, manuel giriş ve çoklu tarama desteği
"""
import asyncio
import argparse
import logging
import json
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from colorama import init, Fore, Style

# Renkli output için
init(autoreset=True)

# .env dosyasını yükle
load_dotenv()

# Logger ayarla
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scraper.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Local imports
from utils.scraper import SahibindenScraper
from utils.database import DatabaseHandler


def print_banner():
    """Program başlangıç banner'ı"""
    print(Fore.CYAN + Style.BRIGHT + r"""
    ╔═══════════════════════════════════════════════════════════╗
    ║         SAHIBINDEN.COM GELIŞMIŞ SCRAPER v2.0              ║
    ║                                                           ║
    ║  - Manuel Giriş Desteği                                   ║
    ║  - Çoklu Tarama                                           ║
    ║  - Cookie Yönetimi                                        ║
    ║  - SQLite Veritabanı                                      ║
    ╚═══════════════════════════════════════════════════════════╝
    """ + Style.RESET_ALL)


async def login_mode(cookie_file: str):
    """
    Manuel giriş modu - Cookie kaydetme
    
    Args:
        cookie_file: Cookie dosya yolu
    """
    print(Fore.YELLOW + "\n🔐 MANUEL GİRİŞ MODU" + Style.RESET_ALL)
    print("=" * 60)
    
    scraper = SahibindenScraper(cookie_file=cookie_file)
    
    try:
        await scraper.login_and_save_cookies()
        print(Fore.GREEN + "✅ Giriş işlemi tamamlandı!" + Style.RESET_ALL)
    except Exception as e:
        logger.error(f"Giriş hatası: {e}")
        print(Fore.RED + f"❌ Hata: {e}" + Style.RESET_ALL)
    finally:
        await scraper.close()


async def single_search(query: str, filters: dict, max_pages: int, 
                       db: DatabaseHandler, scraper: SahibindenScraper):
    """
    Tek arama yap
    
    Args:
        query: Arama terimi
        filters: Filtreler
        max_pages: Maksimum sayfa
        db: Veritabanı handler
        scraper: Scraper instance
    """
    search_name = f"{query}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    print(Fore.YELLOW + f"\n🔍 ARAMA BAŞLATILIYOR: {query}" + Style.RESET_ALL)
    if filters:
        print(Fore.CYAN + f"   Filtreler: {json.dumps(filters, ensure_ascii=False)}" + Style.RESET_ALL)
    print(Fore.CYAN + f"   Maksimum Sayfa: {max_pages}" + Style.RESET_ALL)
    print("-" * 60)
    
    try:
        listings = await scraper.search_listings(
            query=query,
            filters=filters,
            max_pages=max_pages,
            search_name=search_name
        )
        
        # Veritabanına kaydet
        if listings:
            added_count = db.add_listings_batch(listings)
            
            # Arama bilgisini güncelle
            db.update_search(
                name=search_name,
                query=query,
                filters=filters,
                max_pages=max_pages,
                results_count=len(listings)
            )
            
            print(Fore.GREEN + f"\n✅ TAMAMLANDI: {len(listings)} ilan bulundu, {added_count} yeni kayıt eklendi" + Style.RESET_ALL)
            
            # İlk birkaç ilanı göster
            print(Fore.CYAN + "\n📋 ÖRNEK İLANLAR:" + Style.RESET_ALL)
            for i, listing in enumerate(listings[:3], 1):
                print(f"   {i}. {listing['title']} - {listing['price']} TL ({listing['location']})")
        else:
            print(Fore.YELLOW + "⚠️  Hiçbir ilan bulunamadı" + Style.RESET_ALL)
        
        return len(listings)
        
    except Exception as e:
        logger.error(f"Arama hatası: {e}", exc_info=True)
        print(Fore.RED + f"❌ Hata: {e}" + Style.RESET_ALL)
        return 0


async def multi_search(config_file: str, db: DatabaseHandler, scraper: SahibindenScraper):
    """
    Çoklu arama yap (config dosyasından)
    
    Args:
        config_file: Config dosya yolu
        db: Veritabanı handler
        scraper: Scraper instance
    """
    print(Fore.YELLOW + "\n📊 ÇOKLU ARAMA MODU" + Style.RESET_ALL)
    print("=" * 60)
    
    # Config dosyasını yükle
    if not Path(config_file).exists():
        print(Fore.RED + f"❌ Config dosyası bulunamadı: {config_file}" + Style.RESET_ALL)
        print(Fore.YELLOW + "💡 İpucu: config/searches.json.example dosyasını kopyalayın" + Style.RESET_ALL)
        return 0
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    searches = config.get('searches', [])
    
    if not searches:
        print(Fore.RED + "❌ Config dosyasında arama bulunamadı" + Style.RESET_ALL)
        return 0
    
    print(Fore.CYAN + f"📋 Toplam {len(searches)} arama yapılacak\n" + Style.RESET_ALL)
    
    total_listings = 0
    
    for i, search_config in enumerate(searches, 1):
        print(Fore.MAGENTA + f"\n[{i}/{len(searches)}] ARAMA: {search_config.get('name', 'Ad Yok')}" + Style.RESET_ALL)
        
        query = search_config.get('query', '')
        filters = search_config.get('filters', {})
        max_pages = search_config.get('max_pages', 10)
        
        if not query:
            print(Fore.RED + "   ⚠️  Arama terimi belirtilmemiş, atlanıyor..." + Style.RESET_ALL)
            continue
        
        count = await single_search(query, filters, max_pages, db, scraper)
        total_listings += count
        
        # Aramalar arası bekleme
        if i < len(searches):
            print(Fore.CYAN + "\n⏳ Sonraki arama için 5 saniye bekleniyor..." + Style.RESET_ALL)
            await asyncio.sleep(5)
    
    print(Fore.GREEN + f"\n🎉 TÜM ARAMALAR TAMAMLANDI: Toplam {total_listings} ilan" + Style.RESET_ALL)
    return total_listings


def export_data(db: DatabaseHandler, output_file: str = None):
    """
    Verileri JSON'a export et
    
    Args:
        db: Veritabanı handler
        output_file: Çıktı dosya adı
    """
    print(Fore.YELLOW + "\n📤 VERİLER EXPORT EDİLİYOR" + Style.RESET_ALL)
    print("=" * 60)
    
    if not output_file:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_file = f"data/export_{timestamp}.json"
    
    success = db.export_to_json(output_file)
    
    if success:
        print(Fore.GREEN + f"✅ Export başarılı: {output_file}" + Style.RESET_ALL)
    else:
        print(Fore.RED + "❌ Export başarısız" + Style.RESET_ALL)


def show_statistics(db: DatabaseHandler):
    """
    İstatistikleri göster
    
    Args:
        db: Veritabanı handler
    """
    print(Fore.YELLOW + "\n📈 İSTATİSTİKLER" + Style.RESET_ALL)
    print("=" * 60)
    
    stats = db.get_statistics()
    
    if stats:
        print(Fore.CYAN + f"Toplam İlan: {stats.get('total_listings', 0)}" + Style.RESET_ALL)
        
        listings_by_search = stats.get('listings_by_search', {})
        if listings_by_search:
            print(Fore.CYAN + "\nAramalara Göre Dağılım:" + Style.RESET_ALL)
            for name, count in listings_by_search.items():
                print(f"   • {name}: {count}")
        
        recent_searches = stats.get('recent_searches', [])
        if recent_searches:
            print(Fore.CYAN + "\nSon Aramalar:" + Style.RESET_ALL)
            for search in recent_searches[:5]:
                last_run = search.get('last_run', 'N/A')
                count = search.get('results_count', 0)
                print(f"   • {search.get('name', 'N/A')} - {count} sonuç ({last_run})")
    else:
        print(Fore.YELLOW + "Henüz veri yok" + Style.RESET_ALL)


async def main():
    """Ana program"""
    parser = argparse.ArgumentParser(
        description='Sahibinden.com Gelişmiş Scraper',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Örnek Kullanımlar:
  python main.py --login                    Manuel giriş yap ve cookie kaydet
  python main.py --search "Renault Clio"    Tek arama yap
  python main.py --scan                     Tüm yapılandırmış aramaları çalıştır
  python main.py --export                   Verileri JSON'a export et
  python main.py --stats                    İstatistikleri göster
        """
    )
    
    # Modlar
    parser.add_argument('--login', action='store_true',
                       help='Manuel giriş modu - Cookie kaydet')
    parser.add_argument('--search', type=str, metavar='QUERY',
                       help='Tekil arama yap')
    parser.add_argument('--scan', action='store_true',
                       help='Çoklu arama modu (config/searches.json)')
    parser.add_argument('--export', action='store_true',
                       help='Verileri JSON dosyasına export et')
    parser.add_argument('--stats', action='store_true',
                       help='İstatistikleri göster')
    
    # Parametreler
    parser.add_argument('--year-min', type=str, help='Minimum yıl')
    parser.add_argument('--year-max', type=str, help='Maksimum yıl')
    parser.add_argument('--engine', type=str, help='Motor hacmi (örn: 1.5)')
    parser.add_argument('--transmission', type=str, choices=['Manuel', 'Otomatik'],
                       help='Vites tipi')
    parser.add_argument('--max-pages', type=int, default=10,
                       help='Maksimum sayfa sayısı (default: 10)')
    parser.add_argument('--config', type=str, default='config/searches.json',
                       help='Config dosya yolu (default: config/searches.json)')
    parser.add_argument('--output', type=str,
                       help='Export çıktı dosya adı')
    parser.add_argument('--cookie-file', type=str, default='data/cookies.json',
                       help='Cookie dosya yolu (default: data/cookies.json)')
    parser.add_argument('--db-path', type=str, default='data/sahibinden.db',
                       help='Veritabanı dosya yolu (default: data/sahibinden.db)')
    
    args = parser.parse_args()
    
    # Banner göster
    print_banner()
    
    # En az bir argüman gerekli
    if not any([args.login, args.search, args.scan, args.export, args.stats]):
        parser.print_help()
        print(Fore.RED + "\n❌ Lütfen bir mod seçin (--login, --search, --scan, --export, veya --stats)" + Style.RESET_ALL)
        sys.exit(1)
    
    # Database handler oluştur
    db = DatabaseHandler(db_path=args.db_path)
    
    # Scraper oluştur
    scraper = SahibindenScraper(cookie_file=args.cookie_file)
    
    try:
        # Login modu
        if args.login:
            await login_mode(args.cookie_file)
        
        # Tek arama
        elif args.search:
            # Filtreleri topla
            filters = {}
            if args.year_min:
                filters['year_min'] = args.year_min
            if args.year_max:
                filters['year_max'] = args.year_max
            if args.engine:
                filters['engine'] = args.engine
            if args.transmission:
                filters['transmission'] = args.transmission
            
            await single_search(
                query=args.search,
                filters=filters,
                max_pages=args.max_pages,
                db=db,
                scraper=scraper
            )
        
        # Çoklu arama
        elif args.scan:
            await multi_search(args.config, db, scraper)
        
        # Export
        if args.export:
            export_data(db, args.output)
        
        # İstatistikler
        if args.stats:
            show_statistics(db)
    
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n\n⚠️  Kullanıcı tarafından iptal edildi" + Style.RESET_ALL)
    except Exception as e:
        logger.error(f"Program hatası: {e}", exc_info=True)
        print(Fore.RED + f"\n❌ Beklenmeyen hata: {e}" + Style.RESET_ALL)
    finally:
        await scraper.close()
        db.close()
        print(Fore.CYAN + "\n👋 Program sonlandırıldı" + Style.RESET_ALL)


if __name__ == '__main__':
    asyncio.run(main())
