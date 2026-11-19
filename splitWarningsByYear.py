from datetime import datetime
import pandas as pd

years = ["2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021","2022","2023"]
df = pd.read_csv("/Users/thea.sandmael/data/NWS_warnings_verification/2011-2023_NWS_Warnings.csv", encoding="ISO-8859-1")
df["year"]=[datetime.strptime(t, '%m/%d/%y %H:%M').strftime('%Y') for t in df["END TIME"]]
df.sort_values(['BEGIN TIME'], ascending=[1], inplace=True, ignore_index=True)
for yr in years:
   yearlyfile = df[df["year"] == yr]
   yearlyfile.drop(labels=["year"], axis=1, inplace=True)  
   yearlyfile.to_csv(path_or_buf = str("/Users/thea.sandmael/data/NWS_warnings_verification/{}_warnings.csv".format(yr)), index=False)