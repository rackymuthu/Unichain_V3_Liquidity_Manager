# Logging Guide

This guide explains the logging system in the Unichain V3 MVP CLI and how to use logs for debugging and monitoring.

## 📋 **Overview**

The CLI provides comprehensive logging to help you:
- **Debug issues** when commands fail
- **Monitor operations** in real-time
- **Track transaction history** for audit purposes
- **Understand system behavior** during development

## 📁 **Log File Locations**

### **Main Log File**
```bash
# Default location
data/logs/unichain_cli.log

# View recent logs
tail -f data/logs/unichain_cli.log

# View last 50 lines
tail -n 50 data/logs/unichain_cli.log

# Search for specific operations
grep "liquidity_add" data/logs/unichain_cli.log
```

### **Log File Structure**
```
data/
├── logs/
│   ├── unichain_cli.log          # Main application log
│   ├── unichain_cli.log.1        # Rotated log (older)
│   └── unichain_cli.log.2        # Rotated log (oldest)
└── positions/                    # Position tracking files
```

## 🔧 **Log Levels**

The CLI uses different log levels to categorize information:

### **INFO** 📘
**Purpose**: General operation information
```
2024-07-22 10:30:15 - INFO - 💰 Balance Check: Starting balance query for testnet
2024-07-22 10:30:16 - INFO - ✅ Balance Check: Found 3 tokens with balances
```

**When you see it**: Normal operations, successful completions

### **DEBUG** 🔍
**Purpose**: Detailed technical information
```
2024-07-22 10:30:15 - DEBUG - 🔗 Web3 Connection: Connecting to https://sepolia-rollup.arbitrum.io/rpc
2024-07-22 10:30:15 - DEBUG - 📊 Token Manager: Resolving USDC to 0x31d0220469e10c4E...
```

**When you see it**: Only when using `--verbose` flag

### **ERROR** ❌
**Purpose**: Error conditions and failures
```
2024-07-22 10:30:20 - ERROR - ❌ Liquidity Add: Insufficient balance for token0. Required: 1.0, Available: 0.01
2024-07-22 10:30:25 - ERROR - 🔗 Network Error: Connection timeout to RPC endpoint
```

**When you see it**: When operations fail

### **WARNING** ⚠️
**Purpose**: Important notices and deprecations
```
2024-07-22 10:30:18 - WARNING - ⚠️ Deprecated Parameter: --position-id is deprecated, use --token-id instead
2024-07-22 10:30:19 - WARNING - 💰 Low Balance: ETH balance (0.001) may not cover gas fees
```

**When you see it**: Potential issues that don't stop operations

## 🎛️ **Controlling Log Output**

### **Enable Verbose Logging**
```bash
# Show detailed logs in console
cli --verbose balance

# Verbose mode for specific operations
cli --verbose liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0
```

### **Environment Variable Control**
```bash
# Set log level permanently
export LOG_LEVEL=DEBUG

# Verify it's set
echo $LOG_LEVEL

# Run commands (will use DEBUG level)
cli balance
```

**Available levels**: `DEBUG`, `INFO`, `WARNING`, `ERROR`

### **Real-time Monitoring**
```bash
# Watch logs in real-time (separate terminal)
tail -f data/logs/unichain_cli.log

# Filter for specific operations
tail -f data/logs/unichain_cli.log | grep "liquidity"

# Filter for errors only
tail -f data/logs/unichain_cli.log | grep "ERROR"
```

## 📊 **Understanding Log Entries**

### **Log Entry Format**
```
[TIMESTAMP] - [LEVEL] - [EMOJI] [COMPONENT]: [MESSAGE]
```

**Example**:
```
2024-07-22 10:30:15 - INFO - 💎 Liquidity Manager: Adding liquidity to WETH/USDC pool
```

**Components**:
- **2024-07-22 10:30:15**: Timestamp
- **INFO**: Log level
- **💎**: Operation emoji
- **Liquidity Manager**: Component/module
- **Adding liquidity...**: Descriptive message

### **Common Log Patterns**

#### **Successful Operations**
```
2024-07-22 10:30:15 - INFO - 💎 Liquidity Manager: Starting add liquidity operation
2024-07-22 10:30:16 - INFO - 🔍 Pool Checker: Pool exists for WETH/USDC (fee: 3000)
2024-07-22 10:30:17 - INFO - 💰 Token Manager: Balance check passed
2024-07-22 10:30:18 - INFO - 🛡️ Token Manager: Allowance check passed
2024-07-22 10:30:25 - INFO - ✅ Liquidity Manager: Liquidity added successfully: 0xabc123...
```

#### **Failed Operations**
```
2024-07-22 10:30:15 - INFO - 💎 Liquidity Manager: Starting add liquidity operation
2024-07-22 10:30:16 - INFO - 🔍 Pool Checker: Pool exists for WETH/USDC (fee: 3000)
2024-07-22 10:30:17 - ERROR - ❌ Token Manager: Insufficient balance for token0. Required: 1.0, Available: 0.01
2024-07-22 10:30:17 - ERROR - ❌ Liquidity Manager: Failed to add liquidity: Insufficient balance
```

#### **Network Operations**
```
2024-07-22 10:30:10 - DEBUG - 🔗 Web3 Client: Connecting to testnet
2024-07-22 10:30:11 - DEBUG - 🌐 Web3 Client: Connection successful, Chain ID: 1301
2024-07-22 10:30:12 - DEBUG - 🧱 Web3 Client: Current block: 8234567
```

## 🔍 **Debugging Common Issues**

### **Connection Problems**

**Log Pattern**:
```
2024-07-22 10:30:15 - ERROR - 🔗 Network Error: Connection timeout to RPC endpoint
2024-07-22 10:30:15 - ERROR - ❌ Web3 Client: Failed to connect to testnet
```

**What to check**:
1. Internet connection
2. RPC endpoint status
3. Network configuration

**Debug commands**:
```bash
# Test with verbose logging
cli --verbose info

# Check network configuration
cli pool info
```

### **Transaction Failures**

**Log Pattern**:
```
2024-07-22 10:30:20 - INFO - ⚙️ Liquidity Manager: Building transaction
2024-07-22 10:30:25 - ERROR - ❌ Liquidity Manager: Gas estimation failed: execution reverted
2024-07-22 10:30:25 - ERROR - 🔗 Transaction Error: Price slippage check
```

**What to check**:
1. Token balances
2. Token allowances
3. Slippage settings
4. Gas settings

**Debug commands**:
```bash
# Check balances
cli balance

# Check allowances
cli approve check --token USDC
cli approve check --token WETH

# Test with dry run
cli liquidity add --token0 WETH --token1 USDC --amount0 0.01 --amount1 26.0 --dry-run
```

### **Token Resolution Issues**

**Log Pattern**:
```
2024-07-22 10:30:15 - DEBUG - 📊 Token Manager: Resolving token USDC
2024-07-22 10:30:15 - ERROR - ❌ Token Manager: Could not resolve token USDC
2024-07-22 10:30:15 - ERROR - ❌ Liquidity Manager: Token resolution failed
```

**What to check**:
1. Token symbol spelling
2. Token exists on network
3. Network configuration

**Debug commands**:
```bash
# Check available tokens
cli balance

# Verify network
cli info --network testnet
```

## 📈 **Operation Tracking**

### **Command Lifecycle Logging**

Each command follows a consistent logging pattern:

#### **1. Command Start**
```
2024-07-22 10:30:15 - INFO - 🚀 Command Start: liquidity_add
2024-07-22 10:30:15 - INFO - 📊 Parameters: {"token0": "WETH", "token1": "USDC", "amount0": 0.01, "amount1": 26.0}
```

#### **2. Validation Phase**
```
2024-07-22 10:30:16 - INFO - 🔍 Validation: Checking parameters
2024-07-22 10:30:16 - INFO - 💰 Validation: Checking balances
2024-07-22 10:30:17 - INFO - 🛡️ Validation: Checking allowances
```

#### **3. Execution Phase**
```
2024-07-22 10:30:18 - INFO - ⚙️ Execution: Building transaction
2024-07-22 10:30:20 - INFO - 📤 Execution: Sending transaction
2024-07-22 10:30:25 - INFO - ⏳ Execution: Waiting for confirmation
```

#### **4. Completion**
```
2024-07-22 10:30:30 - INFO - ✅ Success: Transaction confirmed: 0xabc123...
2024-07-22 10:30:30 - INFO - 📊 Results: Token ID: 417986, Liquidity: 1287327851
2024-07-22 10:30:30 - INFO - 🏁 Command End: liquidity_add (Duration: 15.2s)
```

### **Transaction Tracking**

Each blockchain transaction is thoroughly logged:

```
2024-07-22 10:30:18 - INFO - 📤 Transaction: Building mint transaction
2024-07-22 10:30:19 - DEBUG - 🔧 Transaction: Gas estimate: 189336
2024-07-22 10:30:20 - DEBUG - 💰 Transaction: Gas price: 1000000000 wei
2024-07-22 10:30:20 - INFO - 🚀 Transaction: Sent with hash: 0xabc123def456...
2024-07-22 10:30:25 - INFO - ⏳ Transaction: Waiting for confirmation...
2024-07-22 10:30:30 - INFO - ✅ Transaction: Confirmed in block 8234567
2024-07-22 10:30:30 - INFO - ⛽ Transaction: Gas used: 189336 (estimated: 189336)
```

## 🛠️ **Log Analysis Tools**

### **Search for Specific Operations**
```bash
# Find all liquidity additions
grep "liquidity_add" data/logs/unichain_cli.log

# Find all errors
grep "ERROR" data/logs/unichain_cli.log

# Find specific transaction
grep "0xabc123" data/logs/unichain_cli.log

# Find operations from today
grep "$(date +%Y-%m-%d)" data/logs/unichain_cli.log
```

### **Extract Transaction Hashes**
```bash
# Get all transaction hashes
grep -o "0x[0-9a-fA-F]\{64\}" data/logs/unichain_cli.log

# Get recent transactions
tail -n 100 data/logs/unichain_cli.log | grep -o "0x[0-9a-fA-F]\{64\}"
```

### **Monitor Specific Components**
```bash
# Watch liquidity operations
tail -f data/logs/unichain_cli.log | grep "Liquidity"

# Watch token operations
tail -f data/logs/unichain_cli.log | grep "Token"

# Watch network operations
tail -f data/logs/unichain_cli.log | grep "Web3\|Network"
```

## 📝 **Log Rotation**

The CLI automatically manages log files:

### **Rotation Policy**
- **Max file size**: 10 MB
- **Max files**: 5 rotated logs
- **Naming**: `unichain_cli.log`, `unichain_cli.log.1`, etc.

### **Manual Log Management**
```bash
# Archive current logs
cp data/logs/unichain_cli.log data/logs/unichain_cli_$(date +%Y%m%d).log

# Clear current logs
> data/logs/unichain_cli.log

# Remove old logs
find data/logs/ -name "*.log.*" -mtime +30 -delete
```

## 🚨 **Troubleshooting with Logs**

### **Step-by-Step Debugging Process**

#### **1. Identify the Problem**
```bash
# Check recent errors
tail -n 50 data/logs/unichain_cli.log | grep "ERROR"

# Find the failed command
grep -B 5 -A 5 "ERROR" data/logs/unichain_cli.log | tail -n 20
```

#### **2. Get More Details**
```bash
# Run command with verbose logging
cli --verbose [your-command]

# Monitor logs in real-time
tail -f data/logs/unichain_cli.log
```

#### **3. Trace the Issue**
```bash
# Find the command that failed
grep "Command Start" data/logs/unichain_cli.log | tail -n 5

# Trace the specific operation
grep -A 20 "Command Start: your_command" data/logs/unichain_cli.log
```

### **Common Error Patterns**

#### **Insufficient Balance**
```
ERROR - ❌ Token Manager: Insufficient balance for token0
```
**Solution**: Check balance with `cli balance`

#### **Insufficient Allowance**
```
ERROR - ❌ Token Manager: Insufficient allowance for USDC
```
**Solution**: Set approval with `cli approve set`

#### **Network Connection**
```
ERROR - 🔗 Network Error: Connection timeout
```
**Solution**: Check internet and RPC endpoint

#### **Transaction Failure**
```
ERROR - ❌ Transaction Error: execution reverted
```
**Solution**: Check gas, slippage, and contract state

## 📊 **Performance Monitoring**

### **Operation Timing**
```bash
# Find operation durations
grep "Duration:" data/logs/unichain_cli.log

# Find slow operations (>30 seconds)
grep "Duration:" data/logs/unichain_cli.log | awk -F"Duration: " '{print $2}' | awk '$1>30'
```

### **Success Rate Analysis**
```bash
# Count successful operations
grep -c "✅ Success" data/logs/unichain_cli.log

# Count failed operations
grep -c "❌.*failed" data/logs/unichain_cli.log

# Success rate for liquidity operations
grep "liquidity" data/logs/unichain_cli.log | grep -c "✅"
```

## 💡 **Best Practices**

### **Regular Monitoring**
```bash
# Daily log check
grep "$(date +%Y-%m-%d)" data/logs/unichain_cli.log | grep "ERROR"

# Weekly summary
grep "$(date -d '7 days ago' +%Y-%m-%d)" data/logs/unichain_cli.log | grep "Success\|failed"
```

### **Debugging Strategy**
1. **Start with recent logs**: `tail -n 100 data/logs/unichain_cli.log`
2. **Use verbose mode**: `--verbose` flag
3. **Search for errors**: `grep "ERROR"`
4. **Trace operations**: Look for "Command Start" to "Command End"
5. **Check components**: Network, Token Manager, Liquidity Manager

### **Log Maintenance**
- **Archive important logs** before major operations
- **Clean old logs** periodically to save space
- **Monitor log size** to prevent disk issues
- **Use log rotation** settings appropriately

---

**Pro Tip**: Always check logs when reporting issues! Include relevant log snippets to help with troubleshooting. The more detail you provide, the faster issues can be resolved! 🚀 