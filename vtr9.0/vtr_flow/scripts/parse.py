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
benchmark_list=['attention_layer','bnn','bwave_like.fixed.large','bwave_like.fixed.small','clstm_like.large','clstm_like.medium','clstm_like.small','conv_layer','conv_layer_hls','dla_like.large','dla_like.medium','dla_like.small','dnnweaver','eltwise_layer','gemm_layer','lenet','lstm','reduction_layer','robot_rl','softmax','spmv','tpu_like.large.os','tpu_like.large.ws','tpu_like.small.os','tpu_like.small.ws']
#benchmark_list=['ASHL','ASHR','RoundShift','SCMP','SignedCeil','SSat','UCMP','USat']'arm_core','bgm','blob_merge','boundtop','ch_intrinsics','diffeq1','diffeq2','LU32PEEng','LU64PEEng','LU8PEEng',
#chan2_list=[282,246,222,84,62,98,76,268,334,392,270,40,38,250,284,250,296,240,208,226,260,90]
#chan_list=[int(i*2.3) for i in chan2_list]


abc_runtime=dict()
vpr_delay=list()
vpr_clb=list()
vpr_delay1=list()
vpr_clb1=list()
vpr_wl=dict()
vpr_rArea=list()
vpr_rArea1=list()
vpr_runtime=list()
vpr_chan=dict()

for i in benchmark_list1: 
    
    
   
    with open('vtr_ALM/{}/vpr_pipe_auto.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                    #if searchObj:
                        
                      #  vpr_clb.append( int(searchObj.group(1)))
                      #  line = f.readline()
                      #  continue
                    
                    searchObj = re.search(r'Total wirelength: (\S+),', line)
                    if searchObj:
                      
                        vpr_rArea.append( float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Final geomean non-virtual intra-domain period: (\S+) ns', line)
                    if searchObj:
                       
                        vpr_delay.append(float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Circuit successfully routed with a channel width factor of (\S+).', line)
                    if searchObj:
                       # #print("vprDelay = ", searchObj.group(1))
                        vpr_clb.append(int(searchObj.group(1)))
                        line = f.readline()
                        continue
                   
                    searchObj = re.search(r'The entire flow of VPR took (\S+) seconds', line)
                    if searchObj:
                        #print("vprRuntime = ", searchObj.group(1))
                        vpr_runtime.append(float(searchObj.group(1)))
                        break
                    line = f.readline()

for i in benchmark_list: 
    
    
   
    with open('koios_ALM/{}/vpr_pipe_auto.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                  #  searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                   # if searchObj:
                        
                       # vpr_clb.append( int(searchObj.group(1)))
                       # line = f.readline()
                       # continue
                    
                    searchObj = re.search(r'Total wirelength: (\S+),', line)
                    if searchObj:
                      
                        vpr_rArea.append( float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Final geomean non-virtual intra-domain period: (\S+) ns', line)
                    if searchObj:
                       
                        vpr_delay.append(float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Circuit successfully routed with a channel width factor of (\S+).', line)
                    if searchObj:
                        #print("vprDelay = ", searchObj.group(1))
                        vpr_clb.append(int(searchObj.group(1)))
                        line = f.readline()
                        continue
                   
                    searchObj = re.search(r'The entire flow of VPR took (\S+) seconds', line)
                    if searchObj:
                        #print("vprRuntime = ", searchObj.group(1))
                        vpr_runtime.append(float(searchObj.group(1)))
                        break
                    line = f.readline()

print("delay",pow(mult(vpr_delay),1/47))
print("clb",pow(mult(vpr_clb),1/47))
print("routing",pow(mult(vpr_rArea),1/47))

for i in benchmark_list1: 
    
    
   
    with open('vtr_FLAIC/{}/vpr_pipe_auto.out'.format(i),'r') as f:
                line = f.readline()
              
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                  #  if searchObj:
                        
                     #   vpr_clb1.append( int(searchObj.group(1)))
                     #   line = f.readline()
                    #    continue
                    
                    searchObj = re.search(r'Total wirelength: (\S+),', line)
                    if searchObj:
                      
                        vpr_rArea1.append( float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Final geomean non-virtual intra-domain period: (\S+) ns', line)
                    if searchObj:
                       
                        vpr_delay1.append(float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Circuit successfully routed with a channel width factor of (\S+).', line)
                    if searchObj:
                        #print("vprDelay = ", searchObj.group(1))
                        vpr_clb1.append(int(searchObj.group(1)))
                        line = f.readline()
                        continue
                   
                    searchObj = re.search(r'The entire flow of VPR took (\S+) seconds', line)
                    if searchObj:
                        #print("vprRuntime = ", searchObj.group(1))
                        vpr_runtime.append(float(searchObj.group(1)))
                        break
                    line = f.readline()

for i in benchmark_list:
   
    with open('koios_FLAIC/{}/vpr_pipe_auto.out'.format(i),'r') as f:
                line = f.readline()
                
                while line:
                    #searchObj = re.search(r'Netlist clb blocks: (\d+)', line)
                  #  if searchObj:
                        
                     #   vpr_clb1.append( int(searchObj.group(1)))
                        #line = f.readline()
                     #   continue
                    
                    searchObj = re.search(r'Total wirelength: (\S+),', line)
                    if searchObj:
                      
                        vpr_rArea1.append( float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Final geomean non-virtual intra-domain period: (\S+) ns', line)
                    if searchObj:
                      
                        vpr_delay1.append(float(searchObj.group(1)))
                        line = f.readline()
                        continue
                    searchObj = re.search(r'Circuit successfully routed with a channel width factor of (\S+).', line)
                    if searchObj:
                        #print("vprDelay = ", searchObj.group(1))
                        vpr_clb1.append(int(searchObj.group(1)))
                        line = f.readline()
                        continue
                   
                    searchObj = re.search(r'The entire flow of VPR took (\S+) seconds', line)
                    if searchObj:
                        #print("vprRuntime = ", searchObj.group(1))
                        vpr_runtime.append(float(searchObj.group(1)))
                        break
                    line = f.readline()
                   
print("delay",pow(mult(vpr_delay1),1/47))
print("clb",pow(mult(vpr_clb1),1/47))
print("routing",pow(mult(vpr_rArea1),1/47))
#for i in range(len(vpr_delay)):
	#print(benchmark_list[i],(vpr_delay1[i]-vpr_delay[i])/vpr_delay[i],(vpr_clb1[i]-vpr_clb[i])/vpr_clb[i],(vpr_rArea1[i]-vpr_rArea[i])/vpr_rArea[i]) 

