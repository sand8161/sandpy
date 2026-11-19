import subprocess
import concurrent.futures
import shlex
import sys
import argparse
import pandas as pd
from os import path

scriptDir = path.dirname(path.abspath(__file__))
createReportScript = path.join(scriptDir, "createReportFile.py")
expandReportsScript = path.join(scriptDir, "expandReports.py")
downloadDATScript = path.join(scriptDir, "downloadDATdata.py")
addTornadoIdScript = path.join(scriptDir, "addTornadoIDtoDAT.py")
removeDuplicatesScript = path.join(scriptDir, "removeDuplicatesInterpolatedTracks.py")
# Default number of concurrent scripts.
maxConcurrentJobs = 2

def generatePhase1Commands(startYear, endYear, torOnly=False):
   # Generates commands for createReportFile.py (Phase 1)
   commands = []
   
   # 1. Original Batch: "base" directory
   if not torOnly:
      for year in range(startYear, endYear + 1):
         baseCmd = (f"{sys.executable} {createReportScript} "
                    f"/Users/thea.sandmael/data/StormReports/base "
                    f"/Users/thea.sandmael/data/radarInfo.csv "
                    f"/Users/thea.sandmael/data/StormEvents_20260618 {year} "
                    f"-c /Users/thea.sandmael/data/TC/1995-2024_TC_Tornadoes_SPC_QCd.csv "
                    f"-n True "
                    f"-p /Users/thea.sandmael/data/pretornadic/cleaned "
                    f"-q /Users/thea.sandmael/data/StormReports/1950-2026_Tornado_Reports\\ -\\ Corrected.csv "
                    f"-sm /Users/thea.sandmael/data/2009-2023_vrot_all_master.csv")
         if year >= 2000:
            baseCmd += " -l /Users/thea.sandmael/data/IEM_LSR_text"
         baseCmd += " -r True"
         commands.append(baseCmd)

   # 2. New Batch: "tornado" directory
   for year in range(max(startYear, 1990), endYear + 1):
      tornCmd = (f"{sys.executable} {createReportScript} "
                 f"/Users/thea.sandmael/data/StormReports/tornado "
                 f"/Users/thea.sandmael/data/radarInfo.csv "
                 f"/Users/thea.sandmael/data/StormEvents_20260618 {year} "
                 f"-c /Users/thea.sandmael/data/TC/1995-2024_TC_Tornadoes_SPC_QCd.csv "
                 f"-p /Users/thea.sandmael/data/pretornadic/cleaned "
                 f"-q /Users/thea.sandmael/data/StormReports/1950-2026_Tornado_Reports\\ -\\ Corrected.csv "
                 f"-sm /Users/thea.sandmael/data/2009-2023_vrot_all_master.csv "
                 f"-l /Users/thea.sandmael/data/IEM_LSR_text "
                 f"-r True -y True")
      commands.append(tornCmd)
      
   # 3. Final Command: Multi-year aggregate for the selected span
   if endYear > startYear:
      finalCmd = (f"{sys.executable} {createReportScript} "
                  f"/Users/thea.sandmael/data/StormReports/tornado "
                  f"/Users/thea.sandmael/data/radarInfo.csv "
                  f"/Users/thea.sandmael/data/StormEvents_20260618 {startYear} "
                  f"-e {endYear} "
                  f"-c /Users/thea.sandmael/data/TC/1995-2024_TC_Tornadoes_SPC_QCd.csv "
                  f"-p /Users/thea.sandmael/data/pretornadic/cleaned "
                  f"-q /Users/thea.sandmael/data/StormReports/1950-2026_Tornado_Reports\\ -\\ Corrected.csv "
                  f"-sm /Users/thea.sandmael/data/2009-2023_vrot_all_master.csv "
                  f"-l /Users/thea.sandmael/data/IEM_LSR_text "
                  f"-r True -y True")
      commands.append(finalCmd)

   return commands

def generatePhase3Commands(startYear, endYear, torOnly=False):
   # Generates commands for expandReports.py (Phase 3)
   commands = []
   
   # 1. Expand All Reports
   if not torOnly:
      for year in range(max(startYear, 1999), endYear + 1):
         expAllCmd = (f"{sys.executable} {expandReportsScript} "
                      f"/Users/thea.sandmael/data/StormReports/base/{year}_Storm_Reports.csv "
                      f"/Users/thea.sandmael/data/radarInfo.csv "
                      f"/Users/thea.sandmael/data/StormReports/expanded "
                      f"-p /Users/thea.sandmael/data/population_density "
                      f"-w /Users/thea.sandmael/data/NWS_warnings "
                      f"-c /Users/thea.sandmael/data/SPC_watches "
                      f"-m /Users/thea.sandmael/data/SPC_mds "
                      f"-l /Users/thea.sandmael/data/SPC_outlooks")
         commands.append(expAllCmd)

   # 2. Expand Tornado Reports
   for year in range(max(startYear, 2000), endYear + 1):
      expTornCmd = (f"{sys.executable} {expandReportsScript} "
                    f"/Users/thea.sandmael/data/StormReports/tornado/{year}_Tornado_Reports.csv "
                    f"/Users/thea.sandmael/data/radarInfo.csv "
                    f"/Users/thea.sandmael/data/StormReports/tornado "
                    f"-p /Users/thea.sandmael/data/population_density "
                    f"-w /Users/thea.sandmael/data/NWS_warnings "
                    f"-c /Users/thea.sandmael/data/SPC_watches "
                    f"-m /Users/thea.sandmael/data/SPC_mds "
                    f"-l /Users/thea.sandmael/data/SPC_outlooks "
                    f"-d /Users/thea.sandmael/data/DATdata")
      commands.append(expTornCmd)
      
   return commands

def generateDAT1Commands(startYear, endYear):
   # Generates commands for downloadDATdata.py
   commands = []
   datCmd = (f"{sys.executable} {downloadDATScript} "
             f"/Users/thea.sandmael/data/DATdata "
             f"-shp -csv -kmz -kml "
             f"-yrng {max(startYear, 2000)} {endYear}")
   commands.append(datCmd)
   return commands

def generateDAT2Commands(startYear, endYear):
   # Generates commands for addTornadoIDtoDAT.py
   commands = []
   for year in range(max(startYear, 2000), endYear + 1):
      addTorIdCmd = (f"{sys.executable} {addTornadoIdScript} "
                     f"/Users/thea.sandmael/data/DATdata "
                     f"/Users/thea.sandmael/data/DATdata "
                     f"/Users/thea.sandmael/data/StormReports/tornado/{year}_Tornado_Reports_Expanded.csv")
      commands.append(addTorIdCmd)
   return commands

def generateNoDupCommands(startYear, endYear):
   # Generates commands for removeDuplicatesInterpolatedTracks.py
   commands = []
   for year in range(max(startYear, 2000), endYear + 1):
      noDupCmd = (f"{sys.executable} {removeDuplicatesScript} "
                  f"/Users/thea.sandmael/data/StormReports/radar/{year}_Storm_Reports_Expanded_tilt0050_radar_r2500.csv "
                  f"/Users/thea.sandmael/data/StormReports/nodup")
      commands.append(noDupCmd)
      if 2011 <= year <= 2013:
         noDupDualpolCmd = (f"{sys.executable} {removeDuplicatesScript} "
                            f"/Users/thea.sandmael/data/StormReports/radar/{year}_Storm_Reports_Expanded_tilt0050_dualpolRadar_r2500.csv "
                            f"/Users/thea.sandmael/data/StormReports/nodup")
         commands.append(noDupDualpolCmd)
   return commands

def combineNoDupDualpolFiles(startYear, endYear):
   # Merges dualpol and radar nodup files for 2011-2013 into the radar nodup file.
   for year in range(max(startYear, 2011), min(endYear, 2013) + 1):
      infile1 = "/Users/thea.sandmael/data/StormReports/nodup/{}_Storm_Reports_Expanded_tilt0050_dualpolRadar_r2500_nodup.csv".format(year)
      infile2 = "/Users/thea.sandmael/data/StormReports/nodup/{}_Storm_Reports_Expanded_tilt0050_radar_r2500_nodup.csv".format(year)

      if not path.exists(infile1):
         print(f"Skipping dualpol merge for {year}: missing {infile1}")
         continue
      if not path.exists(infile2):
         print(f"Skipping dualpol merge for {year}: missing {infile2}")
         continue

      df1 = pd.read_csv(infile1, encoding="utf8", na_values=["-99900", -99900])
      df2 = pd.read_csv(infile2, encoding="utf8", na_values=["-99900", -99900])
      df3 = pd.concat([df1, df2], ignore_index=True)
      df3.sort_values("distToExtractCenter", inplace=True, ignore_index=True)
      duplicates = df3[df3.duplicated(subset=["stormEventsReportID", "radarTimestamp"], keep=False)]
      if len(duplicates) > 0:
         print(f"Merging {len(duplicates)} duplicate rows for {year} dualpol/radar nodup files.")
      df3 = df3.drop_duplicates(subset=["stormEventsReportID", "radarTimestamp"], keep="first")
      df3 = df3.sort_values("timestamp")
      df3.to_csv(infile2, index=False, na_rep=-99900)
      print(f"Updated merged nodup file for {year}: {infile2}")

def getJobName(command):
   # Parses the command to create a clean string for logging purposes.
   parts = command.split()
   scriptName = parts[1].split('/')[-1]
   
   if scriptName == "createReportFile.py":
      folder = parts[2].split('/')[-1]
      year = parts[5]
      if "-e" in parts:
         return f"Create_{folder}_{year}-2026_aggregate"
      return f"Create_{folder}_{year}"
      
   elif scriptName == "expandReports.py":
      csvPath = parts[2]
      folder = csvPath.split('/')[-2]
      year = csvPath.split('/')[-1].split('_')[0]
      return f"Expand_{folder}_{year}"

   elif scriptName == "addTornadoIDtoDAT.py":
      csvPath = parts[4]
      year = csvPath.split('/')[-1].split('_')[0]
      return f"AddTorID_{year}"

   elif scriptName == "downloadDATdata.py":
      if "-yrng" in parts:
         yrngIndex = parts.index("-yrng")
         startYear = parts[yrngIndex + 1]
         endYear = parts[yrngIndex + 2]
         return f"DownloadDAT_{startYear}-{endYear}"
      return "DownloadDAT"

   elif scriptName == "removeDuplicatesInterpolatedTracks.py":
      csvPath = parts[2]
      csvName = path.basename(csvPath).replace(".csv", "")
      return f"NoDup_{csvName}"
      
   return "Unknown_Job"

def runCommand(command):
   jobName = getJobName(command)
   print(f"Starting: {jobName}...")
   try:
      cmdParts = shlex.split(command)
      # Use the active interpreter instead of relying on a 'python' shell alias.
      if cmdParts and cmdParts[0] == "python":
         cmdParts[0] = sys.executable

      subprocess.run(cmdParts,
                     capture_output=True, 
                     text=True, 
                     check=True)
      print(f"Finished successfully: {jobName}")
      return True
   except subprocess.CalledProcessError as e:
      print(f"Error in {jobName}:")
      print(e.stderr)
      return False

def executeBatch(commands, batchName, maxWorkers):
   # Handles the concurrent execution of a list of commands.
   print(f"\n{'='*50}")
   print(f"STARTING {batchName.upper()}")
   print(f"Total commands: {len(commands)}")
   print(f"Max concurrent jobs: {maxWorkers}")
   print(f"{'='*50}\n")

   successCount = 0
   with concurrent.futures.ThreadPoolExecutor(max_workers=maxWorkers) as executor:
      futures = {executor.submit(runCommand, cmd): cmd for cmd in commands}
      
      for future in concurrent.futures.as_completed(futures):
         if future.result():
            successCount += 1

   print(f"\n>>> {batchName} complete! {successCount}/{len(commands)} succeeded.\n")

def main():
   parser = argparse.ArgumentParser(description="Run report-processing batches for selected years and phases.")
   parser.add_argument("years", type=int, nargs="*", help="Years to process")
   parser.add_argument("-e", "--endYear", type=int, default=-1, help="End year for a continuous year range")
   parser.add_argument("-p", "--process",
                 choices=["create", "expand", "dat1", "dat2", "nodup"],
                 default="create",
                       help=("Which processing step to run: "
                    "create, expand, dat1, dat2, or nodup"))
   parser.add_argument("-j", "--jobs", type=int, default=maxConcurrentJobs, help="Number of concurrent processes")
   parser.add_argument("-t", "--torOnly", action="store_true", help="Run tornado-only jobs (skip base/all-reports jobs)")
   args = parser.parse_args()

   selectedProcess = args.process

   if args.jobs < 1:
      print("Error: --jobs must be >= 1")
      sys.exit(1)

   startYear = endYear = None
   if len(args.years) == 0:
      parser.error("years are required")
   if args.endYear != -1 and len(args.years) == 1:
      startYear = args.years[0]
      endYear = args.endYear
   elif len(args.years) == 1:
      startYear = endYear = args.years[0]
   else:
      startYear = min(args.years)
      endYear = max(args.years)

   if selectedProcess == "create":
      phase1Cmds = generatePhase1Commands(startYear, endYear, torOnly=args.torOnly)
      executeBatch(phase1Cmds, "Create Reports", args.jobs)
   if selectedProcess == "expand":
      phase3Cmds = generatePhase3Commands(startYear, endYear, torOnly=args.torOnly)
      executeBatch(phase3Cmds, "Expand Reports", args.jobs)
   if selectedProcess == "dat1":
      datDownloadCmds = generateDAT1Commands(startYear, endYear)
      executeBatch(datDownloadCmds, "Download DAT Data", args.jobs)
   if selectedProcess == "dat2":
      torDatCmds = generateDAT2Commands(startYear, endYear)
      executeBatch(torDatCmds, "Add Tornado IDs to DAT", args.jobs)
   if selectedProcess == "nodup":
      nodupCmds = generateNoDupCommands(startYear, endYear)
      executeBatch(nodupCmds, "Remove Duplicate Tracks", args.jobs)
      combineNoDupDualpolFiles(startYear, endYear)


   print("All processing finished!")

if __name__ == "__main__":
   main()