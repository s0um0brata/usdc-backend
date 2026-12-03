from app.blockchain.ethereum import get_web3
from decimal import Decimal

from app.blockchain.usdc import (
    USDC_CONTRACT_ADDRESS,
    USDC_ABI,
)

MULTICALL3_ADDRESS = "0xcA11bde05977b3631167028862bE2a173976CA11"

MULTICALL3_ABI = [
    {
        "inputs": [],
        "name": "getBlockNumber",
        "outputs": [
            {
                "internalType": "uint256",
                "name": "blockNumber",
                "type": "uint256",
            }
        ],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [
            {
                "components": [
                    {
                        "internalType": "address",
                        "name": "target",
                        "type": "address",
                    },
                    {
                        "internalType": "bool",
                        "name": "allowFailure",
                        "type": "bool",
                    },
                    {
                        "internalType": "bytes",
                        "name": "callData",
                        "type": "bytes",
                    },
                ],
                "internalType": "struct Multicall3.Call3[]",
                "name": "calls",
                "type": "tuple[]",
            }
        ],
        "name": "aggregate3",
        "outputs": [
            {
                "components": [
                    {
                        "internalType": "bool",
                        "name": "success",
                        "type": "bool",
                    },
                    {
                        "internalType": "bytes",
                        "name": "returnData",
                        "type": "bytes",
                    },
                ],
                "internalType": "struct Multicall3.Result[]",
                "name": "returnData",
                "type": "tuple[]",
            }
        ],
        "stateMutability": "payable",
        "type": "function",
    },
]


async def get_multicall3_block_number():
    """
    Verify Multicall3 availability and retrieve its block number.
    """

    w3 = get_web3()

    contract_address = w3.to_checksum_address(MULTICALL3_ADDRESS)

    contract = w3.eth.contract(
        address=contract_address,
        abi=MULTICALL3_ABI,
    )

    block_number = await contract.functions.getBlockNumber().call()

    return {
        "contract_address": contract_address,
        "block_number": block_number,
    }


async def get_usdc_balances_batch(wallet_addresses: list[str]):
    """
    Retrieve multiple USDC wallet balances using Multicall3.

    Maximum batch size: 100 wallets.
    """

    if not wallet_addresses:
        return []

    if len(wallet_addresses) > 100:
        raise ValueError("A batch cannot contain more than 100 wallets.")

    w3 = get_web3()

    multicall_contract = w3.eth.contract(
        address=w3.to_checksum_address(MULTICALL3_ADDRESS),
        abi=MULTICALL3_ABI,
    )

    usdc_contract = w3.eth.contract(
        address=w3.to_checksum_address(USDC_CONTRACT_ADDRESS),
        abi=USDC_ABI,
    )

    calls = []
    normalized_addresses = []

    for wallet_address in wallet_addresses:
        wallet_checksum = w3.to_checksum_address(wallet_address)

        call_data = usdc_contract.functions.balanceOf(
            wallet_checksum
        )._encode_transaction_data()

        calls.append(
            (
                w3.to_checksum_address(USDC_CONTRACT_ADDRESS),
                True,
                call_data,
            )
        )

        normalized_addresses.append(wallet_checksum)

    results = await multicall_contract.functions.aggregate3(calls).call()

    balances = []

    for wallet_address, (success, return_data) in zip(
        normalized_addresses,
        results,
    ):
        if not success:
            balances.append(
                {
                    "wallet_address": wallet_address,
                    "success": False,
                    "balance_raw": None,
                    "balance": None,
                }
            )
            continue

        balance_raw = w3.codec.decode(
            ["uint256"],
            return_data,
        )[0]

        balance = Decimal(balance_raw) / Decimal(10**6)

        balances.append(
            {
                "wallet_address": wallet_address,
                "success": True,
                "balance_raw": str(balance_raw),
                "balance": str(balance),
            }
        )

    return balances
