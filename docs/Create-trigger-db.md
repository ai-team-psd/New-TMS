# 📘 Deployment Guide — PostgreSQL Trigger-Based Aggregation for ANPR Data

## **1️⃣ Prerequisites**

Before starting, ensure:

* ✅ You can connect to your PostgreSQL database (via **psql**, **pgAdmin**, Adminer, or your FastAPI DB connection).
* ✅ You have **SUPERUSER** or **CREATE privilege** to install extensions and create triggers.
* ✅ The aggregation tables already exist:

  * **`anprminutely`**
  * **`anprhourly`**
  * **`anprdaily`**
* Each table must have:

  * `UNIQUE (cam_number, created_at)`
  * `id` as `uuid`
  * `count` as `integer`
  * `created_at` and `updated_at` as `timestamp`

---

## **2️⃣ Enable `pgcrypto` (UUID generation)**

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;
```

**Verify installation:**

```sql
SELECT * FROM pg_extension WHERE extname = 'pgcrypto';
```

---

## **3️⃣ Create the Trigger Function**

```sql
CREATE OR REPLACE FUNCTION update_anpr_aggregates()
RETURNS TRIGGER AS $$
BEGIN
    -- Minutely Aggregation
    INSERT INTO anprminutely (cam_number, count, id, created_at, updated_at)
    VALUES (
        NEW.cam_number,
        1,
        gen_random_uuid(),
        date_trunc('minute', NEW.created_at),
        NOW()
    )
    ON CONFLICT (cam_number, created_at)
    DO UPDATE SET
        count = anprminutely.count + 1,
        updated_at = NOW();

    -- Hourly Aggregation
    INSERT INTO anprhourly (cam_number, count, id, created_at, updated_at)
    VALUES (
        NEW.cam_number,
        1,
        gen_random_uuid(),
        date_trunc('hour', NEW.created_at),
        NOW()
    )
    ON CONFLICT (cam_number, created_at)
    DO UPDATE SET
        count = anprhourly.count + 1,
        updated_at = NOW();

    -- Daily Aggregation
    INSERT INTO anprdaily (cam_number, count, id, created_at, updated_at)
    VALUES (
        NEW.cam_number,
        1,
        gen_random_uuid(),
        date_trunc('day', NEW.created_at),
        NOW()
    )
    ON CONFLICT (cam_number, created_at)
    DO UPDATE SET
        count = anprdaily.count + 1,
        updated_at = NOW();

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
```

---

## **4️⃣ Create the Trigger on `anprdata`**

```sql
CREATE TRIGGER trg_update_anpr_aggregates
AFTER INSERT ON anprdata
FOR EACH ROW
EXECUTE FUNCTION update_anpr_aggregates();
```

---

## **5️⃣ Testing the Deployment**

**Insert sample data:**

```sql
INSERT INTO anprdata (cam_number, plate_number, read_id, id, created_at, updated_at)
VALUES
(1, 'ABC123', 1001, gen_random_uuid(), '2025-08-12 09:34:21', NOW()),
(1, 'XYZ999', 1002, gen_random_uuid(), '2025-08-12 09:34:45', NOW()),
(2, 'LMN555', 1003, gen_random_uuid(), '2025-08-12 10:01:05', NOW());
```

**Check results:**

```sql
SELECT * FROM anprminutely ORDER BY created_at DESC;
SELECT * FROM anprhourly ORDER BY created_at DESC;
SELECT * FROM anprdaily ORDER BY created_at DESC;
```

---

## **6️⃣ Integrating with FastAPI**

Example — Fetch today’s daily count for camera `1`:

```python
from sqlmodel import Session, select
from models import Anprdaily
from datetime import date

with Session(engine) as session:
    results = session.exec(
        select(Anprdaily)
        .where(Anprdaily.cam_number == 1)
        .where(Anprdaily.created_at >= date.today())
    ).all()
```

---

## **7️⃣ Maintenance & Performance Tips**

* If insert rates are **very high**, consider replacing the trigger with a **batch job** for aggregation.
* Monitor table growth:

```sql
\d+ anprminutely
```

* Optimize performance periodically:

```sql
VACUUM ANALYZE anprminutely;
VACUUM ANALYZE anprhourly;
VACUUM ANALYZE anprdaily;
```

* Always test trigger changes in a **staging environment** before deploying to production.
