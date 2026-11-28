"""Generate the synthetic customer datasets and the injected-defect manifest.

    python scripts/generate_data.py

Outputs (committed to the repository, so tests never regenerate data at random):
  data/clean_customers.csv      1,000 valid records
  data/defective_customers.csv  the same records with controlled defects injected (+3 duplicated rows)
  data/injected_defects.csv     one line per injected defect, with the findings it should trigger

All people, emails and phone numbers are fictional. Emails use the reserved example.com /
example.org / example.net domains. A fixed seed makes every run produce identical files.
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261128
COLUMNS = ["customer_id", "first_name", "last_name", "email", "phone", "age", "gender", "country", "city",
           "registration_date", "account_status", "annual_income"]

FIRST = ["Amina", "James", "Wanjiru", "Lucas", "Chloé", "Mateo", "Aisha", "Daniel", "Yuki", "Olga", "Kwame",
         "Priya", "Ethan", "Fatima", "Noah", "Zainab", "Liam", "Mei", "Oliver", "Sofia", "Tunde", "Hana", "Ravi",
         "Grace", "Hugo", "Leila", "Samuel", "Ines", "Kofi", "Emma", "Arjun", "Nadia", "Felix", "Imani", "Jonas",
         "Ana", "Kenji", "Esther", "Mohamed", "Clara"]
LAST = ["Okafor", "Smith", "Mwangi", "Dubois", "Silva", "Kimura", "Patel", "Müller", "Johnson", "Mensah",
        "Garcia", "Otieno", "Martin", "Adeyemi", "Tanaka", "Brown", "Kamau", "Rossi", "Nguyen", "Wilson",
        "Achieng", "Schmidt", "Bernard", "Singh", "Taylor", "Oliveira", "Sato", "Mutua", "Laurent", "Clarke"]
COUNTRIES = {  # country: (calling code, cities)
    "Brazil": ("55", ["São Paulo", "Rio de Janeiro", "Brasília"]),
    "Canada": ("1", ["Toronto", "Vancouver", "Montreal"]),
    "France": ("33", ["Paris", "Lyon", "Marseille"]),
    "Germany": ("49", ["Berlin", "Munich", "Hamburg"]),
    "India": ("91", ["Mumbai", "Bengaluru", "Delhi"]),
    "Japan": ("81", ["Tokyo", "Osaka", "Kyoto"]),
    "Kenya": ("254", ["Nairobi", "Mombasa", "Kisumu"]),
    "Nigeria": ("234", ["Lagos", "Abuja", "Ibadan"]),
    "United Kingdom": ("44", ["London", "Manchester", "Leeds"]),
    "United States": ("1", ["New York", "Chicago", "Austin"]),
}
GENDERS = ["Female"] * 46 + ["Male"] * 46 + ["Non-binary"] * 3 + ["Prefer not to say"] * 5
STATUSES = ["Active"] * 70 + ["Inactive"] * 15 + ["Suspended"] * 5 + ["Closed"] * 10
DOMAINS = ["example.com", "example.org", "example.net"]


def ascii_slug(text: str) -> str:
    table = str.maketrans({"é": "e", "ü": "u", "ã": "a", "í": "i"})
    return text.translate(table).lower()


def clean_records(rng: random.Random) -> list[dict]:
    start, span = date(2018, 1, 1), (date(2026, 10, 31) - date(2018, 1, 1)).days
    rows = []
    for i in range(1, 1001):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        country = rng.choice(sorted(COUNTRIES))
        code, cities = COUNTRIES[country]
        status = rng.choice(STATUSES)
        # Phone is optional for non-active accounts: about 1 in 4 of those has no phone (valid)
        phone = "" if status != "Active" and rng.random() < 0.25 else f"+{code} {rng.randint(10**8, 10**9 - 1)}"
        rows.append({
            "customer_id": f"CUST-{i:05d}", "first_name": first, "last_name": last,
            "email": f"{ascii_slug(first)}.{ascii_slug(last)}{i}@{rng.choice(DOMAINS)}",
            "phone": phone, "age": str(rng.randint(18, 85)), "gender": rng.choice(GENDERS),
            "country": country, "city": rng.choice(cities),
            "registration_date": (start + timedelta(days=rng.randint(0, span))).isoformat(),
            "account_status": status, "annual_income": f"{rng.uniform(12000, 240000):.2f}",
        })
    return rows


def inject(rows: list[dict], rng: random.Random) -> tuple[list[dict], list[dict]]:
    """Return (defective rows, manifest). Each injected defect uses its own row, chosen once."""
    rows = [dict(r) for r in rows]
    manifest: list[dict] = []
    pool = list(range(1, 1001))
    rng.shuffle(pool)
    used: set[int] = set()

    def take(pred=lambda r: True) -> int:
        for n in pool:
            if n not in used and pred(rows[n - 1]):
                used.add(n)
                return n
        raise RuntimeError("no row available")

    def add(row_no, column, defect_type, new_value, expected, note=""):
        r = rows[row_no - 1]
        old = r[column] if column in r else ""
        if column in r:
            r[column] = new_value
        manifest.append({"injection_id": f"INJ-{len(manifest) + 1:03d}", "row_number": row_no,
                         "customer_id": r["customer_id"], "column": column, "defect_type": defect_type,
                         "original_value": old, "injected_value": new_value, "expected_findings": expected,
                         "note": note})

    for col in ["first_name", "first_name", "last_name", "email", "email", "email", "country", "city",
                "registration_date", "age"]:
        add(take(), col, "Missing value", "", f"R01_missing_required_value@{col}")
    add(take(), "customer_id", "Missing value", "", "R01_missing_identifier@customer_id")
    for _ in range(3):
        add(take(lambda r: r["account_status"] == "Active"), "phone", "Missing phone on active account", "",
            "R15_business_rule@phone", "Phone is optional, but active accounts must have one")
    for _ in range(5):  # copy the ID of an EARLIER row, so the later row is the duplicate
        n = take(lambda r: int(r["customer_id"][5:]) > 100)
        src = rng.randint(1, n - 1)
        while src in used:
            src = rng.randint(1, n - 1)
        used.add(src)  # keep the source row untouched so the duplicate stays a duplicate
        add(n, "customer_id", "Duplicate customer ID", rows[src - 1]["customer_id"],
            "R03_duplicate_identifier@customer_id", f"Same ID as row {src}")
    for _ in range(5):
        n = take(lambda r: int(r["customer_id"][5:]) > 100)
        src = rng.randint(1, n - 1)
        while src in used:
            src = rng.randint(1, n - 1)
        used.add(src)  # keep the source row untouched so the duplicate stays a duplicate
        add(n, "email", "Duplicate email address", rows[src - 1]["email"],
            "R04_duplicate_email@email", f"Same email as row {src}")
    for v in ["amina.okafor@", "no-at-sign.example.com", "james smith@example.com", "@example.org",
              "kofi..mensah@example", "priya@example,com", "grace@@example.net", "ravi.patel@.com"]:
        add(take(), "email", "Invalid email format", v, "R05_invalid_email@email")
    for v in ["12345", "+254 7123", "phone number", "+44-ABC-123456", "+1 555 0100 2233 9988 7766",
              "0712 345 678", "++33 612345678", "+91 98765x4321"]:
        add(take(lambda r: r["phone"] != ""), "phone", "Invalid phone number", v, "R06_invalid_phone@phone")
    for v in ["-1", "-25", "-3", "-40"]:
        add(take(), "age", "Negative age", v, "R10_negative_value@age")
    for v in ["150", "212", "7", "16"]:
        add(take(), "age", "Unrealistic age", v, "R07_age_out_of_range@age")
    for v in ["15/03/2021", "03-15-2021", "2021/03/15", "March 5, 2020", "2021-02-30", "2021-13-01",
              "20210315", "2020-06-31"]:
        add(take(), "registration_date", "Incorrect date format", v, "R08_invalid_date@registration_date")
    for v in ["2027-01-15", "2026-12-25", "2030-05-01"]:
        add(take(), "registration_date", "Future registration date", v, "R15_business_rule@registration_date")
    for v in ["Narnia", "Atlantis", "Untied States", "Kenia", "Mars"]:
        add(take(), "country", "Invalid country name", v, "R09_invalid_category@country")
    for v in ["Actve", "Pending", "Deleted", "Unknown", "Banned"]:
        add(take(), "account_status", "Invalid account status", v, "R09_invalid_category@account_status")
    for col, v in [("age", "thirty-five"), ("age", "25.5"), ("age", "N/A"), ("annual_income", "fifty thousand"),
                   ("annual_income", "N/A"), ("annual_income", "12,500.00")]:
        add(take(), col, "Incorrect data type", v, f"R11_invalid_data_type@{col}")
    for col, fn in [("first_name", str.lower), ("first_name", str.upper), ("last_name", str.upper),
                    ("last_name", str.lower), ("country", str.lower), ("account_status", str.lower),
                    ("account_status", str.upper), ("email", str.upper)]:
        n = take(lambda r, c=col: r[c] != "" and fn(r[c]) != r[c])
        add(n, col, "Inconsistent capitalization", fn(rows[n - 1][col]), f"R12_inconsistent_formatting@{col}")
    for col, fmt in [("first_name", " {}"), ("last_name", "{} "), ("email", " {} "), ("city", "{} "),
                     ("account_status", " {}"), ("country", "{}  "), ("first_name", "{}\t"), ("last_name", "  {}")]:
        n = take()
        add(n, col, "Leading/trailing whitespace", fmt.format(rows[n - 1][col]), f"R12_inconsistent_formatting@{col}")
    for v, rule in [("-5000.00", "R10_negative_value"), ("-0.01", "R10_negative_value"),
                    ("2500000.00", "R13_value_out_of_range"), ("99999999.99", "R13_value_out_of_range")]:
        add(take(), "annual_income", "Invalid annual income", v, f"{rule}@annual_income")
    for country, city in [("Kenya", "Paris"), ("France", "Nairobi"), ("Japan", "Toronto"), ("Germany", "Lagos")]:
        n = take()
        rows[n - 1]["country"] = country
        add(n, "city", "City does not belong to country", city, "R14_referential_integrity@city",
            f"Country set to {country}")

    # Exact duplicate records appended at the end (copies of untouched rows)
    for _ in range(3):
        src = take()
        rows.append(dict(rows[src - 1]))
        new_no = len(rows)
        manifest.append({"injection_id": f"INJ-{len(manifest) + 1:03d}", "row_number": new_no,
                         "customer_id": rows[-1]["customer_id"], "column": "*", "defect_type": "Duplicate record",
                         "original_value": "", "injected_value": f"exact copy of row {src}",
                         "expected_findings": "R02_duplicate_record@*;R03_duplicate_identifier@customer_id;"
                                              "R04_duplicate_email@email",
                         "note": "A full duplicate also repeats the ID and email"})
    return rows, manifest


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(out_dir: Path = ROOT / "data") -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    clean = clean_records(rng)
    defective, manifest = inject(clean, random.Random(SEED + 1))
    write_csv(out_dir / "clean_customers.csv", clean, COLUMNS)
    write_csv(out_dir / "defective_customers.csv", defective, COLUMNS)
    write_csv(out_dir / "injected_defects.csv", manifest, list(manifest[0]))
    print(f"clean: {len(clean)} rows | defective: {len(defective)} rows | injected defects: {len(manifest)}")


if __name__ == "__main__":
    import sys
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data")
