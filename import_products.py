import os
import csv
from db import get_db, init_db

CSV_PATH = os.environ.get("PRODUCTS_CSV", "products.csv")


def _to_int(x, default=0):
    try:
        return int(str(x).strip())
    except Exception:
        return default


def _to_float(x, default=0.0):
    try:
        return float(str(x).strip())
    except Exception:
        return default


def import_products(csv_path: str):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV non trovato: {csv_path}")

    init_db()
    conn = get_db()
    cur = conn.cursor()

    inserted = 0
    updated = 0
    skipped = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required_cols = {
            "sku", "name", "description", "category", "image_url",
            "price", "is_active", "qty_on_hand"
        }
        if not required_cols.issubset(set(reader.fieldnames or [])):
            raise ValueError(
                f"CSV intestazione errata. Richieste: {sorted(required_cols)}. "
                f"Trovate: {reader.fieldnames}"
            )

        for row in reader:
            sku = row["sku"].strip()
            name = row["name"].strip()
            description = row["description"].strip()
            category = row["category"].strip()
            image_url = row["image_url"].strip()
            price = _to_float(row["price"], 0.0)
            is_active = _to_int(row["is_active"], 1)
            qty = _to_int(row["qty_on_hand"], 0)

            if not sku or not name or price <= 0:
                skipped += 1
                continue

            # 1) controlla se il prodotto esiste già (sku unico)
            existing = cur.execute(
                "SELECT id FROM products WHERE sku = ?",
                (sku,)
            ).fetchone()

            if existing:
                product_id = existing["id"] if isinstance(existing, dict) else existing[0]

                # Update prodotto
                cur.execute("""
                    UPDATE products
                    SET name=?, description=?, category=?, image_url=?, price=?, is_active=?
                    WHERE id=?
                """, (name, description, category, image_url, price, is_active, product_id))

                # Update stock (se esiste inventory)
                inv = cur.execute(
                    "SELECT product_id FROM inventory WHERE product_id=?",
                    (product_id,)
                ).fetchone()

                if inv:
                    cur.execute("""
                        UPDATE inventory
                        SET qty_on_hand=?, updated_at=CURRENT_TIMESTAMP
                        WHERE product_id=?
                    """, (qty, product_id))
                else:
                    cur.execute("""
                        INSERT INTO inventory (product_id, qty_on_hand)
                        VALUES (?, ?)
                    """, (product_id, qty))

                updated += 1

            else:
                # Inserisci nuovo prodotto
                cur.execute("""
                    INSERT INTO products (sku, name, description, category, image_url, price, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (sku, name, description, category, image_url, price, is_active))

                product_id = cur.lastrowid

                cur.execute("""
                    INSERT INTO inventory (product_id, qty_on_hand)
                    VALUES (?, ?)
                """, (product_id, qty))

                inserted += 1

    conn.commit()
    conn.close()

    print(f"[import_products] CSV: {csv_path}")
    print(f"[import_products] inserted: {inserted}")
    print(f"[import_products] updated:  {updated}")
    print(f"[import_products] skipped:  {skipped}")


if __name__ == "__main__":
    import_products(CSV_PATH)