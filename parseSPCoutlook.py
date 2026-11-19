#############################################################################
#
# Description: Make SPC watch HTMLs into csvs and shapefiles.
#
# Example command: python parseSPCwatch.py 2024 data/SPC_watches data/SPC_watches
#
# Author:    Thea Sandmael - 20250812
# Last edit: Thea Sandmael - 20250906
#
#############################################################################

import argparse, glob, pytz, re, time
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from calendar import timegm
from datetime import datetime, timedelta
from os import listdir, makedirs, path
from shapely.geometry import MultiPolygon, Polygon, LineString, Point, LinearRing
from shapely.validation import explain_validity
from sys import argv
from tqdm import tqdm
import matplotlib.pyplot as plt

def main(year, indir, outdir, boundaryFile, enablePlotting=False, plotTarget='', debug=False):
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
   files.sort()
   otlkfiles = ["{}/{}/{}".format(indir, year, file) for file in files if "html" in file]
   otlkfiles.sort()
   previousYearFile = glob.glob("{}/{}/*outlooks.csv".format(indir, int(year) - 1))

   if len(previousYearFile) > 1:
      print("Multiple files found for {}. Change folder strucure or the code.".format(previousYearFile))
      exit()
   elif len(previousYearFile) == 1:
      previousYearFile = previousYearFile[0]
      try:
         dfprev = pd.read_csv(previousYearFile, encoding = "utf-8", na_values = ["-99900",-99900], keep_default_na=False, low_memory=False)
      except OSError as err:
         print("Unable to read {}.\n{}".format(previousYearFile, err))
         exit(1)
      df = dfprev[dfprev["beginTime"].str[:4] == year].copy()
   else:
      df  = pd.DataFrame()

   if not path.exists("{}/{}".format(outdir, year)):
      print("Output directory {}/{} does not exist.".format(outdir, year))
      exit()

   boundaries = gpd.read_file(boundaryFile)
   boundaryPoly = boundaries.iloc[0].geometry
   boundaryExt = boundaryPoly.exterior
   plotting = False
   plotTarget = plotTarget.lower().strip()
   spcURL   = "https://www.spc.noaa.gov/products/outlook/archive/{}".format(year)
   spcURLd4 = "https://www.spc.noaa.gov/products/exper/day4-8/archive/{}".format(year)

   replaceasum = lambda s: re.sub(r'(?<=summary)(.*)', 
                              lambda m: re.sub(r'(?<!\n)\n(?!\n)', ' ', m.group(1)), 
                              s, flags = re.IGNORECASE | re.DOTALL)
   types = ["Tornado", "Hail", "Wind", "AnySevere"]
   categories = {"Tornado" : ["0.02", "0.05", "0.10", "0.15", "0.25", "0.30", "0.35", "0.45", "0.60", "SIG"], "Hail" : ["0.05", "0.15", "0.25", "0.30", "0.35", "0.45", "0.60", "SIG"],
                 "Wind" : ["0.05", "0.15", "0.25", "0.30", "0.35", "0.45", "0.45", "0.60", "SIG"], "AnySevere" : ["0.05", "0.15", "0.25", "0.30", "0.35", "0.45", "0.60", "SIG"]}
   categories = [t + '_' + c for t in types for c in categories[t]]
   txtcats = {"TSTM" : 1, "MRGL" : 2, "SLGT" : 3, "ENH" : 4, "MDT" : 5, "HIGH" : 6}
   categories += list(txtcats.keys())
   categories = {key: np.nan for key in categories}
   maxprobs = {t +  "MaxProb" : np.nan for t in types}
   if int(year) < 2007:
      nonprobs = ["0.30", "0.60"]
      nonprobs = ["{}_{}".format(t, n) for n in nonprobs for t in types]
   else:
      nonprobs = ["0.25", "0.35"]
      nonprobs = ["{}_{}".format(t, n) for n in nonprobs for t in types]

   for oHTML in tqdm(otlkfiles):
      if enablePlotting:
         if plotTarget:
            plotting = path.basename(oHTML).lower() == plotTarget
         else:
            plotting = True
      else:
         plotting = False
      if plotting:
         print("Plotting enabled for {}".format(oHTML))
      with open(oHTML, "r") as file:
         htmltxt = file.read()
      if not re.search("\n</pre>", htmltxt, re.IGNORECASE):
         htmltxt = htmltxt.replace("   NNNN", '')
         if not re.search("\n</pre>", htmltxt, re.IGNORECASE):
            htmltxt = htmltxt.replace("</pre>", "\n</pre>")
      if not re.search("<pre>", htmltxt, re.IGNORECASE):
         if "sorry for the inconvenience" in htmltxt.lower():
            continue
         print(htmltxt)
      try:
         otxt = htmltxt[re.search("<pre>", htmltxt, re.IGNORECASE).end():re.search("CLICK TO GET", htmltxt, re.IGNORECASE).start()]
      except:
         otxt = htmltxt[re.search("<pre>", htmltxt, re.IGNORECASE).end():re.search("</pre>", htmltxt, re.IGNORECASE).start()]
      otxt = re.sub(r'<span class=\"highlight\">', '', otxt, flags = re.IGNORECASE | re.DOTALL)
      otxt = re.sub(r'</span>', '', otxt, flags = re.IGNORECASE | re.DOTALL)
      otxt = otxt.strip()
      
      if "day4-8" in oHTML:
         oHTML = oHTML[:oHTML.rfind('.')] + "-1200.html"
      else:
         oHTML = oHTML
      productday = re.search("\d{8}_?\d{,4}", oHTML, flags = re.IGNORECASE | re.DOTALL)
      if productday:
         productday = productday.group(0).replace('_', '-')
      else:
         print("Can't find product type in {}".format(oHTML))
         exit()
      idday = re.search("day(\d{1})-?\d?", oHTML, flags = re.IGNORECASE | re.DOTALL)
      if idday:
         id = productday + '-' + idday.group(0).upper() + "-OTLK"
         typ = idday.group(0).upper()
      else:
         print("Can't find 'Day' in {}".format(oHTML))
         exit()
      productday = re.search("\d{8}_?\d{,4}", oHTML, flags = re.IGNORECASE | re.DOTALL)
      if productday:
         productday = productday.group(0).replace('_', '-')
      else:
         print("Can't find product type in {}".format(oHTML))

      description = otxt.replace('\n       ', ' ')
      description = re.sub(" +", ' ', description).strip()
      description = description.replace('\n ', '\n')
      description = description.replace(' \n', '\n')
      description = re.sub("<a[^>]*>(.*?)</a>", r"\1", description, flags = re.IGNORECASE | re.DOTALL)
      description = replaceasum(description)
      description = description.replace('... ', '...\n')

      fordate = otxt.lower()
      if "midnight" in fordate:
         fordate = fordate.replace("midnight", "1200 am")
      
      if "noon" in fordate:
         fordate = fordate.replace("noon", "1200 pm")

      mmddyyyy = re.search("\d{3,4}\s(?:am|pm)\s[a-z]{3}\s[a-z]{3}\s[a-z]{3}\s\d{1,2}\s\d{4}", fordate.lower(), flags = re.DOTALL)
      if mmddyyyy:
         mmddyyyystr = mmddyyyy.group(0).upper()
         mmddyyyysplit = mmddyyyystr.split()
         issuedstr = "{} {} {} {} {}".format(mmddyyyysplit[0].zfill(4), mmddyyyysplit[1], mmddyyyysplit[-3].zfill(2), mmddyyyysplit[-2].zfill(2), mmddyyyysplit[-1])
         dtissue = datetime.strptime(issuedstr, "%I%M %p %b %d %Y")
         localtz = pytz.timezone(timezone_pytz[mmddyyyysplit[2]])
         dtissue = localtz.localize(dtissue)
         utcdtissue = dtissue.astimezone(pytz.utc)
         issued  = utcdtissue.strftime('%Y%m%d-%H%M')
      else:
         print("Regular date format (mmddyyyy) not found for {}. Find solution.".format(oHTML))
         print(fordate)
         exit()

      ddhhmms = re.search("Valid\s(\d{2})(\d{4})Z\s-\s(\d{2})(\d{4})Z", otxt, flags = re.IGNORECASE | re.DOTALL)
      if ddhhmms:
         bdy, bhhmm, edy, ehhmm = ddhhmms.groups()

         # Day offset from issue date
         validdate = utcdtissue + timedelta(days=int(idday.group(1)) - 1)

         # Set the start time using parsed begin day/hour/minute
         validdate = validdate.replace(day=int(bdy))
         startTime = datetime.strptime(bhhmm, "%H%M").time()
         startdt = datetime.combine(validdate.date(), startTime, tzinfo=utcdtissue.tzinfo)

         # Compute day difference safely
         day_diff = int(edy) - int(bdy)
         if day_diff < 0:
            # Crosses into next month/year
            day_diff += 31  # max possible overestimate; timedelta handles overflow

         # Create expire datetime by adding days, then setting the time
         expiredate = startdt + timedelta(days=day_diff)
         endTime = datetime.strptime(ehhmm, "%H%M").time()
         enddt = datetime.combine(expiredate.date(), endTime, tzinfo=utcdtissue.tzinfo)

         # Format results
         valid = startdt.strftime('%Y%m%d-%H%M')
         expire = enddt.strftime('%Y%m%d-%H%M')
      else:
         print("Regular date format (ddhhmms) not found for {}. Find solution.".format(oHTML))
         print(fordate)
         exit()

      forecaster = re.search("(?:\.\.)?([A-Za-z0-9_/]+)(?:\s?\.\.)?\s\d{2}/\d{2}/\d{4}", description.lower(), re.DOTALL)
      if forecaster:
         forecaster = forecaster.group(1).title()
         if "Mc" in forecaster:
            forecaster = forecaster.replace("Mc", "Mc ").title().replace("Mc ","Mc")
         forecaster = re.sub(r'\s+', '', forecaster, re.DOTALL)
         if "ows" in forecaster.lower():
            forecaster = forecaster.upper()
         if "afwa" in forecaster.lower():
            forecaster = forecaster.upper()
      elif re.search("(?:\.\.)?([A-Za-z0-9_/]+)(?:\s?\.\.)?\s\d{2}/\d{2}/\d{2}", description.lower(), re.DOTALL):
         forecaster = re.search("\.\.([A-Za-z/]+)\s?\.\.\s\d{2}/\d{2}/\d{2}", description.lower(), re.DOTALL).group(1).title()
         if "Mc" in forecaster:
            forecaster = forecaster.replace("Mc", "Mc ").title().replace("Mc ","Mc")
         forecaster = re.sub(r'\s+', '', forecaster, re.DOTALL)
         if "ows" in forecaster.lower():
            forecaster = forecaster.upper()
         if "afwa" in forecaster.lower():
            forecaster = forecaster.upper()
      else:
         print(otxt)
         print("No forecaster found for {}.".format(oHTML))
         #exit()
         forecaster = "-99900"

      if "day4" in typ.lower():
         baseURL = spcURLd4
         relfile = "{}/{}/KWNSPTSD48{}.txt".format(indir, year, oHTML[oHTML.rfind('_'):oHTML.rfind('-')])
      else:
         baseURL = spcURL
         relfile = "{}/{}/KWNSPTSDY{}_{}.txt".format(indir, year, typ[-1], oHTML[oHTML.rfind('/'):][oHTML[oHTML.rfind('/'):].find('_'):oHTML[oHTML.rfind('/'):].rfind('.')].replace('_', ''))

      img = re.findall('<img\ssrc=\"(day\d{1,2}\D\S*\.gif)\"', htmltxt, flags = re.IGNORECASE | re.DOTALL)
      if len(img) > 0:
         img = ["{}/{}".format(baseURL, i) for i in img]
      else:
         print(htmltxt)
         print("Could not find image link(s).")
         exit()
         img = ["-99900"]

      url = baseURL + oHTML[oHTML.rfind('/'):]
      #relfile = "/Users/thea.sandmael/data/SPC_outlooks/2023/KWNSPTSDY2_202307161730.txt"
      if "day4" in typ.lower():
         days = [4, 5, 6, 7, 8]
      else:
         days = [int(typ[-1])]
      outlookAreas = {}
      otlkmaxprobs = {}
      maxRisk = np.nan
      for d in days:
         outlookAreas[d] = categories.copy()
         otlkmaxprobs[d] = maxprobs.copy()
      if not path.exists(relfile):
         relfile = ''

      if relfile:
         # if relfile == "/Users/thea.sandmael/data/SPC_outlooks/2010/KWNSPTSDY1_201005270100.txt": plotting = True
         #plotting = True
         with open(relfile, "r") as file:
            txt = file.read()
         #print(txt)
         if "day4" in typ.lower():
            label = "AnySevere_0.30"
            for day in range(4, 9):
               outlookAreas[day][label] = "No risk"
               otlkmaxprobs[day]["AnySevereMaxProb"] = "No risk"
            if "SEVERE WEATHER OUTLOOK POINTS DAY 4-8" in txt.upper():
               dayBlocks = re.findall(r"(D[4-8])\s+((?:\d{8}[\s\n]+)+)", txt, flags=re.IGNORECASE)
               grouped = {}
               for key, value in dayBlocks:
                  if key not in grouped:
                     grouped[key] = [value]
                  else:
                     grouped[key].append(value)
               info = {key: " 99999999 ".join(values) if len(values) > 1
                           else values[0] for key, values in grouped.items()}
               for dayTag, coordText in info.items():
                  day = int(dayTag[1])
                  otlkmaxprobs[day]["AnySevereMaxProb"] = 30
                  rawCoords = re.findall(r"\d{8}", coordText)
                  try:
                     finalPolys = rawCoordsToPolys(rawCoords, boundaryPoly, boundaryExt, plotting, relfile[relfile.rfind('/')+8:relfile.rfind('.')],debug=debug)
                  except Exception as e:
                     print("An error occurred:", e)
                     print("Error for {} {}\n{}".format(relfile, key, rawCoords))
                  for poly in finalPolys:
                     if isinstance(outlookAreas[day][label], MultiPolygon):
                        outlookAreas[day][label] = MultiPolygon([*outlookAreas[day][label].geoms, poly])
                     elif isinstance(outlookAreas[day][label], Polygon):
                        outlookAreas[day][label] = MultiPolygon([outlookAreas[day][label], poly])
                     else:
                        outlookAreas[day][label] = poly
            else:
               label = "AnySevere_0.15"
               for day in range(4, 9):
                  outlookAreas[day][label] = "No risk"
               splitBlocks = re.split(r"SEVERE WEATHER OUTLOOK POINTS DAY (\d)", txt, flags=re.IGNORECASE | re.DOTALL)
               for i in range(1, len(splitBlocks) - 1, 2):
                  day = int(splitBlocks[i])
                  block = splitBlocks[i + 1]
                  severityGroups = re.findall(r"(0\.\d{2})\s+((?:\d{8}[\s\n]+)+)", block, flags=re.IGNORECASE)
                  grouped = {}
                  for key, value in severityGroups:
                     if key not in grouped:
                        grouped[key] = [value]
                     else:
                        grouped[key].append(value)
                  info = {key: " 99999999 ".join(values) if len(values) > 1
                           else values[0] for key, values in grouped.items()}
                  for level, coordText in info.items():
                     maxprob = otlkmaxprobs[day]["AnySevereMaxProb"]
                     currentprob = int(float(level)*100)
                     if maxprob == "No risk":
                        otlkmaxprobs[day]["AnySevereMaxProb"] = currentprob
                     elif currentprob > maxprob:
                        otlkmaxprobs[day]["AnySevereMaxProb"] = currentprob
                     rawCoords = re.findall(r"\d{8}", coordText)
                     try:
                        finalPolys = rawCoordsToPolys(rawCoords, boundaryPoly, boundaryExt, plotting, relfile[relfile.rfind('/')+8:relfile.rfind('.')], debug=debug)
                     except Exception as e:
                        print("An error occurred:", e)
                        print("Error for {} {}\n{}".format(relfile, "AnySevere_" + level, rawCoords))
                     label = "AnySevere_" + level
                     for poly in finalPolys:
                        if isinstance(outlookAreas[day][label], MultiPolygon):
                           outlookAreas[day][label] = MultiPolygon([*outlookAreas[day][label].geoms, poly])
                        elif isinstance(outlookAreas[day][label], Polygon):
                           outlookAreas[day][label] = MultiPolygon([outlookAreas[day][label], poly])
                        else:
                           outlookAreas[day][label] = poly
         else:
            #print(txt)
            day = int(typ[-1])
            for c in txtcats.keys():
               outlookAreas[day][c] = "No risk"
            maxRisk = "No risk"
            if "any severe" not in txt.lower():
               for l in outlookAreas[day]:
                  if ("Hail" in l or "Tornado" in l or "Wind" in l) and l not in nonprobs:
                     outlookAreas[day][l] = "No risk"
               for mp in otlkmaxprobs[day]:
                  if ("Hail" in mp or "Tornado" in mp or "Wind" in mp) and mp not in nonprobs:
                     otlkmaxprobs[day][mp] = "No risk"
            else:
               for l in outlookAreas[day]:
                  if "AnySevere" in l and l not in nonprobs:
                     outlookAreas[day][l] = "No risk"
               for mp in otlkmaxprobs[day]:
                  if "AnySevere" in mp and mp not in nonprobs:
                     otlkmaxprobs[day][mp] = "No risk"
               if day == 3:
                  outlookAreas[day]["AnySevere_0.60"] = np.nan
                  if int(year) < 2007:
                     outlookAreas[day]["AnySevere_0.45"] = np.nan
                     outlookAreas[day]["AnySevere_0.30"] = np.nan

            # --- Probabilistic ---
            probBlockMatch = re.search(r"PROBABILISTIC OUTLOOK POINTS DAY \d+(.*?)(?:CATEGORICAL OUTLOOK POINTS DAY|\Z)", txt, flags=re.DOTALL | re.IGNORECASE)
            if probBlockMatch:
               probBlock = probBlockMatch.group(1)
               # Match all probability blocks with their headers
               probSections = re.findall(r"\.\.\.\s*(TORNADO|HAIL|WIND|ANY SEVERE)?\s*\.\.\.\s*((?:(?:0\.\d{2}|SIGN)\s+(?:\d{8}[\s\n]+)+)+)", probBlock, flags=re.IGNORECASE)
               for header, block in probSections:
                  category = header.strip().title().replace(" ", "") if header else "AnySevere"
                  otlkmaxprobs[day][category + "MaxProb"] = "No risk"
                  severityGroups = re.findall(r"(0\.\d{2}|SIGN)\s+((?:\d{8}[\s\n]+)+)", block)
                  grouped = {}
                  for key, value in severityGroups:
                     if key not in grouped:
                        grouped[key] = [value]
                     else:
                        grouped[key].append(value)
                  info = {key: " 99999999 ".join(values) if len(values) > 1
                           else values[0] for key, values in grouped.items()}
                  #print(severityGroups)
                  for level, coordText in info.items():
                     if level == "SIGN":
                        level = "SIG"
                     else:
                        maxprob = otlkmaxprobs[day][category + "MaxProb"]
                        currentprob = int(float(level)*100)
                        if maxprob == "No risk":
                           otlkmaxprobs[day][category + "MaxProb"] = currentprob
                        elif currentprob > maxprob:
                           otlkmaxprobs[day][category + "MaxProb"] = currentprob
                     rawCoords = re.findall(r"\d{8}", coordText)
                     if plotting:
                        print(category + "_" + level)
                     try:
                        finalPolys = rawCoordsToPolys(rawCoords, boundaryPoly, boundaryExt, plotting, relfile[relfile.rfind('/')+8:relfile.rfind('.')], debug=debug)
                     except Exception as e:
                        print("An error occurred:", e)
                        print("Error for {} {}\n{}".format(relfile, category + "_" + level, rawCoords))
                     key = category + "_" + level
                     for poly in finalPolys:
                        if isinstance(outlookAreas[day][key], MultiPolygon):
                           outlookAreas[day][key] = MultiPolygon([*outlookAreas[day][key].geoms, poly])
                        elif isinstance(outlookAreas[day][key], Polygon):
                           outlookAreas[day][key] = MultiPolygon([outlookAreas[day][key], poly])
                        else:
                           outlookAreas[day][key] = poly
            # --- Categorical ---
            catMatch = re.search(r"CATEGORICAL OUTLOOK POINTS DAY \d+(.*?)(?:&&|\Z)", txt, flags=re.DOTALL | re.IGNORECASE)
            if catMatch:
               maxCat = 0
               for c in txtcats.keys():
                  outlookAreas[day][c] = "No risk"
               block = catMatch.group(1)
               catGroups = re.findall(r"([A-Z]+)\s+((?:\d{8}[\s\n]+)+)", block)
               #if plotting: print(catGroups)
               grouped = {}
               for key, value in catGroups:
                  if key not in grouped:
                     grouped[key] = [value]
                  else:
                     grouped[key].append(value)
               info = {key: " 99999999 ".join(values) if len(values) > 1
                           else values[0] for key, values in grouped.items()}
               #if plotting: print(info)
               for label, coordText in info.items():
                  if plotting:
                     print(label)
                  #print(coordText)
                  if txtcats[label] > maxCat:
                     maxCat = txtcats[label]
                     maxRisk = label
                  rawCoords = re.findall(r"\d{8}", coordText)
                  try:
                     finalPolys = rawCoordsToPolys(rawCoords, boundaryPoly, boundaryExt, plotting, relfile[relfile.rfind('/')+8:relfile.rfind('.')], debug=debug)
                  except Exception as e:
                     print("An error occurred:", e)
                     print("Error for {} {}\n{}".format(relfile, label, rawCoords))
                  for poly in finalPolys:
                     if isinstance(outlookAreas[day][label], MultiPolygon):
                        #print("Adding to multi")
                        outlookAreas[day][label] = MultiPolygon([*outlookAreas[day][label].geoms, poly])
                     elif isinstance(outlookAreas[day][label], Polygon):
                        #print("Adding to poly")
                        outlookAreas[day][label] = MultiPolygon([outlookAreas[day][label], poly])
                     else:
                        #print("New poly")
                        outlookAreas[day][label] = poly
               for l, p in outlookAreas[day].items():
                  if not pd.isnull(p) and p != "No risk":
                     if not p.is_valid:
                        print("Reason:", explain_validity(p))
                        print("Final polygon not valid for {}".format(l))
                        print("Fix file {}".format(url))
                        repaired = p.buffer(0)
                        outlookAreas[day][l] = repaired
                        print("Is poly valid after buffer0? {}".format(repaired.is_valid))

                        def draw_geom(ax, g, color='black'):
                           if g.geom_type == 'MultiPolygon':
                              print("Polys = {}".format(len(list(g.geoms))))
                              for t in g.geoms:
                                 x, y = t.exterior.xy
                                 ax.plot(x, y, color=color)
                                 for hole in t.interiors:
                                    hx, hy = hole.xy
                                    ax.plot(hx, hy, color=color, linestyle='--', linewidth=1)
                           else:
                              x, y = g.exterior.xy
                              ax.plot(x, y, color=color)
                              for hole in g.interiors:
                                 hx, hy = hole.xy
                                 ax.plot(hx, hy, color=color, linestyle='--', linewidth=1)

                        plt.close()
                        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
                        draw_geom(ax1, p)
                        ax1.set_title("{}\nDay {} - {} (before buffer0)".format(valid, day, l))
                        draw_geom(ax2, repaired)
                        ax2.set_title("{}\nDay {} - {} (after buffer0)".format(valid, day, l))
                        if debug:
                           plt.show()
                        else:
                           plt.show(block=False)
                           plt.pause(0.1)
                           time.sleep(0.5)
               if plotting:
                  print("-------------")
                  print(relfile)
                  for l, p in outlookAreas[day].items():
                     if not pd.isnull(p) and p != "No risk":
                        plt.close()
                        print("Plotting {}".format(l))
                        if p.geom_type == 'MultiPolygon':
                           print("Polys = {}".format(len(list(p.geoms))))
                           for t in p.geoms:
                              x, y = t.exterior.xy
                              plt.plot(x, y, color='black')
                              for hole in t.interiors:
                                 hx, hy = hole.xy
                                 plt.plot(hx, hy, color='black', linestyle='--', linewidth=1)
                        else:
                           x, y = p.exterior.xy
                           plt.plot(x, y, color='black')
                           for hole in p.interiors:
                              hx, hy = hole.xy
                              plt.plot(hx, hy, color='black', linestyle='--', linewidth=1)
                        plt.title("{}\nDay {} - {}".format(valid, day, l))
                        if debug:
                           plt.show()
                        else:
                           plt.show(block=False)
                           plt.pause(0.1)
                           time.sleep(0.5)
                  print("-------------")
                  plt.close()
      else:
         print("PTS not found for {}. Not adding data from txt file.".format(oHTML))
      description = re.sub(r'(?<!\n)\n(?!\n)', ' ', description)
      for day, risks in outlookAreas.items(): 
         if day > 3:
            typ = "DAY{}".format(day)
            validdt = startdt + timedelta(days=(day-4))
            valid = validdt.strftime('%Y%m%d-%H%M')
            expiredt = validdt + timedelta(days=1)
            expire = expiredt.strftime('%Y%m%d-%H%M')
            if len(img) >= 4:
               imgd = img[day-4]
            else:
               imgd = img[0]
         else:
            imgd = img[0]
         bu = timegm(time.strptime(valid, "%Y%m%d-%H%M"))
         eu = timegm(time.strptime(expire, "%Y%m%d-%H%M"))
         otlk = {"outlookID": id, "type" : typ, "issuedTime" : issued, "beginTime" : valid, "endTime" : expire,
               "beginUnix" : bu, "endUnix" : eu,
               "year" : valid[:4], "month" : valid[4:6], "day" : valid[6:8], "description" : description, "forecaster": forecaster,
               "url" : url, "img" : imgd, "MaxRisk" : maxRisk}
         merged = otlkmaxprobs[day] | risks
         otlk.update(merged)
         df = pd.concat([df, pd.DataFrame([otlk])], ignore_index=True)
      outlookAreas.clear()
   print("Writing out data...")
   df = df.sort_values(["issuedTime", "type"])
   df.to_csv(path_or_buf = str("{}/{}/{}_outlooks.csv".format(outdir,year,year)), index=False, na_rep=-99900)
   # df2.to_csv(path_or_buf = str("{}/{}/{}__outlooks.csv".format(outdir,year,year)), index=False, na_rep=-99900)
   # df = df.rename(columns={"prob2+tor": "probtor", "prob1+sigtor" : "probsgtor", "prob10+wind" : "probwind",
   #                         "prob1+sigwind" : "probsgwind", "prob10+hail" : "probhail", "prob1+sighail" : "probsghail",
   #                         "prob6+windhail" : "probwndhl", "maxWindGust" : "maxWind", "maxHailSize" : "maxHail", "description" : "text"})
   # df = df[df["geometry"] != "-99900"]
   # gdf = gpd.GeoDataFrame(df, geometry="geometry")
   # gdf.set_crs(epsg=4326, inplace=True)
   # gdf.to_file("{}/{}/{}_watches.shp".format(outdir,year,year))
   # df2 = df2.rename(columns={"prob2+tor": "probtor", "prob1+sigtor" : "probsgtor", "prob10+wind" : "probwind",
   #                         "prob1+sigwind" : "probsgwind", "prob10+hail" : "probhail", "prob1+sighail" : "probsghail",
   #                         "prob6+windhail" : "probwndhl", "maxWindGust" : "maxWind", "maxHailSize" : "maxHail", "description" : "text"})
   # df2 = df2[df2["geometry"] != "-99900"]
   # gdf2 = gpd.GeoDataFrame(df2, geometry="geometry")
   # gdf2.set_crs(epsg=4326, inplace=True)
   # gdf2.to_file("{}/{}/{}_watches_rnd.shp".format(outdir,year,year))
   # print("Done!")
   return 0

def roundCoords(coords, precision):
    return [(round(x, precision), round(y, precision)) for x, y in coords]

def roundPolygonCoords(polygon, precision=4):
   # Round exterior ring
   exterior = roundCoords(polygon.exterior.coords, precision)
   
   # Round interior rings (holes)
   interiors = [roundCoords(interior.coords, precision) for interior in polygon.interiors]
   
   return Polygon(exterior, interiors)

def cleanGeometry(geom):
   if geom is None or geom.is_empty:
      return geom
   if not geom.is_valid:
      try:
         geom = shapely.make_valid(geom)
      except AttributeError:
         geom = geom.buffer(0)
      if (geom is None or geom.is_empty) and hasattr(geom, "buffer"):
         geom = geom.buffer(0)
   return geom

def toPolygons(geom):
   if geom is None or geom.is_empty:
      return []
   if geom.geom_type == "Polygon":
      return [geom]
   if geom.geom_type == "MultiPolygon":
      return [g for g in geom.geoms if g.geom_type == "Polygon" and not g.is_empty]
   if geom.geom_type == "GeometryCollection":
      out = []
      for g in geom.geoms:
         out.extend(toPolygons(g))
      return out
   return []

def parseCoords(rawCoords):
   return [(round(-0.01*int(c[-4:]), 2), round(0.01*int(c[:4]), 2)) if 0.01*int(c[-4:]) > 60 else
                               (round((-0.01*int(c[-4:]))-100, 2), round(0.01*int(c[:4]), 2)) for c in rawCoords]

def extrapolateLineEnds(line, distance, start, end):
   coords = list(line.coords)
   if coords[0] == coords[1] and len(coords) > 2:
      coords = coords[1:]
   # Extrapolate start
   if start:
      p1 = Point(coords[1])
      p0 = Point(coords[0])
      if p0.distance(p1) == 0:
         print(coords)
         print(p0)
         print(p1)
      dx1 = p0.x - p1.x
      dy1 = p0.y - p1.y
      start_ex = (p0.x + dx1 / p0.distance(p1) * distance,
                  p0.y + dy1 / p0.distance(p1) * distance)
   else:
      start_ex = coords[0]
   # Extrapolate end
   if end:
      pN_1 = Point(coords[-2])
      pN = Point(coords[-1])
      dx2 = pN.x - pN_1.x
      dy2 = pN.y - pN_1.y
      end_ex = (pN.x + dx2 / pN.distance(pN_1) * distance,
                pN.y + dy2 / pN.distance(pN_1) * distance)
   else:
      end_ex = coords[-1]
   # Construct new line with extended ends
   new_coords = [start_ex] + coords[1:-1] + [end_ex]
   return LineString(new_coords)

def lsCrossingBoundary(linestring, poly):
   endpts = [Point(linestring.coords[0]), Point(linestring.coords[-1])]
   stin = endpts[0].within(poly)
   enin = endpts[1].within(poly)
   #if stin or enin: print("Start in poly: {}\nEnd in poly: {}".format(stin, enin))
   while stin or enin:
      linestring = extrapolateLineEnds(linestring, 0.01, stin, enin)
      if not linestring.is_simple:
         poly = closeLine(linestring)
         print("Converting line to polygon.")
         if poly:
            return poly
         else:
            print("Something went wrong with linestring closing.")
            print(linestring)
            return None
      endpts = [Point(linestring.coords[0]), Point(linestring.coords[-1])]
      stin = endpts[0].within(poly)
      enin = endpts[1].within(poly)
      #print("Start in poly: {}\nEnd in poly: {}".format(stin, enin))
   return linestring

def rawCoordsToPolys(rawCoords, poly, ext, plotting, relfile, debug):
   #if len(rawCoords) < 3:
   #   print("Not enough coordinates to create a polygon.\n{}".format(rawCoords))
   #   print(relfile)
   if rawCoords[0] == rawCoords[-1]:
         polycords = Polygon(parseCoords(rawCoords))
         polycords = cleanGeometry(polycords)
         inter = cleanGeometry(shapely.intersection_all([polycords, poly]))
         finalPolys = toPolygons(inter)
   else:
      polys = []
      subpolys = []
      lines = []
      if "99999999" not in rawCoords:
         lp = lsCrossingBoundary(LineString(parseCoords(rawCoords)), poly)
         if not lp:
            print(relfile)
            print(rawCoords)
            exit()
         if isinstance(lp, Polygon):
            polys.append(lp)
         else:
            lines = [lp]
      else:
         splitLines = []
         temp = []                        
         for item in rawCoords:
            if item == "99999999":
               if temp[0] == temp[-1]:
                  if len(temp) < 3:
                     print("Not enough coordinates to create a polygon.\n{}".format(temp))
                     print(relfile)
                  else:
                     tpoly = Polygon(parseCoords(temp))
                     inter = cleanGeometry(shapely.intersection_all([cleanGeometry(tpoly), poly]))
                     if LinearRing(tpoly.exterior.coords).is_ccw:
                        subpolys.extend(toPolygons(inter))
                     else:
                        polys.extend(toPolygons(inter))
               else:
                  lp = lsCrossingBoundary(LineString(parseCoords(temp)), poly)
                  if not lp:
                     print(relfile)
                     print(rawCoords)
                     exit()
                  if isinstance(lp, Polygon):
                     polys.append(lp)
                  else:
                     splitLines.append(lp)
               temp = []
            else:
               temp.append(item)
         if temp[0] == temp[-1]:
            if len(temp) < 3:
               print("Not enough coordinates to create a polygon.\n{}".format(temp))
               print(relfile)
            else:
               tpoly = Polygon(parseCoords(temp))
               inter = cleanGeometry(shapely.intersection_all([cleanGeometry(tpoly), poly]))
               if LinearRing(tpoly.exterior.coords).is_ccw:
                  subpolys.extend(toPolygons(inter))
               else:
                  polys.extend(toPolygons(inter))
         else:
            lp = lsCrossingBoundary(LineString(parseCoords(temp)), poly)
            if not lp:
               print(relfile)
               print(rawCoords)
               exit()
            if isinstance(lp, Polygon):
               polys.append(lp)
            else:
               splitLines.append(lp)
         lines = splitLines
      if plotting: pltpolys = polys.copy()
      for l in lines:
         ripo = getRightPolygons(poly, l)
         for r in ripo:
            polys.append(r)
      finalPolys = []
      #print("Number of initial polygons: {}".format(len(polys)))
      if len(polys) == 0:
         print("No polys found for {}. Raw coordinates for debugging:".format(relfile))
         print(rawCoords)
         exit()
      elif len(polys) == 1:
         finalPolys = polys
      else:
         used = set()
         touchingDict = {}
         for i, p in enumerate(polys):
            touching = [i]
            add = True
            for j, p2 in enumerate(polys):
               if i == j or j in used:
                  continue
               #print("Poly {} (p2 = poly {}): p2.intersects(p) = {}, p2.contains(p) = {}".format(i, j, p2.intersects(p), (p2.buffer(0.01)).contains(p)))
               if p2.overlaps(p):
                  touching.append(j)
               if p2.overlaps(p) and not (p2.buffer(0.01)).contains(p):
                  add = False
            if add:
               finalPolys.append(p)
               for t, tlist in touchingDict.items():
                  if i in tlist: tlist.remove(i)
               used.add(i)
            else:
               touchingDict[i] = touching
            #print("Poly {}: {}".format(i, add))
         if plotting and len(touchingDict) > 0: print(touchingDict)
         connectedComponents = getConnectedComponents(touchingDict)
         for group in connectedComponents:
            if plotting: print(group)
            interpoly = shapely.intersection_all([polys[i] for i in group])
            alreadyIn = any(interpoly.equals(existing) for existing in finalPolys)
            if alreadyIn:
               print("Polys originally duplicated.")
               #plotting = True
               pltpolys = polys.copy()
            if not interpoly.is_empty and not alreadyIn:
               finalPolys.append(interpoly)
      if len(finalPolys) == 0: #or len(polys) - len(finalPolys) > 1:
         print("Could not find finalPolys. Look into this case to ensure the final shapes are correct for {}.".format(relfile))
         print(lines)
         print(polys)
      if len(subpolys) > 0:
         if plotting: print("{} subtraction poly(s) exist(s) for {}.".format(len(subpolys), relfile))
         tempfp = []
         for fp in finalPolys:
            newpoly = fp
            for sp in subpolys:
               if newpoly.contains(sp) or newpoly.intersects(sp):
                  if plotting: print("Subtracting from poly.")
                  newpoly = cleanGeometry(newpoly.difference(sp))
            tempfp.extend(toPolygons(newpoly))
         finalPolys = tempfp
         #exit()
      #print("Number of final polygons: {}".format(len(finalPolys)))
      if plotting:# and (len(polys) != len(finalPolys) or len(finalPolys) > 4 or len(subpolys) > 0):
         plt.close()
         fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))
         ax1.set_title("SPC Lines for {}".format(relfile))
         ax1.plot(*ext.xy, color='blue')
         for l in lines:
            x, y = l.xy
            ax1.plot(x, y, color='red')
            if len(x) >= 2:  # Only draw arrow if line has at least 2 points
               ax1.annotate(
                  '',
                  xy=(x[-1], y[-1]), xycoords='data',
                  xytext=(x[-2], y[-2]), textcoords='data',
                  arrowprops=dict(arrowstyle="->", color='red', lw=1.5)
               )
         for p in pltpolys:
            if p.geom_type == "Polygon":
               x, y = p.exterior.xy
            else:
               x, y = p.xy
            ax1.plot(x, y, color='red')
         for p in subpolys:
            x, y = p.exterior.xy
            ax1.plot(x, y, color='magenta')
         ax2.set_title("Polygons (Initial & Final)")
         siz = len(polys)
         cmap = plt.get_cmap("Pastel1")
         colors = [cmap(i / siz) for i in range(siz)]
         for idx, test in enumerate(polys):
            if test.geom_type == "Polygon":
               x, y = test.exterior.xy
               p = test.representative_point()
               ax2.plot(p.x, p.y, 'o', color=colors[idx])
            else:
               x, y = test.xy
            ax2.plot(x, y, color=colors[idx], label=f'Poly {idx}')
         siz = len(finalPolys)
         cmap = plt.get_cmap("tab10")
         colors = [cmap(i / siz) for i in range(siz)]
         for idx, test in enumerate(finalPolys):
            if test.geom_type == "Polygon":
               x, y = test.exterior.xy
               ax2.plot(x, y, color=colors[idx], label=f'Final poly {idx}')
               for hole in test.interiors:
                  hx, hy = hole.xy
                  ax2.plot(hx, hy, color=colors[idx], linestyle='--', linewidth=1)
            else:
               x, y = test.xy
               ax2.plot(x, y, color=colors[idx], label=f'Final poly {idx}')
         handles, labels = ax2.get_legend_handles_labels()
         by_label = dict(zip(labels, handles))
         ax2.legend(by_label.values(), by_label.keys())
         if debug:
            plt.show()
         else:
            plt.show(block=False)
            plt.pause(0.1)
            time.sleep(len(finalPolys))
   final = []
   for fp in finalPolys:
      cleaned = cleanGeometry(fp)
      polys = toPolygons(cleaned)
      if len(polys) == 0:
         print(relfile)
         print(fp.geom_type)
         print("Look into this case {}".format(relfile))
         continue
      for p in polys:
         if not p.is_valid:
            p = cleanGeometry(p)
         for piece in toPolygons(p):
            if not piece.is_empty:
               final.append(roundPolygonCoords(piece))
   return final

def getConnectedComponents(touchingDict):
   groups = []
   for root in touchingDict:
      visited = set()
      queue = [root]
      while queue:
         current = queue.pop()
         if current in visited:
            continue
         visited.add(current)
         for neighbor in touchingDict.get(current, []):
            # Only allow traversal through nodes that touch the root
            if neighbor not in visited and root in touchingDict.get(neighbor, []):
               queue.append(neighbor)
      # Avoid adding duplicates
      group_set = set(visited)
      if not any(group_set == set(g) for g in groups):
         groups.append(list(group_set)) 
   return groups

def isSelfContained(group, touchingDict):
   for idx in group:
      for neighbor in touchingDict.get(idx, []):
         if neighbor not in group:
            return False
   return True

def createRightSideBuffer(line, distance=0.01):
    # Creates a polygon offset to the right side of the line
    # Positive distance is left, so use negative to get right
    return line.parallel_offset(distance, 'right', join_style=2)

def getRightPolygons(polygon, line, buffer_dist=0.01):
   splitResult = shapely.ops.split(polygon, line)
   splitParts = list(splitResult.geoms)

   if len(splitParts) <= 1:
      return [polygon]  # No split happened

   rightSideBuffer = createRightSideBuffer(line, buffer_dist)

   rightPolygons = []

   for p in splitParts:
      # If polygon overlaps right side buffer, consider it right
      if p.intersects(rightSideBuffer):
         rightPolygons.append(p)
      #    print(f"Poly is to the right of the line.")
      # else: print(f"Poly is to the left of the line.")
   # print("Number of r polys: {}".format(len(rightPolygons)))
   return rightPolygons

def closeLine(ls):
   coords = list(ls.coords)
   if len(coords) < 4:
      print("Line too short to self-intersect meaningfully.")
      return None

   # First and last segments
   seg_start = LineString([coords[0], coords[1]])
   seg_end = LineString([coords[-2], coords[-1]])

   # Check for intersection
   if seg_start.intersects(seg_end):
      inter = seg_start.intersection(seg_end)
      if inter.geom_type == 'Point':
         # Replace start and end with intersection point
         coords[0] = (inter.x, inter.y)
         coords[-1] = (inter.x, inter.y)
         coords.append(coords[0])  # close the ring

         ring = LineString(coords)
         if ring.is_ring:
            return Polygon(ring)
         else:
            print("Resulting ring is not valid.")
            return None
      else:
         print("Intersection is not a point:", inter)
         return None
   else:
      print("Start and end segments do not intersect.")
      return None

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Parse SPC watches.")
   parser.add_argument("year",         type=str, nargs=1, help="Year to process data for.")
   parser.add_argument("inputDir",     type=str, nargs=1, help="Input directory where the input files are located.")
   parser.add_argument("outputDir",    type=str, nargs=1, help="Output directory where the output files will be saved.")
   parser.add_argument("boundaryFile", type=str, nargs=1, help="Path to SPC Outlook boundary shapefile.")
   parser.add_argument("-p",  action="store_true", help="Turn plotting on.")
   parser.add_argument("-pt", metavar="plotTarget", type=str, default="", help="Optional HTML file name to plot only one case (e.g., day1otlk_20250325_1300.html).")
   parser.add_argument("-d",  action="store_true", help="Turn debug mode on.")
   args = parser.parse_args(argv[1:])

   # Check if required input directory path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()
   if not path.exists(args.boundaryFile[0]):
      print("Boundary file {} does not exist. Exiting.".format(args.boundaryFile[0]))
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
      
   main(args.year[0], args.inputDir[0], args.outputDir[0], args.boundaryFile[0], enablePlotting=args.p, plotTarget=args.pt, debug=args.d)