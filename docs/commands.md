# Command Guide

This document explains every command available in the Unichain V3 MVP CLI in simple terms.

## 🎯 **Command Categories**

The CLI is organized into logical groups:

- **[General Commands](#general-commands)** - Info, version, help
- **[Balance Commands](#balance-commands)** - Check wallet balances
- **[Approval Commands](#approval-commands)** - Manage token permissions
- **[Pool Commands](#pool-commands)** - Check pool existence and info
- **[Liquidity Commands](#liquidity-commands)** - Manage liquidity positions
- **[Fee Commands](#fee-commands)** - Handle trading fees

---

## 🏠 **General Commands**

### **`cli --help`**
**Purpose**: Shows all available commands and options.

```bash
cli --help
```

**When to use**: When you need to see what commands are available.

**What it shows**:
- List of all command groups
- Global options like `--network` and `--verbose`
- Version information

---

### **`cli info`**
**Purpose**: Shows system and network information.

```bash
# Show general information
cli info

# Show specific network details
cli info --network testnet
```

**When to use**: 
- When setting up the CLI
- When checking network configuration
- When troubleshooting connection issues

**What it shows**:
- Available networks and their details
- Chain IDs and RPC endpoints
- Contract addresses

---

### **`cli version`**
**Purpose**: Shows version information and system details.

```bash
cli version
```

**When to use**: 
- When reporting bugs
- When checking if you have the latest version
- When verifying installation

**What it shows**:
- CLI version number
- Program name and author
- System banner

---

## 💰 **Balance Commands**

### **`cli balance`**
**Purpose**: Check your wallet's ETH and token balances.

```bash
# Check your own wallet
cli balance

# Check specific address
cli balance --address 0x1234...

# Use different network
cli balance --network testnet
```

**When to use**:
- Before adding liquidity (to ensure you have enough tokens)
- To see your portfolio value
- To verify transactions completed

**What it shows**:
- ETH balance
- All ERC20 token balances
- USD values for each token
- Total portfolio value

**Parameters**:
- `--address` (optional): Check specific wallet address
- `--network` (optional): Specify network to use

---

## 🛡️ **Approval Commands**

Token approvals allow smart contracts to spend your tokens. You must approve tokens before using them in DeFi operations.

### **`cli approve check`**
**Purpose**: Check current token allowances.

```bash
# Check all allowances for a token
cli approve check --token USDC

# Check specific spender
cli approve check --token USDC --spender v3_position_manager
```

**When to use**:
- Before adding liquidity
- When transactions fail due to insufficient allowance
- To audit your current approvals

**What it shows**:
- Current allowance amounts for each spender
- Spender addresses and names
- Whether approvals are sufficient for operations

**Parameters**:
- `--token` (required): Token symbol or address to check
- `--spender` (optional): Specific spender to check
- `--network` (optional): Network to use

---

### **`cli approve set`**
**Purpose**: Set token allowance for a spender.

```bash
# Set unlimited allowance (most common)
cli approve set --token USDC --spender v3_position_manager

# Set specific amount
cli approve set --token USDC --spender v3_position_manager --amount 100

# Preview first (dry run)
cli approve set --token USDC --spender v3_position_manager --dry-run

# Skip confirmation
cli approve set --token USDC --spender v3_position_manager --confirm
```

**When to use**:
- Before adding liquidity for the first time
- When allowance is insufficient
- When setting up new DeFi operations

**Common spenders**:
- `v3_position_manager` - For liquidity operations
- `v3_swap_router` - For token swapping
- `v3_universal_router` - For complex operations

**Parameters**:
- `--token` (required): Token symbol to approve
- `--spender` (required): Contract to approve (use aliases or addresses)
- `--amount` (optional): Specific amount (default: unlimited)
- `--dry-run` (optional): Preview without executing
- `--confirm` (optional): Skip confirmation prompt
- `--network` (optional): Network to use

---

### **`cli approve revoke`**
**Purpose**: Remove token allowance (set to 0).

```bash
# Revoke approval
cli approve revoke --token USDC --spender v3_position_manager

# Skip confirmation
cli approve revoke --token USDC --spender v3_position_manager --confirm
```

**When to use**:
- For security (removing unused approvals)
- When changing strategies
- When auditing your approvals

**Parameters**:
- `--token` (required): Token symbol to revoke
- `--spender` (required): Contract to revoke approval from
- `--confirm` (optional): Skip confirmation prompt
- `--network` (optional): Network to use

---

## 🏊 **Pool Commands**

### **`cli pool exists`**
**Purpose**: Check if Uniswap V3 pools exist for token pairs.

```bash
# Check specific fee tier
cli pool exists --token0 WETH --token1 USDC --fee 3000

# Check all fee tiers
cli pool exists --token0 WETH --token1 USDC
```

**When to use**:
- Before adding liquidity
- When exploring available trading pairs
- When troubleshooting liquidity operations

**What it shows**:
- Pool existence status
- Pool addresses
- Fee tiers available

**Parameters**:
- `--token0` (required): First token symbol or address
- `--token1` (required): Second token symbol or address
- `--fee` (optional): Specific fee tier (500, 3000, 10000)
- `--network` (optional): Network to use

---

### **`cli pool info`**
**Purpose**: Show Uniswap V3 configuration for the current network.

```bash
cli pool info
```

**When to use**:
- When setting up the CLI
- When verifying network configuration
- When troubleshooting contract issues

**What it shows**:
- Network configuration
- Contract addresses
- Supported fee tiers
- Chain information

**Parameters**:
- `--network` (optional): Network to show info for

---

## 💎 **Liquidity Commands**

Liquidity commands manage your Uniswap V3 positions.

### **`cli liquidity add`**
**Purpose**: Add liquidity to Uniswap V3 pools to earn trading fees.

```bash
# Basic liquidity addition
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0

# With custom parameters
cli liquidity add \
  --token0 WETH \
  --token1 USDC \
  --amount0 0.01 \
  --amount1 26.0 \
  --fee 3000 \
  --price-range 10 \
  --slippage 0.5

# Preview first (recommended)
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --dry-run

# Skip confirmation
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --confirm
```

**When to use**:
- When you want to earn trading fees
- When you have tokens sitting idle
- When you want to provide liquidity to the ecosystem

**How it works**:
1. You provide two tokens to a pool
2. You earn fees when others trade through your liquidity
3. You get an NFT (token ID) representing your position
4. Fees accumulate automatically

**Parameters**:
- `--token0` (required): First token symbol or address
- `--token1` (required): Second token symbol or address
- `--amount0` (required): Amount of token0 to add
- `--amount1` (required): Amount of token1 to add
- `--fee` (optional): Fee tier - 500 (0.05%), 3000 (0.30%), 10000 (1.00%)
- `--price-range` (optional): Price range percentage (default: 10%)
- `--slippage` (optional): Slippage tolerance percentage (default: 0.5%)
- `--deadline` (optional): Transaction deadline in minutes (default: 20)
- `--dry-run` (optional): Preview without executing
- `--confirm` (optional): Skip confirmation prompt
- `--network` (optional): Network to use

**Tips**:
- Start with dry-run to see the preview
- Use 10-20% price range for balanced exposure
- 0.30% fee tier (3000) is most common for major pairs

---

### **`cli liquidity remove`**
**Purpose**: Remove liquidity from your positions.

```bash
# Remove all liquidity
cli liquidity remove --token-id 417986

# Remove partial liquidity
cli liquidity remove --token-id 417986 --percentage 50

# Preview first
cli liquidity remove --token-id 417986 --dry-run

# Custom parameters
cli liquidity remove \
  --token-id 417986 \
  --percentage 75 \
  --slippage 1.0 \
  --deadline 30
```

**When to use**:
- When you need your tokens back
- When your position is out of range
- When you want to rebalance your portfolio
- When you want to take profits

**How it works**:
1. You specify what percentage to remove
2. You get back your tokens plus any earned fees
3. The position updates (or closes if 100% removed)

**Parameters**:
- `--token-id` (required): NFT token ID of your position
- `--percentage` (optional): Percentage to remove (default: 100%)
- `--slippage` (optional): Slippage tolerance (default: 0.5%)
- `--deadline` (optional): Transaction deadline in minutes
- `--dry-run` (optional): Preview without executing
- `--confirm` (optional): Skip confirmation prompt
- `--network` (optional): Network to use

**Note**: Use `--token-id` not `--position-id` (deprecated).

---

### **`cli liquidity list`**
**Purpose**: View all your liquidity positions.

```bash
# View all positions
cli liquidity list

# Filter by status
cli liquidity list --status active
cli liquidity list --status closed
cli liquidity list --status partially_removed
```

**When to use**:
- To see your portfolio of positions
- To check position status and fees
- To find token IDs for other operations
- To monitor your liquidity providing

**What it shows**:
- Token IDs and trading pairs
- Position status (active, closed, partial)
- Current liquidity percentage
- Unclaimed fees
- Price ranges
- Creation dates

**Parameters**:
- `--status` (optional): Filter by status (all, active, partially_removed, closed)
- `--network` (optional): Network to use

**Position statuses**:
- **Active**: Currently providing liquidity
- **Partial**: Some liquidity removed
- **Closed**: All liquidity removed

---

### **`cli liquidity check`**
**Purpose**: Validate you're ready to add liquidity (production readiness check).

```bash
cli liquidity check --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0
```

**When to use**:
- Before adding liquidity
- When troubleshooting failed transactions
- To verify your setup is correct

**What it checks**:
- Network configuration
- Token resolution
- Pool existence
- Token balances
- Token allowances

**Parameters**:
- `--token0` (required): First token symbol
- `--token1` (required): Second token symbol
- `--amount0` (required): Amount of token0
- `--amount1` (required): Amount of token1
- `--fee` (optional): Fee tier to check
- `--network` (optional): Network to use

---

## 💸 **Fee Commands**

Fee commands handle the trading fees you earn from providing liquidity.

### **`cli fees show`**
**Purpose**: Display available fees from your positions.

```bash
# Show only positions with fees (default)
cli fees show

# Show specific position
cli fees show --token-id 417986

# Show all positions (including those without fees)
cli fees show --all
```

**When to use**:
- To see how much you've earned
- To decide when to collect fees
- To monitor your positions' performance

**What it shows**:
- Fee amounts for each token
- USD value estimates
- Collection status
- Position summaries

**Parameters**:
- `--token-id` (optional): Check specific position
- `--all` (optional): Show all positions, even without fees
- `--network` (optional): Network to use

**Default behavior**: Shows only positions with collectable fees.

---

### **`cli fees collect`**
**Purpose**: Collect accumulated trading fees from your positions.

```bash
# Collect fees from position
cli fees collect --token-id 417986

# Preview first (recommended)
cli fees collect --token-id 417986 --dry-run

# Skip confirmation
cli fees collect --token-id 417986 --confirm

# Custom deadline
cli fees collect --token-id 417986 --deadline 30
```

**When to use**:
- When you have accumulated fees
- When you want to compound your earnings
- When you need the tokens for other purposes

**How it works**:
1. Fees accumulate automatically from trading activity
2. You collect them into your wallet
3. Position continues earning future fees (if still active)

**Parameters**:
- `--token-id` (required): NFT token ID of the position
- `--deadline` (optional): Transaction deadline in minutes
- `--dry-run` (optional): Preview without executing
- `--confirm` (optional): Skip confirmation prompt
- `--network` (optional): Network to use

**Important**: Collecting fees doesn't affect your liquidity position - it just harvests earned fees.

---

## 🔧 **Global Options**

These options work with all commands:

### **`--network` / `-n`**
Specify which network to use.

```bash
cli balance --network testnet
cli balance --network mainnet
```

**Available networks**:
- `testnet` (default) - Unichain testnet
- `mainnet` - Unichain mainnet (when available)

---

### **`--verbose` / `-v`**
Enable detailed logging for debugging.

```bash
cli --verbose balance
cli --verbose liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0
```

**When to use**:
- When troubleshooting issues
- When you want to see detailed operation logs
- When reporting bugs

---

### **`--help`**
Show help for any command.

```bash
cli --help                    # Main help
cli liquidity --help          # Liquidity commands help
cli liquidity add --help      # Specific command help
```

---

## 🎯 **Common Command Patterns**

### **Complete Liquidity Workflow**
```bash
# 1. Check setup
cli info
cli balance

# 2. Check pool exists
cli pool exists --token0 WETH --token1 USDC

# 3. Set approvals
cli approve set --token WETH --spender v3_position_manager
cli approve set --token USDC --spender v3_position_manager

# 4. Preview liquidity addition
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --dry-run

# 5. Add liquidity
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0

# 6. Monitor position
cli liquidity list
cli fees show --all

# 7. Collect fees when available
cli fees collect --token-id <TOKEN_ID>
```

### **Troubleshooting Workflow**
```bash
# Check basic setup
cli --verbose info
cli balance

# Validate liquidity operation
cli liquidity check --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0

# Check approvals
cli approve check --token WETH
cli approve check --token USDC

# Test with dry run
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --dry-run
```

### **Fee Management Workflow**
```bash
# Check all positions for fees
cli fees show --all

# Check specific position
cli fees show --token-id <TOKEN_ID>

# Preview fee collection
cli fees collect --token-id <TOKEN_ID> --dry-run

# Collect fees
cli fees collect --token-id <TOKEN_ID>
```

---

## 💡 **Tips and Best Practices**

### **General Usage**
- Always use `--dry-run` first to preview operations
- Check your balance before operations
- Verify token approvals before adding liquidity
- Use small amounts when learning

### **Adding Liquidity**
- Start with 10% price range for balanced exposure
- Use 0.30% fee tier (3000) for major pairs like WETH/USDC
- Ensure your position will be active at current price
- Keep some ETH for gas fees

### **Managing Positions**
- Check fees regularly with `cli fees show`
- Collect fees when they accumulate to meaningful amounts
- Monitor if your position is still in range
- Consider rebalancing when out of range

### **Security**
- Never share your private key
- Use test amounts on testnet first
- Verify all transaction details before confirming
- Keep your CLI updated

---

**Need more help?** Check the [Logging Guide](logging.md) to understand the detailed logs, or refer to the [Use Cases](use-cases.md) for complete examples! 