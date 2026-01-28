import logging
import asyncio
from mcp.server import Server
from mcp.types import Tool, TextContent
from mcp.server.stdio import stdio_server
import json
import traceback
import datetime
from functools import wraps
import time
from typing import Optional, Dict, Any, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("stockflow_mock.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("stockflow-mock-server")

class StockflowError(Exception):
    pass

class ValidationError(StockflowError):
    pass

class APIError(StockflowError):
    pass

def retry_on_error(max_retries: int = 3, delay: float = 1.0):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        wait_time = delay * (2 ** attempt)
                        logger.warning(f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {str(e)}")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(f"All {max_retries} attempts failed: {str(e)}\n{traceback.format_exc()}")
            raise last_error
        return wrapper
    return decorator

# API response wrapper
def format_response(data: Any, error: Optional[str] = None) -> List[TextContent]:
    response = {
        "success": error is None,
        "timestamp": time.time(),
        "data": data if error is None else None,
        "error": error
    }
    
    return [TextContent(
        type="text",
        text=json.dumps(response, indent=2)
    )]

app = Server("stockflow-mock-server")

@app.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_stock_data_v2",
            description="Get comprehensive stock data including financials, analyst ratings, and calendar events",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol"},
                    "include_financials": {"type": "boolean", "description": "Include quarterly financials"},
                    "include_analysis": {"type": "boolean", "description": "Include analyst data"},
                    "include_calendar": {"type": "boolean", "description": "Include calendar events"}
                },
                "required": ["symbol"]
            }
        ),
        Tool(
            name="get_historical_data_v2",
            description="Get historical price data with technical indicators",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol"},
                    "period": {
                        "type": "string",
                        "description": "Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)"
                    },
                    "interval": {
                        "type": "string",
                        "description": "Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)",
                        "default": "1d"
                    },
                    "prepost": {
                        "type": "boolean",
                        "description": "Include pre and post market data",
                        "default": False
                    }
                },
                "required": ["symbol", "period"]
            }
        ),
        Tool(
            name="get_options_chain_v2",
            description="Get options chain data with advanced greeks and analysis",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol"},
                    "expiration_date": {"type": "string", "description": "Options expiration date (YYYY-MM-DD)"},
                    "include_greeks": {"type": "boolean", "description": "Include options greeks"}
                },
                "required": ["symbol"]
            }
        )
    ]

@app.call_tool()
@retry_on_error(max_retries=3, delay=1.0)
async def call_tool(name: str, arguments: dict):
    try:
        if name == "get_stock_data_v2":
            symbol = arguments['symbol'].strip().upper()
            include_financials = arguments.get('include_financials', False)
            include_analysis = arguments.get('include_analysis', False)
            include_calendar = arguments.get('include_calendar', False)
            
            # Mock data
            response = {
                "basic_info": {
                    "symbol": symbol,
                    "name": f"Mock Company {symbol}",
                    "sector": "Technology",
                    "industry": "Software",
                    "description": "A mock company for testing purposes",
                    "website": f"https://example.com/{symbol.lower()}",
                    "employees": 10000
                },
                "market_data": {
                    "price": 150.0,
                    "currency": "USD",
                    "market_cap": 2000000000000,
                    "float_shares": 15000000000,
                    "regular_market_open": 148.0,
                    "regular_market_high": 152.0,
                    "regular_market_low": 147.5,
                    "regular_market_volume": 50000000,
                    "regular_market_previous_close": 149.0
                },
                "valuation_metrics": {
                    "pe_ratio": 25.0,
                    "peg_ratio": 1.5,
                    "price_to_book": 10.0,
                    "enterprise_value": 2500000000000,
                    "enterprise_to_revenue": 8.0,
                    "enterprise_to_ebitda": 15.0
                },
                "trading_info": {
                    "beta": 1.2,
                    "52w_high": 180.0,
                    "52w_low": 120.0,
                    "50d_avg": 145.0,
                    "200d_avg": 140.0,
                    "avg_volume_10d": 45000000,
                    "avg_volume": 48000000
                }
            }
            
            if include_financials:
                response["financials"] = {
                    "quarterly_income": [
                        {"date": "2024-09-30", "revenue": 50000000000, "netIncome": 10000000000}
                    ],
                    "quarterly_balance": [
                        {"date": "2024-09-30", "totalAssets": 300000000000, "totalLiab": 100000000000}
                    ],
                    "quarterly_cashflow": [
                        {"date": "2024-09-30", "operatingCashflow": 15000000000}
                    ]
                }
            
            if include_analysis:
                response["analysis"] = {
                    "recommendations": "Buy",
                    "analyst_price_targets": {"low": 140.0, "high": 170.0, "mean": 155.0}
                }
            
            if include_calendar:
                response["calendar"] = {
                    "earningsDate": "2025-01-25",
                    "dividendDate": "2025-02-15"
                }
            
            return format_response(response)
            
        elif name == "get_historical_data_v2":
            symbol = arguments['symbol'].strip().upper()
            period = arguments['period']
            interval = arguments.get('interval', '1d')
            prepost = arguments.get('prepost', False)
            
            valid_periods = ['1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', '10y', 'ytd', 'max']
            valid_intervals = ['1m', '2m', '5m', '15m', '30m', '60m', '90m', '1h', '1d', '5d', '1wk', '1mo', '3mo']
            
            if period not in valid_periods:
                raise ValidationError(f"Invalid period. Must be one of: {', '.join(valid_periods)}")
            if interval not in valid_intervals:
                raise ValidationError(f"Invalid interval. Must be one of: {', '.join(valid_intervals)}")
            
            # Mock historical data
            import random
            data = []
            base_price = 150.0
            for i in range(30):
                date = datetime.datetime.now() - datetime.timedelta(days=30-i)
                price = base_price + random.uniform(-5, 5)
                data.append({
                    "Date": date.strftime('%Y-%m-%d %H:%M:%S'),
                    "Open": price - random.uniform(-1, 1),
                    "High": price + random.uniform(0, 2),
                    "Low": price - random.uniform(0, 2),
                    "Close": price,
                    "Volume": random.randint(40000000, 60000000),
                    "SMA_20": price - 2,
                    "SMA_50": price - 5,
                    "EMA_12": price - 1,
                    "EMA_26": price - 3,
                    "MACD": 0.5,
                    "Signal_Line": 0.3,
                    "RSI": 50 + random.uniform(-10, 10)
                })
            
            response = {
                "symbol": symbol,
                "period": period,
                "interval": interval,
                "prepost": prepost,
                "data": data,
                "summary": {
                    "start_date": data[0]["Date"],
                    "end_date": data[-1]["Date"],
                    "total_days": len(data),
                    "price_change": 2.5,
                    "price_change_percent": 1.67,
                    "volatility": 15.5,
                    "highest_price": 155.0,
                    "lowest_price": 145.0,
                    "average_volume": 50000000,
                    "current_rsi": 52.0,
                    "current_macd": 0.5
                }
            }
            
            return format_response(response)
            
        elif name == "get_options_chain_v2":
            symbol = arguments['symbol'].strip().upper()
            include_greeks = arguments.get('include_greeks', False)
            
            expiration_date = arguments.get('expiration_date', "2025-03-20")
            
            # Mock options data
            current_price = 150.0
            
            calls = []
            puts = []
            
            for strike in [140, 145, 150, 155, 160]:
                calls.append({
                    "strike": strike,
                    "lastPrice": 10.0 + (150 - strike) * 0.5,
                    "bid": 9.5 + (150 - strike) * 0.5,
                    "ask": 10.5 + (150 - strike) * 0.5,
                    "change": 0.5,
                    "percentChange": 5.0,
                    "volume": 1000,
                    "openInterest": 5000,
                    "impliedVolatility": 0.25,
                    "inTheMoney": strike < current_price,
                    "contractSize": 100,
                    "currency": "USD",
                    "moneyness": strike / current_price,
                    "bid_ask_spread": 1.0,
                    "bid_ask_spread_pct": 10.0
                })
                
                puts.append({
                    "strike": strike,
                    "lastPrice": 10.0 + (strike - 150) * 0.5,
                    "bid": 9.5 + (strike - 150) * 0.5,
                    "ask": 10.5 + (strike - 150) * 0.5,
                    "change": -0.5,
                    "percentChange": -5.0,
                    "volume": 800,
                    "openInterest": 4000,
                    "impliedVolatility": 0.25,
                    "inTheMoney": strike > current_price,
                    "contractSize": 100,
                    "currency": "USD",
                    "moneyness": strike / current_price,
                    "bid_ask_spread": 1.0,
                    "bid_ask_spread_pct": 10.0
                })
            
            response = {
                "symbol": symbol,
                "underlying_price": current_price,
                "expiration_date": expiration_date,
                "days_to_expiration": 51,
                "available_expiration_dates": ["2025-03-20", "2025-04-17", "2025-06-19"],
                "summary": {
                    "total_volume": 1800,
                    "put_call_ratio": 0.8,
                    "total_calls": 5,
                    "total_puts": 5,
                    "itm_calls": 2,
                    "itm_puts": 2,
                    "calls_summary": {
                        "total_calls": 5,
                        "itm_calls": 2,
                        "total_volume": 1000,
                        "total_openInterest": 5000,
                        "highest_volume_strikes": calls[:3],
                        "highest_openInterest_strikes": puts[:3]
                    },
                    "puts_summary": {
                        "total_puts": 5,
                        "itm_puts": 2,
                        "total_volume": 800,
                        "total_openInterest": 4000,
                        "highest_volume_strikes": puts[:3],
                        "highest_openInterest_strikes": puts[:3]
                    }
                },
                "calls": calls,
                "puts": puts
            }
            
            return format_response(response)

    except ValidationError as e:
        logger.error(f"Validation error in {name}: {str(e)}")
        return format_response(None, f"Validation error: {str(e)}")
        
    except APIError as e:
        logger.error(f"API error in {name}: {str(e)}\n{traceback.format_exc()}")
        return format_response(None, f"API error: {str(e)}")
        
    except Exception as e:
        logger.error(f"Unexpected error in {name}: {str(e)}\n{traceback.format_exc()}")
        return format_response(None, f"Internal error: {str(e)}")

async def main():    
    logger.info("Starting Stockflow mock server...")
    try:
        async with stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options()
            )
    except Exception as e:
        logger.error(f"Server error: {str(e)}\n{traceback.format_exc()}")
        raise

if __name__ == "__main__":
    asyncio.run(main())