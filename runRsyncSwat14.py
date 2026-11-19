
from os import path,system
import time

while True:
#    radars = ['KMXX', 'KHTX', 'KLSX', 'KSHV', 'KNQA', 'KPAH', 'KVAX', 'KTLH','KJKL', 'KLZK', 'KMRX', 'KBMX', 'KEVX', 'KGWX', 'KEOX', 'KLIX', 'KSRX', 'KJGX', 'KHPX', 'KDGX', 'KOHX', 'KVWX', 'KLCH', 'KLVX', 'KFFC', 'KMOB', 'KSGF', 'KGSP', 'KPOE', 'KEAX']
    #radars = ['KSGF', 'KLZK', 'KSHV', 'KPOE', 'KLCH', 'KDGX', 'KGWX', 'KNQA', 'KHTX', 'KOHX', 'KHPX']
    #radars = ['KPAH', 'KMRX', 'KMOB', 'KBMX', 'KMXX', 'KEOX', 'KEVX', 'KTLH', 'KVAX', 'KJAX', 'KJGX', 'KFFC', 'KGSP', 'KCAE']
    #radars = ['KTLX','KFDR','KVNX','KINX','KICT','KAMA']
    radars = ['KBYX', 'KAMX','KTBW','KMLB','KJAX','KTLH']
    #radars = ['KFCC', 'KJGX','KCLX','KCAE','KGSP','KLTX','KVAX','KMXX','KMHX','KRAX','KMRX','KFCX','KJAX','KAKQ']

    for i in radars:

        syscmd = "rsync -avhz w2swat14:/localdata/realtime/radar/{}/ /work/thea.sandmael/radar/Ian/{}".format(i,i)
        print(syscmd)
        system(syscmd)

