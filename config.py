import os
from dotenv import load_dotenv

load_dotenv()  

class Config:
    JWKS_URL = os.getenv('JWKS_URL')