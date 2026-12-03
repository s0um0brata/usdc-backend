from decimal import Decimal

from app.blockchain.ethereum import get_web3

USDC_CONTRACT_ADDRESS = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"


# Minimal ERC-20 ABI
USDC_ABI = [
    {
        "type": "function",
        "name": "name",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
    },
    {
        "type": "function",
        "name": "symbol",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "string"}],
    },
    {
        "type": "function",
        "name": "decimals",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint8"}],
    },
    {
        "type": "function",
        "name": "totalSupply",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "type": "function",
        "name": "balanceOf",
        "stateMutability": "view",
        "inputs": [
            {
                "name": "account",
                "type": "address",
            }
        ],
        "outputs": [
            {
                "name": "",
                "type": "uint256",
            }
        ],
    },
    {
        "anonymous": False,
        "inputs": [
            {
                "indexed": True,
                "name": "from",
                "type": "address",
            },
            {
                "indexed": True,
                "name": "to",
                "type": "address",
            },
            {
                "indexed": False,
                "name": "value",
                "type": "uint256",
            },
        ],
        "name": "Transfer",
        "type": "event",
    },
]


async def get_usdc_contract_info():

    w3 = get_web3()

    contract_address = w3.to_checksum_address(USDC_CONTRACT_ADDRESS)

    contract = w3.eth.contract(
        address=contract_address,
        abi=USDC_ABI,
    )

    # Read contract information
    name = await contract.functions.name().call()
    symbol = await contract.functions.symbol().call()
    decimals = await contract.functions.decimals().call()

    total_supply_raw = await contract.functions.totalSupply().call()

    total_supply = Decimal(total_supply_raw) / (Decimal(10) ** decimals)

    return {
        "contract_address": contract_address,
        "name": name,
        "symbol": symbol,
        "decimals": decimals,
        "total_supply_raw": str(total_supply_raw),
        "total_supply": str(total_supply),
    }


async def get_recent_usdc_transfers(from_block: int, to_block: int):
    w3 = get_web3()

    contract_address = w3.to_checksum_address(USDC_CONTRACT_ADDRESS)

    contract = w3.eth.contract(
        address=contract_address,
        abi=USDC_ABI,
    )

    transfer_logs = await contract.events.Transfer.get_logs(
        from_block=from_block,
        to_block=to_block,
    )

    transfers = []
    block_timestamps = {}

    for log in transfer_logs:
        args = log["args"]
        block_number = log["blockNumber"]

        if block_number not in block_timestamps:
            block = await w3.eth.get_block(block_number)
            block_timestamps[block_number] = block["timestamp"]

        raw_value = args["value"]
        amount = Decimal(raw_value) / Decimal(10**6)

        transfers.append(
            {
                "transaction_hash": log["transactionHash"].hex(),
                "log_index": log["logIndex"],
                "block_number": block_number,
                "block_timestamp": block_timestamps[block_number],
                "from_address": args["from"],
                "to_address": args["to"],
                "amount_raw": str(raw_value),
                "amount": str(amount),
            }
        )

    return transfers


async def get_usdc_wallet_balance(wallet_address: str):
    """
    Retrieve the current USDC balance of an Ethereum wallet.
    """

    w3 = get_web3()

    contract_address = w3.to_checksum_address(USDC_CONTRACT_ADDRESS)

    wallet_checksum = w3.to_checksum_address(wallet_address)

    contract = w3.eth.contract(
        address=contract_address,
        abi=USDC_ABI,
    )

    balance_raw = await contract.functions.balanceOf(wallet_checksum).call()

    decimals = 6

    balance = Decimal(balance_raw) / (Decimal(10) ** decimals)

    return {
        "wallet_address": wallet_checksum,
        "balance_raw": str(balance_raw),
        "balance": str(balance),
        "token": "USDC",
    }
