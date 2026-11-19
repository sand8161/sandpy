#############################################################################
#
# Description: 
#
# Example command: python addSPCInfoToReports.py -h
#
# Author:    Thea Sandmael - 20250812
# Last edit: Thea Sandmael - 20250812
#
#############################################################################

import argparse, glob, time
from calendar import timegm
import numpy as np
import pandas as pd
from shapely.geometry import Point
from shapely.wkt import loads
from os import path, makedirs
from sys import argv, exit
from tqdm import tqdm

def main(year, reportFolder, outputDir, watchFolder = '', mdFolder = '', outlookFolder = '',
         outputFileName = '', timeThreshold = 0, distanceThreshold = 20):
   reportFile = glob.glob("{}/{}*.csv".format(reportFolder, year))
   if len(reportFile) > 1:
      print("Multiple files found for this year. Change folder strucure or the code.")
      exit()
   elif len(reportFile) == 0:
      print("Data for {} not found in {}.".format(year, reportFolder))
      exit()
   else:
      reportFile = reportFile[0]
   try:
      dfrep = pd.read_csv(reportFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
   except OSError as err:
      print("Unable to read {}.\n{}".format(reportFile, err))
      exit(1)
   
   if outputFileName == '':
      info = "_"
      if outlookFolder: info += "Outlook"
      if mdFolder: info += "MD"
      if watchFolder: info += "Watch"
      info += "Info"
      outputFileName = reportFile[reportFile.rfind('/')+1:-4] + info
   
   dfo = dfrep.copy()

   yearmonths = set([t[:6] for t in dfrep["timestamp"]])
   dfrep["point"] = np.array(list([Point(lon, lat) for lon, lat in zip(dfrep["longitude"], dfrep["latitude"])]), dtype = object)

   if "tornadoBeginTime" in dfrep.columns:
      torbeginunix = [timegm(time.strptime(t, "%Y%m%d-%H%M")) if not pd.isnull(t) else np.nan for t in dfrep["tornadoBeginTime"]]
      starttimes = [t1 if tor == 0 else t2 for t1, t2, tor in zip(dfrep["beginUnix"], torbeginunix, dfrep["tornado"])]
   else:
      dfrep["ids"] = [tid if not pd.isnull(tid) else id for tid, id in zip(dfrep["oneTorID"], dfrep["stormEventsReportID"])]
      starttimes = [min(dfrep[dfrep["ids"] == id]["beginUnix"]) if not pd.isnull(id) else np.nan for id in dfrep["ids"]]

   if outlookFolder:
      outlookFile = glob.glob("{}/{}/{}*.csv".format(outlookFolder, year, year))
      if len(outlookFile) > 1:
         print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(outlookFile))
         exit()
      elif len(outlookFile) == 0:
         print("Data for {} not found in {}.".format(year, outlookFolder))
         exit()
      else:
         outlookFile = outlookFile[0]
      try:
         dfoutl = pd.read_csv(outlookFile, encoding='ISO-8859-1', na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.".format(outlookFile, err))
         exit(1)
      print("Creating list of valid outlooks...")
      beginym = dfoutl['beginTime'].str[:6]
      endym = dfoutl['endTime'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validotlks = dfoutl[mask].copy()
      print("Done creating outlook list.")
      geoms = ["Tornado_0.02","Tornado_0.05","Tornado_0.10","Tornado_0.15","Tornado_0.25","Tornado_0.30","Tornado_0.35","Tornado_0.45","Tornado_0.60","Tornado_SIG",
               "Hail_0.05","Hail_0.15","Hail_0.25","Hail_0.30","Hail_0.35","Hail_0.45","Hail_0.60","Hail_SIG",
               "Wind_0.05","Wind_0.15","Wind_0.25","Wind_0.30","Wind_0.35","Wind_0.45","Wind_0.60","Wind_SIG",
               "AnySevere_0.05","AnySevere_0.15","AnySevere_0.25","AnySevere_0.30","AnySevere_0.35","AnySevere_0.45","AnySevere_0.60","AnySevere_SIG",
               "TSTM","MRGL","SLGT","ENH","MDT","HIGH"]
      print("Loading polygons:")
      for poly in tqdm(geoms):
         validotlks[poly] = [loads(p) if p != "No risk" and not pd.isnull(p) else p for p in validotlks[poly]]
      otlkCols = []
      d1times = ["0100", "2000", "1630", "1300", "1200"]
      d2times = ["0600/0700", "1730"]
      d3times = ["0730/0830", "1930"]
      for d in range(1, 3):
         if d == 1:
            times = d1times
         else:
            times = d2times
         for t in times:
            otlkCols.append("otlkD" + str(d) + '-' + t + "_Category")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_Tornado")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_SigTornado")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_Hail")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_SigHail")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_Wind")
            otlkCols.append("otlkD" + str(d) + '-' + t + "_SigWind")
            if d != 1:
               otlkCols.append("otlkD2-" + t + "_Severe")
               otlkCols.append("otlkD2-" + t + "_SigSevere")
      for t in d3times:
         otlkCols.append("otlkD3-" + t + "_Category")
         otlkCols.append("otlkD3-" + t + "_Severe")
         otlkCols.append("otlkD3-" + t + "_SigSevere")
      for d in range(4, 9):
         otlkCols.append("otlkD" + str(d) + "Severe")
      newCols = {col: pd.Series([np.nan] * len(dfrep), dtype=object) for col in otlkCols}
      #dftemp = pd.DataFrame(newCols)
      # geoms.reverse()
      print("Linking outlooks to reports (2):")
      txtcats = {"TSTM" : 1, "MRGL" : 2, "SLGT" : 3, "ENH" : 4, "MDT" : 5, "HIGH" : 6}
      txtcatsinv = {v: k for k, v in txtcats.items()}
      cats = ["TSTM", "MRGL", "SLGT", "ENH", "MDT", "HIGH"]
      startTimeThreshold = validotlks["beginUnix"] - (timeThreshold * 60)
      endTimeThreshold   = validotlks["endUnix"] + (timeThreshold * 60)
      timeotlks = [validotlks[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                     for u in tqdm(dfrep["unixTime"])]
      finalotlks = [{g: [x for _, x in t.iterrows() if pd.notnull(x[g]) and x[g] != "No risk" and x[g].contains(p)]
                     for g in geoms} if len(t) > 0 else {} for p, t in zip(tqdm(dfrep["point"]), timeotlks)]
      tors = [g for g in geoms if "Tornado" in g and "SIG" not in g]
      wind = [g for g in geoms if "Wind"    in g and "SIG" not in g]
      hail = [g for g in geoms if "Hail"    in g and "SIG" not in g]
      sevr = [g for g in geoms if "Any"     in g and "SIG" not in g]
      types = {"Tornado" : tors, "Wind" : wind, "Hail" : hail, "Severe" : sevr}
      maxotlk = pd.Series(["No risk"] * len(dfrep), dtype=object)
      print("Working through outlook columns:")
      for col in tqdm(otlkCols):
         if "1930" in col and int(year) < 2024:
            continue
         if "D2" in col:
            if "Severe" in col and int(year) > 2020:
               continue
            if not "Severe" in col and int(year) < 2020:
               continue
         if '-' in col:
            timepart = col.split('-')[1].split('_')[0]
            times = timepart.split('/') if '/' in timepart else [timepart]
            days = [f"{t}-DAY{col.split('-')[0][-1]}" for t in times]
            day = col[4:col.rfind('_')]
            if "Cat" in col:
               newCols[col] = [[txtcats[c] for c in cats for r in l[c] if len(l[c]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
               maxotlk  = [day if len(l) > 0 else m for l, m in zip(newCols[col], maxotlk)]
               newCols[col] = [txtcatsinv[max(l)] if len(l) > 0 else "No risk" for l in newCols[col]]
            elif "Sig" in col:
               sig = col[col.rfind('_') + 4:] + "_SIG"
               if "Severe" in col:
                  sig = "Any" + sig
               newCols[col] = [[1 for r in l[sig] if len(l[sig]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
               newCols[col] = [1 if len(l) > 0 else 0 for l in newCols[col]]
            else:
               typ = types[col[col.rfind('_')+1:]]
               newCols[col] = [[int(100*float(c[c.rfind('_')+1:])) for c in typ for r in l[c] if len(l[c]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
               newCols[col] = [max(l) if len(l) > 0 else 0 for l in newCols[col]]
            if "1930" in col and int(year) == 2024:
               newCols[col] = [n if u < 1723636800 else np.nan for n, u in zip(newCols[col], starttimes)]
            if "D2" in col and int(year) == 2020:
               if "Severe" in col:
                  newCols[col] = [n if u < 1580472000 else np.nan for n, u in zip(newCols[col], starttimes)]
               else:
                  newCols[col] = [n if u >= 1580472000 else np.nan for n, u in zip(newCols[col], starttimes)] 
         else:
            d = col[5]
            day = "D" + d
            newCols[col] = [[int(100*float(c[c.rfind('_')+1:])) for c in sevr for r in l[c] if len(l[c]) > 0 and d in r["type"]] for l in finalotlks]
            maxotlk  = [day if len(l) > 0 else m for l, m in zip(newCols[col], maxotlk)]
            newCols[col] = [max(l) if len(l) > 0 else 0 for l in newCols[col]]
      dftemp = pd.DataFrame()
      dftemp["earliestOutlook"] = maxotlk
      dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
      dfo = pd.concat([dfo, dftemp], axis=1)
   
   if mdFolder:
      mdFile = glob.glob("{}/{}/{}*_pop.csv".format(mdFolder, year, year))
      if len(mdFile) > 1:
         print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(mdFile))
         exit()
      elif len(mdFile) == 0:
         print("Data for {} not found in {}.".format(year, mdFolder))
         exit()
      else:
         mdFile = mdFile[0]
      try:
         dfmd = pd.read_csv(mdFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.".format(mdFile, err))
         exit(1)
      print("Creating list of valid MDs...")
      beginym = dfmd['beginTime'].str[:6]
      endym = dfmd['endTime'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validMDs = dfmd[mask].copy()
      print("Done creating MD list.")
      validMDs['geometry'] = validMDs['geometry'].apply(lambda x: loads(x))
      dftemp = pd.DataFrame()
      dftemp["md"] = 0
      mdCols = ["mdID", "mdType", "mdProbability", "mdTornadoIntensity", "mdHailSize", "mdWindGust", "mdArea", "mdPointLeadTime", "mdOverallLeadTime"]
      newCols = {col: pd.Series([np.nan] * len(dfrep), dtype=object) for col in mdCols}
      dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
      print("Linking MDs to reports (2):")
      startTimeThreshold = validMDs["beginUnix"] - (timeThreshold * 60)
      # Adding 6 hours to the end of the MD
      endTimeThreshold   = validMDs["endUnix"]   + (timeThreshold * 60) + (360 * 60)
      timeMDs = [validMDs[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                     for u in tqdm(dfrep["unixTime"])]
      finalMDs = [t[t["geometry"].apply(lambda geom: geom.contains(p))].copy() if len(t) > 0 else [] for p, t in zip(tqdm(dfrep["point"]), timeMDs)]
      print("Calculating lead times:")
      pointleadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(tqdm(dfrep["unixTime"]), finalMDs)]
      leadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(starttimes, finalMDs)]

      dftemp["md"]                 = [1 if len(w) > 0 else 0 for w in finalMDs]
      dftemp["mdID"]               = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["mdID"].tolist()]) for w in finalMDs]
      dftemp["mdType"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["type"].tolist()])                 for w in finalMDs]
      dftemp["mdProbability"]      = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["probability"].tolist()])          for w in finalMDs]
      dftemp["mdTornadoIntensity"] = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakTornadoIntensity"].tolist()]) for w in finalMDs]
      dftemp["mdHailSize"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakHailSize"].tolist()])         for w in finalMDs]
      dftemp["mdWindGust"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakWindGust"].tolist()])         for w in finalMDs]
      dftemp["mdArea"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["areakm2"].tolist()])              for w in finalMDs]
      dftemp["mdPointLeadTime"]    = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in pointleadtimes]
      dftemp["mdOverallLeadTime"]  = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in leadtimes]
      dfo = pd.concat([dfo, dftemp], axis=1)
   if watchFolder:
      watchFile = glob.glob("{}/{}/{}*_pop.csv".format(watchFolder, year, year))
      watchFile = [f for f in watchFile if "rnd" not in f]
      if len(watchFile) > 1:
         print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(watchFile))
         exit()
      elif len(watchFile) == 0:
         print("Data for {} not found in {}.".format(year, watchFolder))
         exit()
      else:
         watchFile = watchFile[0]
      try:
         dfwatch = pd.read_csv(watchFile, encoding='ISO-8859-1', na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.".format(watchFile, err))
         exit(1)
      print("Creating list of valid watches...")
      beginym = dfwatch['beginTime'].str[:6]
      endym = dfwatch['endTime'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validWatches = dfwatch[mask].copy()
      print("Done creating watch list.")
      validWatches['geometry'] = validWatches['geometry'].apply(lambda x: loads(x))
      dftemp = pd.DataFrame()
      dftemp["watch"] = 0
      watchCols = ["watchID", "watchType", "watchPDS", "watchHailSize", "watchWindGust",
                   "watchProbTor", "watchProbSigTor", "watchProbWind", "watchProbSigWind",
                   "watchProbHail", "watchProbSigHail", "watchProbWindHail", "watchArea",
                   "watchPointLeadTime", "watchOverallLeadTime"]
      newCols = {col: pd.Series([np.nan] * len(dfrep), dtype=object) for col in watchCols}
      dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
      print("Linking watches to reports (2):")
      startTimeThreshold = validWatches["beginUnix"] - (timeThreshold * 60)
      endTimeThreshold   = validWatches["endUnix"]   + (timeThreshold * 60)
      timeWatches = [validWatches[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                     for u in tqdm(dfrep["unixTime"])]
      finalWatches = [t[t["geometry"].apply(lambda geom: geom.contains(p))].copy() if len(t) > 0 else [] for p, t in zip(tqdm(dfrep["point"]), timeWatches)]
      print("Calculating lead times:")
      pointleadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(tqdm(dfrep["unixTime"]), finalWatches)]
      leadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(starttimes, finalWatches)]
      
      dftemp["watch"]                = [1 if len(w) > 0 else 0 for w in finalWatches]
      dftemp["watchID"]              = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["watchID"].tolist()]) for w in finalWatches]
      dftemp["watchType"]            = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["type"].tolist()]) for w in finalWatches]
      dftemp["watchPDS"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["PDS"].tolist()]) for w in finalWatches]
      dftemp["watchHailSize"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["maxHailSize"].tolist()]) for w in finalWatches]
      dftemp["watchWindGust"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["maxWindGust"].tolist()]) for w in finalWatches]
      dftemp["watchProbTor"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob2+tor"].tolist()]) for w in finalWatches]
      dftemp["watchProbSigTor"]      = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sigtor"].tolist()]) for w in finalWatches]
      dftemp["watchProbWind"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob10+wind"].tolist()]) for w in finalWatches]
      dftemp["watchProbSigWind"]     = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sigwind"].tolist()]) for w in finalWatches]
      dftemp["watchProbHail"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob10+hail"].tolist()]) for w in finalWatches]
      dftemp["watchProbSigHail"]     = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sighail"].tolist()]) for w in finalWatches]
      dftemp["watchProbWindHail"]    = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob6+windhail"].tolist()]) for w in finalWatches]
      dftemp["watchArea"]            = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["areakm2"].tolist()]) for w in finalWatches]
      dftemp["watchPointLeadTime"]   = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in pointleadtimes]
      dftemp["watchOverallLeadTime"] = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in leadtimes]
      dfo = pd.concat([dfo, dftemp], axis=1)
   dfo = dfo.sort_values("timestamp")           
   print("Writing file: {}/{}.csv".format(outputDir, outputFileName))
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFileName)), index = False, na_rep = -99900)
   
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Attaches warning and report info to storm tracks. \
   \n Usage: {} <path_to_warning_shapefile> <path_to_report_csv> <path_to_storm_track_csv> <output_directory>")
   parser.add_argument('-d', metavar='distanceThreshold', type=float, nargs='?', default=20, help='Distance threshold for linking reports (default: 20 km)')    
   parser.add_argument('-m', metavar='mdFolder',          type=str,   nargs='?', default='', help='Folder with reports.')    
   parser.add_argument('-n', metavar='outputFileName',    type=str,   nargs='?', default='', help='Output file name (default: [inFolder]_Info.csv)')    
   parser.add_argument('-o', metavar='outlookFolder',     type=str,   nargs='?', default='', help='Folder with outlooks.')    
   parser.add_argument('-t', metavar='timeThreshold',     type=int,   nargs='?', default=0,  help='Time threshold for linking reports (default: 0 min)')
   parser.add_argument('-w', metavar='watchFolder',       type=str,   nargs='?', default='', help='Folder with warnings.')
   parser.add_argument("year", type=str, nargs=1, help="Process data for this year.")
   parser.add_argument("reportFolder", type=str, nargs=1, help="Folder with reports.")
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')

   args = parser.parse_args(argv[1:])
      
   # Check if required input path is valid
   if not path.exists(args.reportFolder[0]):
      print("Input folder {} does not exist. Exiting.".format(args.reportFolder[0]))
      exit()

   # Check if required input paths are valid
   if not args.m and not args.o and not args.w:
      print("Neither warning folder nor report folder specified. Call with either -m, -o, or -w keyword. Exiting.")
      exit()
      
   if args.m and not path.exists(args.m):
      print("Input MD folder {} does not exist. Exiting.".format(args.m))
      exit()
   if args.o and not path.exists(args.o):
      print("Input outlook folder {} does not exist. Exiting.".format(args.o))
      exit()  
   if args.w and not path.exists(args.w):
      print("Input watch folder {} does not exist. Exiting.".format(args.w))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory '{args.outputDir[0]}' created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.year[0], args.reportFolder[0], args.outputDir[0], watchFolder = args.w,
        mdFolder = args.m, outlookFolder = args.o, outputFileName = args.n,
        timeThreshold = args.t, distanceThreshold = args.d)