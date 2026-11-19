import pandas as pd

inFile1 = '/Users/thea.sandmael/data/NWS_warnings_with_text/2011_tsmf_sbw/wwa_201101010000_201112312359_withText_ids.csv'
df1 = pd.read_csv(inFile1,encoding="ISO-8859-1")

inFile2 = '/Users/thea.sandmael/data/NWS_warnings/2011_tsmf_sbw/wwa_201101010000_201112312359.csv'
df2 = pd.read_csv(inFile2,encoding="ISO-8859-1")

# Create a dictionary from df2 for fast lookup
df2_results = [id for id in list(df1["PROD_ID"].values) if id in df2["PRODUCT_ID"]]

print(df2_results)