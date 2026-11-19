from sys import argv

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python doesNetcdfAndRawMatch.py /localdata/data/radar "code_index.fam"
#
# Author:  Thea Sandmael - 20190611
#
#############################################################################


def main(inText):        
    if inText[0] == '#': print("<color r=\"0x{}\" g=\"0x{}\" b=\"0x{}\" a=\"0xff\"></color>".format(inText[1:3],inText[3:5],inText[5:7]))
    else: print("    <color r=\"0x{}\" g=\"0x{}\" b=\"0x{}\" a=\"0xff\"></color>".format(inText[0:2],inText[2:4],inText[4:6]))
    return 0

if __name__ == "__main__":

    inText = argv[1] 

    main(inText)
