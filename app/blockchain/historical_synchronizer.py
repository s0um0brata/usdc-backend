from app.blockchain.ethereum import get_web3
from app.blockchain.usdc import get_recent_usdc_transfers
from app.database.sync_repository import (
    get_historical_sync_metadata,
    update_historical_sync_metadata,
)
from app.database.transfer_repository import save_usdc_transfers

# USDC contract deployment block on Ethereum Mainnet
USDC_DEPLOYMENT_BLOCK = 6082465


async def sync_historical_usdc_transfers(
    batch_size: int = 10,
    max_batches: int = 10,
):
    """
    Synchronize a limited number of historical USDC batches.

    Each RPC request processes at most 10 blocks.
    Progress is saved independently from live synchronization.
    """

    if batch_size < 1 or batch_size > 10:
        raise ValueError("Batch size must be between 1 and 10.")

    if max_batches < 1 or max_batches > 100:
        raise ValueError("Max batches must be between 1 and 100.")

    w3 = get_web3()

    metadata = await get_historical_sync_metadata()
    last_synced_block = metadata["last_synced_block"]

    if last_synced_block is None:
        current_block = USDC_DEPLOYMENT_BLOCK
    else:
        current_block = last_synced_block + 1

    latest_block = await w3.eth.block_number

    if current_block > latest_block:
        return {
            "success": True,
            "message": "Historical synchronization is up to date.",
            "batches_processed": 0,
            "new_transfers_saved": 0,
            "last_synced_block": last_synced_block,
            "latest_block": latest_block,
        }

    total_transfers_saved = 0
    batches_processed = 0

    while current_block <= latest_block and batches_processed < max_batches:
        batch_end = min(
            current_block + batch_size - 1,
            latest_block,
        )

        transfers = await get_recent_usdc_transfers(
            from_block=current_block,
            to_block=batch_end,
        )

        save_result = await save_usdc_transfers(transfers)

        await update_historical_sync_metadata(batch_end)

        saved_count = save_result["inserted"]

        total_transfers_saved += saved_count
        batches_processed += 1

        print(
            f"Historical sync: {current_block} - {batch_end} | "
            f"New transfers: {saved_count}"
        )

        current_block = batch_end + 1

    metadata = await get_historical_sync_metadata()

    return {
        "success": True,
        "message": "Historical synchronization batch completed.",
        "batches_processed": batches_processed,
        "new_transfers_saved": total_transfers_saved,
        "last_synced_block": metadata["last_synced_block"],
        "latest_block": latest_block,
        "remaining_blocks": max(
            0,
            latest_block - metadata["last_synced_block"],
        ),
    }
