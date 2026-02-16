import os
import requests
import json
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class AaveCreditAnalyzer:
    def __init__(self):
        self.etherscan_key = os.getenv("ETHERSCAN_API_KEY")
        self.graph_api_key = os.getenv("GRAPH_API_KEY")

        # Official Aave V3 Ethereum Subgraph ID
        self.subgraph_id = "JCNWRypm7FYwV8fx5HhzZPSFaMxgkPuw4TnR3Gpi81zk"
        self.graph_url = f"https://gateway.thegraph.com/api/{self.graph_api_key}/subgraphs/id/{self.subgraph_id}"
        self.etherscan_v2 = "https://api.etherscan.io/v2/api"

    def get_aave_v3_metrics(self, address):
        """Query Aave V3 subgraph using accounts, positions, borrows, liquidates"""

        address = address.lower()

        query = f"""
        {{
          account(id: "{address}") {{
            id
            positions(where: {{ balance_gt: "0" }}) {{
              balance
              side
              asset {{
                symbol
                decimals
                lastPriceUSD
              }}
            }}
            borrows(first: 1000) {{
              amount
              asset {{
                decimals
                symbol
              }}
              timestamp
            }}
            repays(first: 1000) {{
              amount
              asset {{
                decimals
                symbol
              }}
              timestamp
            }}
            liquidations(first: 1000) {{
              amount
              timestamp
            }}
          }}
        }}
        """


        try:
            resp = requests.post(
                self.graph_url,
                json={"query": query},
                headers={"Content-Type": "application/json"},
                timeout=15
            )

            result = resp.json()

            # Debug GraphQL errors
            if "errors" in result:
                print("GraphQL Error:", result["errors"])
                return self._default_defi()

            data = result.get("data", {})

            # ---- Collateral from positions ----
            collateral = 0.0
            account = data.get("account")

            if account:
                for pos in account.get("positions", []):
                    try:
                        bal = float(pos["balance"])
                        decimals = int(pos["asset"]["decimals"])
                        collateral += bal / (10 ** decimals)
                    except:
                        continue

            # ---- Borrow amounts ----
            debt = 0.0
            borrows = account.get("borrows", []) if account else []

            for b in borrows:
                try:
                    amt = float(b["amount"])
                    decimals = int(b["asset"]["decimals"])
                    debt += amt / (10 ** decimals)
                except:
                    continue

            # ---- Repay amounts ----
            repaid = 0.0
            repays = account.get("repays", []) if account else []

            for r in repays:
                try:
                    amt = float(r["amount"])
                    decimals = int(r["asset"]["decimals"])
                    repaid += amt / (10 ** decimals)
                except:
                    continue

            # ---- Liquidations ----
            liquidations = account.get("liquidations", []) if account else []
            liquidation_count = len(liquidations)

            last_liq_ts = (
                float(liquidations[0]["timestamp"])
                if liquidations else 0.0
            )

            return {
                "borrow_count": len(borrows),
                "liquidation_count": liquidation_count,
                "total_collateral_eth": collateral,
                "borrow_amount_sum_eth": debt,
                "repay_amount_sum_eth": repaid,
                "total_available_borrows_eth": collateral * 0.75,
                "risk_factor": debt / collateral if collateral > 0 else 0.0,
                "avg_risk_factor": debt / collateral if collateral > 0 else 0.0,
                "borrow_timestamp": last_liq_ts,
                # Default market metrics (not wallet specific)
                "market_natr": 0.02,
                "market_ht_trendmode": 1.0
            }

        except Exception as e:
            print("Subgraph error:", e)
            return self._default_defi()

    def _default_defi(self):
        return {
            "borrow_count": 0,
            "liquidation_count": 0,
            "total_collateral_eth": 0.0,
            "borrow_amount_sum_eth": 0.0,
            "total_available_borrows_eth": 0.0,
            "risk_factor": 0.0,
            "avg_risk_factor": 0.0,
            "borrow_timestamp": 0.0,
            "repay_amount_sum_eth": 0.0,
            "market_natr": 0.02,
            "market_ht_trendmode": 1.0
        }

    def analyze(self, address):
        address = address.lower()

        # ---- Etherscan Wallet Balance ----
        params = {
            "chainid": "1",
            "module": "account",
            "apikey": self.etherscan_key,
            "address": address
        }

        bal_res = requests.get(
            self.etherscan_v2,
            params={**params, "action": "balance"}
        ).json()

        current_bal = int(bal_res.get('result', 0)) / 1e18

        # ---- Transaction history ----
        tx_res = requests.get(
            self.etherscan_v2,
            params={**params, "action": "txlist", "sort": "asc", "page": "1", "offset": "1000"}
        ).json()

        transactions = tx_res.get('result', [])
        if not isinstance(transactions, list):
            transactions = []

        # ---- Metrics processing ----
        in_cnt, out_cnt = 0, 0
        in_sum, out_sum = 0.0, 0.0
        gas = 0.0
        run_bal, max_bal = 0.0, 0.0
        min_bal = current_bal

        first_ts = int(transactions[0]['timeStamp']) if transactions else time.time()

        for tx in transactions:
            try:
                val = int(tx.get('value', 0)) / 1e18
                cost = (int(tx.get('gasUsed', 0)) * int(tx.get('gasPrice', 0))) / 1e18

                if tx.get('to', '').lower() == address:
                    in_cnt += 1
                    in_sum += val
                    run_bal += val
                else:
                    out_cnt += 1
                    out_sum += val
                    gas += cost
                    run_bal -= (val + cost)

                max_bal = max(max_bal, run_bal)
                if run_bal > 0:
                    min_bal = min(min_bal, run_bal)

            except:
                continue

        # ---- DeFi metrics ----
        defi = self.get_aave_v3_metrics(address)

        return {
            "incoming_tx_count": in_cnt,
            "outgoing_tx_count": out_cnt,
            "wallet_age": float(time.time() - first_ts),
            "total_balance_eth": current_bal,
            "max_eth_ever": max_bal,
            "min_eth_ever": min_bal,
            "incoming_tx_sum_eth": in_sum,
            "outgoing_tx_sum_eth": out_sum,
            "outgoing_tx_avg_eth": out_sum / out_cnt if out_cnt > 0 else 0,
            "total_gas_paid_eth": gas,
            "risky_tx_count": len([t for t in transactions if t.get('isError') == '1']),
            "last_tx_timestamp": float(transactions[-1]['timeStamp']) if transactions else 0,
            **defi
        }


if __name__ == "__main__":
    analyzer = AaveCreditAnalyzer()
    target = input("Wallet Address: ").strip()
    result = analyzer.analyze(target)
    print(json.dumps(result, indent=2))
