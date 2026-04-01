"""
Sahibinden.com Scraper Module
Gelişmiş tarama ve veri çekme fonksiyonları
"""
import asyncio
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
import nodriver as uc

logger = logging.getLogger(__name__)


class SahibindenScraper:
    """Sahibinden.com scraper sınıfı"""
    
    def __init__(self, cookie_file: str = "data/cookies.json"):
        """
        Args:
            cookie_file: Cookie dosyası yolu
        """
        self.cookie_file = cookie_file
        self.driver = None
        self.tab = None
        self._ensure_directory()
    
    def _ensure_directory(self):
        """Cookie dizinini oluştur"""
        cookie_dir = Path(self.cookie_file).parent
        cookie_dir.mkdir(parents=True, exist_ok=True)
    
    async def start_browser(self, headless: bool = False) -> uc.Browser:
        """
        Tarayıcıyı başlat
        
        Args:
            headless: Gizli modda çalıştırma
            
        Returns:
            Browser instance
        """
        try:
            # Cookie varsa yükle
            cookies = self._load_cookies()
            
            if headless:
                self.driver = await uc.start(headless=headless)
            else:
                self.driver = await uc.start()
            
            logger.info("Tarayıcı başlatıldı")
            return self.driver
            
        except Exception as e:
            logger.error(f"Tarayıcı başlatma hatası: {e}")
            raise
    
    async def login_and_save_cookies(self):
        """
        Manuel giriş için tarayıcı aç ve cookie'leri kaydet
        """
        if not self.driver:
            await self.start_browser(headless=False)
        
        self.tab = await self.driver.get('https://www.sahibinden.com')
        await self.tab.sleep(3)
        
        print("\n" + "="*60)
        print("SAHIBINDEN.COM GİRİŞ EKRANI AÇILDI")
        print("="*60)
        print("\nLütfen tarayıcıda sahibinden.com'a giriş yapın:")
        print("1. Sağ üstteki 'Giriş Yap' butonuna tıklayın")
        print("2. E-posta ve şifrenizi girin")
        print("3. Giriş yaptıktan sonra bu terminal'e 'giris tamam' yazıp Enter'a basın\n")
        
        # Kullanıcı girişini bekle
        while True:
            user_input = input("Durum: ").strip().lower()
            if 'giris tamam' in user_input or 'tamam' in user_input:
                break
        
        # Cookie'leri kaydet
        await self._save_cookies()
        print("\n✅ Cookie'ler başarıyla kaydedildi!")
        print(f"📁 Dosya: {self.cookie_file}\n")
        
        await self.tab.close()
    
    async def _save_cookies(self):
        """Cookie'leri dosyaya kaydet"""
        try:
            if not self.tab:
                return
            
            # Tüm cookie'leri al
            cookies = await self.tab.cookies.get_all()
            
            # JSON formatında kaydet
            cookie_data = {
                'saved_at': datetime.now().isoformat(),
                'url': 'https://www.sahibinden.com',
                'cookies': cookies
            }
            
            with open(self.cookie_file, 'w', encoding='utf-8') as f:
                json.dump(cookie_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Cookie'ler kaydedildi: {len(cookies)} adet")
            
        except Exception as e:
            logger.error(f"Cookie kaydetme hatası: {e}")
    
    def _load_cookies(self) -> Optional[Dict]:
        """Cookie'leri dosyadan yükle"""
        try:
            if not Path(self.cookie_file).exists():
                logger.warning("Cookie dosyası bulunamadı")
                return None
            
            with open(self.cookie_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Cookie'ler yüklendi: {len(data.get('cookies', []))} adet")
            return data
            
        except Exception as e:
            logger.error(f"Cookie yükleme hatası: {e}")
            return None
    
    async def apply_cookies(self):
        """Kaydedilmiş cookie'leri uygula"""
        try:
            cookie_data = self._load_cookies()
            
            if not cookie_data or 'cookies' not in cookie_data:
                logger.warning("Uygulanacak cookie bulunamadı")
                return False
            
            if not self.tab:
                return False
            
            # Cookie'leri uygula
            for cookie in cookie_data['cookies']:
                try:
                    await self.tab.cookies.set(**cookie)
                except Exception as e:
                    logger.debug(f"Cookie uygulama hatası: {e}")
                    continue
            
            logger.info("Cookie'ler uygulandı")
            return True
            
        except Exception as e:
            logger.error(f"Cookie uygulama hatası: {e}")
            return False
    
    async def search_listings(self, query: str, filters: Dict[str, Any] = None,
                            max_pages: int = 10, search_name: str = "") -> List[Dict]:
        """
        İlan ara ve verileri çek
        
        Args:
            query: Arama terimi
            filters: Filtreler (year_min, year_max, engine, transmission, etc.)
            max_pages: Maksimum sayfa sayısı
            search_name: Arama adı (log için)
            
        Returns:
            List[Dict]: İlan listesi
        """
        all_listings = []
        filters = filters or {}
        
        if not self.driver:
            await self.start_browser(headless=False)
        
        if not self.tab:
            self.tab = await self.driver.get('https://www.sahibinden.com')
            await self.tab.sleep(2)
        
        try:
            # Cookie'leri uygula
            await self.apply_cookies()
            await self.tab.sleep(2)
            
            # Ana sayfaya git
            await self.tab.get('https://www.sahibinden.com')
            await self.tab.sleep(3)
            
            # Cookie kabul et
            await self._accept_cookies()
            
            # Arama yap
            await self._perform_search(query)
            await self.tab.sleep(3)
            
            # Filtreleri uygula
            if filters:
                await self._apply_filters(filters)
                await self.tab.sleep(3)
            
            # İlanları çek
            page = 1
            while page <= max_pages:
                logger.info(f"{search_name} - Sayfa {page}/{max_pages} taranıyor...")
                
                listings = await self._extract_listings(page, search_name)
                
                if not listings:
                    logger.warning(f"Sayfa {page}: İlan bulunamadı")
                    break
                
                all_listings.extend(listings)
                logger.info(f"Sayfa {page}: {len(listings)} ilan bulundu (Toplam: {len(all_listings)})")
                
                # Sonraki sayfaya geç
                if page < max_pages:
                    has_next = await self._go_to_next_page()
                    if not has_next:
                        logger.info("Son sayfaya ulaşıldı")
                        break
                    await self.tab.sleep(2)
                
                page += 1
            
            logger.info(f"Tarama tamamlandı: {len(all_listings)} ilan bulundu")
            return all_listings
            
        except Exception as e:
            logger.error(f"Arama hatası: {e}", exc_info=True)
            return all_listings
    
    async def _accept_cookies(self):
        """Cookie kabul butonuna tıkla"""
        try:
            accept_btn = await self.tab.find('Tüm Çerezleri Kabul Et', best_match=True)
            if accept_btn:
                await accept_btn.click()
                await self.tab.sleep(1)
                logger.debug("Cookie'ler kabul edildi")
        except Exception as e:
            logger.debug(f"Cookie kabul hatası: {e}")
    
    async def _perform_search(self, query: str):
        """Arama kutusuna query gir ve ara"""
        try:
            search_box = await self.tab.select('#searchText')
            if search_box:
                await search_box.send_keys(query)
                await self.tab.sleep(2)
                
                search_button = await self.tab.select('button[type="submit"][value="Ara"]')
                if search_button:
                    await search_button.click()
                    await self.tab.sleep(3)
                
                # İlk öneriye tıkla
                first_suggestion = await self.tab.select('li.first-child.ui-menu-item a')
                if first_suggestion:
                    await first_suggestion.click()
                    await self.tab.sleep(3)
                
                # Kategori seç (vasita)
                category = await self.tab.select('#searchCategoryContainer div div ul li:first-child a')
                if category:
                    await category.click()
                    await self.tab.sleep(3)
                
                logger.info(f"Arama yapıldı: {query}")
                
        except Exception as e:
            logger.error(f"Arama yapma hatası: {e}")
    
    async def _apply_filters(self, filters: Dict[str, Any]):
        """Filtreleri uygula"""
        try:
            # Yıl filtresi
            if 'year_min' in filters:
                year_min_input = await self.tab.select('input[name="a5_min"]')
                if year_min_input:
                    await year_min_input.send_keys(str(filters['year_min']))
                    await self.tab.sleep(1)
            
            if 'year_max' in filters:
                year_max_input = await self.tab.select('input[name="a5_max"]')
                if year_max_input:
                    await year_max_input.send_keys(str(filters['year_max']))
                    await self.tab.sleep(1)
            
            # Motor hacmi
            if 'engine' in filters:
                engine = str(filters['engine']).replace(" ", "")
                motor_selector = self._get_motor_selector(engine)
                if motor_selector:
                    motor_checkbox = await self.tab.select(motor_selector)
                    if motor_checkbox:
                        await motor_checkbox.click()
                        await self.tab.sleep(1)
            
            # Vites tipi
            if 'transmission' in filters:
                transmission = str(filters['transmission']).lower()
                if transmission == 'manuel':
                    selector = 'a[data-value="32467"].js-attribute.facetedCheckbox'
                elif transmission == 'otomatik':
                    selector = 'a[data-value="32466"].js-attribute.facetedCheckbox'
                else:
                    selector = None
                
                if selector:
                    checkbox = await self.tab.select(selector)
                    if checkbox:
                        await checkbox.click()
                        await self.tab.sleep(1)
            
            # Filtreleri uygula butonu
            apply_btn = await self.tab.select('button.js-manual-search-button')
            if apply_btn:
                await apply_btn.click()
                await self.tab.sleep(2)
            
            logger.info("Filtreler uygulandı")
            
        except Exception as e:
            logger.error(f"Filtre uygulama hatası: {e}")
    
    def _get_motor_selector(self, engine: str) -> Optional[str]:
        """Motor hacmi için selector döndür"""
        motor_map = {
            "1.3": 'a[data-value="51977"].js-attribute.facetedCheckbox',
            "1300": 'a[data-value="51977"].js-attribute.facetedCheckbox',
            "1.5": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
            "1.6": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
            "1.8": 'a[data-value="51979"].js-attribute.facetedCheckbox',
            "2.0": 'a[data-value="51980"].js-attribute.facetedCheckbox',
        }
        return motor_map.get(engine)
    
    async def _extract_listings(self, page: int, search_name: str) -> List[Dict]:
        """
        Sayfadaki ilanları çıkar
        
        Args:
            page: Sayfa numarası
            search_name: Arama adı
            
        Returns:
            List[Dict]: İlan listesi
        """
        listings = []
        
        try:
            html_content = await self.tab.get_content()
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # İlan satırlarını bul
            ilanlar = soup.select('tr.searchResultsItem[data-id]')
            
            for ilan in ilanlar:
                try:
                    listing_data = self._parse_listing(ilan, search_name)
                    if listing_data:
                        listings.append(listing_data)
                        
                except Exception as e:
                    logger.debug(f"İlan parse hatası: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Sayfa extract hatası: {e}")
        
        return listings
    
    def _parse_listing(self, ilan, search_name: str) -> Optional[Dict]:
        """
        Tek bir ilanı parse et
        
        Args:
            ilan: BeautifulSoup element
            search_name: Arama adı
            
        Returns:
            Dict: İlan verileri
        """
        try:
            # Listing ID
            listing_id = ilan.get('data-id')
            
            # Resim URL
            img_tag = ilan.select_one('td.searchResultsLargeThumbnail img')
            image_url = img_tag.get('src') if img_tag and img_tag.has_attr('src') else ""
            
            # Marka, Model, Motor
            tag_attrs = ilan.select('td.searchResultsTagAttributeValue')
            brand = tag_attrs[0].text.strip() if len(tag_attrs) > 0 else ""
            model = tag_attrs[1].text.strip() if len(tag_attrs) > 1 else ""
            motor = tag_attrs[2].text.strip() if len(tag_attrs) > 2 else ""
            
            # Başlık ve URL
            baslik_tag = ilan.select_one('td.searchResultsTitleValue a.classifiedTitle')
            title = baslik_tag.text.strip() if baslik_tag else ""
            listing_url = baslik_tag.get('href') if baslik_tag else ""
            if listing_url and not listing_url.startswith('http'):
                listing_url = f"https://www.sahibinden.com{listing_url}"
            
            # Yıl, KM, Renk
            attr_vals = ilan.select('td.searchResultsAttributeValue')
            year_str = attr_vals[0].text.strip() if len(attr_vals) > 0 else ""
            km_str = attr_vals[1].text.strip().replace('.', '') if len(attr_vals) > 1 else ""
            color = attr_vals[2].text.strip() if len(attr_vals) > 2 else ""
            
            # Yıl ve KM'yi integer'a çevir
            try:
                year = int(year_str) if year_str else None
            except ValueError:
                year = None
            
            try:
                kilometer = int(km_str) if km_str else None
            except ValueError:
                kilometer = None
            
            # Fiyat
            fiyat_tag = ilan.select_one('td.searchResultsPriceValue div.classified-price-container span')
            price_str = fiyat_tag.text.strip().replace('.', '').replace(',', '.') if fiyat_tag else ""
            try:
                # TL sembolünü kaldır ve float'a çevir
                price_str = ''.join(c for c in price_str if c.isdigit() or c == '.')
                price = float(price_str) if price_str else None
            except ValueError:
                price = None
            
            # Tarih
            tarih_tag = ilan.select_one('td.searchResultsDateValue')
            date_str = ""
            if tarih_tag:
                spans = tarih_tag.select('span')
                date_str = ' '.join([span.text.strip() for span in spans])
            
            # Şehir
            sehir_tag = ilan.select_one('td.searchResultsLocationValue')
            location = sehir_tag.text.strip().replace(" ", "/") if sehir_tag else ""
            
            return {
                'listing_id': listing_id,
                'title': title,
                'brand': brand,
                'model': model,
                'motor': motor,
                'color': color,
                'year': year,
                'kilometer': kilometer,
                'price': price,
                'currency': 'TL',
                'date': date_str,
                'location': location,
                'image_url': image_url,
                'listing_url': listing_url,
                'search_name': search_name
            }
            
        except Exception as e:
            logger.debug(f"Parse hatası: {e}")
            return None
    
    async def _go_to_next_page(self) -> bool:
        """
        Sonraki sayfaya geç
        
        Returns:
            bool: Başarılı mı?
        """
        try:
            next_button = await self.tab.select('.prevNextBut[title="Sonraki"]')
            if next_button:
                await next_button.click()
                return True
            return False
        except Exception as e:
            logger.debug(f"Sonraki sayfa hatası: {e}")
            return False
    
    async def close(self):
        """Tarayıcıyı kapat"""
        try:
            if self.tab:
                await self.tab.close()
            if self.driver:
                self.driver.stop()
            logger.info("Tarayıcı kapatıldı")
        except Exception as e:
            logger.error(f"Tarayıcı kapatma hatası: {e}")
