from app.database.connection import get_database


async def create_database_indexes():
    db = get_database()

    # Blocks collection
    await db["blocks"].create_index("block_number", unique=True)

    await db["blocks"].create_index("block_hash", unique=True)

    # Transactions collection
    await db["transactions"].create_index("transaction_hash", unique=True)

    await db["transactions"].create_index("block_number")

    await db["transactions"].create_index("from_address")

    await db["transactions"].create_index("to_address")

    # Token transfers collection
    await db["token_transfers"].create_index(
        [("transaction_hash", 1), ("log_index", 1)], unique=True
    )

    await db["token_transfers"].create_index("block_number")

    await db["token_transfers"].create_index("from_address")

    await db["token_transfers"].create_index("to_address")

    await db["token_transfers"].create_index("block_timestamp")

    # Wallets collection
    await db["wallets"].create_index("address", unique=True)

    # Synchronization metadata
    await db["sync_metadata"].create_index("key", unique=True)

    print("Database indexes created successfully!")
