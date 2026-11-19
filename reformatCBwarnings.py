#############################################################################
#
# Downloads warning text from warning shapefiles.
#
# Example command: python downloadWarningText.py /path/to/warning/folder
#
# Author:    Thea Sandmael - 20220815
# Last edit: Thea Sandmael - 20250310
#
#############################################################################

import argparse, glob, time, traceback, requests
import geopandas as gpd
import pandas as pd
import numpy as np
from calendar import timegm
from datetime import datetime
from os import path
from sys import argv
from tqdm import tqdm
from shapely.geometry import Polygon

def main(warningsFolder, cfile):
   paths  = sorted(glob.glob(warningsFolder + "/*/*warnings.csv", recursive=True))
   paths = [x for x in paths if not "old_data" in x and not '-' in x]
   if path.exists(cfile):
      try:                                                                       
         cwash = gpd.read_file(cfile)
      except OSError as err:
         print("Error reading CWA shapefile {}:\n{}\nExiting.".format(cfile, err))
         exit()
      
      #f.to_csv("/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings.csv".format(y, y), index = False, na_rep=-99900)

   print("Reading warning files:")
   for p in tqdm(paths):
      try:
         file = pd.read_csv(p, encoding="utf8", na_values=[-99900, "-99900"])
         if ("".join(file.columns) != ["ID,PRODUCT,PHENOMENA,WFO,ETN,ACTION,BEGIN_TIME,END_TIME,BEGIN_UNIX,END_UNIX,DURATION,URL,POLYGON"]) and ("".join(file.columns) != ["ID,PRODUCT,PHENOMENA,WFO,ETN,ACTION,BEGIN_TIME,END_TIME,BEGIN_UNIX,END_UNIX,DURATION,URL,WRN_TXT,POLYGON"]):
            file.rename(columns={'Warning Type': 'PRODUCT', 
                                 'BEGIN TIME': 'BEGIN_TIME',
                                 "Issuance Date/Time (UTC)" : "BEGIN_TIME", 
                                 'END TIME': 'END_TIME', 
                                 'Expiration Date/Time (UTC)': 'END_TIME', 
                                 'Warning Url': 'URL',
                                 'Warning Polygon': 'POLYGON',
                                 'SOURCE FILE' : 'URL',
                                 'SOURCE_FILE' : 'URL'}, inplace=True)
            if "PHENOMENA" not in file.columns:
               file["PHENOMENA"] = [p[:2] if p == "SVR" or p == "TOR" else "MA" for p in file["PRODUCT"]]
            timecols = ['BEGIN_TIME', 'END_TIME']
            for c in timecols:
               try:
                  file[c] = [datetime.strptime(t, '%m/%d/%y %H:%M').strftime('%Y%m%d-%H%M') if '-' not in t else t for t in file[c]]
               except:
                  file[c] = [datetime.strptime(t, '%m/%d/%Y %H:%M').strftime('%Y%m%d-%H%M') if '-' not in t else t for t in file[c]]
               ncol = c[:-5] + "_UNIX"
               file[ncol] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in file[c]]
            file["DURATION"] = [(e-i)/60.0 for i, e in zip(file["BEGIN_UNIX"], file["END_UNIX"])]
            polylists = [p if pd.isnull(p) else p.replace(" ", "").split(',') for p in file["POLYGON"]]
            file["POLYGON"] = [p if pd.isnull(coords) else 
                               ",".join(np.concatenate([(coords[i], coords[i+1]) if '-' in coords[i+1] else (coords[i], '-' + coords[i+1])
                                                        for i in range(0, len(coords), 2)])) for coords in polylists]
            polylists = [p if pd.isnull(p) else p.replace(" ", "").split(',') for p in file["POLYGON"]]
            file["geometry"] = [p if pd.isnull(coords) else Polygon([(round(float(coords[i+1])*0.01,4), round(float(coords[i])*0.01,4)) for i in range(0, len(coords), 2)]) for coords in polylists]
            
            #TODO: Will come back to this later. Need to get the above line working. Need to get the county polys combined into the missing polygons from the "1986-2007_warnings.csv" file.

            if "WRN_TXT" not in file.columns:
               file["WRN_TXT"] = np.nan
            
            file.sort_values(['BEGIN_UNIX', 'END_UNIX'], ascending=[1, 1], inplace=True, ignore_index=True)
            file["YEAR"] = [t[:4] for t in file["BEGIN_TIME"]]
            years = file["YEAR"].unique()
            finalfile = pd.DataFrame()
            for y in years:
               f = file[file["YEAR"] == y]
               #f = f[["ID","PRODUCT","PHENOMENA","WFO","ETN","BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX","DURATION","URL","WRN_TXT","POLYGON"]]
               f["ETN"] = f.groupby("WFO").cumcount() + 1
               f["ID"] = ["{}-{}{}-{}".format(b[:4], w, p, str(e).zfill(3)) 
                                   for b, w, e, p in zip(f["BEGIN_TIME"], f["WFO"], f["ETN"], f["PRODUCT"])]
               finalfile = pd.concat([finalfile, f])
               
            finalfile[""]
            #file["ID"] = ["{}-{}{}-{}".format(b[:4], w, p, str(e).zfill(3)) 
            #              for b, w, e, p in zip(file["BEGIN_TIME"], file["WFO"], file["ETN"], file["PRODUCT"])]
            
            #if "WRN_TXT" not in file.columns:
            #   filenotxt = file[["ID","PRODUCT","PHENOMENA","WFO","ETN","BEGIN_TIME",
            #                  "END_TIME","BEGIN_UNIX","END_UNIX",
            #                  "DURATION","URL","POLYGON"]].copy()
            #   filenotxt.sort_values(['BEGIN_UNIX', 'END_UNIX'], ascending=[1, 1], inplace=True, ignore_index=True)
            #   filenotxt.to_csv("{}.csv".format(p[:p.rfind(".")]), index = False, na_rep=-99900)

         searchstr = np.array(file[file["WRN_TXT"].isna()]["URL"])
         print("Downloading warning text for {}".format(p))
         for url in tqdm(searchstr):
            response = requests.get(url)
            if response.status_code == 200:
                # Get the text content of the response
                textdata = response.text
                file.loc[file["URL"] == url, "WRN_TXT"] = textdata
            else:
                print(f"Failed to retrieve data. Status code: {response.status_code}")
         #count = 0
         #while (len(searchstr) > 0) and (count < 10):
         #   loop = asyncio.get_event_loop()
         #   results = loop.run_until_complete(request_controller(searchstr))
         #   print("\nAssigning results to file:")
         #   for url, result in tqdm(results):
         #      if type(result) == bytes:
         #         entry = (result).decode("utf-8")
         #      else:
         #         entry = result
         #      file.loc[file["SOURCE_FILE"] == url, "WRN_TXT"] = entry
         #  searchstr = np.array(file[(file["WRN_TXT"]==-99800) | (file["WRN_TXT"] == -99900)]["SOURCE_FILE"])
         #   count += 1
         #if "WARNED AREA COUNT" in file.columns: file.drop(labels=["WARNED AREA COUNT"], axis=1, inplace=True)        
         #file.to_file("{}_withText.shp".format(p))
         file = file[["ID","PRODUCT","PHENOMENA","WFO","ETN","BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX","DURATION","URL","WRN_TXT","POLYGON"]]#,"AREAKM2","CENTER","RADAR","DUALPOL","geometry"]]
         file.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
         # Write out file to shp
         if "withText.csv" in p:
            print("\nWriting files: {}.csv".format(p[:p.rfind(".")]))
            f.to_csv("/Users/thea.sandmael/data/NWS_warnings/{}/{}_warnings.csv".format(y, y), index = False, na_rep=-99900)
         else:
            print("\nWriting files: {}_withText.csv".format(p[:p.rfind(".")]))
            file.to_csv("{}_withText.csv".format(p[:p.rfind(".")]), index = False, na_rep=-99900)

      except Exception as e:
         print("Something went wrong with {}.\n.".format(p))
         traceback.print_exc()
         print("{}".format(e))
         print("Writing out progress.")
         file = file[["ID","PRODUCT","PHENOMENA","WFO","ETN","BEGIN_TIME",
                      "END_TIME","BEGIN_UNIX","END_UNIX",
                      "DURATION","URL","WRN_TXT","POLYGON"]]
         file.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
         # Write out file to shp
         if "withText_partial.csv" in p:
            print("\nWriting files: {}.csv".format(p[:p.rfind(".")]))
            file.to_csv("{}.csv".format(p[:p.rfind(".")]), index = False, na_rep=-99900)
         else:
            print("\nWriting files: {}_withText_partial.csv".format(p[:p.rfind(".")]))
            file.to_csv("{}_withText_partial.csv".format(p[:p.rfind(".")]), index = False, na_rep=-99900)
   return 0

#async def request_controller(urls):
#   connector = aiohttp.TCPConnector(force_close=True)
#   async with aiohttp.ClientSession(connector=connector) as session:
#      tasks = [asyncio.ensure_future(request_worker(session, url)) for url in urls]
#      print("Downloading data:")
#      results = [await f
#                 for f in tqdm(asyncio.as_completed(tasks), total=len(tasks))]
#      #results = await gather(*tasks)
#   return results
#
#async def request_worker(session, url):
#   try:
#      async with session.get(url) as response:
#         #return await response.read()
#         if response.status != 200:
#            textdata = -99900
#         else:
#            textdata =  await response.read()
#         
#         return (url, textdata)
#      
#   except asyncio.TimeoutError:
#        return (url, -99800)
#   except:
#      return (url, -99900)

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Cleans warning csvs and adds county-based polygons.\
   \n Usage: {} <path_to_warning_folder>")
   parser.add_argument("warningsFolder", type=str, nargs=1, help="Path to warning csvs.")
   parser.add_argument("countyFile", type=str, nargs=1, help="Path to county shapefile.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.warningsFolder[0]):
      print("Input folder {} does not exist.\nExiting.".format(args.warningsFolder[0]))
      exit()
      
   main(args.warningsFolder[0], args.countyFile[0])