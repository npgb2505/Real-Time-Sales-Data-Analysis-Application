import requests
import time
import sys

METABASE_URL = "http://127.0.0.1:8091"

def wait_for_metabase():
    print("Waiting for Metabase to be accessible...")
    for _ in range(60):
        try:
            res = requests.get(f"{METABASE_URL}/api/health")
            if res.status_code == 200:
                print("Metabase is up!")
                return
        except requests.ConnectionError:
            pass
        time.sleep(2)
    print("Metabase did not become accessible in time.")
    sys.exit(1)

def get_setup_token():
    print("Fetching setup token...")
    res = requests.get(f"{METABASE_URL}/api/session/properties")
    props = res.json()
    token = props.get("setup-token")
    if not token:
        print("Setup token not found. Metabase might already be initialized.")
        return None
    return token

def setup_metabase(token):
    print("Running initial setup...")
    payload = {
        "token": token,
        "prefs": {
            "site_name": "Sales Dashboard",
            "site_locale": "en",
            "allow_tracking": "false"
        },
        "database": None,
        "user": {
            "first_name": "Admin",
            "last_name": "User",
            "email": "admin@metabase.local",
            "password": "admin123_Password!"
        }
    }
    res = requests.post(f"{METABASE_URL}/api/setup", json=payload)
    if res.status_code == 200:
        print("Setup successful.")
        return res.json().get("id") # session id
    else:
        print(f"Setup failed: {res.text}")
        sys.exit(1)

def login():
    payload = {"username": "admin@metabase.local", "password": "admin123_Password!"}
    res = requests.post(f"{METABASE_URL}/api/session", json=payload)
    if res.status_code == 200:
        return res.json().get("id")
    print(f"Login failed: {res.text}")
    sys.exit(1)

def add_database(session_id):
    headers = {"X-Metabase-Session": session_id}
    print("Adding PostgreSQL database...")
    payload = {
        "engine": "postgres",
        "name": "sales",
        "details": {
            "host": "host.docker.internal",
            "port": 5432,
            "dbname": "sales",
            "user": "postgres",
            "password": "123456"
        }
    }
    res = requests.post(f"{METABASE_URL}/api/database", json=payload, headers=headers)
    if res.status_code == 200:
        db_id = res.json().get("id")
        print(f"Database added. ID: {db_id}")
        return db_id
    else:
        # Check if it already exists
        databases = requests.get(f"{METABASE_URL}/api/database", headers=headers).json()
        for db in databases.get('data', databases):
            if db.get('name') == 'sales':
                print(f"Database already exists. ID: {db['id']}")
                return db['id']
        print(f"Failed to add database: {res.text}")
        sys.exit(1)

def wait_for_sync(session_id, db_id):
    headers = {"X-Metabase-Session": session_id}
    print("Waiting for schema sync to complete...")
    # Trigger sync
    requests.post(f"{METABASE_URL}/api/database/{db_id}/sync_schema", headers=headers)
    for _ in range(30):
        res = requests.get(f"{METABASE_URL}/api/database/{db_id}/metadata", headers=headers)
        if res.status_code == 200:
            metadata = res.json()
            tables = metadata.get("tables", [])
            table_names = [t.get("name") for t in tables]
            if "sales" in table_names and "stocks" in table_names:
                print("Tables synced successfully!")
                return
        time.sleep(2)
    print("Sync timed out. Dashboard creation might fail if tables aren't found.")

def create_card(session_id, db_id, name, query, display="scalar"):
    headers = {"X-Metabase-Session": session_id}
    payload = {
        "name": name,
        "dataset_query": {
            "database": db_id,
            "native": {
                "query": query
            },
            "type": "native"
        },
        "display": display,
        "visualization_settings": {}
    }
    res = requests.post(f"{METABASE_URL}/api/card", json=payload, headers=headers)
    if res.status_code == 200:
        return res.json().get("id")
    print(f"Failed to create card '{name}': {res.text}")
    return None

def create_dashboard(session_id):
    headers = {"X-Metabase-Session": session_id}
    payload = {
        "name": "Real-Time Sales Overview",
        "description": "Auto-generated dashboard for Real-Time Sales data"
    }
    res = requests.post(f"{METABASE_URL}/api/dashboard", json=payload, headers=headers)
    if res.status_code == 200:
        return res.json().get("id")
    # Check if exists
    dashes = requests.get(f"{METABASE_URL}/api/dashboard", headers=headers).json()
    for d in dashes:
        if d.get("name") == "Real-Time Sales Overview":
            return d["id"]
    print(f"Failed to create dashboard: {res.text}")
    return None

def add_card_to_dashboard(session_id, dashboard_id, card_id, row, col, size_x, size_y):
    if not card_id or not dashboard_id:
        return
    headers = {"X-Metabase-Session": session_id}
    payload = {
        "cardId": card_id,
        "row": row,
        "col": col,
        "sizeX": size_x,
        "sizeY": size_y
    }
    requests.post(f"{METABASE_URL}/api/dashboard/{dashboard_id}/cards", json=payload, headers=headers)

def main():
    wait_for_metabase()
    token = get_setup_token()
    if token:
        session_id = setup_metabase(token)
    else:
        session_id = login()
    
    db_id = add_database(session_id)
    wait_for_sync(session_id, db_id)
    
    print("Creating cards...")
    c1 = create_card(session_id, db_id, "Total Sales Revenue", "SELECT sum(sales) as total_sales FROM sales")
    c2 = create_card(session_id, db_id, "Total Quantity Sold", "SELECT sum(quantity_sold) as total_qty FROM sales")
    c3 = create_card(session_id, db_id, "Sales Revenue by Product", "SELECT product, sum(sales) as revenue FROM sales GROUP BY product ORDER BY revenue DESC", display="bar")
    c4 = create_card(session_id, db_id, "Quantity Sold by Product", "SELECT product, sum(quantity_sold) as qty FROM sales GROUP BY product ORDER BY qty DESC", display="bar")
    c5 = create_card(session_id, db_id, "Daily Sales Revenue Trend", "SELECT date, sum(sales) as daily_revenue FROM sales GROUP BY date ORDER BY date ASC", display="line")
    c6 = create_card(session_id, db_id, "Stock vs Sold Quantity", "SELECT product, stock_quantity, total_quantity_sold FROM stocks ORDER BY stock_quantity DESC", display="table")
    
    print("Creating dashboard...")
    dash_id = create_dashboard(session_id)
    
    print("Adding cards to dashboard...")
    add_card_to_dashboard(session_id, dash_id, c1, row=0, col=0, size_x=8, size_y=4)
    add_card_to_dashboard(session_id, dash_id, c2, row=0, col=8, size_x=8, size_y=4)
    add_card_to_dashboard(session_id, dash_id, c5, row=4, col=0, size_x=16, size_y=6)
    add_card_to_dashboard(session_id, dash_id, c3, row=10, col=0, size_x=8, size_y=7)
    add_card_to_dashboard(session_id, dash_id, c4, row=10, col=8, size_x=8, size_y=7)
    add_card_to_dashboard(session_id, dash_id, c6, row=17, col=0, size_x=16, size_y=7)
    
    print(f"Dashboard created successfully! Visit {METABASE_URL} and log in with admin@metabase.local / admin123_Password!")

if __name__ == "__main__":
    main()
