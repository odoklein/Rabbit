import scrapy


class CompanyItem(scrapy.Item):
    place_id = scrapy.Field()
    name = scrapy.Field()
    category = scrapy.Field()
    website = scrapy.Field()
    emails = scrapy.Field()
    phones = scrapy.Field()
    address = scrapy.Field()
    city = scrapy.Field()
    country = scrapy.Field()
    latitude = scrapy.Field()
    longitude = scrapy.Field()
    rating = scrapy.Field()
    reviews = scrapy.Field()
    gmaps_url = scrapy.Field()
    opening_hours = scrapy.Field()
    raw = scrapy.Field()
    source = scrapy.Field()
    keyword = scrapy.Field()
    # carried for the pipeline, not persisted on the company row directly
    job_id = scrapy.Field()
