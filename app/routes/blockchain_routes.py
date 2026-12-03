from fastapi import APIRouter, HTTPException, Query

from app.blockchain.ethereum import get_web3

router = APIRouter(prefix="/api/blockchain", tags=["Blockchain"])


@router.get("/network")
async def get_network_info():
    try:
        w3 = get_web3()

        chain_id = await w3.eth.chain_id
        latest_block = await w3.eth.get_block("latest")

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "chain_id": chain_id,
            "latest_block": {
                "number": latest_block["number"],
                "hash": latest_block["hash"].hex(),
                "timestamp": latest_block["timestamp"],
                "transactions": len(latest_block["transactions"]),
                "gas_used": latest_block["gasUsed"],
                "gas_limit": latest_block["gasLimit"],
            },
        }

    except Exception as error:
        raise HTTPException(
            status_code=503, detail=f"Unable to retrieve Ethereum data: {str(error)}"
        )


@router.get("/blocks")
async def get_latest_blocks(
    limit: int = Query(default=10, ge=1, le=20),
):
    try:
        w3 = get_web3()

        latest_block_number = await w3.eth.block_number

        blocks = []

        for block_number in range(
            latest_block_number,
            max(latest_block_number - limit, -1),
            -1,
        ):
            block = await w3.eth.get_block(block_number)

            blocks.append(
                {
                    "number": block["number"],
                    "hash": block["hash"].hex(),
                    "parent_hash": block["parentHash"].hex(),
                    "timestamp": block["timestamp"],
                    "miner": block["miner"],
                    "transactions": len(block["transactions"]),
                    "gas_used": block["gasUsed"],
                    "gas_limit": block["gasLimit"],
                    "base_fee_per_gas": block.get("baseFeePerGas"),
                }
            )

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "latest_block": latest_block_number,
            "total_blocks": len(blocks),
            "blocks": blocks,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve Ethereum blocks: {str(error)}",
        )


@router.get("/blocks/{block_number}")
async def get_block_details(block_number: int):
    try:
        if block_number < 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid block number",
            )

        w3 = get_web3()
        block = await w3.eth.get_block(block_number)

        return {
            "success": True,
            "network": "Ethereum Mainnet",
            "block": {
                "number": block["number"],
                "hash": block["hash"].hex(),
                "parent_hash": block["parentHash"].hex(),
                "timestamp": block["timestamp"],
                "miner": block["miner"],
                "transactions": len(block["transactions"]),
                "gas_used": block["gasUsed"],
                "gas_limit": block["gasLimit"],
                "base_fee_per_gas": block.get("baseFeePerGas"),
            },
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve block details: {str(error)}",
        )
