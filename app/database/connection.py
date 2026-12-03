import os

from dotenv import load_dotenv
from pymongo import AsyncMongoClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")

client = None
database = None


async def connect_to_mongodb():
    global client, database

    try:
        if not MONGODB_URI:
            raise ValueError("MONGODB_URI is missing from .env")

        if not DATABASE_NAME:
            raise ValueError("DATABASE_NAME is missing from .env")

        client = AsyncMongoClient(MONGODB_URI)

        # Verify MongoDB connection
        await client.admin.command("ping")

        database = client[DATABASE_NAME]

        print("MongoDB connected successfully!")
        print(f"Database: {DATABASE_NAME}")

    except Exception as error:
        print(f"MongoDB connection failed: {error}")
        raise


async def close_mongodb_connection():
    global client, database

    if client:
        await client.close()
        client = None
        database = None

        print("MongoDB connection closed.")


def get_database():
    if database is None:
        raise RuntimeError("MongoDB database is not initialized")

    return database
     