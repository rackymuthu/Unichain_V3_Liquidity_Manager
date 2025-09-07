# Unichain V3 MVP CLI

A comprehensive command-line interface for managing Uniswap V3 liquidity positions and ERC20 tokens on the Unichain network.

## 🚀 **What This Application Does**

The Unichain V3 MVP CLI is a powerful tool that allows you to:

- **💰 Manage Token Balances**: Check your ETH and ERC20 token balances
- **🛡️ Handle Token Approvals**: Set, check, and revoke token allowances for DeFi operations
- **💎 Add Liquidity**: Provide liquidity to Uniswap V3 pools and earn trading fees
- **📊 Remove Liquidity**: Withdraw your liquidity when needed
- **💸 Collect Fees**: Harvest accumulated trading fees from your positions
- **🔍 Monitor Positions**: Track all your liquidity positions and their status
- **🏊 Check Pools**: Verify pool existence and get detailed pool information

## 🌟 **Key Features**

### **Comprehensive Liquidity Management**
- Add liquidity to Uniswap V3 pools with custom price ranges
- Remove liquidity partially or completely
- Collect trading fees earned from your positions
- Real-time position tracking and monitoring

### **Advanced Fee Management**
- Separate fee command module for easy fee operations
- Display available fees across all positions
- Collect fees with transaction previews
- USD value estimation for common trading pairs

### **User-Friendly Interface**
- Rich console output with colors and tables
- Dry-run mode for all operations
- Interactive confirmations
- Detailed transaction previews

### **Production Ready**
- Comprehensive error handling
- Transaction logging and history
- Gas estimation and optimization
- Slippage protection

## 🏗️ **Architecture Overview**

```
├── src/
│   ├── commands/          # CLI command modules
│   │   ├── balance.py     # Balance checking
│   │   ├── approve.py     # Token approvals
│   │   ├── liquidity.py   # Liquidity management
│   │   ├── fees.py        # Fee collection & display
│   │   └── pool.py        # Pool information
│   ├── core/              # Core business logic
│   │   ├── web3/          # Blockchain interaction
│   │   ├── tokens/        # ERC20 token management
│   │   ├── liquidity/     # Uniswap V3 operations
│   │   └── pools/         # Pool checking
│   ├── config/            # Configuration files
│   ├── utils/             # Utility functions
│   └── cli.py             # Main CLI entry point
├── data/                  # Position tracking data
├── docs/                  # Comprehensive documentation
└── tests/                 # Test suites
```

## 📚 **Documentation**

### **Getting Started**
- **[Setup Guide](docs/setup.md)** - Complete project setup instructions
- **[Real-time Use Cases](docs/use-cases.md)** - End-to-end examples with expected outputs

### **Command Reference**
- **[Command Guide](docs/commands.md)** - Detailed explanation of all CLI commands
- **[Logging Guide](docs/logging.md)** - Understanding logs and debugging

### **Advanced Topics**
- **[Configuration](docs/configuration.md)** - Network setup and customization
- **[Troubleshooting](docs/troubleshooting.md)** - Common issues and solutions

## ⚡ **Quick Start**

### **1. Installation**
```bash
# Clone the repository
git clone <repository-url>
cd unichain_v3_mvp

# Set up virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### **2. Configuration**
```bash
# Set up your private key (NEVER commit this)
export PRIVATE_KEY="your_private_key_here"

# Verify setup
cli info
```

### **3. Basic Operations**
```bash
# Check your balance
cli balance

# Check available pools
cli pool exists --token0 WETH --token1 USDC

# Add liquidity (dry run first)
cli liquidity add --token0 WETH --token1 USDC --amount0 0.001 --amount1 3.5 --dry-run

# Check your positions
cli liquidity list

# Check available fees
cli fees show --all
```

## 🛠️ **Available Commands**

### **Balance Management**
```bash
cli balance                 # Check wallet balances
```

### **Token Approvals**
```bash
cli approve set            # Set token allowances
cli approve check          # Check current allowances
cli approve revoke         # Remove token approvals
```

### **Liquidity Operations**
```bash
cli liquidity add          # Add liquidity to pools
cli liquidity remove       # Remove liquidity from positions
cli liquidity list         # View all positions
cli liquidity check        # Validate readiness for operations
```

### **Fee Management**
```bash
cli fees show              # Display available fees
cli fees collect           # Collect accumulated fees
```

### **Pool Information**
```bash
cli pool exists            # Check if pools exist
cli pool info              # Display network pool configuration
```

## 🌐 **Supported Networks**

- **Testnet**: Unichain testnet for development and testing
- **Mainnet**: Ready for production deployment

## 💡 **Key Concepts**

### **Uniswap V3 Liquidity**
Uniswap V3 allows you to provide liquidity within specific price ranges, earning fees when trades occur within your range. Each position is represented by an NFT token with a unique ID.

### **Fee Earning**
You earn fees when:
- Your position has active liquidity (> 0)
- Current price is within your position's range
- Other users trade through your liquidity

### **Position Management**
- **Active**: Currently providing liquidity
- **Partial**: Some liquidity removed
- **Closed**: All liquidity removed

## 🛡️ **Security**

- Never commit private keys to version control
- Use environment variables for sensitive data
- Always test with small amounts first
- Use dry-run mode before executing transactions

## 🚨 **Important Notes**

- This is a testnet implementation - do not use with real funds on mainnet without thorough testing
- Gas costs on Unichain are significantly lower than Ethereum mainnet
- Always verify transaction details before confirming
- Keep your private key secure and never share it

## 🤝 **Contributing**

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 **Support**

- **Documentation**: Check the [docs/](docs/) directory for detailed guides
- **Issues**: Report bugs and feature requests via GitHub issues
- **Logs**: Check `logs/unichain_cli.log` for detailed operation logs

## 🎯 **Next Steps**

1. **[Complete Setup](docs/setup.md)** - Get the project running
2. **[Try Use Cases](docs/use-cases.md)** - Follow real-world examples
3. **[Learn Commands](docs/commands.md)** - Master all available operations
4. **[Understand Logs](docs/logging.md)** - Debug and monitor operations

---

**Ready to start managing your Uniswap V3 positions?** Begin with the **[Setup Guide](docs/setup.md)** and follow the real-time use cases! 🚀 