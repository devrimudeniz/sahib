"""
Sahibinden.com Database Handler
SQLite ve PostgreSQL desteği ile veri yönetimi
"""
import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseHandler:
    """Veritabanı işlemlerini yöneten sınıf"""
    
    def __init__(self, db_path: str = "data/sahibinden.db"):
        """
        Args:
            db_path: SQLite veritabanı dosya yolu
        """
        self.db_path = db_path
        self._ensure_directory()
        self.conn = None
        self._connect()
        self._create_tables()
    
    def _ensure_directory(self):
        """Veritabanı dizinini oluştur"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
    
    def _connect(self):
        """Veritabanına bağlan"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            logger.info(f"Veritabanına bağlanıldı: {self.db_path}")
        except Exception as e:
            logger.error(f"Veritabanı bağlantı hatası: {e}")
            raise
    
    def _create_tables(self):
        """Gerekli tabloları oluştur"""
        cursor = self.conn.cursor()
        
        # İlanlar tablosu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id TEXT UNIQUE,
                title TEXT NOT NULL,
                brand TEXT,
                model TEXT,
                motor TEXT,
                color TEXT,
                year INTEGER,
                kilometer INTEGER,
                price REAL,
                currency TEXT DEFAULT 'TL',
                date TEXT,
                location TEXT,
                image_url TEXT,
                listing_url TEXT,
                search_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Aramalar tablosu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS searches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                query TEXT NOT NULL,
                filters TEXT,
                max_pages INTEGER DEFAULT 10,
                last_run TIMESTAMP,
                results_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Log tablosu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                search_name TEXT,
                page_number INTEGER,
                listings_found INTEGER,
                status TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.commit()
        logger.info("Veritabanı tabloları oluşturuldu/kontrol edildi")
    
    def add_listing(self, data: Dict[str, Any]) -> bool:
        """
        Yeni ilan ekle
        
        Args:
            data: İlan verileri
            
        Returns:
            bool: Ekleme başarılı mı?
        """
        try:
            cursor = self.conn.cursor()
            
            # İlan zaten var mı kontrol et
            cursor.execute(
                "SELECT id FROM listings WHERE listing_id = ?",
                (data.get('listing_id'),)
            )
            
            if cursor.fetchone():
                logger.debug(f"İlan zaten mevcut: {data.get('listing_id')}")
                return False
            
            # Yeni ilan ekle
            cursor.execute("""
                INSERT INTO listings 
                (listing_id, title, brand, model, motor, color, year, kilometer, 
                 price, currency, date, location, image_url, listing_url, search_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get('listing_id'),
                data.get('title'),
                data.get('brand'),
                data.get('model'),
                data.get('motor'),
                data.get('color'),
                data.get('year'),
                data.get('kilometer'),
                data.get('price'),
                data.get('currency', 'TL'),
                data.get('date'),
                data.get('location'),
                data.get('image_url'),
                data.get('listing_url'),
                data.get('search_name')
            ))
            
            self.conn.commit()
            logger.debug(f"Yeni ilan eklendi: {data.get('title')}")
            return True
            
        except Exception as e:
            logger.error(f"İlan ekleme hatası: {e}")
            self.conn.rollback()
            return False
    
    def add_listings_batch(self, listings: List[Dict[str, Any]]) -> int:
        """
        Toplu ilan ekleme
        
        Args:
            listings: İlan listesi
            
        Returns:
            int: Eklenen ilan sayısı
        """
        added_count = 0
        for listing in listings:
            if self.add_listing(listing):
                added_count += 1
        return added_count
    
    def update_search(self, name: str, query: str, filters: Dict, 
                     max_pages: int = 10, results_count: int = 0):
        """Arama bilgisini güncelle veya ekle"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO searches 
                (name, query, filters, max_pages, last_run, results_count)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name,
                query,
                json.dumps(filters),
                max_pages,
                datetime.now(),
                results_count
            ))
            
            self.conn.commit()
            logger.info(f"Arama kaydedildi: {name}")
            
        except Exception as e:
            logger.error(f"Arama kaydetme hatası: {e}")
            self.conn.rollback()
    
    def get_all_listings(self, search_name: Optional[str] = None) -> List[Dict]:
        """
        Tüm ilanları getir
        
        Args:
            search_name: Opsiyonel arama adı filtresi
            
        Returns:
            List[Dict]: İlan listesi
        """
        try:
            cursor = self.conn.cursor()
            
            if search_name:
                cursor.execute(
                    "SELECT * FROM listings WHERE search_name = ? ORDER BY created_at DESC",
                    (search_name,)
                )
            else:
                cursor.execute("SELECT * FROM listings ORDER BY created_at DESC")
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"İlanları getirme hatası: {e}")
            return []
    
    def export_to_json(self, filename: str, search_name: Optional[str] = None) -> bool:
        """
        İlanları JSON dosyasına export et
        
        Args:
            filename: Çıktı dosya adı
            search_name: Opsiyonel arama adı filtresi
            
        Returns:
            bool: Export başarılı mı?
        """
        try:
            listings = self.get_all_listings(search_name)
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(listings, f, ensure_ascii=False, indent=2)
            
            logger.info(f"{len(listings)} ilan JSON dosyasına export edildi: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"JSON export hatası: {e}")
            return False
    
    def log_scan(self, search_name: str, page_number: int, 
                listings_found: int, status: str = "success", 
                error_message: str = ""):
        """Tarama logunu kaydet"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                INSERT INTO scan_logs 
                (search_name, page_number, listings_found, status, error_message)
                VALUES (?, ?, ?, ?, ?)
            """, (search_name, page_number, listings_found, status, error_message))
            
            self.conn.commit()
            
        except Exception as e:
            logger.error(f"Log kaydetme hatası: {e}")
    
    def get_statistics(self) -> Dict:
        """İstatistikleri getir"""
        try:
            cursor = self.conn.cursor()
            
            stats = {}
            
            # Toplam ilan sayısı
            cursor.execute("SELECT COUNT(*) as count FROM listings")
            stats['total_listings'] = cursor.fetchone()['count']
            
            # Arama başına ilan sayısı
            cursor.execute("""
                SELECT search_name, COUNT(*) as count 
                FROM listings 
                GROUP BY search_name
            """)
            stats['listings_by_search'] = {
                row['search_name']: row['count'] 
                for row in cursor.fetchall()
            }
            
            # Son taramalar
            cursor.execute("""
                SELECT name, last_run, results_count 
                FROM searches 
                ORDER BY last_run DESC 
                LIMIT 10
            """)
            stats['recent_searches'] = [dict(row) for row in cursor.fetchall()]
            
            return stats
            
        except Exception as e:
            logger.error(f"İstatistik getirme hatası: {e}")
            return {}
    
    def close(self):
        """Veritabanı bağlantısını kapat"""
        if self.conn:
            self.conn.close()
            logger.info("Veritabanı bağlantısı kapatıldı")
    
    def __del__(self):
        """Destructor"""
        self.close()
