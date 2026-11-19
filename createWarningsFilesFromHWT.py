#############################################################################
#
# Description: Creates files (csv, shp, etc.) from HWT warning text files.
#
# Example command: python createWarningsFilesFromHWT.py 
#
# Author:    Thea Sandmael - 20190509
# Last edit: Thea Sandmael - 20250326
#
#############################################################################

import argparse, datetime, glob, re
import geopandas as gpd
import numpy     as np
import pandas    as pd
from os               import makedirs, path
from pyproj           import Geod
from shapely.geometry import Point, Polygon
from shapely.wkt      import loads
from sys              import argv
from tqdm             import tqdm

def main(indir, outdir, outputFileName = ''):
   if not outputFileName:
      outputFileName = "HWTwarnings"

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
   geod = Geod(ellps='WGS84')

   paths = glob.glob(indir + "/week*/warnings/*/*/*", recursive=True)
   paths.sort()

   filenames = [re.search(r'[A-Z]{6}\.wan\d+', p).group(0) if re.search(r'[A-Z]{6}\.wan\d+', p)
                else "-99900" for p in paths]
   pathParts = [file.split('/') for file in paths]

   texts = []
   for file in paths:
      with open(file, 'r') as rfile:
         texts.append(rfile.read())
   normspacetxt = [" ".join(str(t).split()) for t in texts]

   csv = pd.DataFrame()
   csv["BEGIN_UNIX"] = [int(f[f.find('.')+4:]) if f != "-99900" else np.nan for f in filenames]
   csv["BEGIN_TIME"] = [datetime.datetime.fromtimestamp(d, tz=datetime.timezone.utc).strftime('%Y%m%d-%H%M') if ~pd.isnull(d) else "-99900" for d in csv["BEGIN_UNIX"]]
   csv["END_TIME"]   = [datetime.datetime.strptime(re.search(r'\d{6}T\d{4}Z\-(\d{6}T\d{4}Z)\/', t).group(1), "%y%m%dT%H%MZ").strftime("%Y%m%d-%H%M") if re.search(r'\d{6}T\d{4}Z\-(\d{6}T\d{4}Z)\/', t)
                        else "-99900" for t in normspacetxt]
   csv["END_UNIX"]   = [int(datetime.datetime.strptime(d, "%Y%m%d-%H%M").replace(tzinfo=datetime.timezone.utc).timestamp()) if ~pd.isnull(d) else np.nan for d in csv["END_TIME"]]
   csv["DURATION"]   = [round((e-b)/60) if ~pd.isnull(b) and ~pd.isnull(e) else np.nan for b, e in zip(csv["BEGIN_UNIX"],csv["END_UNIX"])]
   csv["PRODUCT"]    = [f[:3] if f != "-99900" else f for f in filenames]
   csv["WFO"]        = ["HWT" + f[3:6] if f != "-99900" else f for f in filenames]
   csv["PHENOMENA"]  = [re.search(r'[A-Z]{4}\.([A-Z]{2})\.[A-Z]{1}', t).group(1) if re.search(r'[A-Z]{4}\.([A-Z]{2})\.[A-Z]{1}', t)
                        else "-99900" for t in normspacetxt]
   csv["ACTION"]     = [re.search(r'\.([A-Z]{3})\.[A-Z]{4}\.', t).group(1) if re.search(r'\.([A-Z]{3})\.[A-Z]{4}\.', t)
                        else "-99900" for t in normspacetxt]
   csv["WRN_TXT"]    = [txt if txt[0] != '\n' else txt[1:] for txt in texts]
   sig = [
    match.group(1) if (match := re.search(r'\$\$\s*(\S{,30})', txt)) else ps[-2] if len(ps) > 5 else "Unknown"
    for txt, ps in zip(texts, pathParts)]
   csv["SIGNATURE"] = ["{}_{}".format(w[-5], s) for s, w in zip(sig, pathParts)]
   csv["SPEED"]      = [float(re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(2)) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                         else "-99900" for t in normspacetxt]
   csv["DIRECTION"]  = [float(re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(1)) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                         else "-99900" for t in normspacetxt]      
   locs = [re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE).group(3) if re.search("TIME\.\.\.MOT\.\.\..+Z\s(\d{1,3})DEG\s(\d{1,3})KT (\d{4}\s\d{4,5}(?:\s|\d)*)", t, re.IGNORECASE)
                                 else "-99900" for t in normspacetxt]

   locs2 = [[[int(x)*0.01 for x in str(l1).split()][i:i+2] for i in range(0, len([int(x)*0.01 for x in str(l1).split()]), 2)] if str(l1) != "-99900" else "-99900" for l1 in locs]

   csv["LOCATIONS"]  = [" ".join(["({})".format(" -".join(str(round(y,4)) for y in x)) for x in l]) if str(l) != "-99900" else "-99900"for l in locs2]

   csv["POLYGON"]      = [re.search("LAT...LON\s((?:\d{4,5}\s?)*)", t, re.IGNORECASE).group(1)[:-1] if re.search("LAT...LON\s((?:\d{4,5}\s?)*)", t, re.IGNORECASE)
                         else "-99900" for t in normspacetxt]
   polylists = [p.split(' ') for p in csv["POLYGON"]]
   csv["POLYGON"] = [None if coords is None else 
                      ",".join(np.concatenate([(coords[i], coords[i+1]) if '-' in coords[i+1] else (coords[i], '-' + coords[i+1])
                      for i in range(0, len(coords), 2)])) for coords in polylists]
   polylists = [p.split(',') for p in csv["POLYGON"]]
   csv["geometry"] = [None if coords is None else Polygon([(round(float(coords[i+1])*0.01,4), round(float(coords[i])*0.01,4)) for i in range(0, len(coords), 2)]) for coords in polylists]
   polycenters = np.array([Point(round(g.centroid.x, 4), round(g.centroid.y, 4)) for g in [loads(str(geom)) for geom in csv["geometry"]]])
   csv["CENTER"] = polycenters
   print("Calculating polygon area:")
   csv["AREAKM2"] = [round(abs(geod.polygon_area_perimeter(poly.exterior.coords.xy[0], poly.exterior.coords.xy[1])[0])*1e-6,3) for poly in tqdm(csv["geometry"])]

   print("Finding wind tags:")
   windtag = [re.search("WIND\.\.\.HAIL\s?((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE).group(1) if re.search("WIND\.\.\.HAIL\s?((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE)
              else re.search("WIND\.\.\.((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE).group(1) if re.search("WIND\.\.\.((?:<|>)?\d\.?\d*)(?:MPH|KT|KNOT)", t, re.IGNORECASE)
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
                                               re.search("POSSIBL(?:Y|E)\s\w+\s\w*\s?TORNADO", t, re.IGNORECASE) or
                                               re.search("SOME\sWEAK\sROTATION", t, re.IGNORECASE))
             else "OBSERVED" if p == "MA" and (re.search("REPORT[^.]+\s(?:WATER\s?SPOUT|TORNADO)(?!\sTO\sTHE\sNATIONAL\sWEATHER\sSERVICE)", t, re.IGNORECASE) or
                                               re.search("(WATER\s?SPOUT|TORNADO)[^.]*\sREPORT", t, re.IGNORECASE) or
                                               re.search("TRACKING[^.]{0,30}\s(?:WATER\s?SPOUT|TORNADO)", t, re.IGNORECASE) or
                                               re.search("(?<!RADAR\s)OBSERVE[^.]*\s(?:WATER\s?SPOUT|TORNADO)", t, re.IGNORECASE) or
                                               re.search(waterspoutregex, t, re.IGNORECASE))
             else "POSSIBLE" if p == "MA" and (re.search(waterspoutposs, t, re.IGNORECASE) or
                                               re.search("TORNADIC", t, re.IGNORECASE) or
                                               re.search("ROTATION\s[^.]*DETECTED", t, re.IGNORECASE) or
                                               re.search("AREAS?\sOF\sROTATION", t, re.IGNORECASE) or
                                               re.search("(?<!IS\sA\s)(?<!AND\/OR\s)(?<!\sOR\s)TORNADO(?!\sWATCH)", t, re.IGNORECASE))
             else "OBSERVED" if p == "TO" and (re.search("REPORTED[^.]*\sTORNADO", t, re.IGNORECASE) or
                                               re.search("(?<!RADAR\s)OBSERVED[^.]*\sTORNADO", t, re.IGNORECASE) or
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
             for p, t in zip(tqdm(csv["PHENOMENA"]), normspacetxt)]
   print("Finding hail tags.")
   hailtag = [re.search("HAIL\s?SIZE\.\.\.((?:<|>)\d+(?:\.\d{1,2})?)", t, re.IGNORECASE).group(1) if re.search("HAIL\s?SIZE\.\.\.((?:<|>)\d+(?:\.\d{1,2})?)", t, re.IGNORECASE)
              else re.search("WIND...HAIL (?:<?|>?)\d\.?\d*(?:MPH|KTS|KNOTS) ((?:<?|>?)\d?\.?\d{0,2})(?:IN|INCH)", t, re.IGNORECASE).group(1) if re.search("WIND...HAIL (?:<?|>?)\d\.?\d*(?:MPH|KTS|KNOTS) ((?:<?|>?)\d?\.?\d{0,2})(?:IN|INCH)", t, re.IGNORECASE)
              else re.search("HAIL(?:\.\.\.)?\s?((?:<|>)?\d?(?:\.\d{1,2})+)\s?(?:IN|INCH)", t, re.IGNORECASE).group(1) if re.search("HAIL(?:\.\.\.)?\s?((?:<|>)?\d?(?:\.\d{1,2})+)\s?(?:IN|INCH)", t, re.IGNORECASE)
              else re.search("(\d+(?:\.\d{1,2})?)(?:\s|-)(?:IN|INCH)\s(?:DIAMETER\s|OR GREATER\s)?(?:SIZE[^.]*\s)?HAIL", t, re.IGNORECASE).group(1) if re.search("(\d+(?:\.\d{1,2})?)(?:\s|-)(?:IN|INCH)\s(?:DIAMETER\s|OR GREATER\s)?(?:SIZE[^.]*\s)?HAIL", t, re.IGNORECASE)
              else re.search("((?:\.|,)(?:(?:-|\s?)\w)+(?:-|\s?)SIZE[^.]*)\sHAIL", t, re.IGNORECASE).group(1).replace("-"," ") if re.search("((?:\.|,)(?:(?:-|\s?)\w)+(?:-|\s?)SIZE[^.]*)\sHAIL", t, re.IGNORECASE)
              else re.search("(HAIL[^.]*\sTO\s\w+\sSIZE[^.]*\.)", t, re.IGNORECASE).group(1).replace("-"," ") if re.search("(HAIL[^.]*TO\s\w+\sSIZE[^.]*\.)", t, re.IGNORECASE)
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
         print("No size found for ID {}: {}".format(csv["ID"].iloc[count], h))
         e = "-99900"
      htags.append(e)
      count+=1
   print("Assigning damage tags:")
   dmgtag = [re.search("TORNADO\sDAMAGE\sTHREAT\.{3}(CONSIDERABLE|CATASTROPHIC|SIGNIFICANT)", t, re.IGNORECASE).group(1) if p == "TO" and re.search("TORNADO\sDAMAGE\sTHREAT\.{3}(CONSIDERABLE|CATASTROPHIC|SIGNIFICANT)", t, re.IGNORECASE)
             else "TOREMERGENCY" if p == "TO" and re.search("TORNADO\sEMERGENCY", t, re.IGNORECASE)
             else "DESTRUCTIVE" if p != "TO" and ((float(re.sub(">|<", '', str(w))) >= 80 and p != "MA") or (float(re.sub(">|<", '', str(w))) >= 69.52 and p == "MA") or (float(re.sub(">|<", '', str(h))) >= 2.75))
             else "CONSIDERABLESV" if p != "TO" and ((float(re.sub(">|<", '', str(w))) >= 70 and p != "MA") or (float(re.sub(">|<", '', str(w))) >= 60.83 and p == "MA") or (float(re.sub(">|<", '', str(h))) >= 1.75))
             else -99900
             for p, h, w, t in zip(tqdm(csv["PHENOMENA"]), htags, windtag, normspacetxt)]
   csv["HAILTAG"]    = htags
   csv["TORNADOTAG"] = tortag
   csv["WINDTAG"]    = windtag
   csv["DAMAGETAG"]  = dmgtag

   csv.sort_values(['BEGIN_UNIX', 'END_UNIX'], ascending=[1, 1], inplace=True, ignore_index=True)

   csv["ETN"] = csv.groupby("WFO").cumcount() + 1
   csv["ID"] = ["{}-{}{}-{}".format(b[:4], w, p, str(e).zfill(3)) for b, w, e, p in zip(csv["BEGIN_TIME"], csv["WFO"], csv["ETN"], csv["PRODUCT"])]

   csv = csv[["ID","PRODUCT","PHENOMENA","WFO","ACTION","ETN",
              "BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX",
              "DURATION","WRN_TXT","HAILTAG","TORNADOTAG","WINDTAG",
              "DAMAGETAG","SPEED","DIRECTION","LOCATIONS","SIGNATURE",
              "CENTER","POLYGON","AREAKM2","geometry"]]
   #TODO: Add radar info and tags
   #csv = csv[["ID","PRODUCT","PHENOMENA","WFO","ETN",
   #           "BEGIN_TIME","END_TIME","BEGIN_UNIX","END_UNIX",
   #           "DURATION","WRN_TXT","HAILTAG","TORNADOTAG","WINDTAG",
   #           "DAMAGETAG","SPEED","DIRECTION","LOCATIONS","SIGNATURE",
   #           "RADAR", "DUALPOL","CENTER","POLYGON","AREAKM2","geometry"]]
   print("Writing file: {}".format(outputFileName))
   csv.to_csv("{}/{}.csv".format(outdir, outputFileName), index = False, na_rep=-99900)
   df = csv.drop(columns=["CENTER"])
   gdf = gpd.GeoDataFrame(df, geometry="geometry")
   gdf.set_crs(epsg=4326, inplace=True)
   gdf.to_file("{}/{}.shp".format(outdir, outputFileName))
   
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.")
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory where the text warning files are located.')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the shapefiles will be saved.')
   parser.add_argument('-o', metavar='outputFileName', type=str, nargs='?', default='', help='Output file name (default: [warnings])') 
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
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
      
   main(args.inputDir[0], args.outputDir[0], outputFileName = args.o)