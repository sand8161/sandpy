import sys, time
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta


#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python isProductMissing.py /localdata/data/radar "VD_over_SD"
#
# Author:  Thea Sandmael - 20190607
#
#############################################################################


def main(inDir, testProduct, download):    
    # Obtain the current date and time
    currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    # Open a logfile and store the script output
    logfile = open(str('/localdata/data/logfiles/missingProduct_{}_{}.txt'.format(currDateHour,testProduct)),'w')
    sys.stdout = logfile

    dates = listdir(inDir)

    for date in dates:
        radars = listdir("{}/{}".format(inDir,date))
        for radar in radars:
            if radar == "NSE": continue
            if not path.exists("{}/{}/{}/netcdf".format(inDir,date,radar)):            
                print("Folder not found for {}_{}".format(date,radar))
                continue
            products = listdir("{}/{}/{}/netcdf".format(inDir,date,radar))
            x = 0
            for product in products:
                if product == testProduct:
                    x = 1
                    continue
            if x == 0:
                print("{} not found for {}_{}".format(testProduct,date,radar))

                if download == "1":
                    print(("w2circ -i {}/{}/{}/netcdf/code_index.xml -o {}/{}/{}/netcdf -g \"{} /localdata/data/terrain/{}.nc.gz\" -az -opt \"{}\" -S -D -sr -t -w -z ReflectivityQC --verbose=severe").format(inDir,date,radar,inDir,date,radar,radar,radar,testProduct));

                    system(("w2circ -i {}/{}/{}/netcdf/code_index.xml -o {}/{}/{}/netcdf -g \"{} /localdata/data/terrain/{}.nc.gz\" -az -opt \"{}\" -S -D -sr -t -w -z ReflectivityQC --verbose=severe").format(inDir,date,radar,inDir,date,radar,radar,radar,testProduct));
                    
                    print(("makeIndex.pl {}/{}/{}/netcdf code_index.xml").format(inDir,date,radar));

                    system(("makeIndex.pl {}/{}/{}/netcdf code_index.xml").format(inDir,date,radar));

                    print(("replaceIndex -i \"{}/{}/{}/netcdf/code_index.xml {}/{}/NSE/code_index.xml\" -o {}/{}/{}/netcdf/combinedIndex.xml --verbose=severe").format(inDir,date,radar,inDir,date,inDir,date,radar));
                    
                    system(("replaceIndex -i \"{}/{}/{}/netcdf/code_index.xml {}/{}/NSE/code_index.xml\" -o {}/{}/{}/netcdf/combinedIndex.xml --verbose=severe").format(inDir,date,radar,inDir,date,inDir,date,radar));

                    print(("rm -r {}/{}/{}/netcdf/code_index.fam").format(inDir,date,radar));             

                    # remove the code_index.fam directory to free-up that space
                    system(("rm -r {}/{}/{}/netcdf/code_index.fam").format(inDir,date,radar));             
    # Close logfile
    logfile.close()

    return 0

if __name__ == "__main__":

    # If too little input information is given, prompt the user for what is needed.
    if len(argv) < 3:
        print("Usage: {} <path_to_csv> <data_directory>")
        print("Example: {} /data/example.csv /data/radarFiles")
        print("***PLEASE ENTER REQUIRED INPUTS*** Exiting.....")
        exit()

    # Store the input file name and path
    inDir = argv[1] 
    #print("inputFile = {}".format(inputFile))  #TEST OUTPUT
    if not path.exists(inDir):
        print("***INPUT FILE/PATH DOES NOT EXISTS*** Exiting.....")
        exit()

    # Store the output directory
    product = argv[2] 
    
    if len(argv) > 3: download = argv[3]
    else: download = 0 

    main(inDir, product, download)
