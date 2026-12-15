
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.environ["SUPABASE_URL"],
    os.environ["SUPABASE_SECRET_KEY"]
)

tables = [
    "documents",
    "evidence_blocks",
    "chunks",
    "embeddings"
]

for table in tables:
    response = supabase.table(table).select(
        "*", count="exact"
    ).limit(1).execute()

    print(f"{table}: Connected | {response.count} records")

print("All FinLens database tables are accessible!")
