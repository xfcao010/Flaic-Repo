import os
import re
import math

def mult(lista):
     mul=1.0
     for i in lista:
          mul=mul*i
     return mul
#'arm_core','bgm','blob_merge','boundtop','LU32PEEng','LU64PEEng','LU8PEEng'
#benchmark_list=['adder','bar','div','log2','max','multiplier','sin','sqrt','square','arbiter','cavlc','ctrl','dec','i2c','int2float','mem_ctrl','priority','router','voter']
#benchmark_list=['alu4','apex2','apex4','bigkey','clma','des','diffeq','dsip','elliptic','ex5p','ex2020','frisc','misex3','pdc','s298','s38427','s38584.2','seq','spla','tseng']
benchmark_list1=['arm_core','bgm','blob_merge','boundtop','ch_intrinsics','diffeq1','diffeq2','LU32PEEng','LU64PEEng','LU8PEEng','mcml','mkDelayWorker32B','mkPktMerge','mkSMAdapter4B','raygentop','sha','or1200','spree','stereovision0','stereovision1','stereovision2','stereovision3']
benchmark_list=['attention_layer','bnn','bwave_like.fixed.large','bwave_like.fixed.small','clstm_like.large','clstm_like.medium','clstm_like.small','conv_layer','conv_layer_hls','dla_like.medium','dla_like.small','dnnweaver','eltwise_layer','gemm_layer','lenet','lstm','reduction_layer','robot_rl','softmax','spmv','tpu_like.large.os','tpu_like.large.ws','tpu_like.small.os','tpu_like.small.ws']
#benchmark_list=['ASHL','ASHR','RoundShift','SCMP','SignedCeil','SSat','UCMP','USat']'arm_core','bgm','blob_merge','boundtop','ch_intrinsics','diffeq1','diffeq2','LU32PEEng','LU64PEEng','LU8PEEng',
#chan2_list=[282,246,222,84,62,98,76,268,334,392,270,40,38,250,284,250,296,240,208,226,260,90]
#chan_list=[int(i*2.3) for i in chan2_list]

used6_ALM=0
used7_ALM=0
used8_ALM=0
used6_FLAIC=0
used7_FLAIC=0
used8_FLAIC=0
usedALL_ALM=0
usedALL_FLAIC=0
total6_ALM=0
total7_ALM=0
total8_ALM=0
total6_FLAIC=0
total7_FLAIC=0
total8_FLAIC=0
totalALL_ALM=0
totalALL_FLAIC=0
for i in benchmark_list1: 
    
    
   
    with open('vtr_ALM/{}/abc0.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                    #if searchObj:
                        
                      #  vpr_clb.append( int(searchObj.group(1)))
                      #  line = f.readline()
                      #  continue
                   
                    searchObj = re.search(r'Useless cuts  6  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used6_ALM+=int((searchObj.group(1)))
                        total6_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts  7  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used7_ALM+=int((searchObj.group(1)))
                        total7_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    
                    searchObj = re.search(r'Useless cuts  8  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used8_ALM+=int((searchObj.group(1)))
                        total8_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts all = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        usedALL_ALM+=int((searchObj.group(1)))
                        totalALL_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        break
                    line = f.readline()

for i in benchmark_list: 
    
    
   
    with open('koios_ALM/{}/abc0.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                    #if searchObj:
                        
                      #  vpr_clb.append( int(searchObj.group(1)))
                      #  line = f.readline()
                      #  continue
                   
                    searchObj = re.search(r'Useless cuts  6  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used6_ALM+=int((searchObj.group(1)))
                        total6_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts  7  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used7_ALM+=int((searchObj.group(1)))
                        total7_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    
                   
                    searchObj = re.search(r'Useless cuts  8  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used8_ALM+=int((searchObj.group(1)))
                        total8_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts all = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        usedALL_ALM+=int((searchObj.group(1)))
                        totalALL_ALM+=int((searchObj.group(2)))
                        line = f.readline()
                        break
                    line = f.readline()



for i in benchmark_list1: 
    
    
   
    with open('vtr_FLAIC/{}/abc0.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                    #if searchObj:
                        
                      #  vpr_clb.append( int(searchObj.group(1)))
                      #  line = f.readline()
                      #  continue
                   
                    searchObj = re.search(r'Useless cuts  6  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used6_FLAIC+=int((searchObj.group(1)))
                        total6_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts  7  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used7_FLAIC+=int((searchObj.group(1)))
                        total7_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    
                   
                    searchObj = re.search(r'Useless cuts  8  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used8_FLAIC+=int((searchObj.group(1)))
                        total8_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts all = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        usedALL_FLAIC+=int((searchObj.group(1)))
                        totalALL_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        break
                    line = f.readline()

for i in benchmark_list:
   
    with open('koios_FLAIC/{}/abc0.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                    #if searchObj:
                        
                      #  vpr_clb.append( int(searchObj.group(1)))
                      #  line = f.readline()
                      #  continue
                   
                    searchObj = re.search(r'Useless cuts  6  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used6_FLAIC+=int((searchObj.group(1)))
                        total6_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts  7  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used7_FLAIC+=int((searchObj.group(1)))
                        total7_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    
                   
                    searchObj = re.search(r'Useless cuts  8  = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        used8_FLAIC+=int((searchObj.group(1)))
                        total8_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Useless cuts all = +(\S+) +\(out of +(\S+)\)', line)
                    if searchObj:
                      
                        usedALL_FLAIC+=int((searchObj.group(1)))
                        totalALL_FLAIC+=int((searchObj.group(2)))
                        line = f.readline()
                        break
                    line = f.readline()
print(used6_ALM,total6_ALM,used6_ALM/total6_ALM)                   
print(used7_ALM,total7_ALM,used7_ALM/total7_ALM)
print(used8_ALM,total8_ALM,used8_ALM/total8_ALM)
print(usedALL_ALM,totalALL_ALM,usedALL_ALM/totalALL_ALM)
print(used6_FLAIC,total6_FLAIC,used6_FLAIC/total6_FLAIC)                   
print(used7_FLAIC,total7_FLAIC,used7_FLAIC/total7_FLAIC)
print(used8_FLAIC,total8_FLAIC,used8_FLAIC/total8_FLAIC)
print(usedALL_FLAIC,totalALL_FLAIC,usedALL_FLAIC/totalALL_FLAIC)
#for i in range(len(vpr_delay)):
	#print(benchmark_list[i],(vpr_delay1[i]-vpr_delay[i])/vpr_delay[i],(vpr_clb1[i]-vpr_clb[i])/vpr_clb[i],(vpr_rArea1[i]-vpr_rArea[i])/vpr_rArea[i]) 

