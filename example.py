#!/usr/bin/env python3
"""
Example usage of MagicEden NFT Buyer

This script demonstrates how to buy NFTs using both SOL and USDC payments.
"""

import asyncio
import json
import os
from loguru import logger
from nft_buyer import MagicEdenBuyer

async def buy_nft_example():
    """Example function showing how to buy an NFT"""
    
    # Configuration - Replace with your actual values
    PRIVATE_KEY = os.getenv("PRIVATE_KEY")  # Your wallet's private key (base58 encoded)
    NFT_MINT_ADDRESS = "YOUR_NFT_MINT_ADDRESS_HERE"  # The NFT you want to buy
    PRICE_SOL = 1.5  # Price in SOL
    PRICE_USDC = 150.0  # Price in USDC
    
    if not PRIVATE_KEY:
        logger.error("Please set PRIVATE_KEY environment variable")
        return
    
    # Initialize the buyer
    buyer = MagicEdenBuyer(PRIVATE_KEY)
    
    try:
        # Check wallet balances
        logger.info("Checking wallet balances...")
        sol_balance = await buyer.get_wallet_balance("SOL")
        usdc_balance = await buyer.get_wallet_balance("USDC")
        
        logger.info(f"SOL Balance: {sol_balance:.4f} SOL")
        logger.info(f"USDC Balance: {usdc_balance:.2f} USDC")
        
        # Example 1: Buy NFT with SOL
        logger.info("\n=== Buying NFT with SOL ===")
        if sol_balance >= PRICE_SOL:
            result_sol = await buyer.buy_nft(
                mint_address=NFT_MINT_ADDRESS,
                price=PRICE_SOL,
                payment_token="SOL"
            )
            
            if result_sol["success"]:
                logger.success(f"✅ NFT purchased with SOL!")
                logger.info(f"Transaction: https://solscan.io/tx/{result_sol['signature']}")
            else:
                logger.error(f"❌ SOL purchase failed: {result_sol.get('error')}")
        else:
            logger.warning(f"Insufficient SOL balance. Need {PRICE_SOL}, have {sol_balance}")
        
        # Example 2: Buy NFT with USDC
        logger.info("\n=== Buying NFT with USDC ===")
        if usdc_balance >= PRICE_USDC:
            result_usdc = await buyer.buy_nft(
                mint_address=NFT_MINT_ADDRESS,
                price=PRICE_USDC,
                payment_token="USDC"
            )
            
            if result_usdc["success"]:
                logger.success(f"✅ NFT purchased with USDC!")
                logger.info(f"Transaction: https://solscan.io/tx/{result_usdc['signature']}")
            else:
                logger.error(f"❌ USDC purchase failed: {result_usdc.get('error')}")
        else:
            logger.warning(f"Insufficient USDC balance. Need {PRICE_USDC}, have {usdc_balance}")
            
    except Exception as e:
        logger.error(f"Error during NFT purchase: {e}")
    
    finally:
        await buyer.close()

async def get_nft_info_example():
    """Example function showing how to get NFT listing information"""
    
    PRIVATE_KEY = os.getenv("PRIVATE_KEY")
    NFT_MINT_ADDRESS = "YOUR_NFT_MINT_ADDRESS_HERE"
    
    if not PRIVATE_KEY:
        logger.error("Please set PRIVATE_KEY environment variable")
        return
    
    buyer = MagicEdenBuyer(PRIVATE_KEY)
    
    try:
        logger.info(f"Getting listing info for NFT: {NFT_MINT_ADDRESS}")
        listing_info = await buyer.get_nft_listing_info(NFT_MINT_ADDRESS)
        
        logger.info("NFT Listing Information:")
        logger.info(f"  Seller: {listing_info['seller']}")
        logger.info(f"  Price: {listing_info['price']} SOL")
        logger.info(f"  Auction House: {listing_info['auction_house']}")
        logger.info(f"  Token Account: {listing_info['token_account']}")
        
    except Exception as e:
        logger.error(f"Error getting NFT info: {e}")
    
    finally:
        await buyer.close()

def main():
    """Main function with menu options"""
    
    print("🎨 MagicEden NFT Buyer Example")
    print("==============================")
    print("1. Buy NFT (with balance check)")
    print("2. Get NFT listing information")
    print("3. Exit")
    
    choice = input("\nSelect an option (1-3): ").strip()
    
    if choice == "1":
        print("\n⚠️  WARNING: This will attempt to buy an NFT with real money!")
        print("Make sure you have set the correct NFT_MINT_ADDRESS in the code.")
        confirm = input("Are you sure you want to continue? (yes/no): ").strip().lower()
        
        if confirm == "yes":
            asyncio.run(buy_nft_example())
        else:
            print("Purchase cancelled.")
    
    elif choice == "2":
        asyncio.run(get_nft_info_example())
    
    elif choice == "3":
        print("Goodbye!")
    
    else:
        print("Invalid option. Please try again.")
        main()

if __name__ == "__main__":
    # Set up logging
    logger.remove()  # Remove default handler
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    main()