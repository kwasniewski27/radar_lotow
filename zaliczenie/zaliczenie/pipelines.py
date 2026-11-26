# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html


# useful for handling different item types with a single interface
from datetime import datetime
from zoneinfo import ZoneInfo
import psycopg2
import os

class BazaDanychPipeline:
    def __init__(self):
        db_url = os.environ.get("DATABASE_URL")
        if not db_url:
            raise ValueError("brak DATABASE_URL")
        self.con = psycopg2.connect(db_url)
        self.cur = self.con.cursor()
        
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS loty (
                id serial primary key,
                kierunek varchar(250),
                data_lotu varchar(50),
                cena numeric,
                waluta varchar(10),
                data_sprawdzenia date,
                UNIQUE (kierunek, data_lotu, data_sprawdzenia)
            )
        """)
        self.con.commit()
        self.dzisiaj = datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%Y-%m-%d")

    def process_item(self, item, spider):
        raw_price = str(item.get('cena'))
        cleaned_price = raw_price.replace(",", ".").replace(" ", "").replace("\xa0","")
        try:
            self.cur.execute("""
                INSERT INTO loty (kierunek, data_lotu, cena, waluta, data_sprawdzenia)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (kierunek, data_lotu, data_sprawdzenia) do update set cena= excluded.cena
            """, (
                item.get('kierunek'), 
                item.get('data'), 
                cleaned_price, 
                item.get('waluta'), 
                self.dzisiaj 
            ))
            self.con.commit()

        except psycopg2.Error as e:
            print(e)
            self.con.rollback()
        return item

    def close_spider(self, spider):
        self.cur.close()
        self.con.close()