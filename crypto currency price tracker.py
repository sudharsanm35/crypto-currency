import requests
import pandas as pd
from datetime import datetime
import os


TOP_N = 10                         
CURRENCY = "usd"                    
CSV_FILE = "crypto_prices.csv"      


MIN_PRICE = None                   
MIN_24H_CHANGE = None              



def fetch_crypto_data(top_n: int = TOP_N, currency: str = CURRENCY) -> list[dict]:
    """Fetch top N coins from CoinGecko Markets API."""
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": currency,
        "order": "market_cap_desc",
        "per_page": top_n,
        "page": 1,
        "sparkline": False,
        "price_change_percentage": "24h",
    }
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Fetching top {top_n} coins...")
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    return response.json()



def parse_data(raw: list[dict]) -> pd.DataFrame:
    """Extract relevant fields into a DataFrame."""
    records = []
    for coin in raw:
        records.append({
            "Timestamp":       datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Rank":            coin.get("market_cap_rank"),
            "Name":            coin.get("name"),
            "Symbol":          coin.get("symbol", "").upper(),
            "Price (USD)":     coin.get("current_price"),
            "24h Change (%)":  round(coin.get("price_change_percentage_24h") or 0, 2),
            "Market Cap (USD)":coin.get("market_cap"),
            "Volume 24h (USD)":coin.get("total_volume"),
            "Circulating Supply": coin.get("circulating_supply"),
        })
    return pd.DataFrame(records)



def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Filter coins by price or 24h change (if configured)."""
    original_len = len(df)
    if MIN_PRICE is not None:
        df = df[df["Price (USD)"] >= MIN_PRICE]
        print(f"  → Price filter (≥ ${MIN_PRICE}): {len(df)}/{original_len} coins kept")
    if MIN_24H_CHANGE is not None:
        df = df[df["24h Change (%)"] >= MIN_24H_CHANGE]
        print(f"  → 24h change filter (≥ {MIN_24H_CHANGE}%): {len(df)}/{original_len} coins kept")
    return df



def display(df: pd.DataFrame):
    """Pretty-print the data in the terminal."""
    pd.set_option("display.float_format", "{:,.2f}".format)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 120)

    display_df = df.copy()
    display_df["Price (USD)"]      = display_df["Price (USD)"].apply(lambda x: f"${x:,.4f}")
    display_df["Market Cap (USD)"] = display_df["Market Cap (USD)"].apply(lambda x: f"${x:,.0f}")
    display_df["Volume 24h (USD)"] = display_df["Volume 24h (USD)"].apply(lambda x: f"${x:,.0f}")
    display_df["24h Change (%)"]   = display_df["24h Change (%)"].apply(
        lambda x: f"+{x:.2f}%" if x >= 0 else f"{x:.2f}%"
    )

    print("\n" + "═" * 110)
    print("  🪙  CRYPTOCURRENCY PRICE TRACKER  |  Top", TOP_N, "Coins  |", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("═" * 110)
    print(display_df.drop(columns=["Timestamp"]).to_string(index=False))
    print("═" * 110 + "\n")



def save_to_csv(df: pd.DataFrame, filepath: str = CSV_FILE):
    """Append data to CSV (creates file if it doesn't exist)."""
    file_exists = os.path.isfile(filepath)
    df.to_csv(filepath, mode="a", header=not file_exists, index=False)
    action = "Appended to" if file_exists else "Created"
    print(f"  💾  {action} '{filepath}'  ({len(df)} rows added)\n")



def main():
    try:
        raw   = fetch_crypto_data()
        df    = parse_data(raw)
        df    = apply_filters(df)

        if df.empty:
            print("⚠  No coins matched the current filters. Adjust MIN_PRICE / MIN_24H_CHANGE.")
            return

        display(df)
        save_to_csv(df)

       
        gainer = df.loc[df["24h Change (%)"].idxmax()]
        loser  = df.loc[df["24h Change (%)"].idxmin()]
        print(f"  📈  Biggest gainer : {gainer['Name']} ({gainer['24h Change (%)']:+.2f}%)")
        print(f"  📉  Biggest loser  : {loser['Name']}  ({loser['24h Change (%)']:+.2f}%)")
        print(f"  💰  Highest priced : {df.loc[df['Price (USD)'].idxmax()]['Name']}")
        print()

    except requests.exceptions.ConnectionError:
        print("❌  Network error — check your internet connection.")
    except requests.exceptions.HTTPError as e:
        print(f"❌  HTTP error: {e}")
    except Exception as e:
        print(f"❌  Unexpected error: {e}")


if __name__ == "__main__":
    main()