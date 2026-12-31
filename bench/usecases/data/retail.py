# A real shop's orders -> products bought together (UCI Online Retail II, 2009-2011).
import os, pandas as pd
D = os.path.expanduser("~/.cache/bgbench/uc/retail/")
import zipfile
with zipfile.ZipFile(D + "retail.zip") as z:
    name = z.namelist()[0]
    z.extract(name, D)
xl = pd.ExcelFile(D + name)
df = pd.concat([xl.parse(s) for s in xl.sheet_names], ignore_index=True)
print(df.shape, list(df.columns))
df = df[(df["Quantity"] > 0) & df["Invoice"].astype(str).str.isdigit()]
df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
df["Description"] = df["Description"].astype(str).str.strip()
names = df.dropna(subset=["Description"]).groupby("StockCode")["Description"].agg(lambda s: s.value_counts().index[0])
baskets = df.groupby("Invoice")["StockCode"].apply(lambda s: sorted(set(s)))
print("invoices", len(baskets), "products", df["StockCode"].nunique())
open(D + "orders.txt", "w").write(str(len(baskets)))
from collections import Counter
pairs = Counter()
for items in baskets:
    if 2 <= len(items) <= 80:
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                pairs[(items[i], items[j])] += 1
print("pairs", len(pairs))
with open(D + "together.csv", "w") as f:
    for (a, b), n in pairs.items():
        if n >= 3:
            f.write(f"{a},{b},{n}\n")
with open(D + "products.csv", "w", encoding="utf-8") as f:
    for code, d in names.items():
        f.write("%s,%s\n" % (code, d.replace(",", " ")))
print("kept edges", sum(1 for n in pairs.values() if n >= 3))
