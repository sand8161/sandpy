#############################################################################
#
# Downloads warning text from warning shapefiles.
#
# Example command: python getIEMLSRText.py /pth/to/warning/folder
#
# Author:    Thea Sandmael - 20251203
# Last edit: Thea Sandmael - 20251203
#
#############################################################################

import argparse, glob, pytz, re, time
import pandas as pd
from calendar import timegm
from datetime import datetime
from os import path
from sys import argv
from tqdm import tqdm

def main(reportsFile, LSRTextFolder):
   if "SPC" in reportsFile:
      year = reportsFile[reportsFile.rfind('/')-4:reportsFile.rfind('/')]
      allfiles = sorted(glob.glob(f"{LSRTextFolder}/{year}/*.txt"))
      reports = pd.read_csv(reportsFile, encoding="utf8", na_values=["-99900", -99900])
      reports["unixTime"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in reports["timestamp"]]
      allLsrs = [lsrs for f in tqdm(allfiles) if (lsrs := parseLSR(open(f).read()))]
      lsrDf = pd.DataFrame([lsr for sublist in allLsrs for lsr in sublist])
      lsrDf.sort_values(by=["timestamp"], inplace=True, ignore_index=True)
      lsrDf['latitude'] = lsrDf['latitude'].astype(float)
      lsrDf['longitude'] = lsrDf['longitude'].astype(float)
      reports['latitude'] = reports['latitude'].astype(float)
      reports['longitude'] = reports['longitude'].astype(float)
      reports['reportID'] = reports.index
      merged = pd.merge(reports, lsrDf, on=['latitude', 'longitude','timestamp', 'severeType'], how='left', indicator=True)
      nonMatches = merged[merged['_merge'] == 'left_only'].copy()
      matches = merged[merged['_merge'] != 'left_only'].copy()
      bestMatches = (matches.sort_values("issuedUnix").groupby("reportID", as_index=False).first())
      print(bestMatches.columns)
      finalreports = pd.concat([bestMatches, nonMatches], ignore_index=True).sort_values(by=["timestamp"])
      print(nonMatches.columns)
      print(f"Total reports: {len(reports)}")
      print(f"Final reports: {len(finalreports)}")
      print(f"Non-matched reports: {len(nonMatches)}")
      print(nonMatches)
      print(len(bestMatches))
      print(len(nonMatches))
      nonMatches[['timestamp', 'year', 'month', 'day', 'time', 'unixTime', 'latitude',
         'longitude', 'tornado', 'spout', 'anticyclonic', 'hail', 'wind',
         'severeType', 'type', 'magnitude', 'location', 'county', 'state',
         'comments', 'issuedTimestamp', 'issuedUnix']].to_csv(reportsFile[:reportsFile.rfind('.')] + "_missingIssueTime.csv", index = False, na_rep=-99900)
      # finalreports.to_csv(reportsFile[:reportsFile.rfind('.')] + "_withIssueTime.csv", index = False, na_rep=-99900)
      finalreports[['timestamp', 'year', 'month', 'day', 'time', 'unixTime', 'latitude',
         'longitude', 'tornado', 'spout', 'anticyclonic', 'hail', 'wind',
         'severeType', 'type', 'magnitude', 'location', 'county', 'state',
         'comments', 'issuedTimestamp', 'issuedUnix']].to_csv(reportsFile[:reportsFile.rfind('.')] + "_withIssueTime.csv", index = False, na_rep=-99900)
   else:
      year = reportsFile[reportsFile.rfind('/')+1:reportsFile.rfind('/')+5]
      allfiles = sorted(glob.glob(f"{LSRTextFolder}/{year}/*.txt"))
      reports = pd.read_csv(reportsFile, encoding="utf8", na_values=["-99900", -99900])
      allLsrs = [lsrs for f in tqdm(allfiles) if (lsrs := parseLSR(open(f).read()))]
      lsrDf = pd.DataFrame([lsr for sublist in allLsrs for lsr in sublist])
      lsrDf.sort_values(by=["timestamp"], inplace=True, ignore_index=True)
      lsrDf['beginLatitude'] = lsrDf['latitude'].astype(float)
      lsrDf['beginLongitude'] = lsrDf['longitude'].astype(float)
      lsrDf['beginTimestamp'] = lsrDf['timestamp']
      reports['beginLatitude'] = reports['beginLatitude'].astype(float)
      reports['beginLongitude'] = reports['beginLongitude'].astype(float)
      merged = pd.merge(reports, lsrDf, on=['beginLatitude', 'beginLongitude','beginTimestamp', 'severeType'], how='left', indicator=True)
      nonMatches = merged[merged['_merge'] == 'left_only'].copy()
      matches = merged[merged['_merge'] != 'left_only'].copy()
      bestMatches = (matches.sort_values("issuedUnix").groupby("stormEventsReportID", as_index=False).first())
      finalreports = pd.concat([bestMatches, nonMatches], ignore_index=True).sort_values(by=["beginTimestamp"])
      finalreports.drop(columns = ["timestamp", "timeUnix", "latitude", "longitude", "_merge"], inplace=True)
      finalreports["issuedTimeDiff"] = (finalreports["issuedUnix"] - finalreports["beginUnix"]) / 60
      print(f"Total reports: {len(reports)}")
      print(f"Final reports: {len(finalreports)}")
      print(f"Non-matched reports: {len(nonMatches)}")
      print(len(bestMatches))
      finalreports.to_csv(reportsFile[:reportsFile.rfind('.')] + "_withIssueTime.csv", index = False, na_rep=-99900)
   return 0

timeReg = re.compile(r"\n(\d{1,2})(\d{2}) {1,2}(am|pm) {2,}", flags=re.IGNORECASE)
typeReg = re.compile(r" (?:am|pm) {2,}((?:[a-z]+(?:-[a-z]+| [a-z]+){0,3})) ", flags=re.IGNORECASE)
latlonReg = re.compile(r"(\d{2}\.\d{1,3})(N|S)\s+(\d{2,3}\.\d{1,3})(W|E)", flags=re.IGNORECASE)
dateReg = re.compile(r"\n(\d{1,2})\s?\/\s?(\d{1,2})\/\s?(\d{4})", flags=re.IGNORECASE)
issuedReg = re.compile(r"(\d{1,2})(\d{0}|\d{2})\s?(am|pm)\s([a-z]{3,4})\s?(?:\(\d{1,2}\d{0}|\d{2}\s?(?:am|pm)\s[a-z]{3,4}\))?\s[a-z]{3}\s([a-z]{3})\s(\d{1,2})\s(\d{4})", flags=re.IGNORECASE)
azReg = re.compile("national\sweather\sservice\s\w+\sAZ", flags=re.IGNORECASE)
timezonePytz={
   "UTC":"UTC","GMT":"Etc/GMT","EST":"America/New_York","EDT":"America/New_York",
   "CST":"America/Chicago","CDT":"America/Chicago","CSC":"America/Chicago",
   "MST":"America/Denver","MSTA":"US/Arizona","MDT":"America/Denver",
   "PST":"America/Los_Angeles","PDT":"America/Los_Angeles","AKST":"America/Anchorage",
   "AKDT":"America/Anchorage","HST":"Pacific/Honolulu","SST":"Pacific/Pago_Pago",
   "CHST":"Pacific/Guam","GST":"Pacific/Guam","AST":"America/Puerto_Rico",
   "ADT":"America/Halifax","UNK":"UTC"
}
typeoptions = ["TORNADO","HAIL","MARINE HAIL","TSTM WND DMG","TSTM WND GST","MARINE TSTM WIND","WATER SPOUT", "WATERSPOUT"]
svr = ["TORNADO","HAIL","MARINE HAIL","TSTM WND DMG","TSTM WND GST","MARINE TSTM WIND","WATER SPOUT", "WATERSPOUT"]

def parseLSR(text):
   subtxt = text[text.find("..REMARKS.."):text.find("&&")].strip() if "..REMARKS.." in text and "&&" in text else text
   typesOrig = [t.upper() for t in re.findall(typeReg, subtxt)]
   types = ["Tornado" if t in svr and "WATER" in t else "Wind" if t in svr and ("WND" in t or "WIND" in t) else "Hail" if t in svr and "HAIL" in t else t.capitalize() if t in svr else None for t in typesOrig]
   if not [t for t in types if t]:
      return []
   dates = [dict(zip(["month", "day", "year"], m.groups())) for m in dateReg.finditer(subtxt)]
   times = [dict(zip(["hour", "minute", "ampm"], m.groups())) for m in timeReg.finditer(subtxt)]
   latlon = [dict(zip(["latitude", "SorN", "longitude", "WorE"], m.groups())) for m in latlonReg.finditer(subtxt)]
   try:
      [h, m, ampm, tz, mon, day, yr] = issuedReg.search(text).groups()
   except:
      print(text)
      exit()
   isAz = bool(azReg.search(text))
   tzInfo = pytz.timezone(timezonePytz["MSTA"] if isAz else timezonePytz.get(tz, "UTC"))
   issueLocalDt = tzInfo.localize(datetime.strptime(f"{h.zfill(2)}:{m} {ampm} {mon} {day} {yr}", "%I:%M %p %b %d %Y"))
   issuedDateUtc = issueLocalDt.astimezone(pytz.utc)
   issuedStr  = issuedDateUtc.strftime("%Y%m%d-%H%M")
   issuedUnix = int(issuedDateUtc.timestamp())
   localDts = [tzInfo.localize(datetime.strptime(f"{d['month']}/{d['day']}/{d['year']} {r['hour']}:{r['minute']} {r['ampm'].upper()}", "%m/%d/%Y %I:%M %p")) for r, d in zip(times, dates)]
   utcDts = [dt.astimezone(pytz.utc) for dt in localDts]
   utcStrs = [dt.strftime("%Y%m%d-%H%M") for dt in utcDts]
   unixTimes = [int(dt.timestamp()) for dt in utcDts]
   if len(utcStrs) != len(types) or len(dates) != len(times) or len(latlon) != len(types):
      print(text)
      print("{}\nlen = {}".format(utcStrs,len(unixTimes)))
      print("{}\nlen = {}".format(dates,len(dates)))
      print("{}\nlen = {}".format(times,len(times)))
      print("{}\nlen = {}".format(types,len(types)))
      print("{}\nlen = {}".format(latlon,len(latlon)))
   return [{"timestamp": utcStrs[idx],
            "timeUnix": unixTimes[idx],
            "issuedTimestamp": issuedStr,
            "issuedUnix": issuedUnix,
            "severeType": types[idx],
            "latitude": float(latlon[idx]["latitude"]) if latlon[idx]["SorN"] == "N" else -float(latlon[idx]["latitude"]),
            "longitude": -float(latlon[idx]["longitude"]) if latlon[idx]["WorE"] == "W" else float(latlon[idx]["longitude"])} for idx, t in enumerate(types) if t]

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in report csv and adds issued date.\
   \n Usage: {} <path_to_csv>")
   parser.add_argument("reportsFile",       type=str, nargs=1, help="File with reports.")
   parser.add_argument("reportsTextFolder", type=str, nargs=1, help="Folder with LSR text files.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.reportsFile[0]):
      print("Input file {} does not exist. Exiting.".format(args.reportsFile[0]))
      exit()
   if not path.exists(args.reportsTextFolder[0]):
      print("Input directory {} does not exist. Exiting.".format(args.reportsTextFolder[0]))
      exit()   
   main(args.reportsFile[0], args.reportsTextFolder[0])