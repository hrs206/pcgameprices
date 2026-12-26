from django.contrib.sitemaps import Sitemap
from django.shortcuts import reverse
from django.conf import settings

db = settings.db
final_listings = db["final_listings"]

class StaticViewSitemap(Sitemap):
    def items(self):
        return ["home", "deals"]
    
    def location(self, item):
        return reverse(item)
    
class GameSitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8

    def items(self):
        return list(final_listings.find({"pcgp_id": {"$exists": True}}, {"pcgp_id": 1, "_id": 0}))

    def location(self, obj):
        return reverse("content", args=[obj['pcgp_id']])