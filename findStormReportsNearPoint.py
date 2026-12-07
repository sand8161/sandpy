#############################################################################
#
# Example command: python findStormReportsNearPoint.py -t 10 39.7392,-104.9903 /localdata/data/csv/2025_Storm_Reports.csv /localdata/data
#
# Author:      Thea Sandmael - 20190514
# Last edited: 20261207 - Thea Sandmael
#
#############################################################################

import sys, argparse, re, csv
from datetime import datetime, timedelta, timezone
import pandas as pd
import numpy as np
from os import path, makedirs
from sys import argv
from tqdm import tqdm


def parseTimestamp(value):
   if pd.isna(value):
      return pd.NaT
   try:
      numeric = float(value)
      if np.isfinite(numeric):
         if abs(numeric) >= 1e12:
            return pd.to_datetime(numeric, unit="ms", errors="coerce", utc=True)
         if abs(numeric) >= 1e9:
            return pd.to_datetime(numeric, unit="s", errors="coerce", utc=True)
   except (TypeError, ValueError):
      pass
   parsed = pd.to_datetime(value, format="%Y%m%d-%H%M", errors="coerce", utc=True)
   if pd.isna(parsed):
      parsed = pd.to_datetime(value, errors="coerce", utc=True)
   return parsed


def parseTimestampSeries(series):
   numeric = pd.to_numeric(series, errors="coerce")
   unixMillis = numeric.abs().ge(1e12)
   unixSeconds = numeric.abs().ge(1e9) & ~unixMillis

   parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns, UTC]")
   parsed.loc[unixMillis] = pd.to_datetime(numeric.loc[unixMillis], unit="ms", utc=True)
   parsed.loc[unixSeconds] = pd.to_datetime(numeric.loc[unixSeconds], unit="s", utc=True)

   textMask = ~(unixMillis | unixSeconds)
   formatted = pd.to_datetime(series.loc[textMask], format="%Y%m%d-%H%M", errors="coerce", utc=True)
   fallback = pd.to_datetime(series.loc[textMask], errors="coerce", utc=True)
   parsed.loc[textMask] = formatted.fillna(fallback)
   return parsed


def findColumn(columns, candidates):
   normalized = {str(column).strip().lower().replace("_", ""): column for column in columns}
   for candidate in candidates:
      key = candidate.lower().replace("_", "")
      if key in normalized:
         return normalized[key]
   return None


def parsePoint(value):
   if pd.isna(value):
      return None
   clean = re.sub(r"[^0-9+\-.,]", "", str(value))
   if "," not in clean:
      return None
   lat, lon = clean.split(",", 1)
   try:
      return float(lat), float(lon)
   except ValueError:
      return None


def readInputRows(inputFile, fallbackPoint=None, startTime=None, endTime=None):
   try:
      settings = pd.read_csv(inputFile, encoding="ISO-8859-1")
   except OSError as err:
      raise RuntimeError("***ERROR READING INPUT CSV FILE***: {}\n{}".format(inputFile, err))

   startCol = findColumn(settings.columns, [
      "beginTimestamp", "startTimestamp", "beginUnix", "startTime", "beginTime",
      "beginTimestampLocal", "timestamp"
   ])
   endCol = findColumn(settings.columns, [
      "endTimestamp", "endUnix", "endTime", "stopTimestamp", "stopTime", "endTimestampLocal"
   ])
   pointCol = findColumn(settings.columns, ["point", "latLon", "latlon", "latitudeLongitude"])
   latCol = findColumn(settings.columns, ["latitude", "lat", "beginLatitude", "startLatitude"])
   lonCol = findColumn(settings.columns, ["longitude", "lon", "beginLongitude", "startLongitude"])

   rows = []
   for index, row in settings.iterrows():
      point = parsePoint(row[pointCol]) if pointCol is not None else None
      if point is None and latCol is not None and lonCol is not None:
         try:
            point = float(row[latCol]), float(row[lonCol])
         except (TypeError, ValueError):
            point = None
      if point is None:
         point = parsePoint(fallbackPoint) if fallbackPoint is not None else None

      rowStart = parseTimestamp(row[startCol]) if startCol is not None else pd.NaT
      rowEnd = parseTimestamp(row[endCol]) if endCol is not None else pd.NaT
      if pd.isna(rowStart) and startTime is not None:
         rowStart = parseTimestamp(startTime)
      if pd.isna(rowEnd) and endTime is not None:
         rowEnd = parseTimestamp(endTime)

      if point is None:
         print("Skipping row {} in {}: no valid point found.".format(index + 1, inputFile))
         continue
      rows.append((point, rowStart, rowEnd, index))
   return rows


def calculateDist(lat1, lon1, lat2, lon2):
   R = 6373.0
   rlat1 = np.radians(np.asarray(lat1, dtype=float))
   rlon1 = np.radians(np.asarray(lon1, dtype=float))
   rlat2 = np.radians(np.asarray(lat2, dtype=float))
   rlon2 = np.radians(np.asarray(lon2, dtype=float))

   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1

   a = np.sin(dlat / 2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2)**2
   a = np.clip(a, 0.0, 1.0)
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
   return R * c


def calculateSegmentDist(beginLat, beginLon, endLat, endLon, pointLat, pointLon):
   beginLat = np.asarray(beginLat, dtype=float)
   beginLon = np.asarray(beginLon, dtype=float)
   endLat = np.asarray(endLat, dtype=float)
   endLon = np.asarray(endLon, dtype=float)

   meanLat = np.radians((beginLat + endLat) / 2.0)
   cosMeanLat = np.cos(meanLat)

   beginLonRad = np.radians(beginLon)
   endLonDelta = np.radians(endLon - beginLon)
   pointLonDelta = np.radians(np.asarray(float(pointLon)) - beginLon)
   endLonDelta = (endLonDelta + np.pi) % (2 * np.pi) - np.pi
   pointLonDelta = (pointLonDelta + np.pi) % (2 * np.pi) - np.pi

   x1 = beginLonRad * cosMeanLat
   y1 = np.radians(beginLat)
   x2 = x1 + endLonDelta * cosMeanLat
   y2 = np.radians(endLat)
   xp = x1 + pointLonDelta * cosMeanLat
   yp = np.radians(float(pointLat))

   dx = x2 - x1
   dy = y2 - y1
   segmentLengthSquared = dx**2 + dy**2

   projection = np.zeros_like(segmentLengthSquared)
   nonzero = (
      np.isfinite(segmentLengthSquared)
      & np.isfinite(xp)
      & np.isfinite(yp)
      & (segmentLengthSquared > 0)
   )
   if np.any(nonzero):
      numerators = (
         (xp[nonzero] - x1[nonzero]) * dx[nonzero]
         + (yp - y1[nonzero]) * dy[nonzero]
      )
      projection[nonzero] = np.clip(
         numerators / segmentLengthSquared[nonzero],
         0.0,
         1.0
      )

   closestLat = y1 + projection * dy
   closestLon = x1 + projection * dx
   closestLonRad = beginLonRad + (closestLon - x1) / cosMeanLat
   return calculateDist(
      np.degrees(closestLat),
      np.degrees(closestLonRad),
      pointLat,
      pointLon
   )


def inferReportDate(reportFile):
   basename = path.basename(reportFile)
   match = re.search(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})", basename)
   if match:
      try:
         return datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)), tzinfo=timezone.utc)
      except ValueError:
         pass
   if re.search(r"(?i)yesterday", basename):
      return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
   if re.search(r"(?i)today|current", basename):
      return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
   return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)


def parseReportDate(value):
   if not value:
      return None
   parsed = pd.to_datetime(value, format="%Y%m%d", errors="coerce", utc=True)
   if pd.isna(parsed):
      parsed = pd.to_datetime(value, format="%Y-%m-%d", errors="coerce", utc=True)
   if pd.isna(parsed):
      return None
   return parsed.to_pydatetime()


def loadReports(reportFile, reportDate=None):
   try:
      with open(reportFile, "r", encoding="ISO-8859-1", newline="") as handle:
         rows = list(csv.reader(handle))
   except OSError as err:
      raise RuntimeError("***ERROR READING CSV FILE***: {}\n{}".format(reportFile, err))

   alternateFormat = bool(rows) and any(
      len(row) >= 7
      and str(row[0]).strip().lower() == "time"
      and any(str(value).strip().lower() == "lat" for value in row)
      and any(str(value).strip().lower() == "lon" for value in row)
      for row in rows
   )
   if not alternateFormat:
      return pd.read_csv(reportFile, encoding="ISO-8859-1"), False

   if reportDate is None:
      baseDate = inferReportDate(reportFile)
   else:
      baseDate = parseReportDate(reportDate)
      if baseDate is None:
         raise RuntimeError("Invalid report date '{}'. Use YYYYMMDD or YYYY-MM-DD.".format(reportDate))

   normalized = []
   section = None
   headers = None

   for rowNumber, row in enumerate(rows, start=1):
      if not row or not any(str(value).strip() for value in row):
         continue

      cleaned = [str(value).strip() for value in row]
      if cleaned[0].lower() == "time":
         headers = cleaned
         headerText = " ".join(cleaned).lower()
         if "f_scale" in headerText:
            section = "Tornado"
         elif "speed" in headerText:
            section = "Wind"
         elif "size" in headerText:
            section = "Hail"
         else:
            section = None
         continue

      if section is None or headers is None:
         continue

      values = dict(zip(headers, cleaned + [""] * max(0, len(headers) - len(cleaned))))
      timeText = re.sub(r"[^0-9]", "", values.get("Time", ""))
      if len(timeText) < 3:
         continue
      timeText = timeText.zfill(4)[-4:]
      try:
         hour = int(timeText[:2])
         minute = int(timeText[2:])
      except ValueError:
         continue
      if hour > 23 or minute > 59:
         continue

      reportDateTime = baseDate.replace(hour=hour, minute=minute)
      if hour < 12:
         reportDateTime += timedelta(days=1)

      try:
         lat = float(values["Lat"])
         lon = float(values["Lon"])
      except (KeyError, TypeError, ValueError):
         continue

      if section == "Tornado":
         magnitude = values.get("F_Scale", "UNK")
      elif section == "Wind":
         magnitude = values.get("Speed", "UNK")
      else:
         magnitude = values.get("Size", "UNK")

      timestamp = reportDateTime.strftime("%Y%m%d-%H%M")
      eventId = "SPC-{}-{}-{}".format(reportDateTime.strftime("%Y%m%d"), section.lower(), rowNumber)
      normalized.append({
         "timestamp": timestamp,
         "beginTimestamp": timestamp,
         "endTimestamp": timestamp,
         "beginUnix": int(reportDateTime.timestamp()),
         "endUnix": int(reportDateTime.timestamp()),
         "beginLatitude": lat,
         "beginLongitude": lon,
         "endLatitude": lat,
         "endLongitude": lon,
         "latitude": lat,
         "longitude": lon,
         "stormEventsReportID": eventId,
         "severeType": section,
         "magnitude": magnitude,
         "location": values.get("Location", ""),
         "county": values.get("County", ""),
         "state": values.get("State", ""),
         "details": values.get("Comments", "")
      })

   if not normalized:
      raise RuntimeError("No valid tornado, wind, or hail reports found in {}".format(reportFile))
   return pd.DataFrame(normalized), True


def main(reportFile, point, outputDir, outputFile='stormReportsNearX', distanceThreshold=1.5,
         startTime=None, endTime=None, inputFile=None, reportDate=None):
   distanceThreshold = float(distanceThreshold)
   try:
      reports, alternateFormat = loadReports(reportFile, reportDate=reportDate)
   except (OSError, RuntimeError) as err:
      print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(reportFile, err))
      return 1

   requiredColumns = ["stormEventsReportID", "details", "severeType", "magnitude"]
   missingColumns = [column for column in requiredColumns if column not in reports.columns]
   if missingColumns:
      print("***ERROR: MISSING REQUIRED REPORT COLUMNS***: {}".format(', '.join(missingColumns)))
      return 1

   beginTimeCol = findColumn(reports.columns, ["beginTimestamp", "beginUnix", "beginTimestampLocal", "timestamp"])
   endTimeCol = findColumn(reports.columns, ["endTimestamp", "endUnix", "endTimestampLocal"])
   beginLatCol = findColumn(reports.columns, ["beginLatitude", "latitude"])
   beginLonCol = findColumn(reports.columns, ["beginLongitude", "longitude"])
   endLatCol = findColumn(reports.columns, ["endLatitude", "latitude"])
   endLonCol = findColumn(reports.columns, ["endLongitude", "longitude"])

   locationColumns = [beginLatCol, beginLonCol, endLatCol, endLonCol]
   missingLocations = [column for column in locationColumns if column is None]
   if missingLocations:
      print("***ERROR: MISSING REQUIRED START/END LOCATION COLUMNS***")
      return 1

   beginTimes = parseTimestampSeries(reports[beginTimeCol]) if beginTimeCol is not None else pd.Series(pd.NaT, index=reports.index)
   if endTimeCol is not None:
      endTimes = parseTimestampSeries(reports[endTimeCol])
   else:
      endTimes = beginTimes.copy()
   if beginTimeCol is None:
      beginTimes = parseTimestampSeries(reports["timestamp"])
   endTimes = endTimes.fillna(beginTimes)

   windows = []
   if inputFile:
      if not path.exists(inputFile):
         print("{} does not exist. Please restart with valid data.".format(inputFile))
         return 1
      windows = readInputRows(inputFile, fallbackPoint=point, startTime=startTime, endTime=endTime)
   else:
      fallbackPoint = parsePoint(point)
      if fallbackPoint is None:
         print("Invalid point '{}'. Use latitude,longitude.".format(point))
         return 1
      windows.append((fallbackPoint, parseTimestamp(startTime) if startTime else pd.NaT,
                      parseTimestamp(endTime) if endTime else pd.NaT, None))

   if not path.exists(outputDir):
      print("Creating {}.".format(outputDir))
      makedirs(outputDir, exist_ok=True)

   print('Size of data:')
   print(len(reports))

   for point, windowStart, windowEnd, rowIndex in tqdm(windows, desc="Processing locations", unit="location"):
      lat, lon = point

      filteredReports = reports.copy()
      timeMask = pd.Series(True, index=reports.index)
      if not pd.isna(windowStart):
         timeMask &= endTimes.ge(windowStart)
      if not pd.isna(windowEnd):
         timeMask &= beginTimes.le(windowEnd)
      filteredReports = filteredReports.loc[timeMask]

      filteredBeginLats = filteredReports[beginLatCol].to_numpy(dtype=float)
      filteredBeginLons = filteredReports[beginLonCol].to_numpy(dtype=float)
      filteredEndLats = filteredReports[endLatCol].to_numpy(dtype=float)
      filteredEndLons = filteredReports[endLonCol].to_numpy(dtype=float)

      distances = calculateSegmentDist(
         filteredBeginLats,
         filteredBeginLons,
         filteredEndLats,
         filteredEndLons,
         lat,
         lon
      )
      nearbyReports = filteredReports.loc[distances <= distanceThreshold].drop_duplicates(
         subset="stormEventsReportID",
         keep="first"
      ).reset_index(drop=True)

      timestampCol = beginTimeCol if beginTimeCol is not None else findColumn(reports.columns, ["timestamp"])
      df = pd.DataFrame()
      df["timestamp (UTC)"] = nearbyReports[timestampCol].to_numpy() if timestampCol is not None else pd.NA
      df["beginTimestamp (UTC)"] = nearbyReports[timestampCol].to_numpy() if timestampCol is not None else pd.NA
      if endTimeCol is not None:
         df["endTimestamp (UTC)"] = nearbyReports[endTimeCol].to_numpy()
      df["beginLatitude"] = nearbyReports[beginLatCol].to_numpy()
      df["beginLongitude"] = nearbyReports[beginLonCol].to_numpy()
      df["endLatitude"] = nearbyReports[endLatCol].to_numpy()
      df["endLongitude"] = nearbyReports[endLonCol].to_numpy()
      df["eventID"] = nearbyReports["stormEventsReportID"].to_numpy()
      df["eventDescription"] = nearbyReports["details"].to_numpy()
      df["reportType"] = nearbyReports["severeType"].to_numpy()
      df["magnitude"] = nearbyReports["magnitude"].to_numpy()

      df["unit"] = ["inch" if rep == "Hail" else "mph" if rep == "Wind" else "EF" if rep == "Tornado" else "N/A" for rep in df["reportType"]]

      df.sort_values(by='timestamp (UTC)', inplace=True)
      df.reset_index(drop=True, inplace=True)

      pointText = '{},{}'.format(lat, lon)
      finalOutputFile = re.sub(r'X', pointText, outputFile)
      if inputFile and len(windows) > 1:
         suffix = 'row{}'.format(rowIndex + 1) if rowIndex is not None else '1'
         finalOutputFile = '{}_{}'.format(finalOutputFile, suffix)
      if not finalOutputFile.lower().endswith('.csv'):
         finalOutputFile += '.csv'

      df.to_csv(path_or_buf = str('{}/{}'.format(outputDir, finalOutputFile)), index=False)
      print("Final size of data:")
      print(len(df))

   return 0


if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Creates a csv with storm reports within X km of a given location and optional time window.')
   parser.add_argument('-o', metavar='outputFile', type=str, nargs='?', default='stormReportsNearX', help='Output file name (default: stormReportsNearX.csv)')
   parser.add_argument('-t', metavar='distanceThreshold', type=str, nargs='?', default=1.5, help='Distance threshold in km.')
   parser.add_argument('-st', '--startTime', metavar='startTime', type=str, default=None, help='Inclusive start time (YYYYMMDD-HHMM or another pandas-readable UTC timestamp).')
   parser.add_argument('-et', '--endTime', metavar='endTime', type=str, default=None, help='Inclusive end time (YYYYMMDD-HHMM or another pandas-readable UTC timestamp).')
   parser.add_argument('-i', '--inputFile', metavar='inputFile', type=str, default=None, help='Optional CSV containing point and start/end time columns. Point and CLI times are fallbacks.')
   parser.add_argument('-d', '--reportDate', metavar='reportDate', type=str, default=None, help='UTC report date for SPC-style CSV files (YYYYMMDD or YYYY-MM-DD). Filename/yesterday may be inferred.')
   parser.add_argument('point', type=str, nargs=1, help='latitude,longitude point')
   parser.add_argument('reportFile', type=str, nargs=1, help='Input csv')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])

   if not path.exists(args.reportFile[0]):
      print("{} does not exist. Please restart with valid data.".format(args.reportFile[0]))
      exit(1)

   main(args.reportFile[0], args.point[0], args.outputDir[0], outputFile=args.o,
        distanceThreshold=args.t, startTime=args.startTime, endTime=args.endTime,
        inputFile=args.inputFile, reportDate=args.reportDate)
