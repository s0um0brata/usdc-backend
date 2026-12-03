from app.database.transfer_repository import get_global_usdc_analytics


async def get_dashboard_analytics_context():
    """
    Retrieve real USDC analytics data for the AI Assistant.
    """

    analytics = await get_global_usdc_analytics()

    return {
        "data_source": "MongoDB - token_transfers collection",
        "network": "Ethereum Mainnet",
        "token": "USD Coin (USDC)",
        "contract_address": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "decimals": 6,
        "analytics": analytics,
    }
