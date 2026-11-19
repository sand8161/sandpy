import pandas as pd

# Function to drop columns if they exist
def drop_columns_if_exist(df, columns):
    for column in columns:
        if column in df.columns:
            df = df.drop(columns=[column])
    return df

warningFileOld = "/Users/thea.sandmael/data/NWS_warnings_with_text/2011_tsmf_sbw/wwa_201101010000_201112312359.csv"
warningFileNew = "/Users/thea.sandmael/data/NWS_warnings/2011_tsmf_sbw/wwa_201101010000_201112312359.csv"

dfOld = pd.read_csv(warningFileOld,encoding='ISO-8859-1',na_values=-99900)
dfNew = pd.read_csv(warningFileNew,encoding='ISO-8859-1',na_values=-99900)

# Define the columns to drop for each DataFrame
columns_to_drop_old = ['URLs', 'DUALPOL', 'WRN_TXT']
columns_to_drop_new = columns_to_drop_old + ['PRODUCT_ID']

# Drop the specific columns if they exist
dfOld_dropped = drop_columns_if_exist(dfOld, columns_to_drop_old)
dfNew_dropped = drop_columns_if_exist(dfNew, columns_to_drop_new)


# Sort by 'index' column
dfOld_sorted = dfOld_dropped.sort_values(by=["INIT_ISS", "INIT_EXP", "WFO"]).reset_index(drop=True)
dfNew_sorted = dfNew_dropped.sort_values(by=["INIT_ISS", "INIT_EXP", "WFO"]).reset_index(drop=True)

# Compare DataFrames
comparison = dfOld_sorted.compare(dfNew_sorted)

# Check if there are differences and print only the columns with non-NaN differences
if not comparison.empty:
    for col in comparison.columns.levels[0]:  # Accessing the first level of the MultiIndex columns
        print(f"Differences in column: {col}")
        diff_in_col = comparison[(col, 'self')].dropna()
        print(diff_in_col)
        diff_in_col = comparison[(col, 'other')].dropna()
        print(diff_in_col)
else:
    print("No differences found.")
