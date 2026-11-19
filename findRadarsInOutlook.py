#############################################################################
#
# Finds radars in a geojson SPC outlook.
#
# Example command: python findRadarsInOutlook.py /folder/confFile.conf /folder/radarFile.csv  
#
# Author:    Thea Sandmael - 20200414
# Last edit: Thea Sandmael - 20250212
#
#############################################################################
import argparse, datetime, json, sys, time, urllib.request
import pandas as pd
from os import path
from shapely.geometry import Point, shape
from sys import argv

def main(confFile, radarFile, buffer = 0, processDate = '', log = False, maxNumRadars = 10, noWait = False,
         outlookType = "https://www.spc.noaa.gov/products/outlook/day1otlk_cat.nolyr.geojson",
         latName = '', lonName = '', radarCol = '', waitTime = 5,
         waitMin = 60, waitTimeout = 45):
   # Open a logfile and store the script output
   if log:
      logfile = open("log_radarConfigFromSPCOutlook.txt","w")
      sys.stdout = logfile
   currentTime = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")

   print("************************************************************\n"
         "Start time: {} UTC\n".format(currentTime) + \
         "------------------------------------------------------------\n")

   if not processDate:
      processDate = currentTime[:8]

   # Read conf file
   with open(confFile, 'r') as config:
      lines = config.readlines()
   content = "".join(lines)

   timeWaited = 0

   while timeWaited <= waitTimeout:
      if timeWaited > 0:
         print("-----\nWaited {} minutes. Trying again.".format(timeWaited))

      # Get outlook from the SPC
      outlook = urllib.request.urlopen(urllib.request.Request(outlookType)).read()
      outlookDict = json.loads(outlook.decode("utf-8"))

      # Check if there are thunderstorms in the forecast
      if len(outlookDict["features"]) == 0:
         print("Empty outlook. Will try again until {} min timeout is over.".format(waitTimeout))
         continue

      try:
         issueMessage = "# Latest SPC issue date: {}\n".format(outlookDict["features"][0]["properties"]["ISSUE"])
      except KeyError as err:
         print("Unable to find timestamp from key {} in geojson.".format(err))

         timeWaited += waitTime

         time.sleep(waitTime*60)

         continue
      
      print("Current SPC issue date: {}".format(outlookDict["features"][0]["properties"]["ISSUE"]))

      # Check if conf file has comment with issue date and make sure the outlook 
      # has been updated
      if (issueMessage in content):
         if noWait:
            print("No new outlook. Exiting.")
            break

         print("Issue time found in .conf file. No new outlook yet. Will try again in {} minutes.".format(waitTime))

         timeWaited += waitTime

         time.sleep(waitTime*60)
      elif (abs(datetime.datetime.strptime(outlookDict["features"][0]["properties"]["ISSUE"], "%Y%m%d%H%M")
           - datetime.datetime.now(datetime.timezone.utc)) > datetime.timedelta(minutes = waitMin)) \
            and (not noWait):

         print("Current SPC issue time is more than {} min away from current UTC time ({})".format(waitMin, datetime.datetime.now(datetime.timezone.utc)))

         print("Diff = {}".format(abs(datetime.datetime.strptime(outlookDict["features"][0]["properties"]["ISSUE"], "%Y%m%d%H%M") - datetime.datetime.now(datetime.timezone.utc))))

         print("Timedelta = {}".format(datetime.timedelta(minutes = waitMin)))

         print("No new outlook yet. Will try again in {} minutes.".format(waitTime))

         timeWaited += waitTime

         time.sleep(waitTime*60)

      else:
         print(issueMessage)

         # Find way to comment in full radar list
         radarList, fullRadarList = makeRadarList(radarFile, latName, lonName, radarCol, outlookDict, maxNumRadars, buffer, processDate)

         # Manual override of radar list
         #radarList = [ \
         #             'KTLX', 'KFDR', 'KVNX', 'KINX', 'KICT', 'KDDC', 'KSRX', 'KSGF', 'KLZK', 'KDYX' \
         #            ]

         print("Final radar list:")
         # Make radar list into string
         radarString = "group " + ", ".join(radarList) + "\n"

         print(radarString)

         # Find line with radar group in .conf file
         try:
            radarIndex = [idx for idx, s in enumerate(lines) if s[:7] == "group K"][0]
         except IndexError as err:
            print("Group line with radars not found in .conf file.\n"
                  "Try examining the file to determine the error.")
            sys.exit(1)

         lines[radarIndex] = radarString

         # Find line with issue date in .conf file
         try:
            SPCIndex = [idx for idx, s in enumerate(lines) if "# Latest SPC issue date:" in s][0]

            lines[SPCIndex] = issueMessage
         except IndexError as err:
            print("SPC issue message not found. Appending to end of file.")

            lines.append(issueMessage)

         if fullRadarList:
            fullRadarStr = "# Full radar list: "

            for risk, radars in zip(outlookDict["features"][::-1], fullRadarList):
               fullRadarStr += "*** {}: {} ".format(risk["properties"]["LABEL"], ", ".join(radars))
            fullRadarStr += "\n"

            try:
               fullIndex = [idx for idx, s in enumerate(lines) if "# Full radar list" in s][0]

               lines[fullIndex] = fullRadarStr
            except IndexError as err:
               print("Full radar list not found. Appending to end of file.")

               lines.append(fullRadarStr)

         # Write/replace line with new radars and outlook day
         with open(confFile, 'w') as file:
            file.writelines(lines)

         break

   if timeWaited > waitTimeout:
      print("Unable to find new outlook. Keeping old radar group.")
      sys.exit(1)

   print("------------------------------------------------------------\n"
         "End time: {} UTC\n".format(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")) + \
         "************************************************************\n\n")

   if log:
      logfile.close()

   return
   
def readRadarCSV(radarFile, latName, lonName, radarCol, processDate):
   try:
      rdf = pd.read_csv(radarFile, encoding = "ISO-8859-1", na_values=[-99900,"-99900"])
   except OSError as err:
      print("Unable to read {}.".format(radarFile,err))
      sys.exit(1)
   if 'NETWORK' in rdf.columns:
      rdf = rdf.query('NETWORK == "NEXRAD"')
   if 'LAST_DATE' in rdf.columns and 'FIRST_DATE' in rdf.columns:
      rdf.fillna({"LAST_DATE" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
      rdf = rdf[(rdf["FIRST_DATE"] <= int(processDate)) & (rdf["LAST_DATE"] >= int(processDate))]
   if (latName != '') and (latName in rdf):
      lats = rdf[latName]
   elif "lat" in rdf:
      lats = rdf["lat"]
   elif "LAT" in rdf:
      lats = rdf["LAT"]
   elif "latitude" in rdf:
      lats = rdf["latitude"]
   elif "LATITUDE" in rdf:
      lats = rdf["LATITUDE"]
   elif "lats" in rdf:
      lats = rdf["lats"]
   elif "LATS" in rdf:
      lats = rdf["LATS"]
   elif "latitudes" in rdf:
      lats = rdf["latitudes"]
   elif "LATITUDES" in rdf:
      lats = rdf["LATITUDES"]
   else:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (lonName != '') and (lonName in rdf):
      lons = rdf[lonName]
   elif "lon" in rdf:
      lons = rdf["lon"]
   elif "LON" in rdf:
      lons = rdf["LON"]
   elif "longitude" in rdf:
      lons = rdf["longitude"]
   elif "LONGITUDE" in rdf:
      lons = rdf["LONGITUDE"]
   elif "lons" in rdf:
      lons = rdf["lons"]
   elif "LATS" in rdf:
      lons = rdf["LATS"]
   elif "longitudes" in rdf:
      lons = rdf["longitudes"]
   elif "LONGITUDES" in rdf:
      lons = rdf["LONGITUDES"]
   else:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (radarCol != '') and (radarCol in rdf):
      rads = rdf[radarCol]
   elif "rda_id" in rdf:
      rads = rdf["rda_id"]
   elif "ICAO" in rdf:
      rads = rdf["ICAO"]
   else:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   return lats, lons, rads

def makeRadarList(radarFile, latName, lonName, radarCol, outlookDict, maxNumRadars, buffer, processDate):
   lats, lons, radars = readRadarCSV(radarFile, latName, lonName, radarCol, processDate)
   print("Finding radars in outlook:")
   radarsInOutlook = [[rad for lat, lon, rad in zip(lats, lons, radars)
                       if Point(lon, lat).within(shape(json.loads(str(outlookDict["features"][i]["geometry"]).replace("'","\""))))]
                       for i in range(len(outlookDict["features"]))]
   radarsInOutlook = radarsInOutlook[::-1]
   print(radarsInOutlook)
   radarsInOutlookFlat = [item for sublist in radarsInOutlook for item in sublist]
   if (buffer == 0):
      if (len(radarsInOutlookFlat) > maxNumRadars):
         finalRadarList = radarsInOutlookFlat[:maxNumRadars]
      else: finalRadarList = radarsInOutlookFlat
   else:
      if (len(radarsInOutlook[0]) >= maxNumRadars):
         finalRadarList = radarsInOutlookFlat[:maxNumRadars]
      else:
         radarsInOutlookB = [[rad for lat, lon, rad in zip(lats, lons, radars)
                            if Point(lon, lat).within(shape(json.loads(str(outlookDict["features"][i]["geometry"]).replace("'","\""))).buffer(buffer))]
                            for i in range(len(outlookDict["features"]))]
         radarsInOutlookB = radarsInOutlookB[::-1]
         print("Finding radars in outlook (buffered):")
         print(radarsInOutlookB)
         if len(radarsInOutlookB) > 0 and len(radarsInOutlook) > 0 and len(radarsInOutlookB[0]) > maxNumRadars:
            addedRadars = [x for x in radarsInOutlookB[0] if x not in radarsInOutlook[0]]
            newOrderRadars = radarsInOutlook[0] + addedRadars
            radarsInOutlookB[0] = newOrderRadars
         radarsInOutlookFlat = [item for sublist in radarsInOutlookB for item in sublist]
         i = 0
         finalRadarList = []
         while(len(finalRadarList) < maxNumRadars):
            if radarsInOutlookFlat[i] not in finalRadarList:
               finalRadarList.append(radarsInOutlookFlat[i])
            i += 1
   if len(radarsInOutlookFlat) > maxNumRadars:
      fullRadarList = radarsInOutlook
   else:
      fullRadarList = []
   return finalRadarList, fullRadarList

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Finds radars in a geojson SPC outlook.")
   parser.add_argument("-b", metavar = "buffer", type = float, nargs = '?',
                       default = 0, help = "Size of buffer around risk area to "
                       "prioritize radars near higher risks.")
   parser.add_argument("-d", metavar = "processDate", type = str, nargs = '?',
                       default = '',
                       help = "Date of data processing. Assumes current date if none is provided.")
   parser.add_argument("-l", metavar = "log", type = bool, nargs = '?',
                       default = False, help = "Maximum number of radars listed. "
                       "If this number of radars is exceeded, the script will "
                       "look in the higher risk areas first.")
   parser.add_argument("-m", metavar = "maxNumRadars", type = int, nargs = '?',
                       default = 10, help = "Maximum number of radars listed. "
                       "If this number of radars is exceeded, the script will "
                       "look in the higher risk areas first.")
   parser.add_argument("-n", metavar = "noWait", type = bool, nargs = '?',
                       default = False, help = "Will not wait for new outlook.")
   parser.add_argument("-o", metavar = "outlookType", type = str, nargs = '?',
                       default = "https://www.spc.noaa.gov/products/outlook/day1otlk_cat.nolyr.geojson",
                       help = "URL for SPC Outlook as geojson.")
   parser.add_argument("--lt", metavar = "latName", type = str, nargs = '?',
                       default = '', help = "Specify latitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lat, lats, latitude, latitudes.")
   parser.add_argument("--ln", metavar = "lonName", type = str, nargs = '?',
                       default = '', help = "Specify longitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lon, lons, longitude, longitudes.")
   parser.add_argument("-r", metavar = "radarCol", type = str, nargs = '?',
                       default = '', help = "Specify radar column name for list "
                       "of radars if the column name is not one of the following: "
                       "rda_id, ICAO.")
   parser.add_argument("-w", metavar = "waitTime", type = int, nargs = '?',
                       default = 5, help = "Time increment (in minutes) to wait "
                       "to look for new outlook.")
   parser.add_argument("--wt", metavar = "waitTimeout", type = int, nargs = '?',
                       default = 45, help = "Time to wait (in minutes) until "
                       "exiting if no new outlook is found.")
   parser.add_argument("--wm", metavar = "waitMin", type = int, nargs = '?',
                       default = 60, help = "Time difference (in minutes) accepted "
                       "between current time (UTC) and issued time from outlook.")
   parser.add_argument("confFile",  type=str, nargs=1, help="Path to w2alg.conf file.")
   parser.add_argument("radarFile", type=str, nargs=1, help="Path to radar info csv.")
   args = parser.parse_args(argv[1:])

   # Check if required input paths are valid
   if not path.exists(args.confFile[0]):
      print("w2alg.conf file not found. Exiting.")
      sys.exit(1)
   if not path.exists(args.radarFile[0]):
      print("Radar file does not exist. Exiting.")
      sys.exit(1)

   main(args.confFile[0], args.radarFile[0], buffer = args.b, processDate = args.d,
        log = args.l, maxNumRadars = args.m, noWait = args.n, outlookType = args.o,
        latName = args.lt, lonName = args.ln, radarCol = args.r, waitTime = args.w,
        waitMin = args.wm, waitTimeout = args.wt)
   