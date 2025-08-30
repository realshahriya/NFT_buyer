#!/usr/bin/env python3
"""
MagicEden NFT Buyer
A Python script to buy NFTs directly from MagicEden's smart contract using SOL or USDC.

Author: AI Assistant
Version: 1.0.0
"""

import os
import json
import time
from typing import Optional, Dict, Any, Union
from dataclasses import dataclass
from loguru import logger
from dotenv import load_dotenv

# Solana imports
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer
from solders.transaction import Transaction
from solders.message import Message
from solders.instruction import Instruction, AccountMeta
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
from solders.rpc.requests import SendTransactionRequest
from solders.rpc.responses import SendTransactionResp
from solders.hash import Hash
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed, Finalized
from solana.rpc.types import TxOpts
import base58
import requests

# Load environment variables
load_dotenv()

@dataclass
class NFTPurchaseConfig:
    """Configuration for NFT purchase"""
    mint_address: str
    price: float
    payment_token: str  # "SOL" or "USDC"
    seller_address: Optional[str] = None
    auction_house: Optional[str] = None
    max_retries: int = 3
    timeout: int = 30

class MagicEdenBuyer:
    """MagicEden NFT Buyer using direct smart contract interaction"""
    
    # Constants
    MAGICEDEN_PROGRAM_ID = Pubkey.from_string("M2mx93ekt1fmXSVkTrUL9xVFHkmME8HTUi5Cyc5aF7K")
    USDC_MINT = Pubkey.from_string("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v")
    TOKEN_PROGRAM_ID = Pubkey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
    ASSOCIATED_TOKEN_PROGRAM_ID = Pubkey.from_string("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
    SYSTEM_PROGRAM_ID = Pubkey.from_string("11111111111111111111111111111111")
    RENT_PROGRAM_ID = Pubkey.from_string("SysvarRent111111111111111111111111111111111")
    
    # Default auction house (MagicEden's main auction house)
    DEFAULT_AUCTION_HOUSE = Pubkey.from_string("E8cU1WiRWjanGxmn96ewBgk9vPTcL6AEZ1t6F6fkgUWe")
    
    def __init__(self, private_key: str, rpc_url: str = None):
        """Initialize the MagicEden buyer
        
        Args:
            private_key: Base58 encoded private key
            rpc_url: Solana RPC endpoint URL
        """
        self.private_key = private_key
        self.rpc_url = rpc_url or os.getenv("RPC_URL", "https://api.mainnet-beta.solana.com")
        
        # Initialize keypair
        try:
            private_key_bytes = base58.b58decode(private_key)
            self.keypair = Keypair.from_bytes(private_key_bytes)
            self.wallet_pubkey = self.keypair.pubkey()
            logger.info(f"Initialized wallet: {self.wallet_pubkey}")
        except Exception as e:
            logger.error(f"Failed to initialize keypair: {e}")
            raise ValueError("Invalid private key format")
        
        # Initialize RPC client
        self.client = AsyncClient(self.rpc_url)
        
    async def get_nft_listing_info(self, mint_address: str) -> Dict[str, Any]:
        """Get NFT listing information from MagicEden API
        
        Args:
            mint_address: NFT mint address
            
        Returns:
            Dict containing listing information
        """
        try:
            url = f"https://api-mainnet.magiceden.dev/v2/tokens/{mint_address}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            token_data = response.json()
            
            if not token_data.get("listings"):
                raise ValueError("NFT is not currently listed for sale")
            
            # Get the first listing (lowest price)
            listing = token_data["listings"][0]
            
            return {
                "seller": listing["seller"],
                "price": listing["price"],
                "auction_house": listing.get("auctionHouse", str(self.DEFAULT_AUCTION_HOUSE)),
                "token_account": listing.get("tokenAddress"),
                "token_size": listing.get("tokenSize", 1)
            }
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch NFT listing info: {e}")
            raise
        except Exception as e:
            logger.error(f"Error processing listing info: {e}")
            raise
    
    def _get_associated_token_address(self, owner: Pubkey, mint: Pubkey) -> Pubkey:
        """Get associated token account address
        
        Args:
            owner: Owner's public key
            mint: Token mint public key
            
        Returns:
            Associated token account public key
        """
        seeds = [
            bytes(owner),
            bytes(self.TOKEN_PROGRAM_ID),
            bytes(mint)
        ]
        
        address, _ = Pubkey.find_program_address(
            seeds, self.ASSOCIATED_TOKEN_PROGRAM_ID
        )
        return address
    
    def _create_buy_instruction_sol(self, config: NFTPurchaseConfig, listing_info: Dict[str, Any]) -> Instruction:
        """Create buy instruction for SOL payment
        
        Args:
            config: Purchase configuration
            listing_info: NFT listing information
            
        Returns:
            Solana instruction for buying with SOL
        """
        mint_pubkey = Pubkey.from_string(config.mint_address)
        seller_pubkey = Pubkey.from_string(listing_info["seller"])
        auction_house_pubkey = Pubkey.from_string(listing_info["auction_house"])
        
        # Calculate price in lamports
        price_lamports = int(config.price * 1_000_000_000)
        
        # Get associated token accounts
        buyer_token_account = self._get_associated_token_address(self.wallet_pubkey, mint_pubkey)
        seller_token_account = Pubkey.from_string(listing_info["token_account"])
        
        # Create instruction data for buy_v2
        instruction_data = bytearray()
        instruction_data.extend([102, 6, 61, 18, 1, 218, 235, 234])  # buy_v2 discriminator
        instruction_data.extend(price_lamports.to_bytes(8, 'little'))  # price
        instruction_data.extend((1).to_bytes(8, 'little'))  # token_size
        
        # Account metas for buy_v2 instruction
        accounts = [
            AccountMeta(self.wallet_pubkey, is_signer=True, is_writable=True),  # buyer
            AccountMeta(seller_pubkey, is_signer=False, is_writable=True),  # seller
            AccountMeta(mint_pubkey, is_signer=False, is_writable=False),  # token_mint
            AccountMeta(buyer_token_account, is_signer=False, is_writable=True),  # buyer_token_account
            AccountMeta(seller_token_account, is_signer=False, is_writable=True),  # seller_token_account
            AccountMeta(auction_house_pubkey, is_signer=False, is_writable=False),  # auction_house
            AccountMeta(self.TOKEN_PROGRAM_ID, is_signer=False, is_writable=False),  # token_program
            AccountMeta(self.SYSTEM_PROGRAM_ID, is_signer=False, is_writable=False),  # system_program
            AccountMeta(self.RENT_PROGRAM_ID, is_signer=False, is_writable=False),  # rent
        ]
        
        return Instruction(
            program_id=self.MAGICEDEN_PROGRAM_ID,
            accounts=accounts,
            data=bytes(instruction_data)
        )
    
    def _create_buy_instruction_usdc(self, config: NFTPurchaseConfig, listing_info: Dict[str, Any]) -> Instruction:
        """Create buy instruction for USDC payment
        
        Args:
            config: Purchase configuration
            listing_info: NFT listing information
            
        Returns:
            Solana instruction for buying with USDC
        """
        mint_pubkey = Pubkey.from_string(config.mint_address)
        seller_pubkey = Pubkey.from_string(listing_info["seller"])
        auction_house_pubkey = Pubkey.from_string(listing_info["auction_house"])
        
        # Calculate price in USDC (6 decimals)
        price_usdc = int(config.price * 1_000_000)
        
        # Get associated token accounts
        buyer_nft_account = self._get_associated_token_address(self.wallet_pubkey, mint_pubkey)
        seller_nft_account = Pubkey.from_string(listing_info["token_account"])
        buyer_usdc_account = self._get_associated_token_address(self.wallet_pubkey, self.USDC_MINT)
        seller_usdc_account = self._get_associated_token_address(seller_pubkey, self.USDC_MINT)
        
        # Create instruction data for USDC buy
        instruction_data = bytearray()
        instruction_data.extend([102, 6, 61, 18, 1, 218, 235, 234])  # buy_v2 discriminator
        instruction_data.extend(price_usdc.to_bytes(8, 'little'))  # price
        instruction_data.extend((1).to_bytes(8, 'little'))  # token_size
        
        # Account metas for USDC buy instruction
        accounts = [
            AccountMeta(self.wallet_pubkey, is_signer=True, is_writable=True),  # buyer
            AccountMeta(seller_pubkey, is_signer=False, is_writable=True),  # seller
            AccountMeta(mint_pubkey, is_signer=False, is_writable=False),  # token_mint
            AccountMeta(buyer_nft_account, is_signer=False, is_writable=True),  # buyer_token_account
            AccountMeta(seller_nft_account, is_signer=False, is_writable=True),  # seller_token_account
            AccountMeta(self.USDC_MINT, is_signer=False, is_writable=False),  # payment_mint
            AccountMeta(buyer_usdc_account, is_signer=False, is_writable=True),  # buyer_payment_account
            AccountMeta(seller_usdc_account, is_signer=False, is_writable=True),  # seller_payment_account
            AccountMeta(auction_house_pubkey, is_signer=False, is_writable=False),  # auction_house
            AccountMeta(self.TOKEN_PROGRAM_ID, is_signer=False, is_writable=False),  # token_program
            AccountMeta(self.SYSTEM_PROGRAM_ID, is_signer=False, is_writable=False),  # system_program
            AccountMeta(self.RENT_PROGRAM_ID, is_signer=False, is_writable=False),  # rent
        ]
        
        return Instruction(
            program_id=self.MAGICEDEN_PROGRAM_ID,
            accounts=accounts,
            data=bytes(instruction_data)
        )
    
    async def buy_nft(self, mint_address: str, price: float, payment_token: str = "SOL") -> Dict[str, Any]:
        """Buy an NFT from MagicEden
        
        Args:
            mint_address: NFT mint address
            price: Price to pay (in SOL or USDC)
            payment_token: "SOL" or "USDC"
            
        Returns:
            Dict containing transaction signature and status
        """
        try:
            logger.info(f"Starting NFT purchase: {mint_address} for {price} {payment_token}")
            
            # Create purchase configuration
            config = NFTPurchaseConfig(
                mint_address=mint_address,
                price=price,
                payment_token=payment_token.upper()
            )
            
            # Get NFT listing information
            logger.info("Fetching NFT listing information...")
            listing_info = await self.get_nft_listing_info(mint_address)
            
            # Verify price matches or is higher than listing price
            listing_price = listing_info["price"]
            if price < listing_price:
                raise ValueError(f"Offered price {price} is lower than listing price {listing_price}")
            
            # Get recent blockhash
            recent_blockhash_resp = await self.client.get_latest_blockhash()
            recent_blockhash = recent_blockhash_resp.value.blockhash
            
            # Create instructions
            instructions = []
            
            # Add compute budget instructions
            instructions.append(set_compute_unit_limit(300_000))
            instructions.append(set_compute_unit_price(1_000))
            
            # Create buy instruction based on payment token
            if config.payment_token == "SOL":
                buy_instruction = self._create_buy_instruction_sol(config, listing_info)
            elif config.payment_token == "USDC":
                buy_instruction = self._create_buy_instruction_usdc(config, listing_info)
            else:
                raise ValueError(f"Unsupported payment token: {config.payment_token}")
            
            instructions.append(buy_instruction)
            
            # Create and sign transaction
            message = Message.new_with_blockhash(
                instructions,
                self.wallet_pubkey,
                recent_blockhash
            )
            
            transaction = Transaction([self.keypair], message)
            
            # Send transaction
            logger.info("Sending transaction...")
            tx_opts = TxOpts(skip_preflight=False, preflight_commitment=Confirmed)
            
            result = await self.client.send_transaction(
                transaction,
                opts=tx_opts
            )
            
            if result.value:
                signature = str(result.value)
                logger.success(f"Transaction sent successfully: {signature}")
                
                # Wait for confirmation
                logger.info("Waiting for transaction confirmation...")
                confirmation = await self.client.confirm_transaction(
                    result.value,
                    commitment=Finalized
                )
                
                if confirmation.value[0].err:
                    logger.error(f"Transaction failed: {confirmation.value[0].err}")
                    return {
                        "success": False,
                        "signature": signature,
                        "error": str(confirmation.value[0].err)
                    }
                else:
                    logger.success(f"NFT purchase successful! Signature: {signature}")
                    return {
                        "success": True,
                        "signature": signature,
                        "mint_address": mint_address,
                        "price": price,
                        "payment_token": payment_token,
                        "seller": listing_info["seller"]
                    }
            else:
                logger.error("Failed to send transaction")
                return {
                    "success": False,
                    "error": "Failed to send transaction"
                }
                
        except Exception as e:
            logger.error(f"Error buying NFT: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_wallet_balance(self, token: str = "SOL") -> float:
        """Get wallet balance for SOL or USDC
        
        Args:
            token: "SOL" or "USDC"
            
        Returns:
            Balance as float
        """
        try:
            if token.upper() == "SOL":
                balance_resp = await self.client.get_balance(self.wallet_pubkey)
                return balance_resp.value / 1_000_000_000  # Convert lamports to SOL
            elif token.upper() == "USDC":
                usdc_account = self._get_associated_token_address(self.wallet_pubkey, self.USDC_MINT)
                try:
                    account_info = await self.client.get_token_account_balance(usdc_account)
                    return float(account_info.value.ui_amount or 0)
                except:
                    return 0.0  # Account doesn't exist
            else:
                raise ValueError(f"Unsupported token: {token}")
        except Exception as e:
            logger.error(f"Error getting wallet balance: {e}")
            return 0.0
    
    async def close(self):
        """Close the RPC client"""
        await self.client.close()

# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def main():
        # Load configuration from environment
        private_key = os.getenv("PRIVATE_KEY")
        if not private_key:
            logger.error("PRIVATE_KEY environment variable not set")
            return
        
        # Initialize buyer
        buyer = MagicEdenBuyer(private_key)
        
        try:
            # Example: Buy NFT with SOL
            result = await buyer.buy_nft(
                mint_address="YOUR_NFT_MINT_ADDRESS",
                price=1.5,  # 1.5 SOL
                payment_token="SOL"
            )
            
            print(json.dumps(result, indent=2))
            
        finally:
            await buyer.close()
    
    # Run the example
    # asyncio.run(main())
    print("MagicEden NFT Buyer initialized. Use the buy_nft() method to purchase NFTs.")