from datetime import datetime, timezone

from app.database.connection import get_database

USDC_SYNC_KEY = "usdc_transfers"


async def get_sync_metadata():
    """
    Retrieve USDC synchronization progress from MongoDB.
    """

    database = get_database()
    collection = database["sync_metadata"]

    metadata = await collection.find_one(
        {"key": USDC_SYNC_KEY},
        {"_id": 0},
    )

    if metadata is None:
        return {
            "key": USDC_SYNC_KEY,
            "last_synced_block": None,
            "updated_at": None,
        }

    return metadata


async def update_sync_metadata(last_synced_block: int):
    """
    Save the last successfully synchronized block.
    """

    database = get_database()
    collection = database["sync_metadata"]

    await collection.update_one(
        {"key": USDC_SYNC_KEY},
        {
            "$set": {
                "last_synced_block": last_synced_block,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )

    return await get_sync_metadata()


# Separate checkpoint for historical USDC backfill
USDC_HISTORICAL_SYNC_KEY = "usdc_historical_backfill"


async def get_historical_sync_metadata():
    """
    Retrieve historical USDC backfill progress from MongoDB.
    """

    database = get_database()
    collection = database["sync_metadata"]

    metadata = await collection.find_one(
        {"key": USDC_HISTORICAL_SYNC_KEY},
        {"_id": 0},
    )

    if metadata is None:
        return {
            "key": USDC_HISTORICAL_SYNC_KEY,
            "last_synced_block": None,
            "updated_at": None,
        }

    return metadata


async def update_historical_sync_metadata(last_synced_block: int):
    """
    Save the last successfully processed historical block.
    """

    database = get_database()
    collection = database["sync_metadata"]

    await collection.update_one(
        {"key": USDC_HISTORICAL_SYNC_KEY},
        {
            "$set": {
                "last_synced_block": last_synced_block,
                "updated_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )

    return await get_historical_sync_metadata()
