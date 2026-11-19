#############################################################################
#
# Description: 
#
# Example command: Takes tctor.xls and converts it to storm report format.
#
# Author:    Thea Sandmael - 20250612
# Last edit: Thea Sandmael - 20250612
#
#############################################################################

import argparse, time
import numpy as np
import pandas as pd
from calendar import timegm
from sys import argv

def main(tctorFile, tcreportFile, tornadoReportFile):
   # Read in CSV and store as a dataframe
   try:
      dftctor = pd.read_excel(tctorFile, header=1).pipe(lambda d: d.loc[:d[d.isnull().all(axis=1)].index[0] - 1] if not d[d.isnull().all(axis=1)].empty else d)
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(tctorFile, err))
      exit()
   try:
      dftcrep = pd.read_csv(tcreportFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(tcreportFile, err))
      exit()
   try:
      dfrep = pd.read_csv(tornadoReportFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(tornadoReportFile, err))
      exit()

   dfo = pd.DataFrame()
   dfo["beginTimestamp"] = None
   dfo["beginYear"]      = dftctor["Year"]
   dfo["beginMonth"]     = dftctor["UTC-Mo."].astype(int).astype(str).str.zfill(2)
   dfo["beginDay"]       = dftctor["UTC-Date"].astype(int).astype(str).str.zfill(2)
   dfo["beginTime"]      = dftctor["UTC time"].apply(lambda t: t.strftime('%H%M') if pd.notnull(t) else None)
   dfo["beginTimestamp"] = (dfo["beginYear"].astype(str) + dfo["beginMonth"] + dfo["beginDay"] + "-" + dfo["beginTime"].astype(str))
   dfo["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in dfo["beginTimestamp"]]
   dfo["beginLongitude"] = dftctor["LON-start (path)"]
   dfo["beginLatitude"]  = dftctor["LAT-start (path)"]
   dfo["endTimestamp"]   = None
   dfo["endYear"]        = None
   dfo["endMonth"]       = None
   dfo["endDay"]         = None
   dfo["endTime"]        = None
   dfo["endUnix"]        = None
   dfo["endLongitude"]   = dftctor["LON-end (path)"]
   dfo["endLatitude"]    = dftctor["LAT-end (path)"]
   dfo["durationMin"]    = None
   latlonstr = dfo["beginLatitude"].astype(str) + dfo["beginLongitude"].astype(str)
   dftcrep["latlonstr"]  = dftcrep["beginLatitude"].astype(str) + dftcrep["beginLongitude"].astype(str)
   dfo["stormEventsReportID"] = [dftcrep[(dftcrep["latlonstr"] == lls)  & (dftcrep["beginUnix"] == bt)]["stormEventsReportID"].values[0] if len(dftcrep[(dftcrep["latlonstr"] == lls) & (dftcrep["beginUnix"] == bt)]) > 0 else 
                                 dftcrep[dftcrep["latlonstr"] == lls]["stormEventsReportID"].values[0] if len(dftcrep[dftcrep["latlonstr"] == lls]) > 0 and abs(dftcrep[dftcrep["latlonstr"] == lls]["beginUnix"].values[0] - bt) <= 3600
                                 else np.nan for bt, lls in zip(dfo["beginUnix"], latlonstr)]
   print(dfo.iloc[15:25])
   dfo["oneTorID"]       = [np.nan if pd.isnull(id) or len(dfrep[dfrep["stormEventsReportID"] == id]) == 0 else dfrep[dfrep["stormEventsReportID"] == id]["oneTorID"].values[0] for id in dfo["stormEventsReportID"]]
   dfo["TCname"]         = dftctor["TC Name"]
   dfo["QCd"]            = [dftcrep[dftcrep["stormEventsReportID"] == id]["QCd"].values[0]       if len(dftcrep[dftcrep["stormEventsReportID"] == id]) > 0 else np.nan for id in dfo["oneTorID"]]
   dfo["corrected"]      = [dftcrep[dftcrep["stormEventsReportID"] == id]["corrected"].values[0] if len(dftcrep[dftcrep["stormEventsReportID"] == id]) > 0 else np.nan for id in dfo["oneTorID"]]
   dfo["QCnotes"]        = [dftcrep[dftcrep["stormEventsReportID"] == id]["QCnotes"].values[0]   if len(dftcrep[dftcrep["stormEventsReportID"] == id]) > 0 else np.nan for id in dfo["oneTorID"]]
   dfrep["latlonstr"]    = dfrep["beginLatitude"].astype(str) + dfrep["beginLongitude"].astype(str)
   dfo["stormEventsReportID"] = [id if not pd.isnull(id) else dfrep[dfrep["latlonstr"] == lls]["stormEventsReportID"].values[0] if len(dfrep[dfrep["latlonstr"] == lls]) > 0 and abs(dfrep[dfrep["latlonstr"] == lls]["beginUnix"].values[0] - bt) <= 3600 else np.nan for bt, lls, id in zip(dfo["beginUnix"], latlonstr, dfo["stormEventsReportID"])]
   dfo["oneTorID"]       = [id if not pd.isnull(id) else dfrep[dfrep["latlonstr"] == lls]["oneTorID"].values[0] if len(dfrep[dfrep["latlonstr"] == lls]) > 0 and abs(dfrep[dfrep["latlonstr"] == lls]["beginUnix"].values[0] - bt) <= 3600 else np.nan for bt, lls, id in zip(dfo["beginUnix"], latlonstr, dfo["oneTorID"])]
   dfo["endTimestamp"]   = dfo["stormEventsReportID"].map(dfrep.groupby("stormEventsReportID")["endTimestamp"].max())
   dfo["endYear"]        = dfo["endTimestamp"].str[:4].where(dfo["endTimestamp"].notna(), np.nan)
   dfo["endMonth"]       = dfo["endTimestamp"].str[4:6].where(dfo["endTimestamp"].notna(), np.nan)
   dfo["endDay"]         = dfo["endTimestamp"].str[6:8].where(dfo["endTimestamp"].notna(), np.nan)
   dfo["endTime"]        = dfo["endTimestamp"].str[9:].where(dfo["endTimestamp"].notna(), np.nan)
   dfo["endUnix"]        = [np.nan if pd.isnull(t) else timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in dfo["endTimestamp"]]
   dfo["endLatitude"]    = dftctor["LAT-end (path)"]
   dfo["endLongitude"]   = dftctor["LON-end (path)"]
   dfo["durationMin"]    = (dfo["endUnix"] - dfo["beginUnix"])/60
   ids_to_replace = dfo.loc[dfo["QCd"] == 1, "stormEventsReportID"]
   replace_rows = dftcrep[dftcrep["stormEventsReportID"].isin(ids_to_replace)]
   keep_rows = dfo[dfo["QCd"] != 1]
   dfo = pd.concat([keep_rows, replace_rows[dfo.columns]], ignore_index=True)
   dfo["durationMin"]    = dfo["durationMin"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfo["oneTorID"]       = dfo["oneTorID"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfo["stormEventsReportID"] = dfo["stormEventsReportID"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfo["endUnix"]        = dfo["endUnix"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfrep["oneTorID"]     = dfrep["oneTorID"].astype(str)
   dfo["oneTorID"]       = dfo["oneTorID"].astype(str)
   dfo["beginYear"]      = dfo["beginYear"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfo["endYear"]        = dfo["endYear"].apply(lambda x: str(int(x)) if pd.notna(x) else "-99900")
   dfrep["stormEventsReportID"] = dfrep["stormEventsReportID"].astype(str)
   dfo["stormEventsReportID"]   = dfo["stormEventsReportID"].astype(str)

   dftemp = dfrep[dfrep["oneTorID"].isin(dfo["oneTorID"])]
   dfonetor = dftemp[~dftemp["stormEventsReportID"].isin(dfo["stormEventsReportID"])]
   dfonetor = dfonetor.merge(
    dfo[["oneTorID", "TCname"]].drop_duplicates(), 
    on="oneTorID", 
    how="left")
   dfonetor["QCd"]       = None
   dfonetor["corrected"] = None
   dfonetor["QCnotes"]   = None
   #dfonetor["TCname"] = [dfo[dfo["oneTorID"] == id]["TCname"].values[0] for id in dfonetor["oneTorID"]]

   dftemp2 = pd.concat([dfo, dfonetor[dfo.columns]], axis = 0, ignore_index=True)
   
   dftemp2.sort_values(by=['beginUnix','endUnix','beginLatitude'], inplace=True)
   print("Writing file: {}-{}_TC_Tornadoes_SPC.csv".format(min(dfo["beginYear"].dropna()), max(dfo["endYear"].dropna())))
   dftemp2.to_csv("{}-{}_TC_Tornadoes_SPC.csv".format(min(dfo["beginYear"].dropna()), max(dfo["endYear"].dropna())), index = False, na_rep=-99900)
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Formats SPC TC tor file to Storm Report format.\
   \n Usage: {} <tctorFile> <tcreportFile> <stormReportFile>")
   parser.add_argument("tctorFile",         type=str, nargs=1, help="File (xlsx) with SPC TC tor data.")
   parser.add_argument("tcreportFile",      type=str, nargs=1, help="File (csv) with TC tornado reports.")
   parser.add_argument("tornadoReportFile", type=str, nargs=1, help="File (csv) with non-interpolated tornado reports.")
   args = parser.parse_args(argv[1:])
   
   main(args.tctorFile[0], args.tcreportFile[0], args.tornadoReportFile[0])