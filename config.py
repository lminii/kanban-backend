import os
from dotenv import load_dotenv
import logging
load_dotenv()

class config:
  # Clerk Authentication Settings
  CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY")
  CLERK_AUTHORIZED_PARTIES = [p for p in os.getenv("CLERK_AUTHORIZED_PARTIES", "").split(",") if p]
    
 # MongoDB connection
  DATABASE_URL = os.getenv("MONGO_URI") 
  DATABASE_NAME = os.getenv('DATABASE_NAME');
  # App Settings
  DEBUG = os.getenv("DEBUG", "True").lower() == "true"


app_config = config()

