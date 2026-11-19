#############################################################################
#
# Description: 
#
# Example command: 
#
# Author:    Thea Sandmael - 20231115
# Last edit: Thea Sandmael - 20250929
#
#############################################################################

import argparse, shapely.wkt, time
import numpy as np
import pandas as pd
from calendar import timegm
from shapely.geometry import LineString
from shapely.geometry import Point
from sys import argv
from tqdm import tqdm

def main(warningFile, reportFile):
   # Read in CSV and store as a dataframe
   try:
      dfwarn = pd.read_csv(warningFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(warningFile, err))
      exit()
   try:
      dfrep = pd.read_csv(reportFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(warningFile, err))
      exit()
   dfrep = pd.read_csv(reportFile, na_values = ["-99900", -99900], low_memory=False)
   dfrep["beginUnix2"]   = [timegm(time.strptime(bt, "%Y%m%d-%H%M")) if t else timegm(time.strptime(b, "%Y%m%d-%H%M")) for b, t, bt in zip(dfrep["beginTimestamp"], dfrep["tornado"], dfrep["tornadoBeginTime"])]
   dfrep["endUnix2"]     = [timegm(time.strptime(bt, "%Y%m%d-%H%M")) if t else timegm(time.strptime(b, "%Y%m%d-%H%M")) for b, t, bt in zip(dfrep["endTimestamp"], dfrep["tornado"], dfrep["tornadoEndTime"])]
   dfrep["IDwithOneTor"] = [tid if t else id for t, tid, id in zip(dfrep["tornado"], dfrep["oneTorID"], dfrep["stormEventsReportID"])]
   
   dfrep["magnitude"] = dfrep["magnitude"].replace('U', -1).astype(float)
   dfrep["maxMagnitudeAcrossSeg"] = dfrep["maxMagnitudeAcrossSeg"].replace('U', -1).astype(float)
   
   dfwarn.sort_values(by=['PHENOMENA', 'BEGIN_UNIX'], inplace=True)
   year = int(dfwarn["BEGIN_TIME"].loc[0][:4])
   print("\nProcessing {}".format(year))
   dfrepyr = pd.concat([dfrep[dfrep["beginYear"] == year], dfrep[dfrep["endYear"] == year]]).drop_duplicates().reset_index(drop=True)
   dfrepyr.sort_values(by=['beginUnix2'], inplace=True)
   dfo = pd.DataFrame()
   if dfwarn["geometry"].isna().any():
      dfo = dfwarn[dfwarn["geometry"].isna()].copy()
      dfwarn = dfwarn[~dfwarn["geometry"].isna()]
   for phenom in dfwarn["PHENOMENA"].unique():
      print("Finding valid reports for {} warnings:".format(phenom))
      dfphenom = dfwarn[dfwarn["PHENOMENA"] == phenom].copy()

      beginArr = dfrepyr["beginUnix2"].to_numpy()
      endArr   = dfrepyr["endUnix2"].to_numpy()

      sArr = dfphenom["BEGIN_UNIX"].to_numpy()[:, None]
      eArr = dfphenom["END_UNIX"].to_numpy()[:, None]

      mask = ((beginArr >= sArr) & (beginArr <= eArr)) | \
             ((endArr   >= sArr) & (endArr   <= eArr))

      possreps = [list(np.nonzero(row)[0]) for row in mask]
      # possreps = [[ind for ind, (t1, t2) in enumerate(zip(dfrepyr["beginUnix2"], dfrepyr["endUnix2"])) if s <= t1 <= e or s <= t2 <= e] for s, e in zip(tqdm(dfphenom["BEGIN_UNIX"]), dfphenom["END_UNIX"])]
      dfrepyr["lineGeom"] = [LineString([(x1, y1), (x2, y2)])
                             for x1, y1, x2, y2 in zip(dfrepyr["beginLongitude"], dfrepyr["beginLatitude"], dfrepyr["endLongitude"], dfrepyr["endLatitude"])]
      dfrepyr["beginPoint"] = [Point(x, y) for x, y in zip(dfrepyr["beginLongitude"], dfrepyr["beginLatitude"])]
      polygons = [shapely.wkt.loads(poly) if poly else None for poly in dfphenom["geometry"]]
      reps = [[dfrepyr['IDwithOneTor'].iloc[ind] for ind in l
               if dfrepyr['lineGeom'].iloc[ind].intersects(poly)
               or ((dfrepyr['beginLongitude'].iloc[ind] == dfrepyr['endLongitude'].iloc[ind]) and (dfrepyr['beginLongitude'].iloc[ind] == dfrepyr['endLongitude'].iloc[ind]) and poly.contains(dfrepyr['beginPoint'].iloc[ind]))]
               for l, poly in zip(tqdm(possreps), polygons)]
      for typ in ["tornado", "hail", "wind"]:
         print("Processing {} reports".format(typ))
         repsuse = [[s for s in r if len(r) > 0 and not pd.isnull(s) and dfrepyr[dfrepyr["stormEventsReportID"] == s][typ].values[0] == 1] for r in reps]
         if typ == "tornado":
            repsuse = [list(pd.unique(np.array([dfrepyr["IDwithOneTor"][dfrepyr['stormEventsReportID'] == id].values[0] for id in l]))) if len(l) > 0 else np.nan for l in repsuse]
         else:
            repsuse = [l if len(l) > 0 else np.nan for l in repsuse]
         dfphenom[typ] = [len(l) if isinstance(l, list) else 0 for l in repsuse]
         dfphenom[typ + "IDs"] = [";;".join(str(int(x)) for x in l) if isinstance(l, list) else np.nan for l in repsuse]
         reptimes = [[min(dfrepyr["beginTimestamp"][dfrepyr["IDwithOneTor"] == id]) for id in l] if isinstance(l, list) else np.nan for l in repsuse]
         dfphenom[typ + "StartTime"] = [";;".join(str(x) for x in l) if isinstance(l, list) else np.nan for l in reptimes]
         leadtimes = [[int((timegm(time.strptime(tt, "%Y%m%d-%H%M"))-wt)/60.0) for tt in l] if isinstance(l, list) else np.nan for l, wt in zip(reptimes, dfphenom["BEGIN_UNIX"])]
         dfphenom[typ + "LeadTime"] = [";;".join(str(x) for x in l) if isinstance(l, list) else np.nan for l in leadtimes]
         itptimes = [np.arange(timegm(time.strptime(btime, "%Y%m%d-%H%M")), timegm(time.strptime(etime, "%Y%m%d-%H%M")) + 60, 60) for btime, etime in zip(dfrepyr["beginTimestamp"], dfrepyr["endTimestamp"])]
         lats = [np.linspace(b, e, len(t)) for b, e, t in zip(dfrepyr["beginLatitude"], dfrepyr["endLatitude"], itptimes)]
         lons = [np.linspace(b, e, len(t)) for b, e, t in zip(dfrepyr["beginLongitude"], dfrepyr["endLongitude"], itptimes)]
         pointstime = [[(t, Point(x, y)) for x, y, t in zip(lon, lat, tim)] for lat, lon, tim in zip(lats, lons, itptimes)]
         points = {tor : p for tor, p in zip(dfrepyr["stormEventsReportID"], pointstime)}
         if typ == "tornado" :
            grouped = dfrepyr.groupby("IDwithOneTor")["stormEventsReportID"].apply(list)
            torpoints = {key: [item for sublist in [points[idx] for idx in group] for item in sublist] for key, group in grouped.items()}
            points = torpoints
         #tinwarn = [[[p[0] for p in points[id] if shapely.wkt.loads(poly).contains(p[1]) and s < p[0] < e] for id in l] if isinstance(l, list) else np.nan for l, poly, s, e in zip(tqdm(repsuse), dfphenom["geometry"], dfphenom["BEGIN_UNIX"], dfphenom["END_UNIX"])]
         #print("Checking what interpolated report points are in the warning: ")
         inwarn = [[[(id, p[0]) for p in points[id] if shapely.wkt.loads(poly).contains(p[1]) and p[0] <= e] for id in l] if isinstance(l, list) else np.nan for l, poly, e in zip(repsuse, dfphenom["geometry"], dfphenom["END_UNIX"])]
         # Remove reports from warning lead time if report is covered 
         nodups = remove_tuple_duplicates(inwarn)
         leadtimes = [[str(int((min(tt)-wt)/60.0)) if len(tt) > 0 else "-99900" for tt in l] if isinstance(l, list) else np.nan for l, wt in zip(nodups, dfphenom["BEGIN_UNIX"])]
         dfphenom[typ + "OverallLeadTime"] = [";;".join(str(x) for x in l) if isinstance(l, list) else np.nan for l in leadtimes]
         mag = "maxMagnitudeAcrossSeg" if typ == "tornado" else "magnitude"
         maxcolumns = [mag]
         sumcolumns = ['injuriesDirect', 'injuriesIndirect', 'deathsDirect', 'deathsIndirect', 'damageProperty', 'damageCrops']
         if typ == "tornado":
            maxcolumns.append('maxTornadoWidth')
            sumcolumns.append('totalTornadoLength')
         for col in maxcolumns:
            if typ == "tornado":
               if col == mag:
                  dfphenom["tornadoMagnitude"], dfphenom["tornadoMagnitudeWarningMax"] = extractinfo(col, repsuse, dfrepyr, "IDwithOneTor", max)
                  #dfphenom["tornadoMagnitudeWarningMax"] = extractinfototal(col, repsuse, dfrepyr, "IDwithOneTor", max)         
               else:
                  dfphenom["tornadoMaxWidth"], dfphenom["tornadoWidthWarningMax"] = extractinfo(col, repsuse, dfrepyr, "IDwithOneTor", max)
                  #dfphenom["tornadoWidthWarningMax"] = extractinfototal(col, repsuse, dfrepyr, "IDwithOneTor", max)
            else:
               dfphenom[typ + col[0].upper() + col[1:]], dfphenom[typ + col[0].upper() + col[1:] + "WarningMax"] = extractinfo(col, repsuse, dfrepyr, "IDwithOneTor", max)
               #dfphenom[typ + col[0].upper() + col[1:] + "WarningMax"] = extractinfototal(col, repsuse, dfrepyr, "IDwithOneTor", max)
         for col in sumcolumns:
            if col == "totalTornadoLength":
               dfphenom["tornadoPathLength"], dfphenom["tornadoPathLengthWarningTotal"] = extractinfo(col, repsuse, dfrepyr, "IDwithOneTor", sum)         
               #dfphenom["tornadoPathLengthWarningTotal"] = extractinfototal(col, repsuse, dfrepyr, "IDwithOneTor", sum)
            else:
               dfphenom[typ + col[0].upper() + col[1:]], dfphenom[typ + col[0].upper() + col[1:] + "WarningTotal"] = extractinfo(col, repsuse, dfrepyr, "IDwithOneTor", sum)         
               #dfphenom[typ + col[0].upper() + col[1:] + "WarningTotal"] = extractinfototal(col, repsuse, dfrepyr, "IDwithOneTor", sum)
         # if typ == "tornado":
         #    dfphenom["tornadoMagnitude"] = dfphenom["tornadoMagnitude"].replace(-1, 'U')
         #    dfphenom["tornadoMagnitudeWarningMax"] = dfphenom["tornadoMagnitudeWarningMax"].replace(-1, 'U')
      dfo = pd.concat([dfo,dfphenom], ignore_index = True)
   dfo.sort_values(by=['BEGIN_UNIX'], inplace=True)
   print("Writing file: {}_rep.csv".format(warningFile[:warningFile.rfind('.')]))
   dfo.to_csv("{}_rep.csv".format(warningFile[:warningFile.rfind('.')]), index = False, na_rep=-99900)
   return 0

def extractinfo(col, repsuse, dfrepyr, idcol, operation = sum):
   temp = [[operation(dfrepyr[col][dfrepyr[idcol] == id]) for id in l] if isinstance(l, list) else np.nan for l in repsuse]
   temp2 = [[x for x in t if not pd.isnull(x)] if isinstance(t, list) else np.nan for t in temp]
   temp2 = [operation(t) if isinstance(t, list) and len(t) > 0 else np.nan for t in temp2]
   temp2 = ["U" if x == -1 else int(x) if isinstance(x, (int, float)) and not pd.isnull(x) and x == int(x) else x for x in temp2]
   temp = [";;".join("U" if x == -1 else str(int(x)) if isinstance(x, (int, float)) and not pd.isnull(x) and x == int(x)
                     else str(x) if not pd.isnull(x) else "-99900" for x in l) if isinstance(l, list) else np.nan for l in temp]
   return temp, temp2

# def extractinfo(col, repsuse, dfrepyr, idcol, operation = sum):
#    temp = [[operation(dfrepyr[col][dfrepyr[idcol] == id]) for id in l] if isinstance(l, list) else np.nan for l in repsuse]
#    return [";;".join(str(x) if not pd.isnull(x) else "-99900" for x in l) if isinstance(l, list) else np.nan for l in temp]

# def extractinfototal(col, repsuse, dfrepyr, idcol, operation):
#    return [operation([operation(dfrepyr[col][dfrepyr[idcol] == id]) for id in l]) if isinstance(l, list) else np.nan for l in repsuse]

def remove_tuple_duplicates(input_list):
    seen_second_parts = set()
    output_list = []
    for item in input_list:
        if isinstance(item, list):
            new_sublist = []
            for sublist in item:
                if isinstance(sublist, list):
                    new_tuples = [
                        entry[1]
                        for entry in sublist
                        if isinstance(entry, tuple) and entry not in seen_second_parts
                    ]
                    new_sublist.append(new_tuples)
                    seen_second_parts.update(entry for entry in sublist if isinstance(entry, tuple))
                else:
                    new_sublist.append(sublist)
            output_list.append(new_sublist)
        elif isinstance(item, tuple) and item[1] not in seen_second_parts:
            seen_second_parts.add(item[1])
            output_list.append(item[1])
        elif not isinstance(item, tuple):
            output_list.append(item)
    return output_list
 
if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Attaches reports to warnings.\
   \n Usage: {} <warningfile> <reportfile>")
   parser.add_argument("warningFile", type=str, nargs=1, help="File (csv) with warnings.")
   parser.add_argument("reportFile",  type=str, nargs=1, help="File (csv) with non-interpolated reports.")
   args = parser.parse_args(argv[1:])
   
   main(args.warningFile[0], args.reportFile[0])