# Project Setup Guide

This guide will walk you through setting up the Unichain V3 MVP CLI from scratch.

## 📋 **Prerequisites**

### **System Requirements**
- **Python 3.8+** (Python 3.12 recommended)
- **Git** for cloning the repository
- **Terminal/Command Prompt** access
- **Internet connection** for downloading dependencies

### **Knowledge Requirements**
- Basic command line usage
- Understanding of cryptocurrency wallets and private keys
- Basic knowledge of DeFi and liquidity providing

## 🚀 **Step 1: Clone and Setup**

### **1.1 Clone the Repository**
```bash
# Clone the project
git clone <repository-url>
cd unichain_v3_mvp

# Verify you're in the correct directory
ls -la
# You should see: src/, docs/, requirements.txt, README.md, etc.
```

### **1.2 Create Virtual Environment**
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Verify activation (you should see (venv) in your prompt)
which python  # Should point to venv/bin/python
```

### **1.3 Install Dependencies**
```bash
# Install required packages
pip install -r requirements.txt

# Verify installation
pip list
# Should show: web3, click, rich, requests, etc.
```

## 🔐 **Step 2: Configure Wallet**

### **2.1 Get Your Private Key**

⚠️ **SECURITY WARNING**: Never share your private key. Use a test wallet with small amounts only.

**Option A: MetaMask Export**
1. Open MetaMask
2. Click account menu → Account Details
3. Click "Export Private Key"
4. Enter password and copy the key

**Option B: Generate Test Wallet**
```bash
# Generate a new wallet for testing (recommended)
python -c "
from eth_account import Account
account = Account.create()
print(f'Address: {account.address}')
print(f'Private Key: {account.key.hex()}')
"
```

### **2.2 Set Environment Variable**
```bash
# Set private key (NEVER commit this to git)
export PRIVATE_KEY="0x1234567890abcdef..." # Your actual private key

# Verify it's set
echo $PRIVATE_KEY
# Should show your private key

# Make it persistent (optional - add to ~/.bashrc or ~/.zshrc)
echo 'export PRIVATE_KEY="0x1234567890abcdef..."' >> ~/.bashrc
```

### **2.3 Fund Your Wallet (Testnet)**
```bash
# Get your wallet address
cli balance

# Visit Unichain testnet faucet (if available) or bridge from Sepolia
# You'll need:
# - ETH for gas fees
# - USDC for liquidity provision
# - WETH for liquidity provision
```

## ✅ **Step 3: Verify Installation**

### **3.1 Test Basic Commands**
```bash
# Check if CLI works
cli --help
# Should show main command help

# Check system info
cli info
# Should show network information

# Check version
cli version
# Should show version details
```

### **3.2 Test Network Connection**
```bash
# Check your balance
cli balance
# Should show your ETH and token balances

# Verify network connection
cli pool info
# Should show Uniswap V3 configuration
```

### **3.3 Test Pool Availability**
```bash
# Check if pools exist
cli pool exists --token0 WETH --token1 USDC
# Should show pool existence status
```

## 🗂️ **Step 4: Project Structure**

### **4.1 Understanding the Layout**
```
unichain_v3_mvp/
├── src/                    # Main source code
│   ├── cli.py             # CLI entry point
│   ├── commands/          # Command modules
│   │   ├── balance.py     # Balance operations
│   │   ├── approve.py     # Token approvals
│   │   ├── liquidity.py   # Liquidity management
│   │   ├── fees.py        # Fee operations
│   │   └── pool.py        # Pool information
│   ├── core/              # Core business logic
│   │   ├── web3/          # Blockchain interaction
│   │   ├── tokens/        # Token management
│   │   ├── liquidity/     # Uniswap V3 operations
│   │   └── pools/         # Pool operations
│   ├── config/            # Configuration files
│   │   ├── __init__.py    # Network configurations
│   │   ├── constants.py   # System constants
│   │   └── display_constants.py  # UI constants
│   └── utils/             # Utility functions
├── data/                  # Generated data
│   ├── positions/         # Position tracking files
│   └── logs/              # Log files
├── docs/                  # Documentation
├── tests/                 # Test files
├── requirements.txt       # Python dependencies
└── README.md             # Main documentation
```

### **4.2 Data Directories**
```bash
# Create data directories (auto-created on first use)
mkdir -p data/positions
mkdir -p data/logs

# Check structure
tree -a  # or ls -la data/
```

## 🔧 **Step 5: Configuration**

### **5.1 Network Configuration**
The project is pre-configured for Unichain testnet. Check current settings:

```bash
# View current network config
python -c "
from src.config import NETWORKS
import json
print(json.dumps(NETWORKS['testnet'], indent=2))
"
```

### **5.2 Customize Settings (Optional)**
Edit `src/config/__init__.py` if you need to:
- Change default network
- Modify RPC endpoints
- Update contract addresses

### **5.3 Environment Variables**
Create a `.env` file for additional configuration:
```bash
# Create .env file (optional)
cat > .env << EOF
# Network Configuration
DEFAULT_NETWORK=testnet
LOG_LEVEL=INFO

# API Configuration
API_TIMEOUT=30

# Gas Configuration
DEFAULT_GAS_LIMIT=200000
EOF
```

## 🧪 **Step 6: Test Setup**

### **6.1 Run Complete Test**
```bash
# Test full workflow
cli balance               # Check balance
cli pool exists --token0 WETH --token1 USDC  # Check pools
cli liquidity list       # Check positions
cli fees show --all      # Check fees
```

### **6.2 Expected Results**
- **Balance**: Should show your wallet balance (may be 0 if unfunded)
- **Pool**: Should find WETH/USDC pool
- **Positions**: Should show "No positions found" (initially)
- **Fees**: Should show "No positions found" (initially)

## 🎯 **Step 7: Next Steps**

### **7.1 Fund Your Wallet**
```bash
# Get testnet tokens from faucets or bridges
# You'll need:
# - 0.01+ ETH for gas fees
# - Some USDC for liquidity
# - Some WETH for liquidity
```

### **7.2 Test Approvals**
```bash
# Set token approvals (required before adding liquidity)
cli approve set --token USDC --spender v3_position_manager --dry-run
cli approve set --token WETH --spender v3_position_manager --dry-run
```

### **7.3 Ready for Use Cases**
Once setup is complete, continue to:
- **[Real-time Use Cases](use-cases.md)** - Follow end-to-end examples
- **[Command Guide](commands.md)** - Learn all available commands

## 🛠️ **Troubleshooting Setup**

### **Common Issues**

#### **Python Version Error**
```bash
# Check Python version
python --version
# Should be 3.8+

# If wrong version, try:
python3 --version
python3 -m venv venv
```

#### **Permission Errors**
```bash
# On Linux/Mac, you might need:
sudo chown -R $USER:$USER unichain_v3_mvp/
chmod +x venv/bin/activate
```

#### **Package Installation Fails**
```bash
# Update pip first
pip install --upgrade pip

# Install with verbose output
pip install -r requirements.txt -v
```

#### **Private Key Issues**
```bash
# Check if environment variable is set
echo $PRIVATE_KEY

# If empty, re-export:
export PRIVATE_KEY="0x..."

# Verify format (should start with 0x and be 64 characters + 0x)
```

#### **Network Connection Issues**
```bash
# Test internet connection
ping google.com

# Check if RPC is accessible
curl -X POST https://sepolia-rollup.arbitrum.io/rpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

### **Getting Help**
- Check the logs: `tail -f data/logs/unichain_cli.log`
- Enable verbose mode: `cli --verbose <command>`
- Review error messages carefully
- Check network status and funding

## ✅ **Setup Complete!**

Your setup is complete when:
- ✅ All commands run without errors
- ✅ Balance command shows your wallet address
- ✅ Pool commands find available pools
- ✅ Network info displays correctly

**Next**: Continue to **[Real-time Use Cases](use-cases.md)** to see the CLI in action! 