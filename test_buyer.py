#!/usr/bin/env python3
"""
Test script for MagicEden NFT Buyer

This script tests the NFT buyer functionality on devnet with mock data.
"""

import asyncio
import json
import os
from unittest.mock import AsyncMock, patch, MagicMock
from loguru import logger
from nft_buyer import MagicEdenBuyer, NFTPurchaseConfig
from solders.keypair import Keypair
from solders.pubkey import Pubkey
import base58

class TestMagicEdenBuyer:
    """Test class for MagicEden NFT Buyer"""
    
    def __init__(self):
        # Generate a test keypair for devnet
        self.test_keypair = Keypair()
        self.test_private_key = base58.b58encode(bytes(self.test_keypair)).decode()
        self.devnet_rpc = "https://api.devnet.solana.com"
        
        # Mock NFT data
        self.mock_nft_mint = "So11111111111111111111111111111111111111112"  # Wrapped SOL mint for testing
        self.mock_seller = "11111111111111111111111111111111111111111111"
        self.mock_auction_house = "E8cU1WiRWjanGxmn96ewBgk9vPTcL6AEZ1t6F6fkgUWe"
        
    async def test_initialization(self):
        """Test buyer initialization"""
        logger.info("Testing buyer initialization...")
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            assert buyer.wallet_pubkey == self.test_keypair.pubkey()
            logger.success("✅ Buyer initialization test passed")
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ Buyer initialization test failed: {e}")
            return False
    
    async def test_invalid_private_key(self):
        """Test initialization with invalid private key"""
        logger.info("Testing invalid private key handling...")
        
        try:
            buyer = MagicEdenBuyer("invalid_key", self.devnet_rpc)
            logger.error("❌ Should have failed with invalid private key")
            return False
        except ValueError:
            logger.success("✅ Invalid private key test passed")
            return True
        except Exception as e:
            logger.error(f"❌ Unexpected error: {e}")
            return False
    
    async def test_associated_token_address(self):
        """Test associated token address calculation"""
        logger.info("Testing associated token address calculation...")
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            # Test with USDC mint
            usdc_mint = Pubkey.from_string("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v")
            ata = buyer._get_associated_token_address(buyer.wallet_pubkey, usdc_mint)
            
            # Verify it's a valid pubkey
            assert isinstance(ata, Pubkey)
            logger.success("✅ Associated token address test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ Associated token address test failed: {e}")
            return False
    
    async def test_mock_listing_info(self):
        """Test NFT listing info retrieval with mock data"""
        logger.info("Testing NFT listing info retrieval...")
        
        mock_response = {
            "listings": [{
                "seller": self.mock_seller,
                "price": 1.5,
                "auctionHouse": self.mock_auction_house,
                "tokenAddress": "TokenAccount123456789",
                "tokenSize": 1
            }]
        }
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            # Mock the requests.get call
            with patch('requests.get') as mock_get:
                mock_get.return_value.json.return_value = mock_response
                mock_get.return_value.raise_for_status.return_value = None
                
                listing_info = await buyer.get_nft_listing_info(self.mock_nft_mint)
                
                assert listing_info["seller"] == self.mock_seller
                assert listing_info["price"] == 1.5
                assert listing_info["auction_house"] == self.mock_auction_house
                
                logger.success("✅ NFT listing info test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ NFT listing info test failed: {e}")
            return False
    
    async def test_sol_instruction_creation(self):
        """Test SOL buy instruction creation"""
        logger.info("Testing SOL buy instruction creation...")
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            config = NFTPurchaseConfig(
                mint_address=self.mock_nft_mint,
                price=1.5,
                payment_token="SOL"
            )
            
            listing_info = {
                "seller": self.mock_seller,
                "price": 1.5,
                "auction_house": self.mock_auction_house,
                "token_account": "TokenAccount123456789"
            }
            
            instruction = buyer._create_buy_instruction_sol(config, listing_info)
            
            # Verify instruction structure
            assert instruction.program_id == buyer.MAGICEDEN_PROGRAM_ID
            assert len(instruction.accounts) == 9  # Expected number of accounts
            assert len(instruction.data) > 0
            
            logger.success("✅ SOL instruction creation test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ SOL instruction creation test failed: {e}")
            return False
    
    async def test_usdc_instruction_creation(self):
        """Test USDC buy instruction creation"""
        logger.info("Testing USDC buy instruction creation...")
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            config = NFTPurchaseConfig(
                mint_address=self.mock_nft_mint,
                price=150.0,
                payment_token="USDC"
            )
            
            listing_info = {
                "seller": self.mock_seller,
                "price": 150.0,
                "auction_house": self.mock_auction_house,
                "token_account": "TokenAccount123456789"
            }
            
            instruction = buyer._create_buy_instruction_usdc(config, listing_info)
            
            # Verify instruction structure
            assert instruction.program_id == buyer.MAGICEDEN_PROGRAM_ID
            assert len(instruction.accounts) == 12  # Expected number of accounts for USDC
            assert len(instruction.data) > 0
            
            logger.success("✅ USDC instruction creation test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ USDC instruction creation test failed: {e}")
            return False
    
    async def test_balance_checking(self):
        """Test wallet balance checking"""
        logger.info("Testing wallet balance checking...")
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            # Mock the RPC client responses
            with patch.object(buyer.client, 'get_balance') as mock_get_balance, \
                 patch.object(buyer.client, 'get_token_account_balance') as mock_get_token_balance:
                
                # Mock SOL balance
                mock_balance_response = MagicMock()
                mock_balance_response.value = 1500000000  # 1.5 SOL in lamports
                mock_get_balance.return_value = mock_balance_response
                
                sol_balance = await buyer.get_wallet_balance("SOL")
                assert sol_balance == 1.5
                
                # Mock USDC balance
                mock_token_response = MagicMock()
                mock_token_response.value.ui_amount = 150.0
                mock_get_token_balance.return_value = mock_token_response
                
                usdc_balance = await buyer.get_wallet_balance("USDC")
                assert usdc_balance == 150.0
                
                logger.success("✅ Balance checking test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ Balance checking test failed: {e}")
            return False
    
    async def test_price_validation(self):
        """Test price validation logic"""
        logger.info("Testing price validation...")
        
        mock_response = {
            "listings": [{
                "seller": self.mock_seller,
                "price": 2.0,  # Higher listing price
                "auctionHouse": self.mock_auction_house,
                "tokenAddress": "TokenAccount123456789",
                "tokenSize": 1
            }]
        }
        
        try:
            buyer = MagicEdenBuyer(self.test_private_key, self.devnet_rpc)
            
            with patch('requests.get') as mock_get, \
                 patch.object(buyer.client, 'get_latest_blockhash') as mock_blockhash:
                
                mock_get.return_value.json.return_value = mock_response
                mock_get.return_value.raise_for_status.return_value = None
                
                # Test with price lower than listing
                result = await buyer.buy_nft(
                    mint_address=self.mock_nft_mint,
                    price=1.5,  # Lower than listing price of 2.0
                    payment_token="SOL"
                )
                
                assert not result["success"]
                assert "lower than listing price" in result["error"]
                
                logger.success("✅ Price validation test passed")
            
            await buyer.close()
            return True
        except Exception as e:
            logger.error(f"❌ Price validation test failed: {e}")
            return False
    
    async def run_all_tests(self):
        """Run all tests"""
        logger.info("🧪 Starting MagicEden NFT Buyer Tests")
        logger.info("=====================================")
        
        tests = [
            self.test_initialization,
            self.test_invalid_private_key,
            self.test_associated_token_address,
            self.test_mock_listing_info,
            self.test_sol_instruction_creation,
            self.test_usdc_instruction_creation,
            self.test_balance_checking,
            self.test_price_validation
        ]
        
        passed = 0
        total = len(tests)
        
        for test in tests:
            try:
                if await test():
                    passed += 1
                print()  # Add spacing between tests
            except Exception as e:
                logger.error(f"❌ Test {test.__name__} crashed: {e}")
                print()
        
        logger.info(f"\n📊 Test Results: {passed}/{total} tests passed")
        
        if passed == total:
            logger.success("🎉 All tests passed!")
        else:
            logger.warning(f"⚠️  {total - passed} tests failed")
        
        return passed == total

async def main():
    """Main test function"""
    # Set up logging
    logger.remove()  # Remove default handler
    logger.add(
        lambda msg: print(msg, end=""),
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO"
    )
    
    tester = TestMagicEdenBuyer()
    success = await tester.run_all_tests()
    
    if success:
        logger.info("\n✅ All tests completed successfully!")
        logger.info("The NFT buyer is ready for use.")
    else:
        logger.error("\n❌ Some tests failed. Please review the implementation.")

if __name__ == "__main__":
    asyncio.run(main())