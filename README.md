# MagicEden NFT Buyer

A Python script that allows you to buy NFTs directly from MagicEden's smart contract using both SOL and USDC payments.

## Features

- Direct interaction with MagicEden's M2 smart contract (M2mx93ekt1fmXSVkTrUL9xVFHkmME8HTUi5Cyc5aF7K)
- Support for both SOL and USDC payments
- Secure private key handling
- Transaction validation and error handling
- Built with Solders for optimal performance

## Installation

1. Clone or download this repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

```python
from nft_buyer import MagicEdenBuyer

# Initialize the buyer
buyer = MagicEdenBuyer(
    private_key="your_private_key_here",
    rpc_url="https://api.mainnet-beta.solana.com"  # or your preferred RPC
)

# Buy NFT with SOL
result = buyer.buy_nft(
    mint_address="NFT_MINT_ADDRESS",
    price_sol=1.5,  # Price in SOL
    payment_token="SOL"
)

# Buy NFT with USDC
result = buyer.buy_nft(
    mint_address="NFT_MINT_ADDRESS",
    price_usdc=150.0,  # Price in USDC
    payment_token="USDC"
)
```

## Configuration

Create a `.env` file in the project root:

```
PRIVATE_KEY=your_wallet_private_key
RPC_URL=https://api.mainnet-beta.solana.com
USDC_MINT=EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
```

## Security Notes

- Never commit your private key to version control
- Use environment variables or secure key management
- Test on devnet before using on mainnet
- Always verify transaction details before signing

## Disclaimer

This software is provided as-is. Use at your own risk. Always verify transactions and test thoroughly before using with real funds.