import os
import json
import logging
import psycopg2
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class PostgresDedupPipeline:

    def open_spider(self, spider):
        db_url = spider.settings.get(
            "SCRAPER_DATABASE_URL",
            os.environ.get(
                "SCRAPER_DATABASE_URL",
                "postgresql://rabbit:rabbit@127.0.0.1:5432/rabbit",
            ),
        )
        # Parse the URL for psycopg2
        self.conn = psycopg2.connect(db_url)
        self.conn.autocommit = False
        self.cursor = self.conn.cursor()

        # Update job status to en_cours
        if hasattr(spider, "job_id") and spider.job_id:
            self.cursor.execute(
                "UPDATE jobs SET status = 'en_cours', updated_at = NOW() "
                "WHERE id = %s AND status = 'en_attente'",
                (spider.job_id,),
            )
            self.conn.commit()

        self.inserted = 0
        self.skipped = 0

    def process_item(self, item, spider):
        raw_data = item.get("raw_data")
        if isinstance(raw_data, dict):
            raw_data = json.dumps(raw_data)

        try:
            self.cursor.execute(
                """
                INSERT INTO results
                    (job_id, place_id, name, category, address, phone,
                     website, rating, review_count, lat, lng,
                     google_maps_url, raw_data)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (place_id) DO NOTHING
                RETURNING id
                """,
                (
                    item.get("job_id"),
                    item["place_id"],
                    item.get("name"),
                    item.get("category"),
                    item.get("address"),
                    item.get("phone"),
                    item.get("website"),
                    item.get("rating"),
                    item.get("review_count"),
                    item.get("lat"),
                    item.get("lng"),
                    item.get("google_maps_url"),
                    raw_data,
                ),
            )
            result = self.cursor.fetchone()
            if result:
                self.inserted += 1
                self.cursor.execute(
                    "UPDATE jobs SET records_found = records_found + 1, "
                    "updated_at = NOW() WHERE id = %s",
                    (item.get("job_id"),),
                )
            else:
                self.skipped += 1
                logger.info(
                    f"Dedup: place_id={item['place_id']} already exists"
                )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Pipeline error: {e}")
            spider.errors = getattr(spider, "errors", 0) + 1

        return item

    def close_spider(self, spider):
        job_id = getattr(spider, "job_id", None)
        errors = getattr(spider, "errors", 0)

        if job_id:
            if errors > 0:
                self.cursor.execute(
                    "UPDATE jobs SET status = 'echoue', "
                    "error_message = %s, updated_at = NOW() WHERE id = %s",
                    (f"{errors} erreur(s) pendant l'extraction", job_id),
                )
            else:
                self.cursor.execute(
                    "UPDATE jobs SET status = 'termine', updated_at = NOW() "
                    "WHERE id = %s",
                    (job_id,),
                )
            self.conn.commit()

        logger.info(
            f"Pipeline closed: {self.inserted} inserted, "
            f"{self.skipped} skipped (dedup)"
        )
        self.cursor.close()
        self.conn.close()
