import firebase_admin
import pyrebase
from firebase_admin import credentials

from configs import config_loader

firebase_credentials = credentials.Certificate(
    config_loader.firebase_service_account_key
)
firebase_app = firebase_admin.initialize_app(firebase_credentials)
pyrebase_app = pyrebase.initialize_app(config_loader.firebase_base_config)
