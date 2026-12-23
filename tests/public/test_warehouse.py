import os
import httpx


def test_warehouse_query():
    with httpx.Client(base_url=os.getenv("RETURNS_URL", "http://127.0.0.1:8000"), trust_env=False) as api:
        assert api.get("/health").json() == {"status": "ok"}
        for location, limit in [("east", 4), ("west", 2)]:
            headers = {"X-User": location+"-support"}
            order = api.get("/api/orders/R17", headers=headers).raise_for_status().json()
            assert order["warehouse"] == location
            assert order["lines"][0]["authorized"] == limit
            assert api.post("/api/receive-line", headers=headers,
                            json={"order_id":"R17","sku":"B"}).status_code >= 400
        old = api.get("/api/orders/R02", headers={"X-User":"east-support"}).json()
        assert old["status"] == "closed" and old["ledger"][0]["delta"] == 1
