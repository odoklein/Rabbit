from setuptools import setup, find_packages

setup(
    name="rabbit_scraper",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "scrapy>=2.11",
        "scrapy-playwright>=0.0.40",
        "psycopg2-binary>=2.9",
        "python-dotenv>=1.0",
    ],
)
