import os

from dotenv import load_dotenv
from web3 import AsyncWeb3, AsyncHTTPProvider

load_dotenv()

ETHEREUM_RPC_URL = os.getenv("ETHEREUM_RPC_URL")

w3: AsyncWeb3 | None = None


async def connect_to_ethereum():
    global w3

    if not ETHEREUM_RPC_URL:
        raise ValueError("ETHEREUM_RPC_URL is missing from .env")

    provider = AsyncHTTPProvider(ETHEREUM_RPC_URL)

    w3 = AsyncWeb3(provider)

    # Verify RPC connection
    connected = await w3.is_connected()

    if not connected:
        raise ConnectionError("Unable to connect to Ethereum Mainnet")

    # Verify Ethereum network
    chain_id = await w3.eth.chain_id

    if chain_id != 1:
        raise ConnectionError(
            f"Incorrect network. Expected Ethereum Mainnet (1), got {chain_id}"
        )

    # Retrieve latest block
    latest_block = await w3.eth.block_number

    print("Ethereum Mainnet connected successfully!")
    print(f"Chain ID: {chain_id}")
    print(f"Latest Block: {latest_block}")


def get_web3():
    if w3 is None:
        raise RuntimeError("Ethereum connection is not initialized")

    return w3


async def close_ethereum_connection():
    global w3

    if w3 is not None:
        await w3.provider.disconnect()
        w3 = None

        print("Ethereum connection closed.")
