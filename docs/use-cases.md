# Real-time Use Cases

This document provides complete end-to-end examples of using the Unichain V3 MVP CLI, with expected outputs and explanations.

## 🎯 **Overview**

This guide demonstrates real-world scenarios you'll encounter when using the CLI:

1. **Initial Setup & Balance Check**
2. **Token Approval Workflow**
3. **Adding Liquidity to Earn Fees**
4. **Monitoring Positions and Fees**
5. **Collecting Accumulated Fees**
6. **Removing Liquidity**
7. **Troubleshooting Common Issues**

---

## 📊 **Use Case 1: Initial Setup & Balance Check**

### **Scenario**: You've just set up the CLI and want to check your wallet status.

### **Commands & Expected Outputs**

#### **Check Your Wallet Balance**
```bash
cli balance
```

**Expected Output:**
```
💰 Wallet Balance Information
🌐 Network: testnet
📊 Address: 0x742d35Cc62C443532E47c2F463dd93F471234567

┏━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┓
┃ Token            ┃ Balance             ┃ USD Value           ┃ Address              ┃
┡━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━┩
│ ETH              │ 0.050000            │ $130.00             │ Native Token         │
│ WETH             │ 0.025000            │ $65.00              │ 0x4200000000000000… │
│ USDC             │ 100.000000          │ $100.00             │ 0x31d0220469e10c4E… │
└──────────────────┴─────────────────────┴─────────────────────┴─────────────────────┘

💰 Total Portfolio Value: $295.00
```

**What This Tells You:**
- ✅ Your wallet has sufficient ETH for gas fees
- ✅ You have WETH and USDC for liquidity provision
- ✅ CLI is connected to the network properly

---

## 🛡️ **Use Case 2: Token Approval Workflow**

### **Scenario**: Before adding liquidity, you need to approve tokens for the Uniswap V3 position manager.

#### **Check Current Allowances**
```bash
cli approve check --token USDC
```

**Expected Output:**
```
🔍 Checking Token Allowances
🌐 Network: testnet
🪙 Token: USDC

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┓
┃ Spender                   ┃ Address                                    ┃ Allowance           ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━┩
│ V3 Position Manager       │ 0xC36442b4a4622E871B036B65f46...          │ 0.000000            │
│ V3 Swap Router            │ 0x2626664c2603336E57B271c5C075...          │ 0.000000            │
└───────────────────────────┴────────────────────────────────────────────┴─────────────────────┘

ℹ️ No allowances set for USDC
```

#### **Set Token Approval (Dry Run First)**
```bash
cli approve set --token USDC --spender v3_position_manager --dry-run
```

**Expected Output:**
```
🛡️ Setting Token Approval
🌐 Network: testnet
🪙 Token: USDC
🔒 Spender: V3 Position Manager

📋 Approval Preview:
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Parameter            ┃ Value                                        ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Token                │ USDC                                         │
│ Current Allowance    │ 0.000000                                     │
│ New Allowance        │ Unlimited                                    │
│ Spender Address      │ 0xC36442b4a4622E871B036B65f46...            │
│ Gas Estimate         │ 46,000 units                                 │
│ Gas Cost             │ ~$0.002                                      │
└──────────────────────┴──────────────────────────────────────────────┘

⚡ This is a dry run - no transaction will be executed
```

#### **Execute the Approval**
```bash
cli approve set --token USDC --spender v3_position_manager --confirm
```

**Expected Output:**
```
🛡️ Setting Token Approval
🌐 Network: testnet
🪙 Token: USDC

🚀 Executing approval transaction...
✅ Approval successful!
🔗 Transaction: 0xabc123def456...
⛽ Gas Used: 46,251
```

#### **Repeat for WETH**
```bash
cli approve set --token WETH --spender v3_position_manager --confirm
```

---

## 💎 **Use Case 3: Adding Liquidity to Earn Fees**

### **Scenario**: You want to provide liquidity to the WETH/USDC pool to earn trading fees.

#### **Check Pool Existence**
```bash
cli pool exists --token0 WETH --token1 USDC --fee 3000
```

**Expected Output:**
```
🔍 Checking V3 Pool Existence
🌐 Network: testnet
🪙 Pair: WETH/USDC

┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Fee Tier     ┃ Percentage   ┃ Exists     ┃ Pool Address                                 ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ 3000         │ 0.30%        │ ✓ Yes      │ 0x8F463126bBEA80A10DF9Bf6FF5455B6B0292B34e   │
└──────────────┴──────────────┴────────────┴──────────────────────────────────────────────┘

✅ Found 1 pool(s) for WETH/USDC
```

#### **Preview Liquidity Addition (Dry Run)**
```bash
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --fee 3000 --price-range 10 --dry-run
```

**Expected Output:**
```
💎 Adding Liquidity to Uniswap V3 Pool
🌐 Network: testnet
🪙 Pair: WETH/USDC
📊 Amounts: 0.01 WETH + 26.0 USDC

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                                         💎 Liquidity Addition Preview                              ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Token Pair            │ WETH/USDC                                                                      │
│ Fee Tier             │ 0.30% (3000 basis points)                                                     │
│ WETH Amount          │ 0.010000 (~$26.00)                                                           │
│ USDC Amount          │ 26.000000 (~$26.00)                                                          │
│ Price Range          │ ±10.0% around current price                                                   │
│ Current Price        │ 2,600.00 USDC per WETH                                                       │
│ Price Lower          │ 2,340.00 USDC per WETH                                                       │
│ Price Upper          │ 2,860.00 USDC per WETH                                                       │
│ Liquidity Units      │ ~1,287,327,851 (estimated)                                                   │
│ Gas Estimate         │ 180,000 units                                                                │
│ Gas Cost             │ ~$0.01                                                                        │
└───────────────────────┴────────────────────────────────────────────────────────────────────────────┘

💰 Expected Fee Earnings: ~0.30% APY on trading volume
⚡ Position will be active when price is between 2,340.00 and 2,860.00 USDC per WETH
🛡️ Slippage Protection: 0.5%

👁️ Review complete. Run with --confirm to proceed.
ℹ️ This was a dry run. Use --confirm to execute the transaction.
```

#### **Execute Liquidity Addition**
```bash
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --fee 3000 --price-range 10 --confirm
```

**Expected Output:**
```
💎 Adding Liquidity to Uniswap V3 Pool
🌐 Network: testnet
🪙 Pair: WETH/USDC

[Preview table shown again...]

🚀 Execute add liquidity transaction? [y/N]: y

⚙️ Executing transaction...
✅ Liquidity added successfully!
🔗 Transaction: 0xdef789abc123...
🪙 Token ID: 417986
💰 Liquidity Added: 1,287,327,851
⛽ Gas Used: 189,336
🧱 Block: 8,234,567

💎 Position Created Successfully!
📊 Position ID: 417986
💰 WETH Provided: 0.010000
💰 USDC Provided: 26.000000
🎯 Active Price Range: 2,340.00 - 2,860.00 USDC per WETH
```

---

## 📈 **Use Case 4: Monitoring Positions and Fees**

### **Scenario**: You want to check your liquidity positions and see if you've earned any trading fees.

#### **List All Positions**
```bash
cli liquidity list
```

**Expected Output:**
```
📊 Your Liquidity Positions
🌐 Network: testnet
🔽 Status Filter: all

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Metric                    ┃ Count           ┃ Details                        ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Total Positions           │ 2               │ All positions ever created     │
│ Active Positions          │ 1               │ Currently providing liquidity  │
│ Partially Removed         │ 0               │ Some liquidity removed         │
│ Closed Positions          │ 1               │ All liquidity removed          │
└───────────────────────────┴─────────────────┴────────────────────────────────┘

🪙 Position Details (all)
┏━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┓
┃ Token ID ┃ Pair       ┃ Fee    ┃ Status  ┃ Liquidity % ┃ Unclaimed Fees ┃ Price Range      ┃ Created   ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━┩
│ 417985   │ USDC/WETH  │ 0.30%  │ Closed  │ 0%         │ None          │ 2340.00-2860.00 │ 07/21/24  │
│ 417986   │ WETH/USDC  │ 0.30%  │ Active  │ 100%       │ 0.000012 +    │ 2340.00-2860.00 │ 07/22/24  │
│          │            │        │         │            │ 0.031247      │                  │           │
└──────────┴────────────┴────────┴─────────┴────────────┴───────────────┴──────────────────┴───────────┘

ℹ️ Position files are stored in: data/positions/
📊 Use 'cli liquidity remove --token-id <TOKEN_ID>' to remove liquidity
💰 Use 'cli fees collect --token-id <TOKEN_ID>' to collect fees
🔍 Use 'cli fees show --all' to see all available fees
🔽 Use 'cli liquidity list --status <status>' to filter positions
```

#### **Check Available Fees**
```bash
cli fees show --all
```

**Expected Output:**
```
📊 Available Fees Summary
🌐 Network: testnet

💰 Fees Summary - All Positions
┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ Position ID  ┃ Pair            ┃ Token0 Fees     ┃ Token1 Fees     ┃ Status       ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ 417985       │ USDC/WETH       │ 0               │ 0               │ None         │
│ 417986       │ WETH/USDC       │ 0.000012        │ 0.031247        │ Available    │
└──────────────┴─────────────────┴─────────────────┴─────────────────┴──────────────┘

📊 Summary:
  Total Positions: 2
  Positions with Fees: 1

✅ 1 position(s) have collectable fees!
💰 Use: cli fees collect --token-id <ID>
```

#### **Check Specific Position Fees**
```bash
cli fees show --token-id 417986
```

**Expected Output:**
```
📊 Available Fees Summary
🌐 Network: testnet
🔍 Position ID: 417986

💰 Available Fees - Position 417986
┏━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┓
┃ Token           ┃ Available Fees       ┃ Wei Amount                ┃ Status          ┃
┡━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━┩
│ WETH            │ 0.000012             │ 12,000,000,000,000        │ Available       │
│ USDC            │ 0.031247             │ 31,247                    │ Available       │
└─────────────────┴──────────────────────┴───────────────────────────┴─────────────────┘

✅ Fees available for collection!
💰 Run: cli fees collect --token-id 417986
📊 Estimated Value: ~$0.06
```

---

## 💸 **Use Case 5: Collecting Accumulated Fees**

### **Scenario**: You've earned trading fees and want to collect them.

#### **Preview Fee Collection (Dry Run)**
```bash
cli fees collect --token-id 417986 --dry-run
```

**Expected Output:**
```
💰 Collecting Fees from Position
🌐 Network: testnet
📊 Token ID: 417986

📊 Position Information
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Property             ┃ Value                                    ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Token ID             │ 417986                                   │
│ Liquidity            │ 1,287,327,851                            │
│ Tick Lower           │ 181920                                   │
│ Tick Upper           │ 195840                                   │
│ Tokens Owed 0        │ 12000000000000                           │
│ Tokens Owed 1        │ 31247                                    │
└──────────────────────┴──────────────────────────────────────────┘

💰 Fee Collection Preview
┏━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Parameter            ┃ Value                          ┃ Details                              ┃
┡━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Position ID          │ 417986                         │ NFT token ID                         │
│ Fee WETH             │ 0.000012 WETH                  │ Accumulated trading fees             │
│ Fee USDC             │ 0.031247 USDC                  │ Accumulated trading fees             │
│ Total Value          │ ~$0.06                         │ Approximate USD value                │
│ Gas Estimate         │ 120,000 units                  │ Blockchain transaction cost          │
│ Gas Cost             │ ~$0.006                        │ Unichain low-cost execution          │
└──────────────────────┴────────────────────────────────┴──────────────────────────────────────┘

👁️ Review complete. Run without --dry-run to execute.
```

#### **Execute Fee Collection**
```bash
cli fees collect --token-id 417986
```

**Expected Output:**
```
💰 Collecting Fees from Position
🌐 Network: testnet
📊 Token ID: 417986

[Position info table and preview shown...]

💰 Execute fee collection transaction? [y/N]: y

⚙️ Executing fee collection...

✅ Fees collected successfully!
🔗 Transaction: 0x987fed654cba...
🧱 Block: 8,234,601
⛽ Gas Used: 118,432

💰 Collected Fees:
  🪙 0.000012 WETH
  🪙 0.031247 USDC
```

---

## 📤 **Use Case 6: Removing Liquidity**

### **Scenario**: You want to withdraw your liquidity from a position.

#### **Preview Liquidity Removal (Dry Run)**
```bash
cli liquidity remove --token-id 417986 --percentage 50 --dry-run
```

**Expected Output:**
```
🔄 Removing Liquidity from Position
🌐 Network: testnet
📊 Token ID: 417986
📈 Percentage: 50.0%

📊 Remove Liquidity Preview
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Parameter                  ┃ Value                          ┃ Description                                                          ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Position ID                │ 417986                         │ NFT token representing your position                                │
│ Current Liquidity          │ 1,287,327,851                  │ Total liquidity units in position                                   │
│ Liquidity to Remove        │ 643,663,925                    │ Units to be removed (50%)                                           │
│ Remaining Liquidity        │ 643,663,926                    │ Units that will remain                                              │
│ Est. WETH Received         │ 0.005000                       │ Estimated WETH amount                                               │
│ Est. USDC Received         │ 13.000000                      │ Estimated USDC amount                                               │
│ Slippage Protection        │ 0.5%                           │ Minimum amounts after slippage                                      │
│ Gas Estimate               │ 150,000 units                  │ Estimated gas consumption                                            │
│ Gas Cost                   │ ~$0.008                        │ Unichain low cost                                                   │
└────────────────────────────┴────────────────────────────────┴──────────────────────────────────────────────────────────────────────┘

ℹ️ This was a dry run - no liquidity was actually removed
```

#### **Execute Liquidity Removal**
```bash
cli liquidity remove --token-id 417986 --percentage 50 --confirm
```

**Expected Output:**
```
🔄 Removing Liquidity from Position
🌐 Network: testnet

[Preview table shown...]

🚀 Execute remove liquidity transaction? [y/N]: y

⚙️ Executing transaction...
✅ Liquidity removed successfully!
🔗 Transaction: 0x123abc456def...
🪙 WETH Received: 0.005000
🪙 USDC Received: 13.000000
⛽ Gas Used: 147,892
🧱 Block: 8,234,650

ℹ️ Position is now partially removed with 643,663,926 liquidity remaining
📊 Position status updated in tracking system
🔍 View updated positions with: cli liquidity list
```

---

## 🔧 **Use Case 7: Troubleshooting Common Issues**

### **Scenario**: Common problems you might encounter and how to resolve them.

#### **Issue 1: Insufficient Balance**
```bash
cli liquidity add --token0 WETH --token1 USDC --amount0 1.0 --amount1 2600 --dry-run
```

**Expected Error Output:**
```
❌ Error adding liquidity: Insufficient balance for token0. Required: 1.0, Available: 0.01

💡 Troubleshooting Tips:
• Check your balance: cli balance
• Reduce the amount or add more tokens to your wallet
• Ensure you're using the correct token symbols
```

#### **Issue 2: Insufficient Allowance**
```bash
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0
```

**Expected Error Output:**
```
❌ Error adding liquidity: Insufficient allowance for USDC. 
Run: cli approve set --token USDC --spender v3_position_manager

💡 Next Steps:
1. Set approval: cli approve set --token USDC --spender v3_position_manager
2. Set approval: cli approve set --token WETH --spender v3_position_manager
3. Retry liquidity addition
```

#### **Issue 3: No Fees Available**
```bash
cli fees collect --token-id 417985
```

**Expected Output:**
```
💰 Collecting Fees from Position
🌐 Network: testnet
📊 Token ID: 417985

ℹ️ No fees available to collect for this position
📊 Fees are earned when trades occur within your position's price range
🕐 Check back later as trading activity increases
```

#### **Issue 4: Position Out of Range**
```bash
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --price-range 2
```

**Expected Error Output:**
```
❌ Error adding liquidity: Position out of range! Current pool tick 184530 is outside your range [182000, 186000]. 
Increase --price-range to at least 8.5% or wait for price to move into range.

💡 Solutions:
• Increase price range: --price-range 10
• Check current pool price and adjust amounts
• Wait for price movement to enter your range
```

---

## 📊 **Summary of Expected Outcomes**

After completing all use cases, you should have:

### **✅ Successful Operations**
- ✅ Wallet connected and funded
- ✅ Tokens approved for spending
- ✅ Liquidity position created (Token ID: 417986)
- ✅ Trading fees earned and collected
- ✅ Partial liquidity removal completed

### **📈 Your Final State**
```bash
cli liquidity list
```

**Expected Final Output:**
```
📊 Your Liquidity Positions
🌐 Network: testnet

┏━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┓
┃ Token ID ┃ Pair       ┃ Fee    ┃ Status      ┃ Liquidity % ┃ Unclaimed Fees ┃ Price Range      ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━┩
│ 417985   │ USDC/WETH  │ 0.30%  │ Closed      │ 0%         │ None          │ 2340.00-2860.00 │
│ 417986   │ WETH/USDC  │ 0.30%  │ Partial     │ 50%        │ None          │ 2340.00-2860.00 │
└──────────┴────────────┴────────┴─────────────┴────────────┴───────────────┴──────────────────┘

💰 Active positions: 1
📊 Total liquidity value: ~$26.00 (partial position)
```

## 🎯 **Next Steps**

1. **[Learn All Commands](commands.md)** - Master every CLI operation
2. **[Understand Logging](logging.md)** - Debug and monitor operations
3. **Practice** - Try different price ranges, amounts, and fee tiers
4. **Monitor** - Check fees regularly and collect when profitable

---

**Congratulations!** 🎉 You've successfully completed all major use cases. You now know how to manage Uniswap V3 liquidity positions end-to-end using the CLI! 