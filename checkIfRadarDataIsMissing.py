import sys, time
import pandas as pd
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta


#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python checkIfRadarDataIsMissing.py /localdata/data/csv/2013-2016_SPC_Storm_Data.csv /localdata/data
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
    logfile = open(str('{}/logfiles/missingRadarData_{}.txt'.format(outputDir,currDateHour)),'w')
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

        # Get the epoch time of the row and 5 min before and 5 min after
        pointEpoch = timegm(time.strptime(rowDateTime, "%Y%m%d_%H%M"))

        # Check if that folder/radar combo exists
        if path.exists(outputDir + "/radar/" + rowDateTime[0:4] + rowDateTime[4:6] + rowDateTime[6:8] + "/" + rowRadar + "/raw"):
            fileList = listdir(outputDir + "/radar/" + rowDateTime[0:4] + rowDateTime[4:6] + rowDateTime[6:8] + "/" + rowRadar + "/raw")
            timeDiff = []
            for item in fileList: timeDiff.append(abs(pointEpoch - timegm(time.strptime(item[4:19], "%Y%m%d_%H%M%S"))))
            if min(timeDiff) > 120:
                print("Data missing for date={} and radar={}\n".format(rowDateTime,rowRadar))
        else:
            print("Raw folder missing for date={} and radar={}\n".format(rowDateTime,rowRadar))
    
    # Close logfile
    logfile.close()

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
