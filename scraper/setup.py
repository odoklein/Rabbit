# Packaging config used by scrapyd-deploy to build/deploy the project egg.
from setuptools import setup, find_packages

setup(
    name="rabbit-scraper",
    version="1.0.0",
    packages=find_packages(),
    entry_points={"scrapy": ["settings = rabbit_scraper.settings"]},
)
