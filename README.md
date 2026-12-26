# PCGamePrices

A Django website that compares PC game prices across several stores, so you can find the cheapest place to buy a game.

## Features

- Home page with trending games, games under ₹1000 / $10, and games over 50% off
- Search, with filters for price, discount and genre, plus sorting and pagination
- A page for each game with every store's price, system requirements and similar games
- Prices in INR and USD, with a default picked from the visitor's country
- Separate desktop and mobile layouts, and a generated sitemap

## Built with

Python, Django, MongoDB (pymongo), GeoIP2, HTML, CSS and JavaScript

## How it works

Game and price data live in MongoDB. The views query it with filters and aggregation pipelines, and Django templates render the pages. SQLite is used only for Django sessions.

This repository contains the website. The scripts that collect prices and fill the database are not included, so pages need your own data in MongoDB to show games.

## Run it locally

```bash
pip install -r requirements.txt
cd comp
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

You also need:

- A MongoDB database. Put its address in `MONGO_DB_URI` in `.env`.
- MaxMind's free GeoLite2 Country database, saved as `comp/geoip.mmdb`. It is not included here because of its licence.

Set your own `SECRET_KEY`, and set `DEBUG=False` and restrict `ALLOWED_HOSTS` before deploying.

## Main files

| File | Purpose |
|---|---|
| `comp/home/views.py` | Search, filters, pagination, currency and similar games |
| `comp/home/sitemaps.py` | Sitemap for all game pages |
| `comp/home/templates/` | Home, deals and game pages |
| `comp/comp/settings.py` | Settings, read from `.env` |
