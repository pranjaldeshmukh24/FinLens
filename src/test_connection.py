
import os
from dotenv import load_dotenv
from supabase import create_client

# Load credentials from the .env file
load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_SECRET_KEY")

# Check if credentials are available
if not url or not key:
    raise ValueError("Supabase credentials are missing.")

# Connect to Supabase
supabase = create_client(url, key)

# Retrieve data from our test table
response = supabase.table("connection_test").select("*").execute()

# Display the result
print(response.data)
