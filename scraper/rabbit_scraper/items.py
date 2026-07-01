import scrapy


class BusinessItem(scrapy.Item):
    name = scrapy.Field()
    category = scrapy.Field()
    address = scrapy.Field()
    phone = scrapy.Field()
    website = scrapy.Field()
    rating = scrapy.Field()
    review_count = scrapy.Field()
    place_id = scrapy.Field()
    lat = scrapy.Field()
    lng = scrapy.Field()
    google_maps_url = scrapy.Field()
    raw_data = scrapy.Field()
    job_id = scrapy.Field()
