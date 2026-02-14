import os 
from dotenv import load_dotenv
from supabase import create_client

load_dotenv() 


url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPBASE_PUBLISHABLE_KEY")

supabase = create_client(
    url, 
    key    
)