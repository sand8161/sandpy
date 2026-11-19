#############################################################################
#
# Extracts warning tags from warning text.
#
# Example command: python extractWarningTags.py /path/to/warning/folder
#
# Author:    Thea Sandmael - 20240627
# Last edit: Thea Sandmael - 20250327
#
#############################################################################

import argparse, datetime, glob, re, sys, time, traceback
import geopandas as gpd
import numpy as np
import pandas as pd
from calendar import timegm
from os import path
from pyproj import Geod
from shapely.geometry import Polygon, Point, MultiPolygon
from shapely.ops import unary_union, transform
from shapely.geometry.base import BaseGeometry
from shapely.wkt import loads
from tqdm import tqdm

def main(warningsFolder,
         countyfile = "/Users/thea.sandmael/data/shapefiles_for_locations/counties_for_warnings/countiesAndZones.shp",
         marinefile = "/Users/thea.sandmael/data/shapefiles_for_locations/mzs_for_warnings/marineZones.shp",
         popfile = "", qcfile = "",
         radarInfo = "/Users/thea.sandmael/data/radarInfo.csv"):
   paths  = sorted(glob.glob(warningsFolder + "/*.csv", recursive=True))
   paths = [x for x in paths if "withText.csv" in x]# and "2011" in x]
   dfr, latName, lonName, radName, dualpolInfo = readRadarCSV(radarInfo)
   year = int(warningsFolder[-4:])
   print("Reading warning files:")
   warncsvs = {p[:p.rfind('.')]: pd.read_csv(p, encoding="utf8", na_values=["-99900", -99900]) for p in tqdm(paths)}

   hailsizes = {"PEA": 0.25,
                "MOTHBALL": 0.50,
                "MARBLE": 0.50,
                "HALF IN": 0.50,
                "COIN": 0.75,
                "DIME": 0.75,
                "PENNY": 0.75,
                "PENNIES": 0.75,
                "THREE QUARTER IN": 0.75,
                "NICKEL": 0.88,
                "NIKEL": 0.88,
                "NICKLE": 0.88,
                "QUAARTER": 1.00,
                "QUATER": 1.00,
                "QUARTER": 1.00,
                "ONE IN": 1.00,
                "HALF DOLLAR": 1.25,
                "ONE AND ONE QUARTER IN": 1.25,
                "PINGPONG": 1.50,
                "PING-PONG": 1.50,
                "PING PONG": 1.50,
                "PING PONG BALL": 1.50,
                "PINGPONG BALL": 1.50,
                "WALNUT": 1.50,
                "SILVER DOLLAR": 1.50,
                "ONE AND A HALF IN": 1.50,
                "GOFL BALL": 1.75,
                "GOLF BALL": 1.75,
                "GOLFBALL": 1.75,
                "ONE AND THREE QUARTER IN": 1.75,
                "HEN EGG": 2.00,
                "EGG": 2.00,
                "HEN": 2.00,
                "LIME": 2.00,
                "TWO IN": 2.00,
                "TENNIS BALL": 2.50,
                "TWO AND A HALF IN": 2.50,
                "BASEBALL": 2.75,
                "BASE BALL": 2.75,
                "BASEBASLL": 2.75,
                "TWO AND THREE QUARTER IN": 2.75,
                "LARGE APPLE": 3.00,
                "TEA CUP": 3.00,
                "THREE IN": 3.00,
                "SOFTBALL": 4.00,
                "SOFT BALL": 4.00,
                "GRAPEFRUIT": 4.50,
                "DVD": 5.00,
                "COMPUTER CD": 5.00}
   hailsizes = {k: v for k, v in reversed(hailsizes.items())}
   windregex = "(?:(?<!AT\s)(?<!AT\sABOUT\s)(?<!AT\sAROUND\s)(?<!AT\s\d{1})(?<!AT\s\d{2}\sTO\s)(?<!AT\s\d{1}\sTO\s)(?<!DEG\s)(?<!DEG\s\d)(?<!SEVERE\sTHUNDERSTORMS\sCONTAIN\sDAMAGING\sWINDS\s))(\d{2,3})\s?(?:KNOT|MPH|KT)(?![a-zA-Z]{2})(?!\sWILL\sBREAK\sLARGE\sTREE\sLIMBS)(?!\sWILL\sUPROOT\sTREES)(?!\sCAN\sBRING\sDOWN\sTREES)"      
   waterspoutregex = "(?<!CAPABLE\sOF\s)(?<!COULD\sBE\s)(?<!MAY\sBE\s)(?<!LIKELY\s)(?<!RADAR\sINDICATED\sA\sTHUNDERSTORM\.\.\.)(?<!RADAR\sINDICATED\sA\sTHUNDERSTORM\s)(?<!POSSIBILITY\sOF\s)(?<!RADAR\sINDICATED\sA\sLINE\sOF\sTHUNDERSTORMS\.\.\.)(?<!MAY\sALSO\sBE\s)(?<!CAPABLE\sOF\sSUDDENLY\s)(?<!HISTORY\sOF\s)(?<!POSSIBLY\s)(?<!POTENTIAL\sOF\s)(?<!DETECTED\sA\sLINE\sOF\sSTRONG\sTHUNDERSTORMS\.\.\.)(?<!DETECTED\sA\sTHUNDERSTORM\.\.\.)(?<!POSSIBLE\sOF\s)(?<!DETECTED\sA\sLINE\sOF\sTHUNDERSTORMS\.\.\.)(?<!POSSIBLE\sOF\s)(?<!RADAR\sSHOWED\sA\sTHUNDERSTORM\s)PRODUCING[^.]{0,30}(?<!POSSIBLE)\s(?:WATER\s?SPOUT|TORNADO)"
   waterspoutposs = "(?<!THUNDERSTORMS\sCAN\sPRODUCE\sSUDDEN\s)(?<!IF\sA\s)(?<!IF\sYOU\sSIGHT\sA\s)(?<!MOVE\sAWAY\sFROM\sTHE\s)(?<!STRONG\sSTORMS\sCAN\sPRODUCE\s)(?<!IF\sYOU\sSIGHT\sA\s)(?<!THUNDERSTORMS\sCAN\sSPAWN\s)(?<!STRONG\sTHUNDERSTORMS\sCAN\sPRODUCE\s)(?<!\.\sTHUNDERSTORMS\sCAN\sPRODUCE\s)(?<!ANY\sSEVERE\sTHUNDERSTORM\sCAN\sSPAWN\sA\s)(?<!PLEASE\sREPORT\s)(?<!OVERTURNED\sBY\sA\s)WATER\s?SPOUT(?!S\sCAN\sEASILY\sOVERTURN)(?!S\sCAN\sOVERTURN)(?!S\sCAN\sDEVELOP\sSUDDENLY)(?!S\sTO\sTHE\sNATIONAL\sWEATHER\sSERVICE)(?!\sIS\sA\sTORNADO\sOVER\sWATER)(?!\sIS\sTO\sMOVE\sAT\sA\s90\sDEGREE\sANGLE)(?!S\sAND\/OR\sTORNADOES)(?!S\sCAN\sFORM\sWITH\sLITTLE\sOR\sNO\sWARNING\.)(?!\sSIGHTINGS\sTO)(?!\sSIGHTINGS\sDIRECTLY\sTO)"
   zonere = "[A-Z]{2}(?:C|Z)(?:\d{3}(?:-|>))+"
   polyreg = re.compile("lat\.\.\.lon\s*((?:\d{4,5}\s+)+)", re.IGNORECASE)
   geod = Geod(ellps='WGS84')
   print("Running through files:")
   if year < 2008:
      if path.exists(countyfile):
         try:                                                                       
            counties = gpd.read_file(countyfile)
         except OSError as err:
            print("Error reading county shapefile {}:\n{}\nExiting.".format(countyfile, err))
            exit()
      if path.exists(marinefile):
         try:                                                                       
            mzones = gpd.read_file(marinefile)
         except OSError as err:
            print("Error reading county shapefile {}:\n{}\nExiting.".format(countyfile, err))
            exit()
      zones = pd.concat([counties[["ID", "geometry"]], mzones[["ID", "geometry"]]], ignore_index=True)
      pathscb  = sorted(glob.glob(warningsFolder + "/*_cb_2.csv", recursive=True))
      print("Reading warning files:")
      warncbcsvs = {w[:w.rfind('.')]: pd.read_csv(p, encoding="utf8", na_values=["-99900", -99900]) for p, w in zip(tqdm(pathscb), paths)}
   for key in tqdm(warncsvs.keys()):
      try:
         file = warncsvs[key].copy()
         file.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
         if len(file[file["DURATION"] > 500]):
            print(file[file["DURATION"] > 500][["ID", "BEGIN_TIME", "END_TIME", "WRN_TXT"]])
            # file = file[file["DURATION"] < 500]
            # exit()
         year = int(file["BEGIN_TIME"].values[0][:4])
         file.loc[:, "WRN_TXT"] = file["WRN_TXT"].str.strip()
         normspacetxt = [" ".join(str(t).split()) for t in file["WRN_TXT"]]
         polyfromtxt = [",".join(["-" + x.strip() if i % 2 != 0 else x.strip() for i, x in enumerate(polyreg.search(w).group(1).strip().split())]) if polyreg.search(w) else None for w in normspacetxt]
         file["POLYGON"] = [p if pd.notnull(p) else w if w is not None else pd.NA for p, w in zip(file["POLYGON"], polyfromtxt)]
         if year > 2006:
            polylists = [p.split(',') if not pd.isnull(p) else None for p in file["POLYGON"]]
            polys = [None if coords is None or len(coords) < 4 else Polygon([(round(float(coords[i+1])*0.01,4), round(float(coords[i])*0.01,4)) for i in range(0, len(coords), 2)]) for coords in polylists]
         if year < 2008:
            cbfile = warncbcsvs[key]
            cbfile["UGC"] = cbfile["UGC"].replace("SD-C113", "SD-C102")
            print("Finding counties/zones for warnings:")
            txtcs = [[c[:2] + '-' + c[2] + x for c in re.findall(zonere, txt) for x in c[3:-1].replace('>', '-').split('-')] if pd.notnull(txt) else [] for txt in tqdm(file["WRN_TXT"])]
            print(txtcs[:10])
            warncs = [list(cbfile[(cbfile["WFO"] == cwa) & (cbfile["BEGIN_UNIX"] == t) & (cbfile["PRODUCT"] == p)]["UGC"].values) if len(tcs) == 0 else tcs for cwa, t, p, tcs in zip(tqdm(file["WFO"]), file["BEGIN_UNIX"], file["PRODUCT"], txtcs)]
            warncs = [list(cbfile[cbfile["BEGIN_UNIX"] == t]["UGC"].values) if len(c) == 0 else c for c, t in zip(tqdm(warncs), file["BEGIN_UNIX"])]
            print(warncs[:10])
            #counties = [zones[zones["CWA"] == cwa]["geometry"].values for cwa in tqdm(file["WFO"])]
            empt = [t for t, c in zip(file["BEGIN_TIME"], warncs) if len(c) == 0]
            empt2 = [t for t, c in zip(file["BEGIN_TIME"], txtcs) if len(c) == 0]
            print("{} missing counties overall".format(len(empt)))
            print("{} missing counties from text".format(len(empt2)))
            if year != 2007:
               print(empt)
               print(empt2)
            geomdict = dict(zip(zones["ID"], zones["geometry"]))
            zonelist = set(geomdict.keys())
            def replaceId(c):
               if c in zonelist:
                  return c
               if len(c) > 2:
                  attempt = c[:3] + "Z" + c[4:]
                  # print(c)
                  # print(attempt)
                  if attempt in zonelist:
                     return attempt
               return None
            file["geometry"] = [roundCoords(unary_union([geomdict[cid] for cid in map(replaceId, l) if cid is not None])) if len(l) > 0 else None for l in tqdm(warncs)]
            # file["geometry"] = [roundCoords(unary_union([x for x in c if x.intersects(p)])) if p is not None else None for c, p in zip(tqdm(zones), polys)]
         else:
            file["geometry"] = polys
         if year == 2007:
            file["geometry"] = [p if int(t[4:6]) > 9 else cb for p, cb, t in zip(polys, file["geometry"], file["BEGIN_TIME"])]
         file['geometry'] = [p.buffer(0) if p is not None and not p.is_valid else p for p in file['geometry']]
         invalidgeom = [id for p, id in zip(file['geometry'], file["ID"]) if p is None or not p.is_valid]
         if len(invalidgeom) > 0:
            print("Invalid geometry for:")
            print(invalidgeom)
            exit()
         polycenters = np.array([Point(round(g.centroid.x, 4), round(g.centroid.y, 4)) if g is not None and g.centroid.is_empty == False else None for g in [loads(str(geom)) if geom is not None else None for geom in file["geometry"]]])
         file["CENTER"] = polycenters
         print("Calculating polygon area:")
         file["AREAKM2"] = [calculateArea(poly, geod) if poly is not None and poly.is_valid else None for poly in tqdm(file["geometry"])]
         if "ID" not in file.columns:
            file["ID"] = ["{}-{}{}-{}".format(b[:4], p, w, str(e).zfill(4)) for b, w, e, p in zip(file["BEGIN_TIME"], file["WFO"], file["ETN"], file["PRODUCT"])]
         print("Finding nearest radar to each polygon centroid:")
         checkValidRadar = False
         if "last_date" in dfr.columns and "first_date" in dfr.columns:
            dfr.fillna({"last_date" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
            checkValidRadar = True

         # file["DUALPOL"]   = np.nan
         lats = [p.y if p is not None else None for p in file["CENTER"]]
         lons = [p.x if p is not None else None for p in file["CENTER"]]
   
         radlats   = dfr[latName].values
         radlons   = dfr[lonName].values
         radlabels = dfr[radName].values

         radDist = [calculateDistVec(lat, lon, radlats, radlons, radlabels, 300)
                   if not pd.isnull(lat) else np.nan for lat, lon in zip(tqdm(lats), lons)]

         if checkValidRadar:
            print("Filtering out invalid radars (4):")
            radValid = [np.array(dfr.loc[(dfr["first_date"] <= int(btime[:8])) & (dfr["last_date"] >= int(btime[:8])), "icao"].values) for btime in tqdm(file["BEGIN_TIME"])]
            radDist = [radarArray[np.isin(radarArray[:, 1], validRads)] if isinstance(radarArray, np.ndarray) else np.nan
                          for radarArray, validRads in zip(tqdm(radDist), radValid)]
         # if dualpolInfo:
         #    print("Checking for dual-pol data (0-2)...")
         #    years = np.unique(np.array([int(t[:4]) for t in file["BEGIN_TIME"]]))
         #    if all(year < 2011 for year in years):
         #       isdualpol = np.array([False for x in radDist])
         #    elif all(year > 2014 for year in years):
         #       isdualpol = np.array([True for x in radDist])
         #    else:
         #       radValid = [np.array(dfr.loc[(dfr["dualpol_date"] <= int(btime[:8])), "icao"].values) for btime in tqdm(file["BEGIN_TIME"])]
         #       isdualpol = np.array([(radarArray.shape[0] > 0 and radarArray[0, 1] in validRads)
         #                             if isinstance(radarArray, np.ndarray) else False
         #                             for radarArray, validRads in zip(radDist, radValid)])
         #    file["DUALPOL"]  = [1 if d else 0 for d in isdualpol]
         file["RADAR"] = [rads[0][1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
         file["RANGEKM"] = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
         file = file[["ID","PRODUCT","PHENOMENA","WFO","ETN",
                      "BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX",
                      "DURATION","WRN_TXT","RADAR","RANGEKM","CENTER",
                      "POLYGON","AREAKM2","geometry"]]
         print("\nWriting files: {}.csv".format(key))
         # Write out file to csv
         file.to_csv("{}.csv".format(key), index = False, na_rep=-99900)

         print("Finding wind tags:")
         windtag = [re.search("WIND\.\.\.HAIL\s?((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE).group(1) if re.search("WIND\.\.\.HAIL\s?((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE)
                    else re.search("WIND\sGUST\.\.\.((?:<|>)?\d{1,3}\.?\d*)\s?(?:MPH|KT|KNOT)", t, re.IGNORECASE).group(1) if re.search("WIND\sGUST\.\.\.((?:<|>)?\d{1,3}\.?\d*)\s?(?:MPH|KT|KNOT)", t, re.IGNORECASE)
                    else re.search("WIND\.\.\.((?:<|>)?\d\.?\d*)\s?(?:MPH|KT|KNOT)", t, re.IGNORECASE).group(1) if re.search("WIND\.\.\.((?:<|>)?\d\.?\d*)\s?(?:MPH|KT|KNOT)", t, re.IGNORECASE)
                    else re.search(windregex, t, re.IGNORECASE).group(1) if (len(set(re.findall(windregex, t, re.IGNORECASE))) == 1) and (float(re.search(windregex, t, re.IGNORECASE).group(1)) >= 34)
                    else max(set(re.findall(windregex, t, re.IGNORECASE))) if (len(set(re.findall(windregex, t, re.IGNORECASE))) > 1) and all(abs(float(a) - float(b)) <= 5 for a in set(re.findall(windregex, t, re.IGNORECASE)) for b in set(re.findall(windregex, t, re.IGNORECASE)))
                    else max(set(re.findall(windregex, t, re.IGNORECASE)) - set(re.findall("MOVING[^.]+\s(?:NEAR|AROUND|ABOUT)?\s?(\d{2,3})\s?(?:KNOT|MPH|KT)", t, re.IGNORECASE))) if 0 < len(set(re.findall(windregex, t, re.IGNORECASE)) - set(re.findall("MOVING[^.]+\s(?:NEAR|AROUND|ABOUT)?\s?(\d{2,3})\s?(?:KNOT|MPH|KT)", t, re.IGNORECASE))) < 3 and
                    all(abs(float(a) - float(b)) <= 5 for a in list(set(re.findall(windregex, t, re.IGNORECASE)) - set(re.findall("MOVING[^.]+\s(?:NEAR|AROUND|ABOUT)?\s?(\d{2,3})\s?(?:KNOT|MPH|KT)", t, re.IGNORECASE))) for b in list(set(re.findall(windregex, t, re.IGNORECASE)) - set(re.findall("MOVING[^.]+\s(?:NEAR|AROUND|ABOUT)?\s?(\d{2,3})\s?(?:KNOT|MPH|KT)", t, re.IGNORECASE))))
                    else "-99800" if len(set(re.findall(windregex, t, re.IGNORECASE))) > 1
                    else "-99900"
                    for t in tqdm(normspacetxt)]

         print("Finding tornado tags:")
         tortag = ["POSSIBLE" if p == "SV" and (re.search("TORNADO\sMAY[^.]*\s?DEVELOP", t, re.IGNORECASE) or
                                                     re.search("TORNADO\s?[^.]*POSSIBLE", t, re.IGNORECASE) or
                                                     re.search("TORNADO\.\.\.POSSIBLE", t, re.IGNORECASE) or
                                                     re.search("POSSIBL(?:Y|E)\s\w+\s\w*\s?TORNADO", t, re.IGNORECASE) or
                                                     re.search("SOME\sWEAK\sROTATION", t, re.IGNORECASE))
                   else "OBSERVED" if p == "MA" and (re.search("REPORT[^.]+\s(?:WATER\s?SPOUT|TORNADO)(?!\sTO\sTHE\sNATIONAL\sWEATHER\sSERVICE)", t, re.IGNORECASE) or
                                                     re.search("(WATER\s?SPOUT|TORNADO)[^.]*\sREPORT", t, re.IGNORECASE) or
                                                     re.search("TRACKING[^.]{0,30}\s(?:WATER\s?SPOUT|TORNADO)", t, re.IGNORECASE) or
                                                     re.search("(?<!RADAR\s)OBSERVE[^.]*\s(?:WATER\s?SPOUT|TORNADO)", t, re.IGNORECASE) or
                                                     re.search("WATERSPOUT\.\.\.OBSERVED\n", t, re.IGNORECASE) or
                                                     re.search(waterspoutregex, t, re.IGNORECASE))
                   else "POSSIBLE" if p == "MA" and (re.search(waterspoutposs, t, re.IGNORECASE) or
                                                     re.search("TORNADIC", t, re.IGNORECASE) or
                                                     re.search("ROTATION\s[^.]*DETECTED", t, re.IGNORECASE) or
                                                     re.search("AREAS?\sOF\sROTATION", t, re.IGNORECASE) or
                                                     re.search("(?<!IS\sA\s)(?<!AND\/OR\s)(?<!\sOR\s)TORNADO(?!\sWATCH)", t, re.IGNORECASE)) or
                                                     re.search("WATERSPOUT\.\.\.POSSIBLE", t, re.IGNORECASE)
                   else "OBSERVED" if p == "TO" and (re.search("REPORTED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                     re.search("(?<!RADAR\s)OBSERVED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                     re.search("TORNADO\.\.\.OBSERVED", t, re.IGNORECASE) or
                                                     re.search("SIGHTED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                     re.search("TORNADO[^.]*\sOBSERVED", t, re.IGNORECASE) or
                                                     re.search("TORNADO[^.!]*\sREPORT", t, re.IGNORECASE) or
                                                     re.search("TORNADO(?!\sMAY)[^.]*\sON\sTHE\sGROUND", t, re.IGNORECASE) or
                                                     re.search("TORNADO[^.]*\sCONFIRMED", t, re.IGNORECASE) or
                                                     re.search("(?<!RADAR\s)CONFIRMED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                     re.search("TORNADO[^.]*\sIN(?:\s?|-)PROGRESS", t, re.IGNORECASE) or
                                                     re.search("REPORT[^.]+\sWATER\s?SPOUT", t, re.IGNORECASE))
                   else "RADAR INDICATED" if p == "TO" and (re.search("RADAR(?:\s?|-)INDICATED", t, re.IGNORECASE) or
                                                            re.search("RADAR\sOBSERVED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                            re.search("CAPABLE\sOF\sPRODUCING[^.]*\sTORNADO", t, re.IGNORECASE) or
                                                            re.search("LIKELY\sPRODUCING\sA\sTORNADO", t, re.IGNORECASE) or
                                                            re.search("DEVELOPING\sTORNADO\sHAS\sBEEN\sDETECTED", t, re.IGNORECASE))
                   else "FUNNEL" if p == "TO" and re.search("REPORTEDs\A\sFUNNEL", t, re.IGNORECASE)
                   else "WALL CLOUD" if p == "TO" and re.search("WALL\s?CLOUD", t, re.IGNORECASE)
                   else "-99900"
                   for p, t in zip(tqdm(file["PHENOMENA"]), normspacetxt)]

         print("Finding hail tags.")
         hailtag = [re.search("HAIL\s?SIZE\.\.\.((?:<|>)?(?:\d|\.)(?:\.?\d{1,2})?)", t, re.IGNORECASE).group(1) if re.search("HAIL\s?SIZE\.\.\.((?:<|>)?(?:\d|\.)(?:\.?\d{1,2})?)", t, re.IGNORECASE)
                    else re.search("WIND...HAIL (?:<?|>?)\d\.?\d*(?:MPH|KTS|KNOTS) ((?:<?|>?)\d?\.?\d{0,2})(?:IN|INCH)", t, re.IGNORECASE).group(1) if re.search("WIND...HAIL (?:<?|>?)\d\.?\d*(?:MPH|KTS|KNOTS) ((?:<?|>?)\d?\.?\d{0,2})(?:IN|INCH)", t, re.IGNORECASE)
                    else re.search("HAIL(?:\.\.\.)?\s?((?:<|>)?\d?(?:\.\d{1,2})+)\s?(?:IN|INCH)", t, re.IGNORECASE).group(1) if re.search("HAIL(?:\.\.\.)?\s?((?:<|>)?\d?(?:\.\d{1,2})+)\s?(?:IN|INCH)", t, re.IGNORECASE)
                    else re.search("(\d+(?:\.\d{1,2})?)(?:\s|-)(?:IN|INCH)\s(?:DIAMETER\s|OR GREATER\s)?(?:SIZE[^.]*\s)?HAIL", t, re.IGNORECASE).group(1) if re.search("(\d+(?:\.\d{1,2})?)(?:\s|-)(?:IN|INCH)\s(?:DIAMETER\s|OR GREATER\s)?(?:SIZE[^.]*\s)?HAIL", t, re.IGNORECASE)
                    else re.search("((?:\.|,)(?:(?:-|\s?)\w)+(?:-|\s?)SIZE[^.]*)\sHAIL", t, re.IGNORECASE).group(1).replace("-"," ") if re.search("((?:\.|,)(?:(?:-|\s?)\w)+(?:-|\s?)SIZE[^.]*)\sHAIL", t, re.IGNORECASE)
                    else re.search("(HAIL[^.]*TO\s\w+\sSIZE[^.]*\.)", t, re.IGNORECASE).group(1).replace("-"," ") if re.search("(HAIL[^.]*TO\s\w+\sSIZE[^.]*\.)", t, re.IGNORECASE)
                    else re.search("(HAIL[^.]*\sTHE\sSIZE[^.]*\.)", t, re.IGNORECASE).group(1) if re.search("(HAIL[^.]*\sTHE\sSIZE[^.]*\.)", t, re.IGNORECASE)
                    else re.search("HAIL\sUP\sTO\s(\w+\s\w*\s?\w*\s?\w*\s?\w*\s?SIZE(?:(?:\s?\w*\s?\w*\s?\w*\s?\w*)|\.))", t, re.IGNORECASE).group(1) if re.search("HAIL\sUP\sTO\s(\w+\s\w*\s?\w*\s?\w*\s?\w*\s?SIZE(?:(?:\s?\w*\s?\w*\s?\w*\s?\w*)|\.))", t, re.IGNORECASE)
                    else re.search("CAPABLE\sOF\sPRODUCING\s(\w+\s\w*\s?\w*\s?\w*\s?\w*\s?(?:SIZE\w*|DIAMETER|INCH)\sHAIL)", t, re.IGNORECASE).group(1) if re.search("CAPABLE\sOF\sPRODUCING\s(\w+\s\w*\s?\w*\s?\w*\s?\w*\s?(?:SIZE\w*|DIAMETER|INCH)\sHAIL)", t, re.IGNORECASE)
                    else re.search("HAIL\sOF\s((?:(?:\w+\s?\w*\s?\w*\s?\w*)|(?:\d{0,1}\.{0,1}\d{0,2}))\s(?:IN|INCH))", t, re.IGNORECASE).group(1) if re.search("HAIL\sOF\s((?:(?:\w+\s?\w*\s?\w*\s?\w*)|(?:\d{0,1}\.{0,1}\d{0,2}))\s(?:IN|INCH))", t, re.IGNORECASE)
                    else re.search("HAIL\sLARGER\sTHAN\s(\w+\s?\w*\s?\w*\s?\w*\s?\w*)", t, re.IGNORECASE).group(1) if re.search("HAIL\sLARGER\sTHAN\s(\w+\s?\w*\s?\w*\s?\w*\s?\w*)", t, re.IGNORECASE)
                    else re.search("HAIL\sLARGER\sTHAN\s(\d{0,1}\.{0,1}\d{0,2}\sIN)", t, re.IGNORECASE).group(1) if re.search("HAIL\sLARGER\sTHAN\s(\d{0,1}\.{0,1}\d{0,2}\sIN)", t, re.IGNORECASE)
                    else re.search("(\S*)\s(?:IN|INCH)\sDIAMETER\sHAIL", t, re.IGNORECASE).group(1) if re.search("(\S*)\s(?:IN|INCH)\sDIAMETER\sHAIL", t, re.IGNORECASE)
                    else re.search("HAIL\s(\w+\s?\w*\s?\w*\s?\w*\s(?:IN|INCH))", t, re.IGNORECASE).group(1) if re.search("HAIL\s(\w+\s?\w*\s?\w*\s?\w*\s(?:IN|INCH))", t, re.IGNORECASE)
                    else "-99900"
                    for t in tqdm(normspacetxt)]

         hailtag = [(h.replace("\n", "")).replace("\r","").replace("    "," ").replace("   "," ").replace("  "," ").upper() if type(h) == str else h for h in hailtag]
         tortag = [t.upper() if type(t) == str else t for t in tortag]

         htags = []
         count = 0

         for h in hailtag:
            e = h
            found = False
            if type(h) == str and not re.sub(">|<|-|\.", '', str(h)).isnumeric():
               if re.search("(\d+(?:\.\d{1,2})?)\s?IN", h, re.IGNORECASE):
                  e = re.search("(\d+(?:\.\d{1,2})?)\s?IN", h, re.IGNORECASE).group(1)
                  found = True
               else:
                  for k in hailsizes.keys():
                     if k in h:
                        e = hailsizes[k]
                        found = True
                        break
            else: found = True
            if not found:
               print("No size found for ID {}: {}".format(file["ID"].iloc[count], h))
               e = "-99900"
            htags.append(e)
            count+=1

         print("Assigning damage tags:")
         dmgtag = [re.search("TORNADO\sDAMAGE\sTHREAT\.{3}(CONSIDERABLE|CATASTROPHIC|SIGNIFICANT)", t, re.IGNORECASE).group(1) if p == "TO" and re.search("TORNADO\sDAMAGE\sTHREAT\.{3}(CONSIDERABLE|CATASTROPHIC|SIGNIFICANT)", t, re.IGNORECASE)
                   else "TOREMERGENCY" if p == "TO" and re.search("TORNADO\sEMERGENCY", t, re.IGNORECASE)
                   else "DESTRUCTIVE" if p != "TO" and ((float(re.sub(">|<", '', str(w))) >= 80 and p != "MA") or (float(re.sub(">|<", '', str(w))) >= 69.52 and p == "MA") or (float(re.sub(">|<", '', str(h))) >= 2.75))
                   else "CONSIDERABLESV" if p != "TO" and ((float(re.sub(">|<", '', str(w))) >= 70 and p != "MA") or (float(re.sub(">|<", '', str(w))) >= 60.83 and p == "MA") or (float(re.sub(">|<", '', str(h))) >= 1.75))
                   else -99900
                   for p, h, w, t in zip(tqdm(file["PHENOMENA"]), htags, windtag, normspacetxt)]

         file["HAILTAG"]    = htags
         file["TORNADOTAG"] = tortag
         file["WINDTAG"]    = windtag
         file["DAMAGETAG"]  = dmgtag
         file["SPEED"]      = [float(re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(2)) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                               else "-99900" for t in normspacetxt]
         file["DIRECTION"]  = [float(re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(1)) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                               else "-99900" for t in normspacetxt]

         locs = [re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(3) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                              else "-99900" for t in normspacetxt]

         locs2 = [[[int(x)*0.01 for x in str(l1).split()][i:i+2] for i in range(0, len([int(x)*0.01 for x in str(l1).split()]), 2)] if str(l1) != "-99900" else "-99900" for l1 in locs]

         file["LOCATIONS"] = [" ".join(["({})".format(" -".join(str(round(y,4)) for y in x)) for x in l]) if str(l) != "-99900" else "-99900"for l in locs2]
         file["SIGNATURE"] = [re.search(r'\$\$\n*(.+)', t).group(1) if re.search(r'\$\$\n*(.+)', t) else "-99900" for t in normspacetxt]
         file["SIGNATURE"] = file["SIGNATURE"].str.strip()
         
         if qcfile:
            dfqc = pd.read_csv(qcfile, encoding = "utf8", na_values=[-99900, "-99900"])
            dfqc = dfqc[~dfqc["QCNOTES"].notna()]
            qccols = ["HAILTAG", "TORNADOTAG", "WINDTAG", "DAMAGETAG"]
            file = file.merge(dfqc[["ID"] + qccols], on="ID", how="left")

         file = file[["ID","PRODUCT","PHENOMENA","WFO","ETN",
                      "BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX",
                      "DURATION","WRN_TXT","HAILTAG","TORNADOTAG","WINDTAG",
                      "DAMAGETAG","SPEED","DIRECTION","LOCATIONS","SIGNATURE",
                      "RADAR","RANGEKM","CENTER","POLYGON","AREAKM2","geometry"]]
         print("Writing file: {}".format(key))
         file.to_csv("{}_tags.csv".format(key), index = False, na_rep=-99900)
         df = file.drop(columns=["CENTER"])
         gdf = gpd.GeoDataFrame(df, geometry="geometry")
         gdf.set_crs(epsg=4326, inplace=True)
         gdf.to_file("{}_tags.shp".format(key))
         if popfile:
            if path.exists(popfile):
               dfpop = pd.read_csv(popfile, encoding = "utf8", na_values=[-99900, "-99900"])
               popcols = ["populationCount_15_min", "populationCount_2pt5_min", "populationCount_30_sec"]
               file = file.merge(dfpop[["ID"] + popcols], on="ID", how="left")
               file.to_csv("{}_tags_pop2.csv".format(key), index = False, na_rep=-99900)
               print("{}/{}/{} pop counts missing.".format(file[popcols[0]].isna().sum(), file[popcols[1]].isna().sum(), file[popcols[2]].isna().sum()))
            else:
               print("{} does not exist. Skipping adding population count.".format(popfile))
      except Exception as e:
         print("Something went wrong with {}.\nSkipping.".format(key))
         traceback.print_exc()
         print("{}".format(e))      
   return 0

def readRadarCSV(radarFile, latName = "", lonName = "", radName = ""):
   try:
      dfr = pd.read_csv(radarFile, encoding = "utf8", na_values=[-99900, "-99900"])
   except OSError as err:
      print("Unable to read radar file {}.".format(radarFile, err))
      sys.exit(1)
   if latName:
      latName = latName.lower()
   if lonName:
      lonName = lonName.lower()
   if radName:
      radName = radName.lower()
   dfr.columns = dfr.columns.str.lower()
   if "network" in dfr.columns:
      dfr = dfr.query("network == 'NEXRAD'")
   latNames = [latName, "lat", "latitude", "lats", "latitudes"]
   lonNames = [lonName, "lon", "longitude", "lons", "longitudes"]
   radNames = [radName, "icao", "rda_id"]
   latName = next((key for key in latNames if key != "" and key in dfr), None)
   lonName = next((key for key in lonNames if key != "" and key in dfr), None)
   radName = next((key for key in radNames if key != "" and key in dfr), None)
   if not latName:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if not lonName:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if not radName:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   dualpol = True
   if "dualpol_date" not in dfr.columns:
      dualpol = False
      print("Cannot find DUALPOL_DATE in columns in {}.\nTurning off dual-pol filtering.".format(radarFile))
   return dfr, latName, lonName, radName, dualpol

def calculateDistVec(lat1, lon1, lat2, lon2, labels = [], limit = None):
   R = 6373.0
   rlat1 = np.radians(lat1)
   rlon1 = np.radians(lon1)
   rlat2 = np.radians(lat2)
   rlon2 = np.radians(lon2)
   dlat = rlat2 - rlat1
   dlon = rlon2 - rlon1
   a = np.sin(dlat / 2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2)**2
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
   distance = R * c
   if len(labels) > 0:
      labels = np.array(labels)
      pairedResult = np.column_stack((distance, labels))
      if limit:
         filteredResult = pairedResult[pairedResult[:, 0] < limit]
      sortefilelteredResult = filteredResult[filteredResult[:, 0].argsort()]
      return sortefilelteredResult
   return distance

def calculateArea(poly, geod):
   if poly is None or not poly.is_valid:
      return None
   elif isinstance(poly, Polygon):
      x, y = poly.exterior.coords.xy
      area, _ = geod.polygon_area_perimeter(x, y)
      return round(abs(area) * 1e-6, 3)
   elif isinstance(poly, MultiPolygon):
      total_area = 0
      for subpoly in poly.geoms:
         if subpoly.is_valid:
            x, y = subpoly.exterior.coords.xy
            area, _ = geod.polygon_area_perimeter(x, y)
            total_area += abs(area)
      return round(total_area * 1e-6, 3)
   else:
       return None

def roundCoords(geom: BaseGeometry, precision: int = 4):
   if geom is None or geom.is_empty:
      return geom
   try:
      return transform(lambda x, y, z = None: (np.round(x, precision), np.round(y, precision), ), geom)
   except Exception as e:
      print("Failed to round geometry: {}".format(e))
      return geom

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Adds warning text info and creates shapefiles.\
   \n Usage: {} <path_to_warning_folder>")
   parser.add_argument("warningsFolder", type=str, nargs=1, help="Path to warning csvs.")
   parser.add_argument("-c", metavar="countyfile", type=str, nargs="?", default="/Users/thea.sandmael/data/shapefiles_for_locations/counties_for_warnings/countiesAndZones.shp", help="File with county geometries.")
   parser.add_argument("-m", metavar="marinefile", type=str, nargs="?", default="/Users/thea.sandmael/data/shapefiles_for_locations/mzs_for_warnings/marineZones.shp", help="File with marine zone geometries.")
   parser.add_argument("-p", metavar="popfile",    type=str, nargs="?", default="", help="File with population count.")
   parser.add_argument("-q", metavar="qcfile",     type=str, nargs="?", default="", help="File with QCd warning tags.")
   parser.add_argument("-r", metavar="radarInfo",  type=str, nargs="?", default="/Users/thea.sandmael/data/radarInfo.csv", help="File with radar locations.")
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.warningsFolder[0]):
      print("Input folder {} does not exist.\nExiting.".format(args.warningsFolder[0]))
      exit()
   
   if not path.exists(args.c):
      print("County file {} does not exist.\nExiting.".format(args.c))
      exit()

   if not path.exists(args.m):
      print("Marine zone file {} does not exist.\nExiting.".format(args.m))
      exit()

   if not path.exists(args.r):
      print("Radar info file {} does not exist.\nExiting.".format(args.r))
      exit()
      
   main(args.warningsFolder[0], countyfile = args.c, marinefile = args.m, popfile = args.p,
        qcfile = args.q, radarInfo = args.r)