#############################################################################
#
# Description: Make SPC watch HTMLs into csvs and shapefiles.
#
# Example command: python parseSPCwatch.py 2024 data/SPC_watches data/SPC_watches
#
# Author:    Thea Sandmael - 20250804
# Last edit: Thea Sandmael - 20250813
#
#############################################################################

import argparse, pytz, re, time
import geopandas as gpd
import pandas as pd
import shapely
from calendar import timegm
from datetime import datetime, timedelta
from os import listdir, makedirs, path
from pyproj import Geod
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union
from sys import argv
from tqdm import tqdm

def main(year, indir, outdir, countyFile, marineFile):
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
   countyRegex = "[A-Z]{3}(?:\d{3}-\s*)+"
   files = listdir("{}/{}".format(indir, year))
   files.sort()
   wwfiles = ["{}/{}/{}".format(indir, year, file) for file in files if "html" in file and "ww" in file and "prob" not in file]
   wwfiles.sort()

   counties = gpd.read_file(countyFile)
   counties["ID"] = [s + 'C' + f[-3:] for s, f in zip(counties["STATE"], counties["FIPS"])]
   mzones = gpd.read_file(marineFile)
   zones = pd.concat([counties[["ID", "geometry"]], mzones[["ID", "geometry"]]], ignore_index=True)

   spcURL = "https://www.spc.noaa.gov/products/watch/{}".format(year)
   mdURL = "https://www.spc.noaa.gov/products/md/{}".format(year)

   replaceasum = lambda s: re.sub(r'(?<=summary)(.*)', 
                              lambda m: re.sub(r'(?<!\n)\n(?!\n)', ' ', m.group(1)), 
                              s, flags = re.IGNORECASE | re.DOTALL)
   replaceaeff = lambda s: re.sub(r'(?<=effective)(.*)(?<=primary threats include)', 
                              lambda m: re.sub(r'(?<!\n)\n(?!\n)', ' ', m.group(1)), 
                              s, flags = re.IGNORECASE | re.DOTALL)
   replaceaeffold = lambda s: re.sub(r'(?<=effective)(.*)', 
                              lambda m: re.sub(r'(?<!\n)\n(?!\n)', ' ', m.group(1)), 
                              s, flags = re.IGNORECASE | re.DOTALL)
   geod = Geod(ellps='WGS84')

   df = pd.DataFrame()
   df2 = pd.DataFrame()
   for wHTML in tqdm(wwfiles):
      with open(wHTML, "r") as file:
         htmltxt = file.read()
      if not re.search("\n</pre>", htmltxt, re.IGNORECASE):
         htmltxt = htmltxt.replace("   NNNN", '')
         if not re.search("\n</pre>", htmltxt, re.IGNORECASE):
            htmltxt = htmltxt.replace("</pre>", "\n</pre>")
      if not re.search("<pre>", htmltxt, re.IGNORECASE):
         if "sorry for the inconvenience" in htmltxt.lower():
            continue
         print(htmltxt)

      wwtxt = htmltxt[re.search("<pre>",htmltxt, re.IGNORECASE).end():re.search("\n</pre>", htmltxt, re.IGNORECASE).start()]
      wwtxt = re.sub(r'<span class=\"highlight\">', '', wwtxt, flags = re.IGNORECASE | re.DOTALL)
      wwtxt = re.sub(r'</span>', '', wwtxt, flags = re.IGNORECASE | re.DOTALL)
      wwtxt = wwtxt.strip()

      id = year + "-WW" + wHTML[wHTML.rfind('.')-4:wHTML.rfind('.')]
      number = id[-4:]
      description = wwtxt.replace('\n       ', ' ')
      description = re.sub(" +", ' ', description).strip()
      description = description.replace('\n ', '\n')
      description = re.sub("<a[^>]*>(.*?)</a>", r"\1", description, flags = re.IGNORECASE | re.DOTALL)
      description = replaceasum(description)
      if "primary threats include" in description.lower():
         description = replaceaeff(description)
      else:
         description = replaceaeffold(description)

      if re.search("\n *\*? *effective", wwtxt, re.IGNORECASE):
         effectivestart = wwtxt[re.search("\n *\*? *effective", wwtxt, re.IGNORECASE).start():]
         if re.search("\n\n", effectivestart, re.IGNORECASE):
            effective = re.sub(r'\s+', ' ', effectivestart[:re.search("\n\n", effectivestart, re.IGNORECASE).start()]).strip().lower()
         elif re.search("\n\s*\n", effectivestart, re.IGNORECASE):
            effective = re.sub(r'\s+', ' ', effectivestart[:re.search("\n\s*\n", effectivestart, re.IGNORECASE).start()]).strip().lower()
         else:
            print("'Effective' text not as expected.")
            print(effectivestart)
            exit()
         if "midnight" in effective:
            effective = effective.replace("midnight", "1200 am")
         if "noon" in effective:
            effective = effective.replace("noon", "1200 pm")
         fordate = wwtxt.lower()
         if "midnight" in fordate:
            fordate = fordate.replace("midnight", "1200 am")
         if "noon" in fordate:
            fordate = fordate.replace("noon", "1200 pm")

         mmddyyyy = re.search("\d{3,4}\s(?:am|pm)\s[a-z]{3}\s[a-z]{3}\s[a-z]{3}\s\d{1,2}\s\d{4}", fordate.lower(), flags = re.DOTALL)
         if mmddyyyy:
            mmddyyyystr = mmddyyyy.group(0).upper()
            mmddyyyysplit = mmddyyyystr.split()
            issuedstr = "{} {} {} {} {}".format(mmddyyyysplit[0].zfill(4), mmddyyyysplit[1], mmddyyyysplit[-3].zfill(2), mmddyyyysplit[-2].zfill(2), mmddyyyysplit[-1])
            dt = datetime.strptime(issuedstr, "%I%M %p %b %d %Y")
            localtz = pytz.timezone(timezone_pytz[mmddyyyysplit[2]])
            dt = localtz.localize(dt)
            utcdt = dt.astimezone(pytz.utc)
            byear  = str(utcdt.year)
            bmonth = str(utcdt.month).zfill(2)
            bday   = str(utcdt.day).zfill(2)
         else:
            print("Regular date format not found for {}. Find solution.".format(wHTML))
            print(fordate)
            exit()
         hhmms = re.search("from\s+(\d{3,4})\s*([a|p]m)\s+until\s+(\d{3,4})\s*([a|p]m)\s+([a-z]{3})", effective.lower(), re.DOTALL)
         if hhmms:
            bhm, bapm, ehm, eapm, timezone = hhmms.groups()
            localtz = pytz.timezone(timezone_pytz[timezone.upper()])
            bhm = bhm.zfill(4)
            ehm = ehm.zfill(4)
            startTime = datetime.strptime("{} {}".format(bhm, bapm), "%I%M %p").time()
            endTime   = datetime.strptime("{} {}".format(ehm, eapm), "%I%M %p").time()

            # Combine date from dt with time from start_time
            startdt = datetime.combine(dt.date(), startTime, dt.tzinfo)
            enddt = datetime.combine(dt.date(), endTime, dt.tzinfo)

            # If end time is earlier, it crossed midnight
            if enddt <= startdt:
                enddt += timedelta(days=1)
            utcstartdt = startdt.astimezone(pytz.utc)
            utcenddt = enddt.astimezone(pytz.utc)
            byear  = str(utcdt.year)
            bmonth = str(utcdt.month).zfill(2)
            bday   = str(utcdt.day).zfill(2)
            begin  = utcstartdt.strftime('%Y%m%d-%H%M')
            expire = utcenddt.strftime('%Y%m%d-%H%M')
      elif re.search("in effect", wwtxt, re.IGNORECASE):
         effectivestart = wwtxt[re.search("in effect", wwtxt, re.IGNORECASE).start():]

         effective = re.sub(r'\s+', ' ', effectivestart[:re.search("\n\s*\n", effectivestart, re.IGNORECASE).start()]).strip().lower()
         if "midnight" in effective:
            effective = effective.replace("midnight", "1200 am")
         if "noon" in effective:
            effective = effective.replace("noon", "1200 pm")
         fordate = wwtxt.lower()
         if "midnight" in fordate:
            fordate = fordate.replace("midnight", "1200 am")
         if "noon" in fordate:
            fordate = fordate.replace("noon", "1200 pm")
         
         mmddyyyy = re.search("\d{3,4}\s(?:am|pm)\s[a-z]{3}\s[a-z]{3}\s[a-z]{3}\s\d{1,2}\s\d{4}", fordate.lower(), flags = re.DOTALL)
         if mmddyyyy:
            mmddyyyystr = mmddyyyy.group(0).upper()
            mmddyyyysplit = mmddyyyystr.split()
            issuedstr = "{} {} {} {} {}".format(mmddyyyysplit[0].zfill(4), mmddyyyysplit[1], mmddyyyysplit[-3].zfill(2), mmddyyyysplit[-2].zfill(2), mmddyyyysplit[-1])
            dt = datetime.strptime(issuedstr, "%I%M %p %b %d %Y")
            localtz = pytz.timezone(timezone_pytz[mmddyyyysplit[2]])
            dt = localtz.localize(dt)
            utcdt = dt.astimezone(pytz.utc)
            byear  = str(utcdt.year)
            bmonth = str(utcdt.month).zfill(2)
            bday   = str(utcdt.day).zfill(2)
         else:
            print("Regular date format not found for {}. Find solution.".format(wHTML))
            print(fordate)
            exit()
         hhmms = re.search("\s+until\s+(\d{3,4})\s*([a|p]m)\s+([a-z]{3})", effective.lower(), re.DOTALL)
         if hhmms:
            ehm, eapm, timezone = hhmms.groups()
            ehm = ehm.zfill(4)
            localtz = pytz.timezone(timezone_pytz[timezone.upper()])

            endTime   = datetime.strptime("{} {}".format(ehm, eapm), "%I%M %p").time()

            enddt = datetime.combine(dt.date(), endTime, dt.tzinfo)

            # If end time is earlier, it crossed midnight
            if enddt <= dt:
               enddt += timedelta(days=1)
            utcenddt = enddt.astimezone(pytz.utc)
            begin  = utcdt.strftime('%Y%m%d-%H%M')
            expire = utcenddt.strftime('%Y%m%d-%H%M')
         else:
            print("Regular date format not found for {}.".format(wHTML))
            print("{}.".format(effective))
            continue
            #date = re.search("valid\s+(\d{2})(\d{2})(\d{2})z.*?(\d{2})\/(\d{2})\/(\d{4})", description.lower(), re.DOTALL)
      else:
         print("Effective not found for {}. Skipping.".format(wHTML))
         print(wwtxt)
         continue

      url = spcURL + '/' + wHTML[wHTML.rfind('.')-6:]
      img = re.search('href="(ww\d{4}_radar_init.gif)"', htmltxt, re.IGNORECASE)
      if img:
         img = "{}/{}".format(spcURL, img.group(1))
      else:
         img = re.search('href="(ww\d{4}.init.gif)"', htmltxt, re.IGNORECASE)
         if img:
            img = "{}/{}".format(spcURL, img.group(1))
         else:
            print(htmltxt)
            print("Could not find image link.")
            img = "-99900"

      if re.search("\n(.*)watch\snumber\s\d+", wwtxt, re.IGNORECASE):
         typ = re.search("\n(.*)watch\snumber\s\d+", wwtxt, re.IGNORECASE).group(1).strip().title()
      elif re.search("(.*)watch\soutline\supdate\s", wwtxt, re.IGNORECASE):
         typ = re.search("(.*)watch\soutline\supdate\s", wwtxt, re.IGNORECASE).group(1).strip().title()
      else:
         print("Could not find type.")
         typ = "-99900"

      forecaster = re.search("\s{2,}\.\.\.(\S+\s?/?\s?\S*)$", wwtxt, flags = re.IGNORECASE | re.DOTALL)
      if forecaster:
         forecaster = forecaster.group(1).strip().title()
         if "Mc" in forecaster:
            forecaster = forecaster.replace("Mc", "Mc ").title().replace("Mc ","Mc")
         forecaster = re.sub(r'\s+', '', forecaster, re.DOTALL)
         if "ows" in forecaster.lower():
            forecaster = forecaster.upper()
         if "afwa" in forecaster.lower():
            forecaster = forecaster.upper()
      else:
         print(wwtxt)
         print("No forecaster found for {}.".format(wHTML))
         forecaster = "-99900"

      mds = list(set(re.findall(r'(md\d{4})', htmltxt.lower())))
      if mds:
         mds = [mdURL + '/' + m + ".html" for m in mds if "0000" not in m]
         mds.sort()
         mds = ";;".join(mds)
      else:
         mds = "-99900"

      if re.search("threats\sinclude\.\.\.(.*)summary", description.lower(), re.DOTALL):
         threats = re.search("threats\sinclude\.\.\.(.*)summary", description.lower(), re.DOTALL)
         threats = threats.group(1)
         threats = threats.replace("\n       ", " ").strip()
         threats = threats.split("\n")
         threats = ";;".join([t.strip().capitalize() for t in threats])
      elif re.search("threats\sinclude\.\.\.\s*((?:[^\n]*\S[^\n]*\n)+)", description.lower(), re.DOTALL):
         threats = re.search("threats\sinclude\.\.\.\s*((?:[^\n]*\S[^\n]*\n)+)", description.lower(), re.DOTALL)
         threats = threats.group(1).split("\n")
         threats = ";;".join([re.sub(r'\s+', ' ', t.strip()).capitalize() for t in threats if t and "lightning" not in t])
         if not "tornado" in threats and not "hail" in threats and not "wind" in threats:
            threats = "-99900"
            print(description)
            print("No threats found for {}.".format(wHTML))
      elif re.search("\n\s*\n(.*?)\n\s*\n", effectivestart.lower(), re.DOTALL):
         if "particularly dangerous situation..." in effectivestart.lower():
            effectivestart = wwtxt[re.search("particularly dangerous situation\.\.\.", wwtxt, re.IGNORECASE).start():]
         threats = re.search("\n\s*\n(.*?)\n\s*\n", effectivestart.lower(), re.DOTALL)
         threats = re.sub(r'\s+', ' ', threats.group(1)).strip()
         if "likely" in threats.lower() or "possible" not in threats.lower():
            print("Issue with threats in {}:".format(wHTML))
            print(threats)
            threats = "-99900"
         else:
            threats = threats.split("...")
            threats = ";;".join([t.strip().capitalize() + " possible" for t in threats if "lightning" not in t])
            if not "tornado" in threats and not "hail" in threats and not "wind" in threats:
               threats = "-99900"
               print(effectivestart)
               print("No threats found for {}.".format(wHTML))
      else:
         print(description)
         print("No threats found for {}.".format(wHTML))
         threats = "-99900"
      if "particularly dangerous situation" in wwtxt.lower():
         pds = 1
      else:
         pds = 0

      relfiles = {f[:f.rfind(number)] : "{}/{}/{}".format(indir, year, f) for f in files if number in f and (f[:f.rfind(number)] != "ww" or "prob" in f)}
      prods = {}
      for t, f in relfiles.items():
         with open(f, "r") as file:
            temp = file.read()
         try:
            if "ww" in t:
               prods[t] = temp
            else:
               txt = temp[re.search("<pre>",temp, re.IGNORECASE).end():re.search("\n</pre>", temp, re.IGNORECASE).start()]
               txt.replace("<a href=\"","<a target=\"_blank\" href=\"https://www.spc.noaa.gov/")
               prods[t] = txt
         except:
            print("Something went wrong with {}".format(f))
            print(t)
            exit()

      if "wwp" in prods.keys():
         txt = prods["wwp"]
         txt = txt.replace("/F2-F5/", "/EF2-EF5/")
         if len(re.findall("prob of .*?:\s+.?\d+", txt.lower())) > 0:
            probs = {label.strip() : value.strip() for label, value in (match.rsplit(":", 1) for match in re.findall("prob of .*?:\s+.?\d+", txt.lower()))}
         attrTable = re.search("attribute table:\n(.*?)\n&&", txt, flags = re.IGNORECASE | re.DOTALL).group(1)
         # Split into lines first
         lines = attrTable.lower().splitlines()

         # Match only lines that contain a colon (key-value)
         matches = [line for line in lines if re.match(r'^.*?:\s*.*$', line)]
         if matches:
            attr = {label.strip() : value.strip() if value.strip() else "-99900" for label, value in (match.rsplit(":", 1) for match in matches)}
            attr["stormDir"]   = attr["mean storm motion vector /degrees and knots/"][:3]
            attr["stormSpeed"] = attr["mean storm motion vector /degrees and knots/"][-2:]
            attr["maxTopsFt"]  = 100*int(attr['max tops /x 100 feet/'])
            if attr["particularly dangerous situation"] == "yes":
               pds = 1
            else:
               pds = 0
      else:
         if "ww" in prods.keys():
            txt = prods["ww"]
            txt = re.sub("<br\s*/?>", ' ', txt, flags = re.IGNORECASE | re.DOTALL)
            txt = re.sub("\s+", ' ', txt, flags = re.IGNORECASE | re.DOTALL).strip()
            txt = txt.replace("(F2-F5)", "/EF2-EF5/")
            txt = txt.replace("&gt;", ">=")
            probs = re.findall("(probability of\s+.+?)<[^>]*?>.*?(\d+)%", txt.lower(), flags = re.IGNORECASE | re.DOTALL)
            if len(probs) < 6:
               print("Could not find probs for {}.".format(wHTML))
               probs = {"prob of 2 or more tornadoes"                        : "-99900",
                        "prob of 1 or more strong /ef2-ef5/ tornadoes"       : "-99900",
                        "prob of 10 or more severe wind events"              : "-99900",
                        "prob of 1 or more wind events >= 65 knots"          : "-99900",
                        "prob of 10 or more severe hail events"              : "-99900",
                        "prob of 1 or more hail events >= 2 inches"          : "-99900",
                        "prob of 6 or more combined severe hail/wind events" : "-99900"}
            elif len(probs) == 6:
               probs = {k.replace("probability", "prob").replace("hailstones", "hail events").strip() : p for k, p in probs}
               if "prob of 6 or more combined severe hail/wind events" not in probs.keys():
                  probs["prob of 6 or more combined severe hail/wind events"] = "-99900"
               else:
                  print("Other prob missing for {}. Look into issue.".format(wHTML))
            else:
               probs = {k.replace("probability", "prob").replace("hailstones", "hail events").strip() : p for k, p in probs}
            if re.search("aviation\.\.\.", description, re.IGNORECASE):
               aviation = description[re.search("aviation\.\.\.", description, re.IGNORECASE).start():].lower()
               aviation = re.sub("\s+", ' ', aviation, flags = re.IGNORECASE | re.DOTALL).strip()
               attr = {}
               if re.search("hail.*?to\s(\d{1,}\.?\d*)\sinch", aviation, re.IGNORECASE):
                  attr["max hail /inches/"] = re.search("hail.*?to\s(\d{1,}\.?\d*)\sinch", aviation, re.IGNORECASE).group(1)
               else:
                  attr["max hail /inches/"] = "-99900"
               if re.search("wind\sgusts\s.?to\s(\d{1,}\.?\d*)\sknots", aviation, re.IGNORECASE):
                  attr["max wind gusts surface /knots/"] = re.search("wind\sgusts\s.?to\s(\d{1,}\.?\d*)\sknots", aviation, re.IGNORECASE).group(1)
               else:
                  attr["max wind gusts surface /knots/"] = "-99900"
               if re.search("mean\sstorm\smotion\svector\s(\d{3})(\d{2,})", aviation, re.IGNORECASE):
                  attr["stormDir"]   = re.search("mean\sstorm\smotion\svector\s(\d{3})(\d{2,})", aviation, re.IGNORECASE).group(1)
                  attr["stormSpeed"] = re.search("mean\sstorm\smotion\svector\s(\d{3})(\d{2,})", aviation, re.IGNORECASE).group(2)
               else:
                  attr["stormDir"]   = "-99900"
                  attr["stormSpeed"] = "-99900"
               if re.search("maximum\stops\sto\s(\d{2,})", aviation, re.IGNORECASE):
                  attr["maxTopsFt"] = 100*int(re.search("maximum\stops\sto\s(\d{2,})", aviation, re.IGNORECASE).group(1))
               else:
                  attr["maxTopsFt"] = "-99900"
         else:
            print("No wwp file for {}.".format(wHTML))
            print("No prob file found for {}.".format(wHTML))

      if "wou" in prods.keys():
         txt = prods["wou"]
         cs = re.findall(countyRegex, txt)
         cs = [re.sub(r"\s*", "", x) for x in cs]
         watchcounties = [c[:3]+x for c in cs for x in c[3:-1].split('-')]
         polys = []
         for c in watchcounties:
            for p in zones[zones["ID"] == c]["geometry"].values:
               polys.append(p)
         watchpoly = unary_union(polys)
         watchpoly2 = shapely.set_precision(watchpoly, grid_size=0.000001)

         area = 0.0
         if watchpoly.geom_type == 'Polygon':
            lons, lats = watchpoly.exterior.coords.xy
            area = abs(geod.polygon_area_perimeter(lons, lats)[0])
         elif watchpoly.geom_type == 'MultiPolygon':
            for poly in watchpoly.geoms:
               lons, lats = poly.exterior.coords.xy
               area += abs(geod.polygon_area_perimeter(lons, lats)[0])
         area = round(area * 1e-6, 3)

         if "attn...wfo..." in txt.lower():
            temp = txt[re.search("attn\.\.\.wfo\.\.\.", txt, re.IGNORECASE).end():]
            wfos = re.findall(r'\b[A-Z]{3}\b', temp, re.IGNORECASE)
            wfos.sort()
            wfos = ";;".join(wfos)
         else:
            wfos = "-99900"
      elif "wou" in htmltxt.lower():
         txt = htmltxt
         cs = re.findall(countyRegex, txt)
         cs = [re.sub(r"\s*", "", x) for x in cs]
         watchcounties = [c[:3]+x for c in cs for x in c[3:-1].split('-')]
         polys = []
         for c in watchcounties:
            for p in zones[zones["ID"] == c]["geometry"].values:
               polys.append(p)
         watchpoly = unary_union(polys)
         watchpoly2 = shapely.set_precision(watchpoly, grid_size=0.000001)

         area = 0.0
         if watchpoly.geom_type == 'Polygon':
            lons, lats = watchpoly.exterior.coords.xy
            area = abs(geod.polygon_area_perimeter(lons, lats)[0])
         elif watchpoly.geom_type == 'MultiPolygon':
            for poly in watchpoly.geoms:
               lons, lats = poly.exterior.coords.xy
               area += abs(geod.polygon_area_perimeter(lons, lats)[0])
         area = round(area * 1e-6, 3)

         if "attn...wfo..." in txt.lower():
            temp = txt[re.search("attn\.\.\.wfo\.\.\.", txt, re.IGNORECASE).end():]
            temp = temp[:re.search("(</pre>)", temp, flags = re.IGNORECASE | re.DOTALL).start(1)]
            wfos = re.findall(r'\b[A-Z]{3}\b', temp, re.IGNORECASE)
            wfos.sort()
            wfos = ";;".join(wfos)
         else:
            wfos = "-99900"
      else:
         if int(year) > 2004:
            print("No wou file for {}.".format(wHTML))
         watchpoly = "-99900"
         watchpoly2 = "-99900"
         area = "-99900"
         wfos = "-99900"

      if "ws" in prods.keys():
         txt = prods["ws"]
         ws = re.sub(r'<a[^>]*>(.*?)</a>', r'\1', txt, re.IGNORECASE).strip()
         if not ws:
            ws = "-99900"
      else:
         print("No ws file for {}.".format(wHTML))
         ws = "-99900"
        
      #description = re.sub(r'(?<!\n)\n(?!\n)', ' ', description)
      ww = {"watchID": id, "type" : typ, "beginTime" : begin, "endTime" : expire,
            "beginUnix" : timegm(time.strptime(begin, "%Y%m%d-%H%M")), "endUnix" : timegm(time.strptime(expire, "%Y%m%d-%H%M")),
            "year" : byear, "month" : bmonth, "day" : bday, "number" : int(id[-4:]),
            "prob2+tor"      : probs["prob of 2 or more tornadoes"],
            "prob1+sigtor"   : probs["prob of 1 or more strong /ef2-ef5/ tornadoes"],
            "prob10+wind"    : probs["prob of 10 or more severe wind events"],
            "prob1+sigwind"  : probs["prob of 1 or more wind events >= 65 knots"],
            "prob10+hail"    : probs["prob of 10 or more severe hail events"],
            "prob1+sighail"  : probs["prob of 1 or more hail events >= 2 inches"],
            "prob6+windhail" : probs["prob of 6 or more combined severe hail/wind events"],
            "PDS" : pds, "maxWindGust" : attr["max wind gusts surface /knots/"], "maxHailSize" : attr["max hail /inches/"],
            "threats" : threats, "description" : description, "statusrpts" : ws, "maxTopsFt" : attr["maxTopsFt"],
            "stormDir" : attr["stormDir"],
            "stormSpeed" : attr["stormSpeed"],
            "WFO" : wfos, "forecaster": forecaster,
            "url" : url, "img" : img, "md": mds, "areakm2" : area, "geometry": watchpoly}
      ww2 = {"watchID": id, "type" : typ, "beginTime" : begin, "endTime" : expire,
            "beginUnix" : timegm(time.strptime(begin, "%Y%m%d-%H%M")), "endUnix" : timegm(time.strptime(expire, "%Y%m%d-%H%M")),
            "year" : byear, "month" : bmonth, "day" : bday, "number" : int(id[-4:]),
            "prob2+tor" : probs["prob of 2 or more tornadoes"],
            "prob1+sigtor" : probs["prob of 1 or more strong /ef2-ef5/ tornadoes"],
            "prob10+wind" : probs["prob of 10 or more severe wind events"],
            "prob1+sigwind" : probs["prob of 1 or more wind events >= 65 knots"],
            "prob10+hail" : probs["prob of 10 or more severe hail events"],
            "prob1+sighail" : probs["prob of 1 or more hail events >= 2 inches"],
            "prob6+windhail" : probs["prob of 6 or more combined severe hail/wind events"],
            "PDS" : pds, "maxWindGust" : attr["max wind gusts surface /knots/"], "maxHailSize" : attr["max hail /inches/"],
            "threats" : threats, "description" : description, "statusrpts" : ws, "maxTopsFt" : attr["maxTopsFt"],
            "stormDir" : attr["stormDir"],
            "stormSpeed" : attr["stormSpeed"],
            "WFO" : wfos, "forecaster": forecaster,
            "url" : url, "img" : img, "md": mds, "areakm2" : area, "geometry": watchpoly2}
      probs = {k : "-99900" for k, i in probs.items()}
      attr  = {k : "-99900" for k, i in attr.items()}
      df = pd.concat([df, pd.DataFrame([ww])], ignore_index=True)
      df2 = pd.concat([df2, pd.DataFrame([ww2])], ignore_index=True)
   print("Writing out data...")
   df.to_csv(path_or_buf = str("{}/{}/{}_watches.csv".format(outdir,year,year)), index=False, na_rep=-99900)
   df2.to_csv(path_or_buf = str("{}/{}/{}_watches_rnd.csv".format(outdir,year,year)), index=False, na_rep=-99900)
   df = df.rename(columns={"prob2+tor": "probtor", "prob1+sigtor" : "probsgtor", "prob10+wind" : "probwind",
                           "prob1+sigwind" : "probsgwind", "prob10+hail" : "probhail", "prob1+sighail" : "probsghail",
                           "prob6+windhail" : "probwndhl", "maxWindGust" : "maxWind", "maxHailSize" : "maxHail", "description" : "text"})
   df = df[df["geometry"] != "-99900"]
   gdf = gpd.GeoDataFrame(df, geometry="geometry")
   gdf.set_crs(epsg=4326, inplace=True)
   gdf.to_file("{}/{}/{}_watches.shp".format(outdir,year,year))
   df2 = df2.rename(columns={"prob2+tor": "probtor", "prob1+sigtor" : "probsgtor", "prob10+wind" : "probwind",
                           "prob1+sigwind" : "probsgwind", "prob10+hail" : "probhail", "prob1+sighail" : "probsghail",
                           "prob6+windhail" : "probwndhl", "maxWindGust" : "maxWind", "maxHailSize" : "maxHail", "description" : "text"})
   df2 = df2[df2["geometry"] != "-99900"]
   gdf2 = gpd.GeoDataFrame(df2, geometry="geometry")
   gdf2.set_crs(epsg=4326, inplace=True)
   gdf2.to_file("{}/{}/{}_watches_rnd.shp".format(outdir,year,year))
   print("Done!")
   return 0

def roundCoords(coords, precision):
    return [(round(x, precision), round(y, precision)) for x, y in coords]

def roundPolygonCoords(polygon, precision=4):
    # Round exterior ring
    exterior = roundCoords(polygon.exterior.coords, precision)
    
    # Round interior rings (holes)
    interiors = [roundCoords(interior.coords, precision) for interior in polygon.interiors]
    
    return Polygon(exterior, interiors)

def roundMultipolygonCoords(multipolygon, precision=4):
    return MultiPolygon([roundPolygonCoords(poly, precision) for poly in multipolygon.geoms])

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Parse SPC watches.")
   parser.add_argument("year",      type=str, nargs=1, help="Year to process data for.")
   parser.add_argument("inputDir",  type=str, nargs=1, help="Input directory where the input files are located.")
   parser.add_argument("outputDir", type=str, nargs=1, help="Output directory where the output files will be saved.")
   parser.add_argument("countyFile",  type=str, nargs=1, help="Path to county shapefile.")
   parser.add_argument("marineFile",  type=str, nargs=1, help="Path to marine zone shapefile.")
   args = parser.parse_args(argv[1:])

   # Check if required input directory path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()
   if not path.exists(args.countyFile[0]):
      print("County file {} does not exist. Exiting.".format(args.countyFile[0]))
      exit()
   if not path.exists(args.marineFile[0]):
      print("County file {} does not exist. Exiting.".format(args.marineFile[0]))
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
      
   main(args.year[0], args.inputDir[0], args.outputDir[0], args.countyFile[0], args.marineFile[0])