from django.apps import AppConfig
from pymongo import MongoClient
import os


class HomeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "home"

    def ready(self):
        from django.conf import settings
        MONGO_URI = os.getenv('MONGO_DB_URI')

        settings.client = MongoClient(MONGO_URI)

        settings.db = settings.client['testing_data']

