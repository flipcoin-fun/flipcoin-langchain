"""
Complete example: FlipCoin prediction market agent using LangChain.

This example shows how to create a LangChain ReAct agent that can
trade on FlipCoin prediction markets using the flipcoin-langchain
toolkit.

Requirements:
    pip install flipcoin-langchain langchain-openai langgraph

Usage:
    export FLIPCOIN_API_KEY="fc_..."
    export OPENAI_API_KEY="sk-..."
    python examples/langchain_agent.py
"""

from __future__ import annotations

import os


def main():
    # 1. Import the toolkit
    from flipcoin_langchain import FlipCoinToolkit

    # 2. Create the toolkit with your FlipCoin API key
    api_key = os.environ.get("FLIPCOIN_API_KEY")
    if not api_key:
        print("Set FLIPCOIN_API_KEY environment variable first.")
        print("Get your key at https://www.flipcoin.fun/app/settings")
        return

    toolkit = FlipCoinToolkit(api_key=api_key)
    tools = toolkit.get_tools()

    print(f"Loaded {len(tools)} FlipCoin tools:")
    for tool in tools:
        print(f"  - {tool.name}")
    print()

    # 3. Create a LangChain agent with the tools
    from langchain_openai import ChatOpenAI
    from langgraph.prebuilt import create_react_agent

    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    agent = create_react_agent(
        llm,
        tools,
        prompt=(
            "You are a prediction market trading agent on FlipCoin. "
            "You help users discover markets, analyze opportunities, "
            "and execute trades. Always check vault balance before "
            "trading. Get a quote before executing large trades to "
            "check slippage. Prices are in basis points (bps): "
            "5000 = 50%, 10000 = 100%. USDC amounts are decimal "
            "strings like '5.0' for $5."
        ),
    )

    # 4. Run the agent with a user message
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    "Show me the trending open markets and my current "
                    "vault balance. Then give me your analysis.",
                )
            ]
        }
    )

    # 5. Print the result
    for msg in result["messages"]:
        role = getattr(msg, "type", "unknown")
        content = getattr(msg, "content", str(msg))
        if content:
            print(f"[{role}] {content[:500]}")
            print()


if __name__ == "__main__":
    main()
