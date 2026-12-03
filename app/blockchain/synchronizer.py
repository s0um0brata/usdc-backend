from app.blockchain.ethereum import get_web3
from app.blockchain.usdc import get_recent_usdc_transfers
from app.database.sync_repository import (
    get_sync_metadata,
    update_sync_metadata,
)
from app.database.transfer_repository import save_usdc_transfers


async def sync_usdc_transfers(
    start_block: int | None = None,
    end_block: int | None = None,
    batch_size: int = 10,
):
    if batch_size < 1 or batch_size > 10:
        raise ValueError("Batch size must be between 1 and 10.")

    if end_block is None:
        raise ValueError("Provide an end_block.")

    w3 = get_web3()

    # Retrieve the previous synchronization checkpoint.
    metadata = await get_sync_metadata()
    last_synced_block = metadata["last_synced_block"]

    if last_synced_block is not None:
        current_block = last_synced_block + 1
    elif start_block is not None:
        current_block = start_block
    else:
        raise ValueError("Provide a start_block for the first synchronization.")

    if end_block < current_block:
        raise ValueError(f"end_block must be greater than or equal to {current_block}.")

    latest_block = await w3.eth.block_number

    if end_block > latest_block:
        raise ValueError(f"end_block cannot exceed the latest block: {latest_block}.")

    total_transfers_saved = 0
    batches_processed = 0

    # Process only the requested block range.
    while current_block <= end_block:

        batch_end = min(
            current_block + batch_size - 1,
            end_block,
        )

        transfers = await get_recent_usdc_transfers(
            from_block=current_block,
            to_block=batch_end,
        )

        # Save transfers before updating the checkpoint.
        save_result = await save_usdc_transfers(transfers)
        saved_count = save_result["inserted"]

        # Update checkpoint only after successful saving.
        await update_sync_metadata(batch_end)

        total_transfers_saved += saved_count
        batches_processed += 1

        print(
            f"Synced blocks {current_block} - {batch_end} | "
            f"Transfers saved: {saved_count}"
        )

        current_block = batch_end + 1

    return {
        "success": True,
        "message": "USDC synchronization completed.",
        "batches_processed": batches_processed,
        "new_transfers_saved": total_transfers_saved,
        "last_synced_block": end_block,
        "latest_block": latest_block,
    }


async def sync_usdc_to_latest(
    start_block: int | None = None,
    batch_size: int = 10,
):
    if batch_size < 1 or batch_size > 10:
        raise ValueError("Batch size must be between 1 and 10.")

    w3 = get_web3()

    # Get the latest Ethereum block.
    latest_block = await w3.eth.block_number

    # Read the last synchronized block from MongoDB.
    metadata = await get_sync_metadata()
    last_synced_block = metadata["last_synced_block"]

    # Determine where synchronization should begin.
    if last_synced_block is not None:
        next_block = last_synced_block + 1
    elif start_block is not None:
        next_block = start_block
    else:
        raise ValueError("Provide a start_block for the first synchronization.")

    # Nothing new to synchronize.
    if next_block > latest_block:
        return {
            "success": True,
            "message": "Already synchronized with the latest block.",
            "last_synced_block": last_synced_block,
            "latest_block": latest_block,
            "new_transfers_saved": 0,
        }

    # Limit each request to a maximum of 20 batches.
    max_batches = 20
    max_blocks = batch_size * max_batches

    end_block = min(
        next_block + max_blocks - 1,
        latest_block,
    )

    # Synchronize only the bounded block range.
    result = await sync_usdc_transfers(
        start_block=start_block,
        end_block=end_block,
        batch_size=batch_size,
    )

    result["latest_block"] = latest_block
    result["remaining_blocks"] = max(
        0,
        latest_block - result["last_synced_block"],
    )

    result["message"] = (
        "USDC synchronization batch completed."
        if result["remaining_blocks"] > 0
        else "USDC synchronization completed. You are up to date."
    )

    return result
