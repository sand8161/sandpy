# ----------------------------------------------------------------------------
# Collection of functions for reading Level 3 radar data.
#
# Written by: Heather Grams on LINUX Redhat 7 64-bit (heather.grams@noaa.gov)
# Last modified: July 22, 2019
#
# Current list of Packet types it supports: 
#  - 12, 16, AF1F, BA07, 0802
#
# Usage: 
#     1. Save this file in your scripts working directory
#     2. Add 'import pyL3' to your python script
#     3. Call the function pyL3.read_L3(infile). Will get an error if it's an
#        unsupported packet type.
# ----------------------------------------------------------------------------

import os, sys, stat, struct
import numpy as N
import math as m
#import hexdump as hd
import bz2
import datetime

def twos_comp(val, bits):
    """compute the 2's complement of int value val"""
    if (val & (1 << (bits - 1))) != 0: # if sign bit is set e.g., 8bit: 128-255
        val = val - (1 << bits)        # compute negative value
    return val  

def read_L3(datafile):
    msgheader,totalbytes=read_msg_header(datafile)
    pdb,totalbytes=read_prod_desc(datafile)

    #totalbytes = 148

    if pdb['sym_offset'] > 0:   
        #bpos is the offset to the end of symbology block if we want to read 
        #the next block
        radheader,bpos,pkt_code = read_prod_sym(datafile,pdb,totalbytes)
    else:
        bpos = 0
        radheader = {}

    if pdb['graph_offset'] > 0:
        grp=read_graphic(datafile,pdb,totalbytes,bpos)
    else:
        grp = {}

    #There is a tabular block, so try to decode it!
    if pdb['tab_offset']>0:
        tab=read_tabular(datafile,pdb,totalbytes,bpos)
    else:
        tab={}

    return msgheader,pdb,radheader,grp,tab

def read_msg_header(datafile):
    #Define some constants
    MAX_AZM = 360
    MAX_BINS = 920

    #Some variables we need to understand and read the binary data
    fileinfo=os.stat(datafile)
    filesize=fileinfo[stat.ST_SIZE]

    #otherstuff = filesize - (MAX_AZM*MAX_BINS*2)

    data=open(datafile,'rb')

    #databits = data.read()

    msgheader={}

    #skip 30 byte AWIPS header -----------------------------------------
    data.seek(30)
    totalbytes = 30
#    totalbytes = 0 #use when there is no AWIPS header

    #read message header block -----------------------------------------

    msgheader['msg_code'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    msgheader['msg_date'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    msgheader['msg_time'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    #Convert the datetime to a string yyyymmdd.hhMMss
    epochtime = (msgheader['msg_date']-1)*86400 + msgheader['msg_time']
    msgheader['msg_datestr'] = datetime.datetime.fromtimestamp(epochtime).strftime('%Y%m%d.%H%M%S')

    msgheader['msg_len'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    msgheader['srcID'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    msgheader['destID'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    msgheader['num_blocks'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    data.close()
    return msgheader, totalbytes

def read_prod_desc(datafile,totalbytes=48):

    #Open the Level 3 File
    data=open(datafile,'rb')

    pdb={}

    #skip bytes already read and block divider--------------------------
    #totalbytes=18 #use when there is no AWIPS header
    data.seek(totalbytes) 

    #read product description block (graphical product message)---------

    #NOTE: For negative integers we need to compute the two's complement
    # (see https://stackoverflow.com/questions/1604464/twos-complement-in-python)
    i = struct.unpack('>H', data.read(2))[0]
    out = twos_comp(i,16)
    totalbytes += 2

    #See page 3-28 of RPG to Class 1 User ICD -------------------------
    #HW 11-12
    i = struct.unpack('>I', data.read(4))[0]
    pdb['radlat'] = twos_comp(i,32)/1000.0
    totalbytes += 4

    #HW 13-14
    i = struct.unpack('>I', data.read(4))[0]
    pdb['radlon'] = twos_comp(i,32)/1000.0
    totalbytes += 4

    #HW 15
    pdb['radhgt'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 16
    pdb['prod_code'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 17
    pdb['op_mode'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 18
    pdb['vcp'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 19
    pdb['seq_num'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 20
    pdb['vol_num'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 21
    pdb['vol_date'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 22-23
    pdb['vol_time'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    #Convert the datetime to a string yyyymmdd.hhMMss
    epochtime = (pdb['vol_date']-1)*86400 + pdb['vol_time']
    pdb['vol_datestr'] = datetime.datetime.utcfromtimestamp(epochtime).strftime('%Y%m%d.%H%M%S')

    #HW 24
    pdb['gen_date'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #HW 25-26
    pdb['gen_time'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    #Convert the datetime to a string yyyymmdd.hhMMss
    epochtime = (pdb['gen_date']-1)*86400 + pdb['gen_time']
    pdb['gen_datestr'] = datetime.datetime.fromtimestamp(epochtime).strftime('%Y%m%d.%H%M%S')

    #Product-Dependent Halfwords 27/28 go here ------------------------------------
    if pdb['prod_code'] in [171,172]: #DSA/DTA and STA/PTA
        pdb['start_accum_date'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['start_accum_time'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2
    elif pdb['prod_code']==170: #DAA
        pdb['min_time_1hr'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['total_time_1hr'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2
    else: #skip HWs (unused in prods HCA (165), OHA (169))
        data.seek(totalbytes+4) #skip unused halfwords

    #END Product-Dependent Halfwords section -------------------------------------

    #HW 29
    pdb['elev_num'] = struct.unpack('>H', data.read(2))[0]
    totalbytes += 2

    #Product-Dependent Halfword 30 goes here ------------------------------------
    if pdb['prod_code'] in [170]: #DAA
        pdb['null_flag'] = struct.unpack('>H', data.read(2))[0]/10.0
        totalbytes += 2
    elif pdb['prod_code'] in [37,134]: #CR,DVL
        pdb['avset_elev'] = struct.unpack('>H', data.read(2))[0]/10.0
        totalbytes += 2
    else:
        pdb['elev_ang'] = struct.unpack('>H', data.read(2))[0]/10.0
        totalbytes += 2
    #END Product-Dependent Halfwords section -------------------------------------

    #This is where the product data levels get stored (HWs 31-46) ----------------
    #See RPG to Class 1 User ICD page 3-32

    if pdb['prod_code']==134: #DVL
        #HW 31
        pdb['linear_scale'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #HW 32
        pdb['linear_offset'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #HW 33
        pdb['log_start_val'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #HW 34
        pdb['log_scale'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #HW 35
        pdb['log_offset'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #Skip 36-46 for now
        #hexdata = hd.dump(data.read(22),size=4,sep=' ')
        data.read(22)
        totalbytes += 22 
    elif pdb['prod_code']==94: #N0Q (Reflectivity)
        #HW 31
        pdb['min_Z_dBZ'] = struct.unpack('>H', data.read(2))[0]/10.0
        totalbytes += 2

        #HW 32
        pdb['delta_Z_dBZ'] = struct.unpack('>H', data.read(2))[0]/10.0
        totalbytes += 2

        #HW 33
        pdb['num_data_levels'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #Skip 34-46 for now
        #hexdata = hd.dump(data.read(26),size=4,sep=' ')
        data.read(26)
        totalbytes += 26 
    else:
        #hexdata = hd.dump(data.read(32),size=4,sep=' ')
        data.read(32)
        totalbytes += 32 #skip unused halfwords 31-46 (HCA)

    #These are extra product dependent parameters that 
    #HCA doesn't use

    #Product-Dependent Halfwords 47-50 go here ------------------------------------
    if pdb['prod_code'] in [169,170,171,172]: #OHA,DAA,DSA/DTA,STA/PTA
        pdb['max_accum'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['end_accum_date'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['end_accum_time'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['mean_field_bias'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2
    elif pdb['prod_code']==134: #DVL
        pdb['max_dvl'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['num_edited_rads'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #hexdata = hd.dump(data.read(4),size=4,sep=' ')
        data.read(4)
        totalbytes += 4 #skip unused halfwords 49/50
    elif pdb['prod_code']==37: #CR
        pdb['max_Z'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        #hexdata = hd.dump(data.read(6),size=4,sep=' ')
        data.read(6)
        totalbytes += 6 #skip unused halfwords 48/49/50
    elif pdb['prod_code']==61: #TDA/NTV
        #See Table V (Page G-39) of RPG to Class 1 User ICD
        #NOTE: If these are negative then total number exceeds
        #what can fit in adaptable parameters list
        pdb['nTVS'] = struct.unpack('>H', data.read(2))[0]
        pdb['nETVS'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 4
        
        #skip halfwords 49/50
        data.read(4)
        totalbytes+=4
    else: #skip the halfwords
        #hexdata = hd.dump(data.read(8),size=4,sep=' ')
        data.read(8)
        totalbytes += 8 #skip unused halfwords 47-50 (HCA)

    #END Product-Dependent Halfwords section -------------------------------------

    #Halfword 51
    #For STA and OHA this is the sample size of radar/gauge pairs
    if pdb['prod_code'] in [169,171]: #OHA,STA/PTA
        pdb['rg_samples'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['compress'] = 0
    elif pdb['prod_code']==37: #CR:
        pdb['cal_const1'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

        pdb['compress'] = 0
    else:
        pdb['compress'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2

    #Halfword 52/53
    if pdb['prod_code']==37: #CR:
        pdb['cal_const2'] = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2
        #databit = data.read(4)
        #pdb['cal_const2'] = struct.unpack('<f', databit)[0]
        #totalbytes += 4

        #pdb['cal_const2'] = 0
        i = struct.unpack('>H', data.read(2))[0]
        totalbytes += 2 #skip unused halfword 53
    else:
        #"uncompressed" size of product
        pdb['full_size'] = struct.unpack('>I', data.read(4))[0]
        totalbytes += 4

    #Halfword 54
    pdb['version'] = struct.unpack('>B', data.read(1))[0]
    totalbytes += 1

    pdb['spot_blank'] = struct.unpack('>B', data.read(1))[0]
    totalbytes += 1

    pdb['sym_offset'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    pdb['graph_offset'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    pdb['tab_offset'] = struct.unpack('>I', data.read(4))[0]
    totalbytes += 4

    data.close()

    return pdb,totalbytes

def read_graphic(datafile,pdb,sym_offset,graph_offset):
    #Some variables we need to understand and read the binary data
    fileinfo=os.stat(datafile)
    filesize=fileinfo[stat.ST_SIZE]

    data=open(datafile,'rb')
    #databit = data.read()

    grp={}
    grpdata=[]

    graph_offset = pdb['graph_offset'] * 2 + 30

    if pdb['compress']==1:
        databit = data.read()
        datafull = bz2.decompress(databit[sym_offset:])
        datafull = datafull[graph_offset-sym_offset:] #skip symbology block
    else:
        #data.seek(tab_offset) 
        #data.seek(pdb['tab_offset']+30)
        databit = data.read()
        datafull = databit[graph_offset:]

    bpos = 0

    #This is the block divider
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2
 
    #This is Block ID (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This is Block Length (see RPG to Class 1 User ICD page G-37) 
    grp['grp_len'] = struct.unpack('>I', datafull[bpos:bpos+4])[0]
    bpos+=4

    #Number of pages
    grp['npages'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Page Number
    grp['pagenum'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Page Length
    grp['pagelen'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2
 
    k = 0
    while bpos < grp['grp_len']:
        #Packet code (TVS product = packet 8)
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #This is Block Length 
        nchar = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        if i==8: #Packet Code 8
            #color level of text string
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            grp['color_code'] = i
            bpos+=2

            #istart (screen coordinates)
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            grp['ipos'] = i
            bpos+=2

            #jstart (screen coordinates)
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            grp['jpos'] = i
            bpos+=2

            #Read the lines until we encounter the end of the page
            string = struct.unpack('>80s', datafull[bpos:bpos+80])[0]
            string.strip()
            grpdata.append(string)
            bpos+=80
        elif i==10: #Packet Code 10
            #color level of text string
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            grp['color_code'] = i
            bpos+=2

            #skip the remaining bytes for now
            bpos+=nchar-2

    grp['data'] = grpdata

    return grp
       
def read_tabular(datafile,pdb,sym_offset,tab_offset):
    #Some variables we need to understand and read the binary data
    fileinfo=os.stat(datafile)
    filesize=fileinfo[stat.ST_SIZE]

    data=open(datafile,'rb')
    #databit = data.read()

    tabhdr={}
    tabdata = []

    tab_offset = pdb['tab_offset'] * 2 + 30

    if pdb['compress']==1:
        databit = data.read()
        datafull = bz2.decompress(databit[sym_offset:])
        datafull = datafull[tab_offset-sym_offset:] #skip symbology block
    else:
        databit = data.read()
        datafull = databit[tab_offset:]

    bpos = 0

    #This is the block divider
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2
 
    #This is Block ID (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This is Block Length (see RPG to Class 1 User ICD page G-37) 
    tabhdr['tab_len'] = struct.unpack('>I', datafull[bpos:bpos+4])[0]
    bpos+=4

    #Skip 120 bytes to get past the second header block
    data.read(120)
    #hexdata = hd.dump(data.read(120),size=4,sep=' ')
    bpos += 120 #skip unused halfwords 47-50 (HCA)

    #Another block divider here
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of tabular pages
    tabhdr['npages'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of chars in a line
    tabhdr['line_len'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    pgcnt = 0
    while pgcnt < tabhdr['npages']:
        #Read the lines until we encounter the end of the page
        i = struct.unpack('>80s', datafull[bpos:bpos+tabhdr['line_len']])[0]
        tabdata.append(i)
        bpos+=tabhdr['line_len']

        if (struct.unpack('<h', datafull[bpos:bpos+2])[0]) == -1:
            #skip divider, go to next page
            bpos+=4
            pgcnt+=1
        else:
            #skip the extra bit
            bpos+=2

    tabhdr['data'] = tabdata

    return tabhdr


def read_prod_sym(datafile,pdb,totalbytes):
    #Some variables we need to understand and read the binary data
    fileinfo=os.stat(datafile)
    filesize=fileinfo[stat.ST_SIZE]

    data=open(datafile,'rb')
    #databit = data.read()

    totalbytes = 150 #works for HR VIL, CR
    #totalbytes = 148
    #pdb['compress'] = 0

    if pdb['compress']==1:
        databit = data.read()
        datafull = bz2.decompress(databit[totalbytes:])
    else:
        data.seek(totalbytes)
        datafull = data.read()
	#datafull = databit[totalbytes:]

    bpos=0
    #This is the block divider
    i = struct.unpack('<h', datafull[bpos:bpos+2])[0]
    bpos+=2
   
    #This is Block ID (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This is Block Length (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>I', datafull[bpos:bpos+4])[0]
    bpos+=4

    #This is Number of Layers (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2
    
    #This is Layer Divider (see RPG to Class 1 User ICD page G-37) 
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    out = twos_comp(i,16)
    bpos += 2

    #This is Data Layer Length (see RPG to Class 1 User ICD page G-37) 
    data_len = struct.unpack('>I', datafull[bpos:bpos+4])[0]
    bpos+=4

    # DATA BLOCK STARTS HERE --------------------------------------

    #This is Packet Code (see RPG to Class 1 User ICD Figures 3-7 to 3-14)
    #	HCA is Packet 16 (page G-110) 
    pkt = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    hexdata = hex(pkt)[2::].upper()

    #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')

    # Packet AF1F is the STA's packet type
    if hexdata not in ["AF1F","BA07","802"]:
    	pkt_code = pkt
    else:
    	pkt_code = hexdata
    bpos+=2

    if pkt_code==16: #DSA, DVL
        sym_metadata,bpos = decode_packet16(datafull,bpos,pdb)
    elif pkt_code=="AF1F": #STA
        sym_metadata,bpos = decode_packet_AF1F(datafull,bpos)
    elif pkt_code=="BA07": #CR
        sym_metadata,bpos = decode_packet_BA07(datafull,bpos)
    elif pkt_code=="802": #MLDA
        sym_metadata,bpos = decode_packet_0802(datafull,bpos)
    elif pkt_code==12: #TDA
        sym_metadata,bpos = decode_packet12(datafull,bpos,data_len)
    else:
        print("Packet type not yet supported! Exiting...")
        sys.exit()

    return sym_metadata,bpos,pkt_code

def decode_packet12(datafull,bpos,data_len):

    sym={}
    iarray = []
    jarray = []
    sidiarray = []
    sidjarray = []
    sidarray = []

    k = 0
    kk = 1
    while bpos<data_len:
        if kk>1:
            #Packet Code
            pkt_code = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
            #bytelen = int(hexdata, 16)
            bpos+=2

        #Length of block (bytes)
        bytelen = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #I Position of marker
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        ii = twos_comp(i,16)
        iarray.append(ii)
        bpos+=2

        #J Position of marker
        j = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        jj = twos_comp(j,16)
        jarray.append(jj)
        bpos+=2
 
        #Apparently another packet type (5) for Storm ID
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #Length of block (bytes)
        bytelen = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #I Position of Storm ID
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        ii = twos_comp(i,16)
        sidiarray.append(ii)
        bpos+=2

        #J Position of Storm ID
        j = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        jj = twos_comp(j,16)
        sidjarray.append(jj)
        bpos+=2

        #Apparently there are two characters here (storm ID name?)
        sid = struct.unpack('<2s', datafull[bpos:bpos+2])[0]
        sidarray.append(sid)
        bpos+=2

        kk+=1

    sym['ipos'] = iarray
    sym['jpos'] = jarray
    sym['stormID_ipos'] = sidiarray
    sym['stormID_jpos'] = sidjarray
    sym['stormID'] = sidarray 

    return sym,bpos

def decode_packet16(datafull,bpos,pdb):

    sym={}

    #First Range Gate Index
    sym['gate0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of Range Bins
    sym['ngates'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #I Center of Sweep
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #J Center of Sweep
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Range Scale Factor (ICD says data type is scaled integer?)
    sym['range_scale'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of Radials
    sym['nrays'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This list of dicts will hold the radial headers
    sym_metadata=[]

    #This numpy array will hold our data
    darray = N.zeros((sym['nrays'],sym['ngates']))

    i=0
    irad=0
    while i<sym['nrays']:

        #Number of Bytes in Radial
        sym['nbytes'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #First Radial (ICD says data type is scaled integer)
        sym['ray0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]/10.0
        bpos+=2

        if i==0:
            irad = sym['ray0']

        #Radial Delta (ICD says data type is scaled integer)
        sym['dray'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]/10.0
        bpos+=2

        #Append the header data to the list for this radial
        sym_metadata.append(sym)

        #Now read the data!

        j=0
        while j<sym['ngates']:
            #hexdata = hd.dump(datafull[bpos:bpos+1],size=2,sep=' ')
            #ii = int(hexdata, 16)
            ii = struct.unpack('>B', datafull[bpos:bpos+1])[0]
            if pdb['prod_code'] == 134: #DVL
                darray[irad,j] = decode_VIL(ii)
            elif pdb['prod_code']==94: #N0Q (Reflectivity)
                darray[irad,j] = decode_Z(ii,pdb)
            else:
                darray[irad,j] = ii
            bpos+=1
            j+=1

        i+=1

        if irad<359:
            irad+=1
        else:
            irad=0

    if pdb['prod_code']==134: #DVL
        darray_masked = N.ma.masked_less_equal(darray,0.0)
    elif pdb['prod_code']==94: #N0Q (Reflectivity)
        darray_masked = N.ma.masked_less_equal(darray,-50.0)
    else:
        darray_masked = darray
    sym['data'] = darray_masked
  
    return sym_metadata,bpos

def decode_packet_AF1F(datafull,bpos):

    sym={}

    #First Range Gate Index
    sym['gate0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of Range Bins
    sym['ngates'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #I Center of Sweep
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #J Center of Sweep
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Range Scale Factor (ICD says data type is scaled integer?)
    sym['range_scale'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of Radials
    sym['nrays'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This list of dicts will hold the radial headers
    sym_metadata=[]

    #This numpy array will hold our data
    darray = N.zeros((sym['nrays'],sym['ngates']))

    i=0
    irad=0
    while i<sym['nrays']:
        #Number of Bytes in Radial (for packet AF1F these are RLE HWs)
        sym['nHWs'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #First Radial (ICD says data type is scaled integer)
        sym['ray0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]/10.0
        bpos+=2

        if i==0:
            irad = sym['ray0']

        #Radial Delta (ICD says data type is scaled integer)
        sym['dray'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]/10.0
        bpos+=2

        #Append the header data to the list for this radial
        sym_metadata.append(sym)

        j=0 #Halfword counter
        jj=0 #Range gate counter
        k=0 #Run counter
        #while jj<sym['ngates']:
        #    # "4-bit run code per ICD (page G-107)
        #    #hexdata = hd.dump(datafull[bpos:bpos+1],size=2,sep=' ')
        #    databit = struct.unpack('>B', datafull[bpos:bpos+1])[0]
        #    hexdata = hex(databit)[2:4]
        #    bpos+=1
        #    runcnt = int(hexdata[0], 16)
        #    color_code = int(hexdata[1], 16)
        #    k=0
        #    
        #    while k<runcnt:
        #        darray[irad,jj+k] = color_code
        #        k+=1
        #    jj=jj+k
        #    j+=1
        i+=1

        if irad<359:
            irad+=1
        else:
            irad=0

    sym['data'] = darray

    return sym_metadata,bpos

#See page 3-110 of RPG to Class 1 User ICD
def decode_packet_BA07(datafull,bpos):

    sym={}

    #Packet Code
    #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
    #sym['pkt_code'] = hexdata
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    sym['pkt_code'] = hex(i)[2:6].upper()
    bpos+=2

    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    #sym['pkt_code'] = hex(i)[2:6].upper()
    bpos+=2

    #I Start
    sym['i0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #J Start
    sym['j0'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #X Scale INT (scale factor for grid)
    sym['x_scale_int'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #X Scale DEC (OPUP only?)
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Y Scale INT (scale factor for grid)
    sym['y_scale_int'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Y Scale DEC (OPUP only?)
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Number of Rows
    sym['nrows'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #Packing Descriptor
    #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
    #i = int(hexdata, 16)
    i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
    bpos+=2

    #This list of dicts will hold the radial headers
    sym_metadata=[]

    #This numpy array will hold our data
    #darray = N.zeros((360,460))
    darray=[]

    i=0
    irad=0
    while i<sym['nrows']:

        #Packing Descriptor
        #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
        #i = int(hexdata, 16)
        #bpos+=2

        #Number of Bytes in Row (for packet BA07 these are RLE HWs)
        sym['nHWs'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #if i==0:
        #    irad = sym['i0']-1

        #Append the header data to the list for this radial
        #sym_metadata.append(sym)

        j=0 #Halfword counter
        jj=0 #Range gate counter
        k=0 #Run counter
        while j<sym['nHWs']:
            # "4-bit run code per ICD (page G-107)
            #hexdata = hd.dump(datafull[bpos:bpos+1],size=2,sep=' ')
            databit = struct.unpack('>B', datafull[bpos:bpos+1])[0]
            hexdata = hex(databit)[2:4]
            bpos+=1
            runcnt = int(hexdata[0], 16)
            color_code = int(hexdata[1], 16)

            k=0
            while k<runcnt:
                #darray[irad,jj+k] = color_code
                darray.append(color_code)
                k+=1

            j+=1

        bpos+=2
        i+=1

    darray2 = N.reshape(N.array(darray),(sym['nrows'],sym['nrows']))
    darray2 = N.flipud(darray2)
    sym['data'] = darray2

    return sym,bpos

#See page 3-102 of RPG to Class 1 User ICD (Fig 3-8a)
def decode_packet_0802(datafull,bpos):

    sym={}
    levels=[]

    azimuth = N.zeros((4,360))
    rangekm = N.zeros((4,360))

    k=0
    while k<4:
        if k>0: #skip packet code only the first time
            #Packet Code
            #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            hexdata = hex(i)[2:6].upper()
            bpos+=2

        #Color Code
        #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        hexdata = hex(i)[2:6].upper()
        sym['color'] = hexdata
        bpos+=2

        #Data Value
        #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        levels.append(i)
        bpos+=2

        #Now read the linked vectors for this color level-----
        #Packet Code
        #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        hexdata = hex(i)[2:6].upper()
        bpos+=2

        #Initial Point Indicator
        #hexdata = hd.dump(datafull[bpos:bpos+2],size=4,sep=' ')
        #i = int(hexdata, 16)
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        #I Starting Point
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        sym['i0'] = twos_comp(i,16)
        bpos+=2

        #J Starting Point
        i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        sym['j0'] = twos_comp(i,16)
        bpos+=2

        #Length of Vector (Bytes)
        sym['len_vectors'] = struct.unpack('>H', datafull[bpos:bpos+2])[0]
        bpos+=2

        j=0
        while j<360:
            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            ii = twos_comp(i,16)
            bpos+=2

            i = struct.unpack('>H', datafull[bpos:bpos+2])[0]
            jj = twos_comp(i,16)
            bpos+=2


            azm,rng = convert_ij_to_azran(ii,jj)
            azimuth[k,j] = azm
            rangekm[k,j] = rng

            j+=1

        k+=1

    sym['levels'] = levels
    sym['azm'] = azimuth
    sym['rng'] = rangekm
    
    return sym,bpos

#Adapted from the RPGCS_xy_to_azran function in RPGCS library
def convert_ij_to_azran(i,j):
    scale = 0.25 #cartesian grid has grid spacing of 1/4 km

    rng = scale * m.sqrt((i*i)+(j*j))
    
    if i==0 and j==0:
        azm=0
    else:
        azm = m.atan2(i,j)

    if azm < 0:
        azm = azm + 2.0*m.pi

    azm = azm*180.0/m.pi

    return azm,rng

def decode_VIL(x):
    if x==0:
        return 0.0
    elif x==1:
        return -3.0
    elif x<20:
        y = (x-2.0)/90.66
        return y
    elif x<254:
        y = m.exp((x-83.9028)/38.8763)
        return y
    elif x==254:
        return 80.0
    elif x==255: #spare
        return -5.0
    else:
        print("Error reading VIL value of "+str(x)+". EXITING.")
        sys.exit()

def decode_Z(x,pdb):
    if x==0:
        return -99.0
    elif x==1:
        return -999.9
    else:
        y = pdb['min_Z_dBZ'] + (x-2)*pdb['delta_Z_dBZ']
        return y
