import argparse, difflib, glob, pytz, re, time
import pandas as pd
import numpy as np
from calendar import timegm
from datetime import datetime, timedelta, timezone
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

def main(warningsFile, warningTextFolder, addToFile = False, applyCorrections = False, checkCountyFile = False):
   spanish_months = {
    'enero': "JAN", 'febrero': "FEB", 'marzo': "MAR", 'abril': "APR",
    'mayo': "MAY", 'junio': "JUN", 'julio': "JUL", 'agosto': "AUG",
    'septiembre': "SEP", 'octubre': "OCT", 'noviembre': "NOV", 'diciembre': "DEC"
    }
   timezone_pytz = {
    "UTC": "UTC",
    "GMT": "Etc/GMT",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "CSC": "America/Chicago",  # Assuming typo for CST/CDC
    "MST": "America/Denver",
    "MSTA": "US/Arizona",
    "MDT": "America/Denver",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "AKST": "America/Anchorage",
    "AKDT": "America/Anchorage",
    "HST": "Pacific/Honolulu",
    "SST": "Pacific/Pago_Pago",       # Samoa Standard Time (American Samoa)
    "CHST": "Pacific/Guam",           # Chamorro Standard Time (Guam, CNMI)
    "GST": "Pacific/Guam",            # Assuming you meant "Guam Standard Time"
    "AST": "America/Puerto_Rico",     # Atlantic Standard Time (Eastern Canada)
    "ADT": "America/Halifax",         # Atlantic Daylight Time
    "UNK": "UTC"                      # Fallback/Unknown
   }
   wfonames = {"ABQ": "Albuquerque NM", "ABR": "Aberdeen SD", "AKQ": "Wakefield VA", "ALY": "Albany NY", "AMA": "Amarillo TX", "APX": "Gaylord MI", "ARX": "La Crosse WI", "BGM": "Binghamton NY", "BIS": "Bismarck ND", "BMX": "Birmingham AL", "BOI": "Boise ID", "BOU": "Denver CO", "BOX": "Boston/Norton MA", "BRO": "Brownsville TX", "BTV": "Burlington VT", "BUF": "Buffalo NY", "CAE": "Columbia SC", "CAR": "Caribou ME", "CHS": "Charleston SC", "CLE": "Cleveland OH", "CRP": "Corpus Christi TX", "CTP": "State College PA", "CYS": "Cheyenne WY", "DDC": "Dodge City KS", "DLH": "Duluth MN", "DMX": "Des Moines IA", "DTX": "Detroit/Pontiac MI", "DVN": "Quad Cities IA IL", "EAX": "Kansas City/Pleasant Hill MO", "EKA": "Eureka CA", "EPZ": "El Paso Tx/Santa Teresa NM", "EWX": "Austin/San Antonio TX", "FFC": "Peachtree City GA", "FGF": "Grand Forks ND", "FGZ": "Flagstaff AZ", "FSD": "Sioux Falls SD", "FWD": "Fort Worth TX", "GGW": "Glasgow MT", "GID": "Hastings NE", "GJT": "Grand Junction CO", "GLD": "Goodland KS", "GRB": "Green Bay WI", "GRR": "Grand Rapids MI", "GSP": "Greenville-Spartanburg SC", "GYX": "Gray ME", "HFO": "Honolulu HI", "HGX": "Houston/Galveston TX", "HNX": "Hanford CA", "HUN": "Huntsville AL", "ICT": "Wichita KS", "ILM": "Wilmington NC", "ILN": "Wilmington OH", "ILX": "Lincoln IL", "IND": "Indianapolis IN", "IWX": "Northern Indiana", "JAN": "Jackson MS", "JAX": "Jacksonville FL", "JKL": "Jackson KY", "KEY": "Key West FL", "LBF": "North Platte NE", "LCH": "Lake Charles LA", "LIX": "New Orleans LA", "LKN": "Elko NV", "LMK": "Louisville KY", "LOT": "Chicago IL", "LOX": "Los Angeles/Oxnard CA", "LSX": "St Louis MO", "LUB": "Lubbock TX", "LWX": "Baltimore MD/Washington DC", "LZK": "Little Rock AR", "MAF": "Midland/Odessa TX", "MEG": "Memphis TN", "MFL": "Miami FL", "MFR": "Medford OR", "MHX": "Newport/Morehead City NC", "MKX": "Milwaukee/Sullivan WI", "MLB": "Melbourne FL", "MOB": "Mobile AL", "MPX": "Twin Cities/Chanhassen MN", "MQT": "Marquette MI", "MRX": "Morristown TN", "MSO": "Missoula MT", "MTR": "San Francisco CA", "OAX": "Omaha/Valley NE", "OHX": "Nashville TN", "OKX": "Upton NY", "OTX": "Spokane WA", "OUN": "Norman OK", "PAH": "Paducah KY", "PBZ": "Pittsburgh PA", "PDT": "Pendleton OR", "PHI": "Mount Holly NJ", "PQR": "Portland OR", "PSR": "Phoenix AZ", "PUB": "Pueblo CO", "RAH": "Raleigh NC", "REV": "Reno NV", "RLX": "Charleston WV", "RNK": "Blacksburg VA", "SEW": "Seattle WA", "SGF": "Springfield MO", "SGX": "San Diego CA", "SHV": "Shreveport LA", "SJT": "San Angelo TX", "SJU": "San Juan PR", "SLC": "Salt Lake City UT", "STO": "Sacramento CA", "TAE": "Tallahassee FL", "TBW": "Tampa Bay Ruskin FL", "TOP": "Topeka KS", "TSA": "Tulsa OK", "TWC": "Tucson AZ", "UNR": "Rapid City SD", "VEF": "Las Vegas NV", "TFX": "Great Falls MT", "BYZ": "Billings MT", "PIH": "Pocatello ID", "RIW": "Riverton WY", "PPG": "Pago Pago  AS", "PQE": "Micronesia Domain East", "PQW": "Micronesia Domain West", "GUM": "Tiyan GU", "AFC": "Anchorage AK", "AFG": "Fairbanks AK", "AJK": "Juneau AK"}
   otw = {
    "ALB": "ALY",
    "ROW": "ABQ",
    "AER": "AFC",
    "SAT": "EWX",
    "AUS": "EWX",
    "WBC": "LWX",
    "BWI": "LWX",
    "BIL": "BYZ",
    "BHM": "BMX",
    "ISN": "BIS",
    "CRW": "RLX",
    "CHI": "LOT",
    "YNG": "CLE",
    "DEN": "BOU",
    "DSM": "DMX",
    "DTW": "DTX",
    "ARB": "DTX",
    "ELP": "EPZ",
    "EKO": "LKN",
    "FAI": "AFG",
    "FLG": "FGZ",
    "FTW": "FWD",
    "APN": "APX",
    "GRI": "GID",
    "FAR": "FGF",
    "PWM": "GYX",
    "GTF": "TFX",
    "FAT": "HNX",
    "HI1": "HFO",
    "GLS": "HGX",
    "HOU": "HGX",
    "HSV": "HUN",
    "JNU": "AJK",
    "MCI": "EAX",
    "EYW": "KEY",
    "LSE": "ARX",
    "ESF": "LCH",
    "LAS": "VEF",
    "SPI": "ILX",
    "LIT": "LZK",
    "LAX": "LOX",
    "SDF": "LMK",
    "LBB": "LUB",
    "MEM": "MEG",
    "MIA": "MFL",
    "MKE": "MKX",
    "PHL": "PHI",
    "BNA": "OHX",
    "NEW": "LIX",
    "HAT": "MHX",
    "OKC": "OUN",
    "VTN": "LBF",
    "FWA": "IWX",
    "BOS": "BOX",
    "OMA": "OAX",
    "EVV": "PAH",
    "ATL": "FFC",
    "PHX": "PSR",
    "PIT": "PBZ",
    "PDX": "PQR",
    "MLI": "DVN",
    "RDU": "RAH",
    "RAP": "UNR",
    "RNO": "REV",
    "SAC": "STO",
    "SAN": "SGX",
    "SFO": "MTR",
    "SEA": "SEW",
    "GEG": "OTX",
    "STL": "LSX",
    "TLH": "TAE",
    "TUS": "TWC",
    "TUL": "TSA",
    "MSP": "MPX",
    "NYC": "OKX"
   }
   otwreverse = {v: k for k, v in otw.items()}
   otwreverse["EWX"] = "SAT|AUS"
   otwreverse["LWX"] = "WBC|BWI"
   otwreverse["DTX"] = "DTW|ARB"
   otwreverse["HGX"] = "GLS|HOU"
   year = warningsFile[warningsFile.rfind('/')-4:warningsFile.rfind('/')]
   allfiles = glob.glob(f"{warningTextFolder}/{year}/*.txt")
   allfiles = allfiles + glob.glob(f"{warningTextFolder}/SMWs/{year}/*.txt")
   allfiles = [a for a in allfiles if "SPN_" not in a]
   filedates = [p[p.rfind('_')+1:p.rfind('.')] for p in allfiles]
   strfiles = " ".join(allfiles)
   filedates = [p[:8] + '-' + p[8:] for p in filedates]
   warnings = pd.read_csv(warningsFile, encoding="utf8", na_values=["-99900", -99900])
   warnings = warnings[warnings["DURATION"] < 10000]
   warnings["WFO"] = [w if w not in otw.keys() else otw[w] for w in warnings["WFO"]]
   orig  = sorted(glob.glob(warningsFile[:warningsFile.rfind('/')] + '/' + year + "_warnings.csv", recursive=True))[0]
   origwarnings = pd.read_csv(orig, encoding="utf8", na_values=["-99900", -99900])
   cbfile = glob.glob("{}/*_cb_2.csv".format(warningsFile[:warningsFile.rfind('/')]))
   if cbfile and path.exists(cbfile[0]):
      cb = pd.read_csv(cbfile[0], encoding="utf8", na_values=["-99900", -99900])
   if warnings["WRN_TXT"].isna().sum() > 0:
      if int(year) > 2004:
         dates = np.array([datetime.strptime(i, '%Y%m%d-%H%M').strftime('%Y%m%d%H%M') for i in warnings["BEGIN_TIME"]])
         patterns = {id: re.compile("{}/{}/{}{}_{}\.txt".format(warningTextFolder, year, id[5:8], id[8:11], d)) if id[5:8] != "SMW"
               else re.compile("{}/SMWs/{}/{}{}_{}\.txt".format(warningTextFolder, year, id[5:8], id[8:11], d))
               for id, txt, d in zip(warnings["ID"], warnings["WRN_TXT"], dates) if pd.isnull(txt)}
      else:
         dates = np.array([datetime.strptime(i, '%Y%m%d-%H%M').strftime('%Y%m%d%H%M') for i in warnings["BEGIN_TIME"]])
         smw = ["{}/SMWs".format(warningTextFolder) if p == "SMW" else warningTextFolder for p in warnings["PRODUCT"]]
         otwreversekeys = np.array(list(otwreverse.keys()))
         patterns = {id: re.compile("{}/{}/{}(?:{}|{})_{}\.txt".format(s, year, id[5:8], id[8:11], otwreverse[id[8:11]], d)) if id[8:11] in otwreversekeys
                     else re.compile("{}/{}/{}{}_{}\.txt".format(s, year, id[5:8], id[8:11], d))
                     for id, txt, d, s in zip(warnings["ID"], warnings["WRN_TXT"], dates, smw) if pd.isnull(txt)}
      print("\n\n-------------------------\n\n")
      print("Matching file names:")
      filenames = {id : re.findall(p, strfiles) for id, p in tqdm(patterns.items())}
      filenameslen = {id : f for id, f in filenames.items() if len(f) != 1}
      if filenameslen:
         print("\n\n-------------------------\n\n")
         print("Missing text with no matching text file or more than one:")
         print(filenameslen)         
         warns = warnings[warnings["ID"].isin(filenameslen.keys())].sort_values(["ID"]).copy()
         warns["WFO2"] = [otwreverse[x] if x in otwreversekeys else x for x in warns["WFO"]]
         warns["PFULL"] = ["TORNADO" if x == "TOR" else "SEVERE THUNDERSTORM" if x == "SVR" else "SPECIAL MARINE" for x in warns["PRODUCT"]]         
         print(warns[["ID", "BEGIN_TIME", "END_TIME", "WFO2"]])
         cbs = [cb[(cb["WFO"] == w) & (cb["BEGIN_TIME"] == b)] for w, b in zip(warns["WFO"], warns["BEGIN_TIME"])]
         wrntxt = {"{}/{}/{}{}_{}.txt".format(warningTextFolder, year, p, w, datetime.strptime(b, '%Y%m%d-%H%M').strftime('%Y%m%d%H%M')) :
                   '000 \nWXUS5X K{}/{} {}\n{}{}/{}\n{}-{}-\n\nBULLETIN - EAS ACTIVATION REQUESTED\n{} WARNING\nNATIONAL WEATHER SERVICE {}\n{}\n\nNO TEXT AVAILABLE'.format(
                     w, w2, datetime.strptime(b, '%Y%m%d-%H%M').strftime('%d%H%M'), p, w, w2, "-".join(c["UGC"].str.replace("-", "", regex=False).values),
                     datetime.strptime(e, '%Y%m%d-%H%M').strftime('%d%H%M'), f, wfonames[w], datetime.strptime(b, '%Y%m%d-%H%M').strftime('%I%M %p UTC %a %b %d %Y')).upper()
                   for c, w, w2, b, e, p, f in zip(cbs, warns["WFO"], warns["WFO2"], warns["BEGIN_TIME"], warns["END_TIME"], warns["PRODUCT"], warns["PFULL"])}
         for i, t in wrntxt.items():
            with open(i, "w") as f:
               f.write(t)
            print(t + '\n----------\n')
      texts = {id: open(f[0]).read() if f and path.exists(f[0]) else None for id, f in filenames.items()}
      print("\n\n-------------------------\n\n")
      print("Number of missing text before: {}".format(warnings["WRN_TXT"].isna().sum()))
      warnings["WRN_TXT"] = [w if pd.notnull(w) else texts[id] if id in texts.keys() else pd.NA for w, id in zip(warnings["WRN_TXT"], warnings["ID"])]
      print("Number of missing text after: {}".format(warnings["WRN_TXT"].isna().sum()))
      print("\n\n-------------------------\n\n")
   warnings["WRN_TXT"] = warnings["WRN_TXT"].str.strip()
   if "---" in warnings["ETN"].values:
      print("Fix ETNs before running.")
      print(warnings[warnings["ETN"] == "---"])
      exit()
   datereg = re.compile("\d{3,4}\s?(?:am|pm)\s[a-z]{3,4}\s?(?:\(\d{3,4}\s?(?:am|pm)\s[a-z]{3,4}\))?\s[a-z]{3}\s[a-z]{3}\s\d{1,2}\s\d{4}", re.IGNORECASE)
   # txtlookup = [re.findall(datereg, w)[0] if re.findall(datereg, w)
   #              else w for w in warnings["WRN_TXT"] if pd.notnull(w)]
   notinwarntxt = {}
   if checkCountyFile and cbfile and path.exists(cbfile[0]):
      bulist = np.array(warnings["BEGIN_UNIX"].values)
      notinwarn = [cb[cb["BEGIN_UNIX"] == u] for u in cb["BEGIN_UNIX"] if u not in bulist]
      if notinwarn:
         print("\n\n-------------------------\n\n")
         print("Rows for cb warnings not in overall warning file:\n")
         for i in notinwarn: print(i)
      cbdates = np.array([i["BEGIN_TIME"].values[0] for i in notinwarn])
      cbprod  = np.array([i["PRODUCT"].values[0] for i in notinwarn])
      niwpatterns = [re.compile("{}/{}/{}[A-Z]{{3}}_{}\.txt".format(warningTextFolder, year, typ, d)) for typ, d in zip(cbprod, cbdates)]
      niwfilenames = [re.findall(p, strfiles) for p in niwpatterns]
      if niwfilenames:
         print("\n\n-------------------------\n\n")
         print("File names for cb warning text not in overall warning file:\n")
         for i in niwfilenames: print(i)
      niwfilenames = [f[0] if len(f) > 0 else None for f in niwfilenames]
      niwtexts = [open(f).read().strip() if f is not None and path.exists(f) else None for f in niwfilenames]
      print("{} warnings to add from cb files".format(len(niwtexts)))
      if niwtexts:
         print("\n\n-------------------------\n\n")
         print("Cb warning text not in overall warning file:\n")
         for i in niwtexts: print(i + '\n----------\n')
      alldates = np.array(["{}{}_{}{}".format(p, w, t[:8], t[-4:]) for t, w, p in zip(warnings["BEGIN_TIME"], warnings["WFO"], warnings["PRODUCT"])])
      cbdates  = np.array(["{}{}_{}{}".format(p, w, t[:8], t[-4:]) for t, w, p in zip(cb["BEGIN_TIME"], cb["WFO"], cb["PRODUCT"])])
      alldates = np.concatenate((alldates, cbdates))
      fileids = [f[f.rfind('/')+1:f.rfind('.')] for f in allfiles]
      print("\n\n-------------------------\n\n")
      print("Reading in missing files:")
      txtdates = {id: open(f).read().strip() for id, f in zip(tqdm(fileids), allfiles) if id not in alldates}
      # txtdates = {d: f for d, f in txtdates.items() if f not in niwtexts and all(w not in f for w in txtlookup)}
   else:
      alldates = np.array(["{}{}_{}{}".format(p, w, t[:8], t[-4:]) for t, w, p in zip(warnings["BEGIN_TIME"], warnings["WFO"], warnings["PRODUCT"])])
      _, counts = np.unique(alldates, return_counts=True)
      dups = np.unique(alldates)[counts > 1]
      # urls = ["https://mesonet.agron.iastate.edu/wx/afos/p.php?pil={}&e={}".format(d[:d.find('_')], d[d.find('_')+1:]) for d in dups]
      duplicates = ["{}-2".format(x) for x in dups]
      alldates = np.array(list(set(alldates)) + duplicates)
      fileids = [f[f.rfind('/')+1:f.rfind('.')] for f in allfiles]
      # duptimes = [f[:f.find("-")] for f in fileids if "-" in f]
      # alldates = [a for a in alldates if a not in duptimes]
      print("\n\n-------------------------\n\n")
      print("Reading in missing files:")
      txtdates = {id: open(f).read().strip() for id, f in zip(tqdm(fileids), allfiles) if id not in alldates}
      # if len(txtdates) > 0:
      #    print(txtdates.keys())
      #    print([id for id in txtdates.keys() if "-" in id])
      print("\n\n-------------------------\n\n")
      print("{} text files with no matching warnings first pass.".format(len(txtdates)))
      # txtdates = {d: f for d, f in txtdates.items() if all(w not in f for w in txtlookup)}
   print("\n\n-------------------------\n\n")
   print("{} text files with no matching warnings.".format(len(txtdates)))
   if len(txtdates) > 0:
      iemtxt = [f for d, f in txtdates.items()]
      datereg = re.compile("(\d{3,4})\s?(am|pm)\s([a-z]{3,4})\s?(?:\(\d{3,4}\s?(?:am|pm)\s[a-z]{3,4}\))?\s[a-z]{3}\s([a-z]{3})\s(\d{1,2})\s(\d{4})", re.IGNORECASE)
      spanishreg = re.compile("(\d{3,4})\s?(am|pm)\s([a-z]{3,4})\s(?:[a-z]{3,9})\s(\d{1,2})\s(?:de\s)?([a-z]{3,10})\s(?:de\s)?(\d{4})", re.IGNORECASE)
      endreg = re.compile("\d{3}-\d{2}(\d{4})")
      idreg = re.compile("[A-Z]{1}[A-Z]{3}\.[A-Z]{2}\.[A-Z]{1}\.(\d{4})\.\d{6}T\d{4}Z-\d{6}T\d{4}Z")
      azreg = re.compile("national\sweather\sservice\s\w+\sAZ", flags=re.IGNORECASE)
      preidreg = re.compile("\s((?:SVR|TOR|SMW)[A-Z]{3})\s")
      zonereg = re.compile("([A-Z]{2}(?:C|Z)(?:\d{3}(?:-|>))+)")
      notidtxt = [w for w in iemtxt if pd.isnull(w) or not idreg.search(w)]
      notidtxt = [w for w in notidtxt if "SPN" not in w]
      corrections = [txt for txt in iemtxt if txt and (".COR." in txt or "CORRECTED" in txt)]
      print("{} are corrections.".format(len(corrections)))
      if int(year) < 2006:
         idtxt = [w for w in iemtxt if w and preidreg.search(w)]
         begdates = [list(datereg.search(w).groups()) if datereg.search(w) else list(spanishreg.search(w).groups()) for w in idtxt if w and (datereg.search(w) or spanishreg.search(w))]
         az = [True if azreg.search(w) or ("azc" in w.lower() and "mst" in w.lower()) else False for w in idtxt if w and (datereg.search(w) or spanishreg.search(w))]
         enddates = [endreg.search(w).group(1) if endreg.search(w) else None for w in idtxt if w and datereg.search(w)]
         noenddates = [idtxt[i] for i, e in enumerate(enddates) if e is None]
         tzs = [pytz.timezone(timezone_pytz[s[2]]) if not a else pytz.timezone(timezone_pytz["MSTA"]) for s, a in zip(begdates, az)]
         # print(begdates[10345:10360])
         # print(enddates[10345:10360])
         begdates = [((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], s[3], s[4].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) if len(s[4]) < 4 else
            ((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], spanish_months[s[4].lower()], s[3].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) for s, t in zip(begdates, tzs)]
         # enddates = [datetime.strptime("{} {} {} {}".format(b.year, str(b.month).zfill(2), str(b.day).zfill(2), e), "%Y %m %d %H%M").replace(tzinfo=timezone.utc) if e else None for b, e in zip(tqdm(begdates), enddates)]
         enddates = [datetime.strptime("{} {} {} {}".format(b.year, str(b.month).zfill(2), str(b.day).zfill(2), e), "%Y %m %d %H%M").replace(tzinfo=timezone.utc) if e else None for b, e in zip(begdates, enddates)]
         enddates = [(e + timedelta(days=1)).strftime("%Y%m%d-%H%M") if e and e < b else e.strftime("%Y%m%d-%H%M") if e else None for b, e in zip(begdates, enddates)]
         begdates = [d.strftime("%Y%m%d-%H%M") for d in begdates]
         txtids = [preidreg.search(w).group(1) for id, w in txtdates.items() if w and preidreg.search(w)]
         # txtids = [preidreg.search(w).group(1) for id, w in txtdates.items() if w and preidreg.search(w) and (datereg.search(w) or spanishreg.search(w))]
         if len(begdates) != len(txtids):
            print("check on data")
            print("len(begdates) = {}".format(len(begdates)))
            print("len(txtids) = {}".format(len(txtids)))
            missdt = [w for w in idtxt if w and not (datereg.search(w) or spanishreg.search(w))]
            for i in missdt: print(i + '\n')
            # print("len(txtids2) = {}".format(len(txtids2)))
            exit()
         txtids = ["{}-{}-{}_{}Z".format(year, t, b, e) for t, b, e in zip(txtids, begdates, enddates)]
         txtids = [x if x[8:11] not in otw.keys() else "{}{}{}".format(x[:8], otw[x[8:11]], x[11:]) for x in txtids]
         # print("Possible warning IDs:")
         # print(txtids)
         ids = np.array(["{}-{}{}-{}_{}Z".format(year, p, w, b, e) if w not in otw.keys() else "{}-{}{}-{}_{}Z".format(year, p, otw[w], b, e) for p, w, b, e in zip(warnings["PRODUCT"], warnings["WFO"], warnings["BEGIN_TIME"], warnings["END_TIME"])])
         notinwarnid = [id for id, txt in zip(txtids, idtxt) if id not in ids and (".COR." not in txt and "CORRECTED" not in txt)]
         notinwarntxt = {id : txt for id, txt in zip(txtids, idtxt) if id not in ids and (".COR." not in txt and "CORRECTED" not in txt)}
         begdates = [id[12:25] for id in notinwarntxt.keys()]
         enddates = [id[26:39] for id in notinwarntxt.keys()]
         possdups = [txt for id, txt in zip(txtids, idtxt) if id in ids and (".COR." not in txt and "CORRECTED" not in txt)]
      else:
         idtxt = [w for w in iemtxt if w and idreg.search(w)]
         txtids = {id: idreg.search(w).group(1) for id, w in txtdates.items() if w and idreg.search(w)}
         txtids = ["{}-{}-{}".format(year, id[:id.find("_")], t) for id, t in txtids.items()]
         ids = np.array(warnings["ID"].values)
         begdates = [list(datereg.search(w).groups()) if datereg.search(w) else list(spanishreg.search(w).groups()) for w in iemtxt if w and (datereg.search(w) or spanishreg.search(w))]
         az = [True if azreg.search(w) or ("azc" in w.lower() and "mst" in w.lower()) else False for w in iemtxt if w and (datereg.search(w) or spanishreg.search(w))]
         enddates = [endreg.search(w).group(1) if endreg.search(w) else None for w in iemtxt if w and datereg.search(w)]
         noenddates = [iemtxt[i] for i, e in enumerate(enddates) if e is None]
         tzs = [pytz.timezone(timezone_pytz[s[2]]) if not a else pytz.timezone(timezone_pytz["MSTA"]) for s, a in zip(begdates, az)]
         begdates = [((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], s[3], s[4].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) if len(s[4]) < 4 else
                     ((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], spanish_months[s[4].lower()], s[3].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) for s, t in zip(begdates, tzs)]
         enddates = [datetime.strptime("{} {} {} {}".format(b.year, str(b.month).zfill(2), str(b.day).zfill(2), e), "%Y %m %d %H%M").replace(tzinfo=timezone.utc) if e else None for b, e in zip(begdates, enddates)]
         enddates = [(e + timedelta(days=1)).strftime("%Y%m%d-%H%M") if e and e < b else e.strftime("%Y%m%d-%H%M") if e else None for b, e in zip(begdates, enddates)]
         begdates = [d.strftime("%Y%m%d-%H%M") for d in begdates]
         notinwarnid = [id for id, txt in zip(txtids, idtxt) if id not in ids and (".COR." not in txt and "CORRECTED" not in txt)]
         notinwarntxt = {id : txt for id, txt in zip(txtids, idtxt) if id not in ids and (".COR." not in txt and "CORRECTED" not in txt)}
         possdups = [txt for id, txt in zip(txtids, idtxt) if id in ids and (".COR." not in txt and "CORRECTED" not in txt)]
         if applyCorrections:
            notinwarntxt = {id : txt for id, txt in zip(txtids, idtxt) if (".COR." not in txt and "CORRECTED" not in txt)}
            begdates = [list(datereg.search(w).groups()) if datereg.search(w) else list(spanishreg.search(w).groups()) for id, w in notinwarntxt.items() if w and (datereg.search(w) or spanishreg.search(w))]
            enddates = [endreg.search(w).group(1) if endreg.search(w) else None for id, w in notinwarntxt.items() if w and datereg.search(w)]
            az = [True if azreg.search(w) or ("azc" in w.lower() and "mst" in w.lower()) else False for w in iemtxt if w and (datereg.search(w) or spanishreg.search(w))]
            tzs = [pytz.timezone(timezone_pytz["MSTA"]) if a and s[2] == "MST" else pytz.timezone(timezone_pytz[s[2]]) for s, a in zip(begdates, az)]
            begdates = [((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], s[3], s[4].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) if len(s[4]) < 4 else
                         ((t.localize(datetime.strptime("{} {} {} {} {}".format(s[0].zfill(4), s[1], spanish_months[s[4].lower()], s[3].zfill(2), s[5]), "%I%M %p %b %d %Y"))).astimezone(pytz.utc)) for s, t in zip(begdates, tzs)]
            enddates = [datetime.strptime("{} {} {} {}".format(b.year, str(b.month).zfill(2), str(b.day).zfill(2), e), "%Y %m %d %H%M").replace(tzinfo=timezone.utc) if e else None for b, e in zip(begdates, enddates)]
            enddates = [(e + timedelta(days=1)).strftime("%Y%m%d-%H%M") if e and e < b else e.strftime("%Y%m%d-%H%M") if e else None for b, e in zip(begdates, enddates)]
            begdates = [d.strftime("%Y%m%d-%H%M") for d in begdates]
      print("{} have IDs unique to the text (ETN not found in warning file).".format(len(notinwarnid)))
      print("{} have IDs.".format(len(idtxt)))
      nondates = [w for w in iemtxt if pd.isnull(w) or (not datereg.search(w) and not spanishreg.search(w))]
      # nondates = [w for w in nondates if "SPN" not in w]
      noenddates = [begdates[i] for i, e in enumerate(noenddates) if e is None]
      print("{} of these has/have normal date format.".format(len(begdates)))
      print("{} of these has/have something wrong with the end date.".format(len(noenddates)))
      if notidtxt and int(year) > 2004:
         print("\n\n-------------------------\n\n")
         print("Text for files without ID:\n")
         for i in notidtxt: print(i + '\n----------\n')
      if possdups:
         print("\n\n-------------------------\n\n")
         print("Text for files with possible duplicates ({}):\n".format(len(possdups)))
         for i in possdups: print(i + '\n----------\n')
      if corrections:
         print("\n\n-------------------------\n\n")
         print("Text for files with corrections:\n")
         for i in corrections: print(i + '\n----------\n')
      if nondates:
         print("\n\n-------------------------\n\n")
         print("Text for files with no dates:\n")
         for i in nondates: print(i + '\n----------\n')
      if noenddates:
         print("\n\n-------------------------\n\n")
         print("Dates for files with no end dates:\n")
         for i in noenddates: print(i + '\n----------\n')
   if notinwarntxt:
      print("\n\n-------------------------\n\n")
      print("Text for files with no warning:\n")
      for d, i in notinwarntxt.items(): print(d + '\n' + i + '\n----------\n')
   else:
      print("notinwarntxt empty.")
   if addToFile and notinwarntxt:
      txt = pd.DataFrame()
      for id, w in notinwarntxt.items():
         if w and datereg.search(w):  # only those that passed datereg
            if not endreg.search(w):
                  print(f"[WARN] No END match for id={id}: {w}")
      txt["BEGIN_TIME"] = begdates
      txt["END_TIME"]   = enddates
      txt["BEGIN_UNIX"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in txt["BEGIN_TIME"]]
      txt["END_UNIX"]   = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in txt["END_TIME"]]
      txt["DURATION"]   = (txt["END_UNIX"] - txt["BEGIN_UNIX"]) // 60
      txt["ID"]         = [id for id, w in notinwarntxt.items()]
      print("\n\n-------------------------\n\n")
      print("IDs added:")
      for id in sorted(txt["ID"].values): print(id)
      print("\n\n-------------------------\n\n")
      txt["WFO"]        = [id[8:11] if id[8:11] not in otw.keys() else otw[id[8:11]] for id in txt["ID"]]
      print(txt)
      txt["PRODUCT"]    = [id[5:8] for id in txt["ID"]]
      txt["WRN_TXT"]    = [w for id, w in notinwarntxt.items()]
      if int(year) < 2006:
         txt["ID"] = pd.NA
         txt["ETN"] = pd.NA
         if int(year) == 2005:
            txt["ETN"] = [pd.NA if not idreg.search(w) else idreg.search(w).group(1) for w in txt["WRN_TXT"]]
      else:
         txt["ETN"] = [int(id[12:]) for id in txt["ID"]]
      txt["PHENOMENA"]  = [p[:2] if p != "SMW" else "MA" for p in txt["PRODUCT"]]
      latlonreg = re.compile("LAT\.\.\.LON\s?(?:\d{4,5}\s+)+")
      txt["POLYGON"] = [",".join([n if i % 2 == 0 else f"-{n}" for i, n in enumerate(re.findall(r"\d{4,5}", m.group(0)))]) if (m := latlonreg.search(t)) else None for t in txt["WRN_TXT"]]
      mergedDf = warnings.set_index("ID").join(txt.set_index("ID"), lsuffix="_old", rsuffix="_new", how="inner")
      oldCols = [c[:-4] for c in mergedDf.filter(like="_old").columns]
      changes = []
      for idVal, row in mergedDf.iterrows():
         changedCols = []
         for col in oldCols:
            oldVal = row[f"{col}_old"]
            newVal = row[f"{col}_new"]
            if pd.isna(oldVal) and pd.isna(newVal):
               continue
            if str(oldVal).strip() != str(newVal).strip():
               changedCols.append(col)
         if changedCols:
            entry = {"ID": idVal, "ChangedColumns": changedCols}
            for col in changedCols:
               entry[f"{col}Old"] = row[f"{col}_old"]
               entry[f"{col}New"] = row[f"{col}_new"]
            changes.append(entry)
      changesDf = pd.DataFrame(changes)
      print("Rows replaced ({}):\n".format(len(changesDf)))
      for _, row in changesDf.iterrows():
         print(f"ID {row['ID']} changed:")
         for col in row["ChangedColumns"]:
            if col == "WRN_TXT":
               print(f"   {col} diff:\n   {colorDiff(row[f'{col}Old'], row[f'{col}New'])}")
            else:
               print(f"   {col}: {row[f'{col}Old']} → {row[f'{col}New']}")
         print('\n----------\n')
      print("\n\n-------------------------\n\n")
      print("{} warnings before adding anything".format(len(warnings)))      
      warnings = pd.concat([warnings, txt], ignore_index = True)
      warnings["wrntxtnospace"] = warnings["WRN_TXT"].str.replace(r"\s+", "", regex=True)
      duplicates1 = warnings[warnings.duplicated(subset="wrntxtnospace", keep=False)]
      print("{} warnings after adding".format(len(warnings)))
      warnings = warnings.drop_duplicates(subset="wrntxtnospace", keep="last")
      print("{} warnings after removing duplicate text".format(len(warnings)))
      if int(year) < 2006:
         warnings["ETN"] = pd.to_numeric(warnings["ETN"], errors="coerce")
         warnings["max_etn"] = warnings.groupby(["PRODUCT", "WFO"])["ETN"].transform("max").fillna(0)
         warnings["missing_rank"] = warnings.groupby(["PRODUCT", "WFO"])["ETN"].transform(make_missing_rank)
         warnings["ETN"] = warnings["ETN"].fillna(warnings["max_etn"] + warnings["missing_rank"])
         warnings["ETN"] = warnings["ETN"].astype(int)
         warnings = warnings.drop(columns=["max_etn", "missing_rank"])
         warnings["ID"] = ["{}-{}{}-{}".format(year, p, w, str(e).zfill(4)) for w, e, p in zip(warnings["WFO"], warnings["ETN"], warnings["PRODUCT"])]
      warnings.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
      print("{} warnings added overall".format(len(warnings)-len(origwarnings)))
      duplicates2 = warnings[warnings.duplicated(subset="ID", keep=False)]
      if int(year) > 2004:
         warnings = warnings.drop_duplicates(subset="ID", keep="last")
      warnings["COUNTIES"] = warnings["WRN_TXT"].str.extract(zonereg, expand=False)
      warnings["has_rra_cca"] = warnings["WRN_TXT"].str.contains(r"\b(?:RRA|CCA)\b", case=False, na=False)
      mask_group_has_rra_cca = warnings.groupby(["BEGIN_TIME", "WFO", "COUNTIES", "PRODUCT"])["has_rra_cca"].transform("any")
      duplicates3 = warnings[mask_group_has_rra_cca & warnings.duplicated(subset=["BEGIN_TIME", "WFO", "COUNTIES", "PRODUCT"], keep=False)].copy()
      warnings = warnings[~(mask_group_has_rra_cca & warnings.duplicated(subset=["BEGIN_TIME", "WFO", "COUNTIES", "PRODUCT"]))].copy()
      print("{} warnings after removing duplicate IDs".format(len(warnings)))
      if len(duplicates1) > 0:
         print("Duplicate text:")
         print(duplicates1[["ID", "BEGIN_TIME", "WRN_TXT"]])
      if len(duplicates2) > 0:
         print("Duplicate IDs:")
         print(duplicates2[["ID", "BEGIN_TIME", "WRN_TXT"]])
      if len(duplicates3) > 0:
         print("Duplicate time+wfo:")
         print(duplicates3[["ID", "BEGIN_TIME", "WRN_TXT"]])
      warnings = warnings.drop(columns=["wrntxtnospace", "has_rra_cca", "COUNTIES"])
      if int(year) < 2005:
         warnings = warnings.sort_values(by=['PRODUCT', 'WFO', 'BEGIN_UNIX'])
         warnings['ETN'] = warnings.groupby(['PRODUCT', 'WFO']).cumcount() + 1
         warnings["ID"] = ["{}-{}{}-{}".format(b[:4], p, w, str(e).zfill(4)) for b, w, e, p in zip(warnings["BEGIN_TIME"], warnings["WFO"], warnings["ETN"], warnings["PRODUCT"])]
      warnings.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
      warnings.to_csv(warningsFile + "test.csv", index = False, na_rep=-99900)
   # elif warnings["WRN_TXT"].isna().sum() > 0:
   #    warnings.sort_values(['BEGIN_UNIX', 'END_UNIX', "ETN"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
   #    warnings.to_csv(warningsFile + "test.csv", index = False, na_rep=-99900)
   return 0

def colorDiff(oldText, newText):
   RED = "\033[91m"
   GREEN = "\033[92m"
   RESET = "\033[0m"
   oldLines = oldText.splitlines()
   newLines = newText.splitlines()
   
   # Make diff of lines (align lines first)
   sm = difflib.SequenceMatcher(None, oldLines, newLines)
   result = []

   for tag, i1, i2, j1, j2 in sm.get_opcodes():
      if tag == "equal":
         result.extend(oldLines[i1:i2])
      elif tag == "replace" or tag == "delete" or tag == "insert":
         # Process each line pair individually if both exist
         oldChunk = oldLines[i1:i2]
         newChunk = newLines[j1:j2]
         maxLen = max(len(oldChunk), len(newChunk))
         for k in range(maxLen):
            oldLine = oldChunk[k] if k < len(oldChunk) else ""
            newLine = newChunk[k] if k < len(newChunk) else ""
            
            # Word-level diff per line
            oldWords = re.findall(r'\S+|\s+', oldLine)
            newWords = re.findall(r'\S+|\s+', newLine)
            
            # Extract words only (skip pure spaces for diffing)
            oldWordTokens = [t for t in oldWords if not t.isspace()]
            newWordTokens = [t for t in newWords if not t.isspace()]
            
            lineDiff = []
            wordIter = iter(oldWords)
            for token in difflib.ndiff(oldWordTokens, newWordTokens):
               word = token[2:]
               if "^" in word:
                  continue
               # Consume leading spaces
               ws = ""
               while True:
                  try:
                     t = next(wordIter)
                     if t.isspace():
                        ws += t
                     else:
                        break
                  except StopIteration:
                     break
               if token.startswith("- "):
                  lineDiff.append(" " + f"{RED}{word}{RESET}")
               elif token.startswith("+ "):
                  lineDiff.append(" " + f"{GREEN}{word}{RESET}")
               else:
                  lineDiff.append(ws + word)
            
            # Add remaining spaces
            for t in wordIter:
               lineDiff.append(t)
            
            result.append("".join(lineDiff))
   
   return "\n   ".join(result)

def make_missing_rank(s):
   ranks = np.zeros(len(s), dtype=int)
   if s.isna().any():
      ranks[s.isna()] = np.arange(1, s.isna().sum() + 1)
   return ranks

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in warning csv and adds ETN and fixes IDs.\
   \n Usage: {} <path_to_csv>")
   parser.add_argument("warningsFile",       type=str, nargs=1, help="File with warnings.")
   parser.add_argument("warningsTextFolder", type=str, nargs=1, help="Folder with warning text.")
   parser.add_argument("-a", metavar="addToFile",        type=bool, nargs="?", default=False, help="Add warnings from text to original warning file (default: False)")    
   parser.add_argument("-c", metavar="applyCorrections", type=bool, nargs="?", default=False, help="Add corrections for duplicate ID warnings from text to original warning file (default: False)")    
   parser.add_argument("-f", metavar="checkCountyFile",  type=bool, nargs="?", default=False, help="Use cb file to find missing warnings (default: False)")    
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.warningsFile[0]):
      print("Input file {} does not exist. Exiting.".format(args.warningsFile[0]))
      exit()
   if not path.exists(args.warningsTextFolder[0]):
      print("Input directory {} does not exist. Exiting.".format(args.warningsTextFolder[0]))
      exit()   
   main(args.warningsFile[0], args.warningsTextFolder[0], addToFile = args.a, applyCorrections = args.c, checkCountyFile = args.f)