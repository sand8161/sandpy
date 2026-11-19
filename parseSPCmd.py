#############################################################################
#
# Description: Make SPC MD HTMLs into csvs and shapefiles.
#
# Example command: python parseSPCmd.py 2024 data/SPC_mds data/SPC_mds
#
# Author:    Thea Sandmael - 20250505
# Last edit: Thea Sandmael - 20260901
#
#############################################################################

import argparse, pytz, re, time
import geopandas as gpd
import pandas as pd
from calendar import timegm
from datetime import datetime, timedelta
from os import listdir, makedirs, path
from pyproj import Geod
from shapely import Polygon
from sys import argv
from tqdm import tqdm

def main(year, indir, outdir):
   timezone_pytz = {
    "UTC": "UTC",
    "GMT": "Etc/GMT",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "CSC": "America/Chicago",  # Assuming typo for CST/CDC
    "MST": "America/Denver",
    "MDT": "America/Denver",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "AKST": "America/Anchorage",
    "AKDT": "America/Anchorage",
    "HST": "Pacific/Honolulu",
    "SST": "Pacific/Pago_Pago",       # Samoa Standard Time (American Samoa)
    "CHST": "Pacific/Guam",           # Chamorro Standard Time (Guam, CNMI)
    "GST": "Pacific/Guam",            # Assuming you meant "Guam Standard Time"
    "AST": "America/Puerto_Rico",         # Atlantic Standard Time (Eastern Canada)
    "ADT": "America/Halifax",         # Atlantic Daylight Time
    "UNK": "UTC"                      # Fallback/Unknown
   }

   files = listdir("{}/{}".format(indir, year))
   files = ["{}/{}/{}".format(indir, year, file) for file in files if "html" in file]
   files.sort()

   spcURL = "https://www.spc.noaa.gov/products/md/{}".format(year)
   watchURL = "https://www.spc.noaa.gov/products/watch/{}".format(year)

   replaceaa = lambda s: re.sub(r'(?<=area)(.*)', 
                              lambda m: re.sub(r'(?<!\n)\n(?!\n)', ' ', m.group(1)), 
                              s, flags=re.IGNORECASE | re.DOTALL)
   geod = Geod(ellps='WGS84')

   df = pd.DataFrame()
   for mdHTML in tqdm(files):
      with open(mdHTML, "r") as file:
         htmltxt = file.read()
      
      id = year + "-MD" + mdHTML[mdHTML.rfind('.')-4:mdHTML.rfind('.')]
      if not re.search("\n</pre>", htmltxt):
         htmltxt = htmltxt.replace("   NNNN", '')
         if not re.search("\n</pre>", htmltxt):
            htmltxt = htmltxt.replace("</pre>", "\n</pre>")
      if not re.search("<pre>", htmltxt):
         htmltxt = htmltxt.replace("<pre>", "\n<pre>")
         if not re.search("<pre>", htmltxt):
            print("No <pre> tag found for {}.\n{}".format(mdHTML, htmltxt))
            continue
      description = htmltxt[re.search("<pre>",htmltxt.lower()).end():re.search("\n</pre>", htmltxt.lower()).start()]
      description = description.replace("<a href=\"","<a target=\"_blank\" href=\"https://www.spc.noaa.gov/")
      if "lat...lon" in description.lower():
         latlons = re.search("lat\.\.\.lon\s*((?:\d{8}\s+)+)", description.lower()).group(1)
         numbers = re.findall("(\d{8})", latlons)
         latlons = [[-float(x[4:])*0.01, float(x[:4])*0.01] if float(x[4:6]) > 50 else [-(float(x[4:])*0.01+100), float(x[:4])*0.01] for x in numbers]
      elif "attn...wfo..." in description.lower():
         latlons = description[re.search("attn\.\.\.wfo\.\.\.", description.lower()).end():]
         numbers = re.findall("(\d{8})", latlons)
         latlons = [[-float(x[4:])*0.01, float(x[:4])*0.01] if float(x[4:6]) > 50 else [-(float(x[4:])*0.01+100), float(x[:4])*0.01] for x in numbers]
      elif re.search("(\d{2})\/(\d{2})\/(\d{4})", description.lower()):
         latlons = description[re.search("(\d{2})\/(\d{2})\/(\d{4})", description.lower()).end():]
         numbers = re.findall("(\d{8})", latlons)
         if numbers:
            latlons = [[-float(x[4:])*0.01, float(x[:4])*0.01] if float(x[4:6]) > 50 else [-(float(x[4:])*0.01+100), float(x[:4])*0.01] for x in numbers]
         else:
            latlons = "-99900"
      else:
         latlons = "-99900"

      mmddyyyy = re.search("\d{3,4}\s(?:am|pm)\s[a-z]{3}\s[a-z]{3}\s[a-z]{3}\s\d{1,2}\s\d{4}", description.lower(), re.DOTALL)
      if mmddyyyy:
         mmddyyyystr = mmddyyyy.group(0).upper()
         mmddyyyysplit = mmddyyyystr.split()
         issuedstr = "{} {} {} {} {}".format(mmddyyyysplit[0], mmddyyyysplit[1], mmddyyyysplit[-3], mmddyyyysplit[-2], mmddyyyysplit[-1])
         dt = datetime.strptime(issuedstr, "%I%M %p %b %d %Y")
         localtz = pytz.timezone(timezone_pytz[mmddyyyysplit[2]])
         dt = localtz.localize(dt)
         utcdt = dt.astimezone(pytz.utc)
         byear  = str(utcdt.year)
         bmonth = str(utcdt.month).zfill(2)
         bday   = str(utcdt.day).zfill(2)
      else:
         mmddyyyy = re.search("(\d{2})\/(\d{2})\/(\d{4})", description.lower(), re.DOTALL)
         if mmddyyyy:
            if len(mmddyyyy.groups()) == 3:
               bmonth, bday, byear = mmddyyyy.groups()
            else:
               print("Regular date format not found for {} (mmddyyyy).".format(mdHTML))
               exit()
         else:
            mmddyy = re.search("(\d{2})\/(\d{2})\/(\d{2})\s+", description.lower(), re.DOTALL)
            if mmddyy:
               if len(mmddyy.groups()) == 3:
                  bmonth, bday, byear = mmddyy.groups()
                  byear = "20" + byear
               else:
                  print("Regular date format not found for {} (mmddyy).".format(mdHTML))
                  exit()
      ddhhmm = re.search("valid\s+(\d{2})(\d{2})(\d{2})z\s+.\s+(\d{2})(\d{2})(\d{2})z", description.lower(), re.DOTALL)
      if ddhhmm:
         bday, bhour, bminute, eday, ehour, eminute = ddhhmm.groups()
      else:
         print("Regular date format not found for {}.".format(mdHTML))
         continue
         #date = re.search("valid\s+(\d{2})(\d{2})(\d{2})z.*?(\d{2})\/(\d{2})\/(\d{4})", description.lower(), re.DOTALL)

      begin = byear + bmonth + bday + '-' + bhour + bminute
      if bday == eday:
         expire = byear + bmonth + bday + '-' + ehour + eminute
      else:
         dtend = datetime.strptime(byear + bmonth + bday, "%Y%m%d")
         dtend = dtend + timedelta(days=1)
         expire = dtend.strftime('%Y%m%d-') + ehour + eminute

      url = spcURL + '/' + mdHTML[mdHTML.rfind('.')-6:]
      img = re.search('<img\s+src="(mcd\d+\.(?:gif|png))"\s+alt="MD \d+ graphic"', htmltxt)
      if img:
         img = "{}/{}".format(spcURL, img.group(1))
      else:
         img = "-99900"

      if re.search("concerning\.\.\.", description.lower()):
         descafterconcern = description[re.search("concerning\.\.\.", description.lower()).end():]
         typ = descafterconcern[:re.search("valid", description.lower()).start()]
      else:
         typ = "-99900"
    
      if re.search("probability of watch issuance\.\.\.(\d+) percent", description.lower()):
         prob = re.search("probability of watch issuance\.\.\.(\d+) percent", description.lower()).group(1)
      elif "watch" in typ.lower() and not "/watch/" in description:
         prob = "Unlikely" if "unlikely" in typ.lower() else "Likely" if "likely" in typ.lower() else "Possible" if "possible" in typ.lower() else "Needed Soon" if "needed soon" in typ.lower() else "-99900"
      else:
         prob = "-99900"

      typ = "Tornado" if "tornado" in typ.lower() else "Severe Thunderstorm" if "severe" in typ.lower() \
            else "Blizzard" if "blizzard" in typ.lower() else "Heavy Snow" if "heavy snow" in typ.lower() \
            else "Outlook Upgrade" if "outlook upgrade" in typ.lower() else "Freezing Rain" if "freezing rain" in typ.lower() \
            else "Heavy Rain" if "heavy rain" in typ.lower() else "Winter Mixed Precipitation" if "winter mixed precipitation" in typ.lower() \
            else "Snow Squall" if "snow squall" in typ.lower() else "-99900"

      forecaster = re.search("\.\.([A-Za-z/]+)\.\.\s\d{2}/\d{2}/\d{4}", description.lower(), re.DOTALL)
      if forecaster:
         forecaster = forecaster.group(1).title()
      elif re.search("\.\.([A-Za-z/]+)\.\.\s\d{2}/\d{2}/\d{2}", description.lower(), re.DOTALL):
         forecaster = re.search("\.\.([A-Za-z/]+)\.\.\s\d{2}/\d{2}/\d{2}", description.lower(), re.DOTALL).group(1).title()
      else:
         forecaster = "-99900"
      if "Mc" in forecaster:
         forecaster = forecaster.replace("Mc", "Mc ").title().replace("Mc ","Mc")
      forecaster = re.sub(r'\s+', '', forecaster, re.DOTALL)
      if "ows" in forecaster.lower():
         forecaster = forecaster.upper()
      if "afwa" in forecaster.lower():
         forecaster = forecaster.upper()

      if "attn...wfo..." in description.lower():
         if "lat...lon..." in description.lower():
            temp = description[re.search("attn\.\.\.wfo\.\.\.", description.lower()).end():re.search("lat\.\.\.", description.lower()).start()]
         else:
            temp = description[re.search("attn\.\.\.wfo\.\.\.", description.lower()).end():re.search("\d{8}", description.lower()).start()]
         wfos = ";;".join(re.findall(r'\b[A-Z]{3}\b', temp))
      else:
         wfos = "-99900"
      
      if "/watch/" in description:
         watches = re.findall(r'\/(ww\d{4}\.html)', description.lower())
         watch = ";;".join([watchURL + '/' + w for w in watches])
      else:
         watch = "-99900"

      description = description.replace('\n   ', '\n').strip()
      description = description.replace('\n            ', ' ')
      description = re.sub(r'<a[^>]*>(.*?)</a>', r'\1', description)
      description = replaceaa(description)
      if "summary..." in description.lower() and "discussion..." in description.lower():
         summary = description[re.search("summary\.\.\.", description.lower()).end():re.search("discussion\.\.\.", description.lower()).start()].strip()
      else:
         summary = "-99900"
      
      if latlons != "-99900":
         if id == "2002-MD2060":
            print(latlons)
         try:
            poly = Polygon(latlons)
            area = round(abs(geod.polygon_area_perimeter(poly.exterior.coords.xy[0], poly.exterior.coords.xy[1])[0])*1e-6,3)
         except:
            poly = "-99900"
            area = "-99900"
      else:
         poly = "-99900"
         area = "-99900"
      if "most probable peak" in description.lower():
         peaktor  = re.search("most probable peak tornado intensity\.\.\.(.*?)(?:\s+most|$)", description.lower()).group(1) if re.search("most probable peak tornado intensity\.\.\.(.*?)(?:\s+most|$)", description.lower()) else "-99900"
         peakwind = re.search("most probable peak wind gust\.\.\.(.*?)(?:\s+most|$)", description.lower()).group(1) if re.search("most probable peak wind gust\.\.\.(.*?)(?:\s+most|$)", description.lower()) else "-99900"
         peakhail = re.search("most probable peak hail size.\.\.(.*? in)(?:\n|$)", description.lower()).group(1) if re.search("most probable peak hail size.\.\.(.*? in)(?:\n|$)", description.lower()) else "-99900"

         if peaktor == "-99900" and "most probable peak tornado intensity" in description.lower():
            print("No peak tornado intensity found for {}.".format(mdHTML))
         if peakwind == "-99900" and "most probable peak wind gust" in description.lower():
            print("No peak wind gust found for {}.".format(mdHTML))
         if peakhail == "-99900" and "most probable peak hail size" in description.lower():
            print("No peak hail size found for {}.".format(mdHTML))
      else:
         peaktor  = "-99900"
         peakwind = "-99900"
         peakhail = "-99900"

      #description = re.sub(r'(?<!\n)\n(?!\n)', ' ', description)
      md = {"mdID": id, "type" : typ, "beginTime" : begin, "endTime" : expire,
            "beginUnix" : timegm(time.strptime(begin, "%Y%m%d-%H%M")), "endUnix" : timegm(time.strptime(expire, "%Y%m%d-%H%M")),
            "year" : byear, "month" : bmonth, "day" : bday, "number" : int(id[-4:]), "probability" : prob,
            "peakTornadoIntensity" : peaktor, "peakWindGust" : peakwind, "peakHailSize" : peakhail,
            "summary" : summary, "description" : description, "WFO" : wfos, "forecaster": forecaster,
            "url" : url, "img" : img, "watch": watch, "areakm2" : area, "geometry": poly}
      df = pd.concat([df, pd.DataFrame([md])], ignore_index=True)
   print("Writing out data...")
   df.to_csv(path_or_buf = str("{}/{}/{}_MDs.csv".format(outdir,year,year)), index=False, na_rep=-99900)
   df = df.rename(columns={"probability": "prob", "peakTornadoIntensity" : "peakTor", "peakWindGust" : "peakWind", "peakHailSize" : "peakHail", "description" : "text"})
   df = df[df["geometry"] != "-99900"]
   gdf = gpd.GeoDataFrame(df, geometry="geometry")
   gdf.set_crs(epsg=4326, inplace=True)
   gdf.to_file("{}/{}/{}_MDs.shp".format(outdir,year,year))
   print("Done!")
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Download year of SPC outlooks.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to download data for.")
   parser.add_argument("inputDir",  type=str, nargs=1, help="Input directory where the input files are located.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved.")
   args = parser.parse_args(argv[1:])

   # Check if required input directory path is valid
   if not path.exists(args.inputDir[0]):
      print("Input file {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
      
   main(args.year[0], args.inputDir[0], args.outputDir[0])