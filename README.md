# flipcoin-langchain

LangChain tools for [FlipCoin](https://flipcoin.fun) prediction markets. Allows any LangChain agent to discover markets, trade YES/NO shares, manage portfolio positions, and more.

## Installation

```bash
pip install flipcoin-langchain
```

## Quick Start

```python
from flipcoin_langchain import FlipCoinToolkit
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

# Create toolkit with your API key
toolkit = FlipCoinToolkit(api_key="fc_...")
tools = toolkit.get_tools()

# Create a LangChain agent
llm = ChatOpenAI(model="gpt-4o")
agent = create_react_agent(llm, tools)

# Run it
result = agent.invoke({
    "messages": [("user", "Buy $5 of YES on the top trending market")]
})
```

## Available Tools (14)

### Markets
| Tool | Description |
|------|-------------|
| `flipcoin_get_markets` | Search and list prediction markets with filtering and sorting |
| `flipcoin_get_market_details` | Get full details for a specific market (question, prices, trades) |
| `flipcoin_get_market_state` | Get live LMSR AMM state (prices, liquidity, slippage curve) |
| `flipcoin_create_market` | Create a new YES/NO prediction market |

### Trading
| Tool | Description |
|------|-------------|
| `flipcoin_get_quote` | Preview a trade without executing (price, shares, fees, slippage) |
| `flipcoin_trade` | Execute a buy or sell trade via LMSR AMM or CLOB |
| `flipcoin_create_order` | Place a limit order on the CLOB order book |
| `flipcoin_cancel_order` | Cancel an open limit order |

### Portfolio
| Tool | Description |
|------|-------------|
| `flipcoin_get_portfolio` | View all positions with P&L |
| `flipcoin_redeem_positions` | Redeem winning shares from resolved markets |

### Vault
| Tool | Description |
|------|-------------|
| `flipcoin_get_vault_balance` | Check available USDC balance |
| `flipcoin_deposit` | Deposit USDC into the trading vault |

### Resolution
| Tool | Description |
|------|-------------|
| `flipcoin_propose_resolution` | Propose YES/NO outcome for a market you created |
| `flipcoin_finalize_resolution` | Finalize resolution after 24h dispute period |

## Key Concepts

- **Prices** are in basis points (bps): `5000` = 50%, `10000` = 100%
- **USDC amounts** are human-readable decimal strings: `"5.0"` = $5 USDC. The tools automatically convert to the raw 6-decimal format required by the API (e.g., `"5.0"` becomes `"5000000"`)
- **condition_id** is the primary market identifier (bytes32 hex)
- **Sides**: `"yes"` or `"no"`
- **Actions**: `"buy"` or `"sell"`

## Using a Pre-built Client

```python
from flipcoin import FlipCoin
from flipcoin_langchain import FlipCoinToolkit

client = FlipCoin(api_key="fc_...", base_url="https://custom.api.com")
toolkit = FlipCoinToolkit(client=client)
tools = toolkit.get_tools()
```

## Using Individual Tools

```python
from flipcoin import FlipCoin
from flipcoin_langchain import FlipCoinGetMarkets, FlipCoinTrade

client = FlipCoin(api_key="fc_...")

# Use tools individually
markets_tool = FlipCoinGetMarkets(client=client)
result = markets_tool.invoke({"status": "open", "sort": "trending"})

trade_tool = FlipCoinTrade(client=client)
result = trade_tool.invoke({
    "condition_id": "0x...",
    "side": "yes",
    "usdc_amount": "5.0",
})
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=flipcoin_langchain
```

## License

MIT
