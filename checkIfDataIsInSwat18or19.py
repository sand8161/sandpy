import sys, time
import pandas as pd
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta
import numpy as np
import subprocess

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python checkIfDataIsInSwat18or19.py /localdata/data/csv/2013-2016_SPC_Storm_Data.csv /localdata/data
#
# Author:  Thea Sandmael - 20190503
#
#############################################################################


def main(inputFile, outputDir):

    # Make sure logfile directory exists in output directory...if not...make it
    if not path.exists(outputDir + "/logfiles"):
        print("Creating directory {}/logfiles".format(outputDir))
        system("mkdir -p {}/logfiles".format(outputDir))

    # Obtain the current date and time
    currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    # Open a logfile and store the script output
    logfile = open(str('{}/logfiles/swatcheck_{}.txt'.format(outputDir,currDateHour)),'w')
    sys.stdout = logfile

    # Read in CSV and store as a dataframe
    try:
        df = pd.read_csv(inputFile,encoding='ISO-8859-1')
    except OSError as err:
        print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(inputFile,err))
        exit()

    # Make sure time_utc column is bumped out to 4 places when written back out
    df['time'] = df['time'].apply('{:0>4}'.format).astype(str)
    df['month'] = df['month'].apply('{:0>2}'.format).astype(str)
    df['day'] = df['day'].apply('{:0>2}'.format).astype(str)
    df['year'] = df['year'].astype(str)

    # Loop through the dataframe to download radar data for each DI
    for row in df.itertuples(index=True, name='Pandas'):
        
        # Pull data for the row
        rowRadar = getattr(row, "radar")
        rowDateTime = getattr(row, "year") + getattr(row, "month") + getattr(row, "day") + "_" + getattr(row, "time")

        year  = rowDateTime[0:4]
        month = rowDateTime[4:6]
        day   = rowDateTime[6:8]

        # Get the epoch time of the row and 5 min before and 5 min after
        pointEpoch = timegm(time.strptime(rowDateTime, "%Y%m%d_%H%M"))
        
        outPath = outputDir + "/radar/" + year + month + day + "/" + rowRadar + "/raw"

        # Check if that folder/radar combo exists
        if not path.exists(outPath): timeDiff = -99900
        else:
            fileList = listdir(outputDir + "/radar/" + year + month + day + "/" + rowRadar + "/raw")
            timeDiff = []
            for item in fileList: timeDiff.append(abs(pointEpoch - timegm(time.strptime(item[4:19], "%Y%m%d_%H%M%S"))))
            if not timeDiff: timeDiff = -99900
        # If data is missing
        if np.min(timeDiff) > 300 or timeDiff == -99900:                
            if int(rowDateTime[0:4]) > 2014: machine = "w2swat18"
            else: machine = "w2swat19"
            
            # Check if data is on swat machine
            swatPath = '/localdata/NTDA/data/' + year + month + day + '/' + rowRadar + '/ldm/'
            try:
                command = 'ssh ' + machine + ' ls ' + swatPath
                lsOutput = subprocess.check_output(command, shell=True, encoding='850')
            except (KeyboardInterrupt):
                break
            except:
                print("Command not working {}. Probably no ldm folder existing.".format(command))
                continue

            if lsOutput != '':
                swatFileList = lsOutput.split('\n')[:-1]
                
                timeDiff = []
                for item in swatFileList: timeDiff.append(abs(pointEpoch - timegm(time.strptime(item[0:14], "%Y%m%d%H%M%S"))))
                if np.min(timeDiff) < 300:
                    if not path.exists(outPath):
                        print("Creating directory {}".format(outPath))
                        system("mkdir -p {}".format(outPath))
                    
                    syscmd = "scp {}:{}{} {}/{}{}_{}_V06".format(machine,swatPath,swatFileList[np.argmin(timeDiff)],outPath,rowRadar,swatFileList[np.argmin(timeDiff)][0:8],swatFileList[np.argmin(timeDiff)][8:14])
                    print(syscmd)
                    system(syscmd)
                    pullNSE(outputDir, rowRadar, pointEpoch, pointEpoch)
                else:
                    print("Data not found for {} {}".format(rowDateTime,rowRadar))
            else: print("Data not found for {} {}".format(rowDateTime,rowRadar))
        
    # Close logfile
    logfile.close()

    return 0

def pullNSE(outputDir, radar, startEpoch, endEpoch):

    print("\nChecking for NSE files...")

    # Calculate and store the YYYY/MM/DD for each date in the period
    startTime = datetime.strptime(time.strftime('%Y%m%d%H', time.gmtime(startEpoch)), '%Y%m%d%H')
    endTime = datetime.strptime(time.strftime('%Y%m%d%H', time.gmtime(endEpoch)), '%Y%m%d%H')

    dateHourList = []
    advanceHour = timedelta(hours=1)
    counterTime = startTime
    while counterTime <= endTime:
        dateHourList.append(counterTime)
        counterTime = counterTime + advanceHour
        
    # Create directories for NSE/SoundingTable/*radar* 
    if not path.exists(outputDir + "/NSE/SoundingTable/" + radar):
        print("Creating directory {}/NSE/SoundingTable/{}".format(outputDir,radar))
        try:
            system("mkdir -p {}/NSE/SoundingTable/{}".format(outputDir,radar))
        except OSError as err:
            print("***ERROR MAKING DIRECTORY***: {}/NSE/SoundingTable/{}\n{}\n".format(outputDir,radar,err))

    # Create directories for NSE/SoundingTable/*radar* 
    if not path.exists(outputDir + "/NSE/NearRadarEnvironmentTable"):
        print("Creating directory {}/NSE/NearRadarEnvironmentTable".format(outputDir))
        try:
            system("mkdir -p {}/NSE/NearRadarEnvironmentTable".format(outputDir))
        except OSError as err:
            print("***ERROR MAKING DIRECTORY***: {}/NSE/NearRadarEnvironmentTable\n{}\n".format(outputDir,err))

    # Loop through each date within the period
    for j in dateHourList:
        currDate = j.strftime("%Y%m%d")
        currHour = j.strftime("%H")
           
        # Pull NSE SoundingTable
        hwtarcPath = ('/data6/NSE/' + currDate + '/NSE/SoundingTable/' + radar + '/' +
                       currDate + '-' + currHour + '*')
        try:
            syscmd = "rsync -auq wdssii@hwtarchive:{} {}/NSE/SoundingTable/{}".format(hwtarcPath,outputDir,radar)
            print(syscmd)
            system(syscmd)
        except (KeyboardInterrupt):
            break
        except OSError as err:
            print(err)
            print("SoundingTable for {} @ {} UTC is not available!".format(currDate,currHour))

        # Pull NSE NearRadarEnvironmentTable
        hwtarcPath = ('/data6/NSE/' + currDate + '/NSE/NearRadarEnvironmentTable/' +
                       currDate + '-' + currHour + '*')
        try:
            syscmd = "rsync -auq wdssii@hwtarchive:{} {}/NSE/NearRadarEnvironmentTable".format(hwtarcPath,outputDir)
            print(syscmd)
            system(syscmd)
        except (KeyboardInterrupt):
            break
        except OSError as err:
            print(err)
            print("NearRadarEnvironmentTable for {} @ {} UTC is not available!".format(currDate,currHour))

    system("makeIndex.pl {}/NSE code_index.xml".format(outputDir))
 
    return 0

if __name__ == "__main__":

    # If too little input information is given, prompt the user for what is needed.
    if len(argv) != 3:
        print("Usage: {} <path_to_csv> <data_directory>")
        print("Example: {} /data/example.csv /data/radarFiles")
        print("***PLEASE ENTER REQUIRED INPUTS*** Exiting.....")
        exit()

    # Store the input file name and path
    inputFile = argv[1] 
    #print("inputFile = {}".format(inputFile))  #TEST OUTPUT
    if not path.exists(inputFile):
        print("***INPUT FILE/PATH DOES NOT EXISTS*** Exiting.....")
        exit()

    # Store the output directory
    outputDir = argv[2] 
    #print("outputDir = {}".format(outputDir))  #TEST OUTPUT
    if not path.exists(outputDir):
        print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
        exit()

    main(inputFile, outputDir)
