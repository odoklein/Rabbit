"""Persist scraped companies to Postgres and keep the job row updated."""
from __future__ import annotations

import logging

from itemadapter import ItemAdapter

from rabbit_scraper import db

logger = logging.getLogger(__name__)


class PostgresPipeline:
    def open_spider(self, spider):
        self.conn = db.connect()
        self.job_id = int(getattr(spider, "job_id", 0)) or None
        self.scraped = 0
        self.new = 0
        if self.job_id:
            db.job_started(self.conn, self.job_id)
            db.log(self.conn, "info", f"Spider started for job {self.job_id}", self.job_id)

    def process_item(self, item, spider):
        data = ItemAdapter(item).asdict()
        data.pop("job_id", None)
        try:
            company_id, is_new = db.upsert_company(self.conn, data)
            if self.job_id:
                db.add_result(self.conn, self.job_id, company_id, data.get("raw") or {}, is_new)
            self.scraped += 1
            self.new += int(is_new)
        except Exception as e:  # noqa: BLE001
            self.conn.rollback()
            logger.exception("pipeline error: %s", e)
            if self.job_id:
                db.log(self.conn, "error", f"pipeline error: {e}", self.job_id)
        return item

    def close_spider(self, spider):
        if self.job_id:
            reason = getattr(spider, "_finish_reason", "finished")
            status = "done" if reason == "finished" else "failed"
            db.job_finished(self.conn, self.job_id, status, self.scraped, self.new)
            db.log(
                self.conn, "info",
                f"Spider finished job {self.job_id}: {self.scraped} scraped, {self.new} new",
                self.job_id,
            )
        self.conn.close()
