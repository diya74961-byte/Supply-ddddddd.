"""
Supply Chain Blockchain Tracker - Streamlit App

Run Instructions:
1. Save as app.py
2. pip install -r requirements.txt
3. streamlit run app.py
"""

import streamlit as st
import hashlib
import json
import pandas as pd
from datetime import datetime
from typing import List, Dict

def hash_block(block: Dict) -> str:
    block_string = json.dumps(block, sort_keys=True).encode()
    return hashlib.sha256(block_string).hexdigest()

def create_genesis_block() -> Dict:
    genesis = {
        "index": 0,
        "timestamp": datetime.utcnow().isoformat(),
        "transactions": [],
        "previous_hash": "0",
    }
    genesis["hash"] = hash_block(genesis)
    return genesis

def create_block(index: int, transactions: List[Dict], previous_hash: str) -> Dict:
    block = {
        "index": index,
        "timestamp": datetime.utcnow().isoformat(),
        "transactions": transactions,
        "previous_hash": previous_hash,
    }
    block["hash"] = hash_block(block)
    return block

def verify_chain(chain: List[Dict]) -> bool:
    if not chain:
        return True
    for i in range(1, len(chain)):
        prev = chain[i - 1]
        curr = chain[i]
        if curr["previous_hash"] != prev["hash"]:
            return False
        temp = curr.copy()
        stored_hash = temp.pop("hash", None)
        if hash_block(temp) != stored_hash:
            return False
    return True

def add_transaction_to_pool(pool: List[Dict], tx: Dict):
    pool.append(tx)

def mine_block(chain: List[Dict], pool: List[Dict]):
    index = len(chain)
    previous_hash = chain[-1]["hash"] if chain else "0"
    block = create_block(index=index, transactions=pool.copy(), previous_hash=previous_hash)
    chain.append(block)
    pool.clear()
    return block

def get_product_history(chain: List[Dict], product_id: str) -> List[Dict]:
    history = []
    for block in chain:
        for tx in block.get("transactions", []):
            if tx.get("product_id") == product_id:
                rec = tx.copy()
                rec["block_index"] = block["index"]
                rec["block_timestamp"] = block["timestamp"]
                history.append(rec)
    history.sort(key=lambda x: x.get("timestamp", ""))
    return history

st.set_page_config(page_title="Supply Chain Blockchain Tracker", layout="wide")
st.title("📦 Supply Chain Blockchain Tracker (Demo)")

if "chain" not in st.session_state:
    st.session_state.chain = [create_genesis_block()]
if "tx_pool" not in st.session_state:
    st.session_state.tx_pool = []

if "seeded" not in st.session_state:
    sample_txs = [
        {
            "product_id": "MANGO-001",
            "from_role": "Farmer",
            "to_role": "Wholesaler",
            "amount": 1000.0,
            "currency": "INR",
            "customer_name": "Guest Customer",
            "timestamp": datetime(2018, 1, 1, 6, 0).isoformat(),
            "location": "Village A",
            "notes": "Harvested and packed",
        },
        {
            "product_id": "MANGO-001",
            "from_role": "Wholesaler",
            "to_role": "Distributor",
            "amount": 1200.0,
            "currency": "INR",
            "customer_name": "Guest Customer",
            "timestamp": datetime(2018, 1, 2, 10, 30).isoformat(),
            "location": "City Hub",
            "notes": "Loaded onto refrigerated truck",
        },
    ]
    st.session_state.chain.append(create_block(index=1, transactions=sample_txs, previous_hash=st.session_state.chain[-1]["hash"]))
    st.session_state.seeded = True

left, right = st.columns([1, 2])

with left:
    st.header("Add a Supply-Chain Step")
    with st.form("tx_form"):
        product_id = st.text_input("Product ID", value="", placeholder="e.g., MANGO-001")
        from_role = st.selectbox("From (role)", ["Farmer", "Wholesaler", "Distributor", "Retailer", "Customer"])
        to_role = st.selectbox("To (role)", ["Wholesaler", "Distributor", "Retailer", "Customer"], index=0)
        amount = st.number_input("Amount (numeric)", min_value=0.0, value=0.0, format="%.2f")
        currency = st.text_input("Currency", value="INR")
        customer_name = st.text_input("Customer name (default)", value="Guest Customer")
        location = st.text_input("Location", value="")
        notes = st.text_area("Notes", value="")
        use_custom_time = st.checkbox("Use custom timestamp", value=False)
        if use_custom_time:
            custom_time = st.datetime_input("Timestamp (UTC)", value=datetime.utcnow())
            tx_timestamp = custom_time.isoformat()
        else:
            tx_timestamp = datetime.utcnow().isoformat()

        submitted = st.form_submit_button("Add transaction to pool")

    if submitted:
        if not product_id:
            st.error("Please provide a Product ID.")
        else:
            tx = {
                "product_id": product_id.strip(),
                "from_role": from_role,
                "to_role": to_role,
                "amount": float(amount),
                "currency": currency.strip() or "INR",
                "customer_name": customer_name.strip() or "Guest Customer",
                "timestamp": tx_timestamp,
                "location": location.strip(),
                "notes": notes.strip(),
            }
            add_transaction_to_pool(st.session_state.tx_pool, tx)
            st.success(f"Transaction added to pool for product {tx['product_id']}. Pool size: {len(st.session_state.tx_pool)}")

    st.markdown("---")
    st.subheader("Pending transaction pool")
    if st.session_state.tx_pool:
        df_pool = pd.DataFrame(st.session_state.tx_pool)
        st.dataframe(df_pool)
        if st.button("Mine block (commit pending txs)"):
            new_block = mine_block(st.session_state.chain, st.session_state.tx_pool)
            st.success(f"Mined block #{new_block['index']} with {len(new_block['transactions'])} tx(s).")
    else:
        st.info("No pending transactions. Add one using the form above.")

with right:
    st.header("Search product journey")
    search_id = st.text_input("Enter Product ID to search", value="MANGO-001")
    if st.button("Show journey"):
        if not search_id.strip():
            st.error("Please enter a Product ID.")
        else:
            history = get_product_history(st.session_state.chain, search_id.strip())
            if not history:
                st.warning("No records found for that product ID.")
            else:
                df = pd.DataFrame(history)
                cols_order = [
                    "block_index", "block_timestamp", "timestamp", "from_role", "to_role", "location",
                    "amount", "currency", "customer_name", "notes", "product_id",
                ]
                cols_present = [c for c in cols_order if c in df.columns]
                df = df[cols_present]

                st.subheader(f"Journey for {search_id.strip()} — {len(df)} event(s)")
                st.dataframe(df)

                total_amount = df["amount"].sum() if "amount" in df.columns else 0
                first_time = df["timestamp"].min() if "timestamp" in df.columns else None
                last_time = df["timestamp"].max() if "timestamp" in df.columns else None

                st.markdown("**Summary**")
                col1, col2, col3 = st.columns(3)
                col1.metric("Total amount (sum)", f"{total_amount:.2f} {df['currency'].iloc[0] if 'currency' in df.columns else ''}")
                col2.metric("First seen (tx time)", first_time)
                col3.metric("Last seen (tx time)", last_time)

                st.markdown("**Timeline (most recent first)**")
                st.table(df.sort_values(by="timestamp", ascending=False).reset_index(drop=True))

    st.markdown("---")
    st.header("Blockchain & Chain Explorer")
    st.write(f"Chain length: {len(st.session_state.chain)} block(s)")
    if st.button("Verify chain integrity"):
        ok = verify_chain(st.session_state.chain)
        if ok:
            st.success("Chain verified — all hashes match and previous_hash links intact.")
        else:
            st.error("Chain verification failed! Data tampering suspected.")

    for block in st.session_state.chain:
        with st.expander(f"Block #{block['index']} — {len(block.get('transactions', []))} tx(s) — hash: {block['hash'][:12]}..."):
            st.json({k: block[k] for k in block if k != "transactions"})
            if block.get("transactions"):
                st.dataframe(pd.DataFrame(block["transactions"]))

st.markdown("---")
st.info("This is a teaching demo. Extend with CSV export, DB persistence, or maps if needed.")
