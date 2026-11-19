#! /bin/bash

import aiohttp, argparse, asyncio, glob, re, time, traceback
import geopandas as gpd
import pandas as pd
import numpy as np
from calendar import timegm
from datetime import datetime
from os import path
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Downloads warning text from warning shapefiles.
#
# Example command: python downloadWarningText.py /pth/to/warning/folder
#
# Author:    Thea Sandmael - 20220815
# Last edit: Thea Sandmael - 20240614
#
#############################################################################

def main(warningsFolder):
   # paths  = sorted(glob.glob(warningsFolder + "/*/*.shp", recursive=True))
   # paths  = sorted(glob.glob(warningsFolder + "/*/*.csv", recursive=True))
   # existing = glob.glob(warningsFolder + "/*/*tags.csv", recursive=True)
   # existing = [x.replace("_tags",'') for x in existing]
   # paths = [x for x in paths if "_withText.csv" in x and "torwarnings" not in x and x not in existing]
   paths = [warningsFolder]
   
   print("Reading warning files:")
   # warnshps = {p[:p.rfind('.')]: gpd.read_file(p, crs=gpd.read_file(p).crs) for p in tqdm(paths)}
   dfs = {p : pd.read_csv(p, encoding="utf8", na_values=["-99900", -99900]) for p in paths}
   pwfos = np.array(["AFC", "AFG", "AJK", "HFO", "GUM"])
   twfos = np.array(["JSJ"])

   for pth, file in tqdm(dfs.items()):
      try:
         # file = file[file["PHENOM"] != "FF"].reset_index()
         # file = file.drop(columns=[i for i in file.columns if "HV_" in i])
         dates = np.array([datetime.strptime(i, '%Y%m%d-%H%M').strftime('%Y%m%d%H%M') for i in file["BEGIN_TIME"]])
         # timecols = ['ISSUED', 'EXPIRED', 'INIT_ISS', 'INIT_EXP', 'POLY_BEG', 'POLY_END']
         # for c in timecols:
         #    file[c] = [datetime.strptime(t, '%Y%m%d%H%M').strftime('%Y%m%d-%H%M') for t in file[c]]
         if "PROD_ID" in file.columns:
            searchstr = np.array(["https://mesonet.agron.iastate.edu/api/1/nwstext/{}".format(id) for id in file["PROD_ID"]])
            file["IEM_URLs"] = searchstr
         else:
            wfo = np.array(["P{}".format(i) if i in pwfos else "T{}".format(i) if i in twfos else "{}{}".format("K", i) for i in file["WFO"]])
            phenom = np.array(["TOR" if i == "TO" else "SVR" if i == "SV" else "SMW" if i == "MA" else "UNK" for i in file["PHENOMENA"]])
            code = np.array(["WUAK59" if w[:2] == "PA" and p == "SVR" else "WHAK59" if w[:2] == "PA" and p == "SMW" else "WFUS52" if p == "TOR" else "WUUS52" if p == "SVR" else "WHUS52" if p == "SMW" else "UNK" for p, w in zip(phenom, wfo)])
            ids = np.array(["{}-{}-{}-{}GUM".format(d, w, c, p) if w == "PGUM" else
                                  "{}-{}-{}-{}SJU".format(d, w, c, p) if w == "TJSJ" else
                                  "{}-{}-{}-{}{}".format(d, w, c, p, w[-3:]) for d, w, p, c in zip(dates, wfo, phenom, code)])
            #file["PROD_ID"] = ids
            # file["URLs"]    = ["https://mesonet.agron.iastate.edu/api/1/nwstext/{}".format(id) for id in ids]
            file["IEM_URLs"]  = ["https://mesonet.agron.iastate.edu/api/1/nwstext/{}".format(id) for id in ids]
            searchstr = np.array(file[file["WRN_TXT"].isna()]["IEM_URLs"].values)
         #print(searchstr)

         # file["WRN_TXT"] = -99900
         print("Downloading warning text for {}".format(pth))
         count = 0
         while (len(searchstr) > 0) and (count < 5):
            loop = asyncio.get_event_loop()
            results = loop.run_until_complete(request_controller(searchstr))
            print("\nAssigning results to file:")
            for url, result in tqdm(results):
               if type(result) == bytes:
                  entry = (result).decode("utf-8")
               else:
                  entry = result
               file.loc[file["IEM_URLs"] == url, "WRN_TXT"] = entry
            searchstr = np.array(file[(file["WRN_TXT"]==-99800) | (file["WRN_TXT"] == -99900)]["IEM_URLs"])
            count += 1
         # datecolumns = [i for i in file.columns if type(file[i].iloc[0])==str and re.search("^\d{4}[0-1][0-9][0-3][0-9][0-2][0-9][0-5][0-9]$", file[i].iloc[0])]   
         # print("Reformatting date columns:")
         # for c in tqdm(datecolumns):
         #    file[c] = [i[:-4] + '-' + i[-4:] for i in file[c].values]
         
         # file.to_file("{}_withText.shp".format(pth))
         # file["UNIX_ISS"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["ISSUED"]]
         # file["UNIX_EXP"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["EXPIRED"]]
         # file["DURATION_MINUTES"] = [(e-i)/60.0 for i, e in zip(file["UNIX_ISS"], file["UNIX_EXP"])]
         # file["UNIX_INIT_ISS"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["INIT_ISS"]]
         # file["UNIX_INIT_EXP"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file["INIT_EXP"]]
         # file["DURATION_INIT_MINUTES"] = [(e-i)/60.0 for i, e in zip(file["UNIX_INIT_ISS"], file["UNIX_INIT_EXP"])]
         
         # file.sort_values(['UNIX_ISS', 'UNIX_EXP'], ascending=[1, 1], inplace=True, ignore_index=True)
         # if "PROD_ID" in file.columns:
         #    file = file[['index', 'WFO', 'ISSUED', 'EXPIRED', 'INIT_ISS', 'INIT_EXP', 'UNIX_ISS', 'UNIX_EXP', 'DURATION_MINUTES', 'UNIX_INIT_ISS', 'UNIX_INIT_EXP', 'DURATION_INIT_MINUTES', 'PHENOM', 'GTYPE', 'SIG', 'ETN', 'STATUS', 'NWS_UGC', 'AREA_KM2', 'UPDATED', 'EMERGENC', 'POLY_BEG', 'POLY_END', 'WINDTAG', 'HAILTAG', 'TORNTAG', 'DAMAGTAG', 'geometry', 'PROD_ID', 'URLs', 'WRN_TXT']]
         # else:
         #    file = file[['index', 'WFO', 'ISSUED', 'EXPIRED', 'INIT_ISS', 'INIT_EXP', 'UNIX_ISS', 'UNIX_EXP', 'DURATION_MINUTES', 'UNIX_INIT_ISS', 'UNIX_INIT_EXP', 'DURATION_INIT_MINUTES', 'PHENOM', 'GTYPE', 'SIG', 'ETN', 'STATUS', 'NWS_UGC', 'AREA_KM2', 'UPDATED', 'EMERGENC', 'POLY_BEG', 'POLY_END', 'WINDTAG', 'HAILTAG', 'TORNTAG', 'DAMAGTAG', 'geometry', 'URLs', 'WRN_TXT']]
         print("\nWriting files: {}".format(pth))
         # Write out file to shp
         file = file.drop(columns=["IEM_URLs"])
         file.to_csv("{}_partial2.csv".format(pth[:-4]), index = False, na_rep=-99900)
      except Exception as e:
         print("Something went wrong with {}.\nSkipping.".format(pth))
         traceback.print_exc()
         print("{}".format(e))
   
   return 0

async def request_controller(urls):
   connector = aiohttp.TCPConnector(force_close=True)
   async with aiohttp.ClientSession(connector=connector) as session:
      tasks = [asyncio.ensure_future(request_worker(session, url)) for url in urls]
      print("Downloading data:")
      results = [await f
                 for f in tqdm(asyncio.as_completed(tasks), total=len(tasks))]
      #results = await gather(*tasks)
   return results

async def request_worker(session, url):
   try:
      async with session.get(url) as response:
         #return await response.read()
         if response.status != 200:
            textdata = -99900
         else:
            textdata =  await response.read()
         
         return (url, textdata)
      
   except asyncio.TimeoutError:
        return (url, -99800)
   except:
      return (url, -99900)

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_storm_reports_csv> <path_to_radar_csv> <output_directory>")
   parser.add_argument("warningsFolder",        type=str, nargs=1, help="Folder to warning shapefiles")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.warningsFolder[0]):
      print("***warningsFolder DOES NOT EXIST*** Exiting.....")
      exit()
      
   main(args.warningsFolder[0])#, args.outputDir[0])