from decimal import Decimal

from pymongo import UpdateOne

from app.database.connection import get_database

import re

from datetime import datetime, timezone


async def save_usdc_transfers(transfers: list[dict]):
    """
    Save USDC transfer events into MongoDB.

    Prevents duplicates and retains only the latest 10,000 records.
    """

    MAX_STORED_TRANSFERS = 10000

    database = get_database()
    collection = database["token_transfers"]

    inserted = 0
    matched = 0
    modified = 0

    if transfers:
        operations = []

        for transfer in transfers:
            filter_query = {
                "transaction_hash": transfer["transaction_hash"],
                "log_index": transfer["log_index"],
            }

            operation = UpdateOne(
                filter_query,
                {
                    "$setOnInsert": transfer,
                },
                upsert=True,
            )

            operations.append(operation)

        result = await collection.bulk_write(
            operations,
            ordered=False,
        )

        inserted = result.upserted_count
        matched = result.matched_count
        modified = result.modified_count

    total_documents = await collection.count_documents({})

    deleted_oldest = 0

    if total_documents > MAX_STORED_TRANSFERS:
        cutoff_results = (
            await collection.find(
                {},
                {
                    "_id": 0,
                    "block_number": 1,
                    "log_index": 1,
                },
            )
            .sort(
                [
                    ("block_number", -1),
                    ("log_index", -1),
                ]
            )
            .skip(MAX_STORED_TRANSFERS - 1)
            .limit(1)
            .to_list(length=1)
        )

        if cutoff_results:
            cutoff = cutoff_results[0]

            delete_filter = {
                "$or": [
                    {"block_number": {"$lt": cutoff["block_number"]}},
                    {
                        "block_number": cutoff["block_number"],
                        "log_index": {"$lt": cutoff["log_index"]},
                    },
                ]
            }

            delete_result = await collection.delete_many(delete_filter)

            deleted_oldest = delete_result.deleted_count

    return {
        "inserted": inserted,
        "matched": matched,
        "modified": modified,
        "deleted_oldest": deleted_oldest,
    }


async def get_saved_usdc_transfers(
    page: int = 1,
    limit: int = 20,
):
    """
    Retrieve saved USDC transfers from MongoDB with pagination.
    """

    database = get_database()
    collection = database["token_transfers"]

    skip = (page - 1) * limit

    total_transfers = await collection.count_documents({})

    cursor = (
        collection.find(
            {},
            {"_id": 0},
        )
        .sort("block_number", -1)
        .skip(skip)
        .limit(limit)
    )

    transfers = await cursor.to_list(length=limit)

    return {
        "total_transfers": total_transfers,
        "page": page,
        "limit": limit,
        "total_pages": (total_transfers + limit - 1) // limit,
        "transfers": transfers,
    }


async def get_wallet_usdc_transfers(
    wallet_address: str,
    page: int = 1,
    limit: int = 20,
):
    """
    Retrieve USDC transfers associated with a wallet.

    Includes both sent and received transfers.
    """

    database = get_database()
    collection = database["token_transfers"]

    normalized_address = wallet_address.lower()

    query = {
        "$or": [
            {
                "from_address": {
                    "$regex": f"^{normalized_address}$",
                    "$options": "i",
                }
            },
            {
                "to_address": {
                    "$regex": f"^{normalized_address}$",
                    "$options": "i",
                }
            },
        ]
    }

    skip = (page - 1) * limit

    total_transfers = await collection.count_documents(query)

    cursor = (
        collection.find(
            query,
            {"_id": 0},
        )
        .sort(
            [
                ("block_number", -1),
                ("log_index", -1),
            ]
        )
        .skip(skip)
        .limit(limit)
    )

    transfers = await cursor.to_list(length=limit)

    return {
        "wallet_address": wallet_address,
        "total_transfers": total_transfers,
        "page": page,
        "limit": limit,
        "total_pages": (total_transfers + limit - 1) // limit,
        "transfers": transfers,
    }


async def get_wallet_usdc_analytics(wallet_address: str):
    """
    Calculate USDC transfer analytics for a wallet,
    including first and latest indexed transaction timestamps.
    """

    database = get_database()
    collection = database["token_transfers"]

    normalized_address = wallet_address.lower()

    query = {
        "$or": [
            {
                "from_address": {
                    "$regex": f"^{normalized_address}$",
                    "$options": "i",
                }
            },
            {
                "to_address": {
                    "$regex": f"^{normalized_address}$",
                    "$options": "i",
                }
            },
        ]
    }

    cursor = collection.find(query)

    total_received = Decimal("0")
    total_sent = Decimal("0")
    total_transfers = 0

    first_transaction_timestamp = None
    latest_transaction_timestamp = None
    activity_timeline = {}

    async for transfer in cursor:
        amount = Decimal(transfer["amount"])

        timestamp = transfer.get("block_timestamp")

    if timestamp is not None:
        if (
            first_transaction_timestamp is None
            or timestamp < first_transaction_timestamp
        ):
            first_transaction_timestamp = timestamp

        if (
            latest_transaction_timestamp is None
            or timestamp > latest_transaction_timestamp
        ):
            latest_transaction_timestamp = timestamp

    sender = transfer["from_address"].lower()
    receiver = transfer["to_address"].lower()

    # Determine the UTC transaction date
    if timestamp is not None:
        transaction_date = datetime.fromtimestamp(
            timestamp,
            tz=timezone.utc,
        ).strftime("%Y-%m-%d")

        if transaction_date not in activity_timeline:
            activity_timeline[transaction_date] = {
                "received": Decimal("0"),
                "sent": Decimal("0"),
            }

    if receiver == normalized_address:
        total_received += amount

        if timestamp is not None:
            activity_timeline[transaction_date]["received"] += amount

    if sender == normalized_address:
        total_sent += amount

        if timestamp is not None:
            activity_timeline[transaction_date]["sent"] += amount

            total_transfers += 1

    net_movement = total_received - total_sent

    return {
        "wallet_address": wallet_address,
        "total_received": str(total_received),
        "total_sent": str(total_sent),
        "net_movement": str(net_movement),
        "total_transfers": total_transfers,
        "first_transaction_timestamp": first_transaction_timestamp,
        "latest_transaction_timestamp": latest_transaction_timestamp,
        "activity_timeline": [
            {
                "date": date,
                "received": str(values["received"]),
                "sent": str(values["sent"]),
            }
            for date, values in sorted(activity_timeline.items())
        ],
            }


async def get_global_usdc_analytics():
    """
    Calculate global USDC analytics from stored transfer events.
    """

    database = get_database()
    collection = database["token_transfers"]

    # Calculate total transfers and volume.
    pipeline = [
        {
            "$group": {
                "_id": None,
                "total_transfers": {"$sum": 1},
                "total_volume_raw": {"$sum": {"$toDecimal": "$amount_raw"}},
            }
        }
    ]

    cursor = await collection.aggregate(pipeline)
    results = await cursor.to_list(length=1)

    if not results:
        return {
            "total_transfers": 0,
            "total_volume": "0",
            "average_transfer": "0",
            "unique_senders": 0,
            "unique_receivers": 0,
        }

    result = results[0]

    total_transfers = result["total_transfers"]

    total_volume_raw = Decimal(str(result["total_volume_raw"]))

    total_volume = total_volume_raw / Decimal(10**6)

    average_transfer = (
        total_volume / Decimal(total_transfers) if total_transfers > 0 else Decimal("0")
    )

    # Count unique senders without building a large array.
    sender_pipeline = [
        {"$group": {"_id": "$from_address"}},
        {"$count": "total"},
    ]

    sender_cursor = await collection.aggregate(sender_pipeline)
    sender_results = await sender_cursor.to_list(length=1)

    unique_senders = sender_results[0]["total"] if sender_results else 0

    # Count unique receivers without building a large array.
    receiver_pipeline = [
        {"$group": {"_id": "$to_address"}},
        {"$count": "total"},
    ]

    receiver_cursor = await collection.aggregate(receiver_pipeline)
    receiver_results = await receiver_cursor.to_list(length=1)

    unique_receivers = receiver_results[0]["total"] if receiver_results else 0

    return {
        "total_transfers": total_transfers,
        "total_volume": str(total_volume),
        "average_transfer": str(average_transfer),
        "unique_senders": unique_senders,
        "unique_receivers": unique_receivers,
    }


async def get_tracked_usdc_wallets():
    """
    Retrieve unique wallet addresses found in saved USDC transfers.

    Normalizes addresses to lowercase and excludes the zero address.
    """

    database = get_database()
    collection = database["token_transfers"]

    zero_address = "0x0000000000000000000000000000000000000000"

    pipeline = [
        {
            "$project": {
                "addresses": [
                    "$from_address",
                    "$to_address",
                ]
            }
        },
        {"$unwind": "$addresses"},
        {
            "$match": {
                "addresses": {
                    "$type": "string",
                    "$ne": zero_address,
                }
            }
        },
        {"$group": {"_id": {"$toLower": "$addresses"}}},
    ]

    cursor = await collection.aggregate(pipeline)
    results = await cursor.to_list(length=None)

    wallets = [result["_id"] for result in results]

    return {
        "total_wallets": len(wallets),
        "wallets": wallets,
    }


async def search_usdc_transfers(
    search_query: str,
    page: int = 1,
    limit: int = 10,
):
    """
    Search saved USDC transfers by transaction hash,
    wallet address, or block number.
    """

    database = get_database()
    collection = database["token_transfers"]

    search_query = search_query.strip()

    if not search_query:
        raise ValueError("Search query cannot be empty.")

    # Escape input to prevent unintended regex patterns.
    escaped_query = re.escape(search_query)

    search_filter = {
        "$or": [
            {
                "transaction_hash": {
                    "$regex": f"^{escaped_query}$",
                    "$options": "i",
                }
            },
            {
                "from_address": {
                    "$regex": f"^{escaped_query}$",
                    "$options": "i",
                }
            },
            {
                "to_address": {
                    "$regex": f"^{escaped_query}$",
                    "$options": "i",
                }
            },
        ]
    }

    # Also search by block number when the query is numeric.
    if search_query.isdigit():
        search_filter["$or"].append({"block_number": int(search_query)})

    skip = (page - 1) * limit

    total_transfers = await collection.count_documents(search_filter)

    cursor = (
        collection.find(
            search_filter,
            {"_id": 0},
        )
        .sort(
            [
                ("block_number", -1),
                ("log_index", -1),
            ]
        )
        .skip(skip)
        .limit(limit)
    )

    transfers = await cursor.to_list(length=limit)

    return {
        "search_query": search_query,
        "total_transfers": total_transfers,
        "page": page,
        "limit": limit,
        "total_pages": (total_transfers + limit - 1) // limit,
        "transfers": transfers,
    }
