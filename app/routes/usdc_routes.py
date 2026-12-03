from fastapi import APIRouter, HTTPException, Query

from app.blockchain.usdc import (
    get_usdc_contract_info,
    get_recent_usdc_transfers,
    get_usdc_wallet_balance,
)

from app.database.transfer_repository import (
    save_usdc_transfers,
    get_saved_usdc_transfers,
    get_wallet_usdc_transfers,
    get_wallet_usdc_analytics,
    get_global_usdc_analytics,
    get_tracked_usdc_wallets,
    search_usdc_transfers,
)

from app.blockchain.synchronizer import sync_usdc_transfers

from app.blockchain.historical_synchronizer import (
    sync_historical_usdc_transfers,
)

from app.blockchain.multicall import get_multicall3_block_number

from app.blockchain.multicall import get_usdc_balances_batch

import random

from app.database.transfer_repository import (
    get_tracked_usdc_wallets,
)

from app.blockchain.multicall import (
    get_usdc_balances_batch,
)

router = APIRouter(prefix="/api/usdc", tags=["USDC Token"])


@router.get("/info")
async def get_usdc_info():
    try:
        token_info = await get_usdc_contract_info()

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "token": token_info,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve USDC information: {str(error)}",
        )


@router.get("/transfers")
async def get_usdc_transfers(
    from_block: int = Query(..., ge=0),
    to_block: int = Query(..., ge=0),
    limit: int = Query(50, ge=1, le=1000),
):
    try:
        if from_block > to_block:
            raise HTTPException(
                status_code=400,
                detail="from_block cannot be greater than to_block",
            )

        if to_block - from_block > 100:
            raise HTTPException(
                status_code=400,
                detail="Block range cannot exceed 100 blocks",
            )

        # Retrieve all matching USDC Transfer events
        transfers = await get_recent_usdc_transfers(
            from_block=from_block,
            to_block=to_block,
        )

        # Save all retrieved transfers into MongoDB
        storage_result = await save_usdc_transfers(transfers)

        # Limit only the API response, not database storage
        limited_transfers = transfers[:limit]

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "block_range": {
                "from_block": from_block,
                "to_block": to_block,
            },
            "total_transfers": len(transfers),
            "returned_transfers": len(limited_transfers),
            "limit": limit,
            "database": {
                "collection": "token_transfers",
                **storage_result,
            },
            "transfers": limited_transfers,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve or save USDC transfers: {str(error)}",
        )


@router.get("/saved-transfers")
async def get_saved_transfers(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    try:
        result = await get_saved_usdc_transfers(
            page=page,
            limit=limit,
        )

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            **result,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve saved USDC transfers: {str(error)}",
        )


@router.get("/wallet/{wallet_address}/transfers")
async def get_wallet_transfers(
    wallet_address: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    try:
        result = await get_wallet_usdc_transfers(
            wallet_address=wallet_address,
            page=page,
            limit=limit,
        )

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            **result,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve wallet transfers: {str(error)}",
        )


@router.get("/wallet/{wallet_address}/analytics")
async def get_wallet_analytics(wallet_address: str):
    try:
        analytics = await get_wallet_usdc_analytics(
            wallet_address=wallet_address,
        )

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "analytics": analytics,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve wallet analytics: {str(error)}",
        )


@router.get("/analytics")
async def get_global_analytics():
    try:
        analytics = await get_global_usdc_analytics()

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "token": "USDC",
            "analytics": analytics,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve global USDC analytics: {str(error)}",
        )


@router.post("/sync")
async def synchronize_usdc(
    start_block: int | None = Query(default=None, ge=0),
    end_block: int = Query(..., ge=0),
    batch_size: int = Query(default=10, ge=1, le=10),
):
    try:
        result = await sync_usdc_transfers(
            start_block=start_block,
            end_block=end_block,
            batch_size=batch_size,
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"USDC synchronization failed: {str(error)}",
        )


@router.post("/sync/latest")
async def synchronize_usdc_to_latest(
    start_block: int | None = Query(default=None, ge=0),
    batch_size: int = Query(default=10, ge=1, le=10),
):
    try:
        from app.blockchain.synchronizer import sync_usdc_to_latest

        result = await sync_usdc_to_latest(
            start_block=start_block,
            batch_size=batch_size,
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Incremental synchronization failed: {str(error)}",
        )


@router.post("/sync/historical")
async def synchronize_historical_usdc(
    batch_size: int = Query(default=10, ge=1, le=10),
    max_batches: int = Query(default=10, ge=1, le=100),
):
    try:
        result = await sync_historical_usdc_transfers(
            batch_size=batch_size,
            max_batches=max_batches,
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Historical USDC synchronization failed: {str(error)}",
        )


@router.get("/tracked-wallets")
async def get_tracked_wallets():
    try:
        result = await get_tracked_usdc_wallets()

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "token": "USDC",
            **result,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve tracked USDC wallets: {str(error)}",
        )


@router.get("/wallet/{wallet_address}/balance")
async def get_wallet_balance(wallet_address: str):
    try:
        balance = await get_usdc_wallet_balance(wallet_address)

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "balance": balance,
        }

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid Ethereum wallet address.",
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve wallet USDC balance: {str(error)}",
        )


@router.get("/multicall/status")
async def get_multicall_status():
    try:
        result = await get_multicall3_block_number()

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "multicall3": result,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to verify Multicall3: {str(error)}",
        )


@router.get("/multicall/test-balances")
async def test_multicall_balances():
    test_wallets = [
        "0xc66C742fE1Cc22f9aa9aD5FcFA3a01Da26707234",
        "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
        "0x00000000000000171ede64904551eedf3c6c9788",
        "0x00000000000014aa86c5d3c41765bb24e11bd701",
        "0x000000000000c9b3e2c3ec88b1b4c0cd853f4321",
    ]

    try:
        balances = await get_usdc_balances_batch(test_wallets)

        successful_calls = sum(1 for item in balances if item["success"])

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "method": "Multicall3 aggregate3",
            "requested_wallets": len(test_wallets),
            "successful_calls": successful_calls,
            "failed_calls": len(balances) - successful_calls,
            "balances": balances,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Multicall3 balance test failed: {str(error)}",
        )


@router.get("/holders/sample")
async def get_usdc_holder_analytics(
    sample_size: int = Query(default=50, ge=1, le=100),
):
    try:
        tracked_data = await get_tracked_usdc_wallets()

        all_wallets = tracked_data["wallets"]

        if not all_wallets:
            return {
                "success": True,
                "total_tracked_wallets": 0,
                "sampled_wallets": 0,
                "holders": [],
            }

        selected_wallets = random.sample(
            all_wallets,
            min(sample_size, len(all_wallets)),
        )

        balances = await get_usdc_balances_batch(selected_wallets)

        successful_balances = [item for item in balances if item["success"]]

        ranked_holders = sorted(
            successful_balances,
            key=lambda item: int(item["balance_raw"]),
            reverse=True,
        )

        for rank, holder in enumerate(ranked_holders, start=1):
            holder["rank"] = rank

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "token": "USDC",
            "scope": "Random sample of tracked wallets",
            "total_tracked_wallets": len(all_wallets),
            "sampled_wallets": len(selected_wallets),
            "successful_calls": len(successful_balances),
            "failed_calls": len(balances) - len(successful_balances),
            "holders": ranked_holders,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve USDC holder analytics: {str(error)}",
        )


@router.get("/search")
async def search_transfers(
    query: str = Query(..., min_length=1, max_length=100),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    try:
        result = await search_usdc_transfers(
            search_query=query,
            page=page,
            limit=limit,
        )

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            **result,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to search USDC transfers: {str(error)}",
        )
