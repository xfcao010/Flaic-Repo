import os
#'arm_core','bgm','blob_merge','boundtop','LU32PEEng','LU64PEEng','LU8PEEng'
#benchmark_list=['adder','bar','div','log2','max','multiplier','sin','sqrt','square','arbiter','cavlc','ctrl','dec','i2c','int2float','mem_ctrl','priority','router','voter']
#benchmark_list=['alu4','apex2','apex4','bigkey','clma','des','diffeq','dsip','elliptic','ex5p','ex2020','frisc','misex3','pdc','s298','s38427','s38584.2','seq','spla','tseng']
benchmark_list=['mcml','mkDelayWorker32B','mkPktMerge','mkSMAdapter4B','raygentop','sha','or1200','spree','stereovision0','stereovision1','stereovision2','stereovision3']
benchmark_list1=['attention_layer','bnn','bwave_like.fixed.large','bwave_like.fixed.small','bwave_like.float.small','clstm_like.large','clstm_like.medium','clstm_like.small','conv_layer','conv_layer_hls','dla_like.large','dla_like.medium','dla_like.small','dnnweaver','eltwise_layer','gemm_layer','lenet','lstm','reduction_layer','robot_rl','softmax','spmv','tpu_like.large.os','tpu_like.large.ws','tpu_like.small.os','tpu_like.small.ws']
#'arm_core','bgm','blob_merge','boundtop','ch_intrinsics','diffeq1','diffeq2','LU32PEEng','LU64PEEng'
print("VTR")
for i in benchmark_list:  
   print("ALM and FLAIC auto channel width on pipeline benchmark")
   os.system('./run_vtr_flow.py  vtr_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr '.format(i,i))  
   os.system('mv temp/vpr.out vtr_FLAIC/{}/vpr_pipe_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_FLAIC/{}/report_timing_pipe_auto.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  vtr_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr '.format(i,i))  
   os.system('mv temp/vpr.out vtr_ALM/{}/vpr_pipe_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_ALM/{}/report_timing_pipe_auto.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   print("ALM and FLAIC 300 channel width on pipeline benchmark")
   os.system('./run_vtr_flow.py  vtr_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr --route_chan_width 300'.format(i,i))  
   os.system('mv temp/vpr.out vtr_FLAIC/{}/vpr_pipe.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_FLAIC/{}/report_timing_pipe.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  vtr_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr --route_chan_width 300'.format(i,i))
   os.system('mv temp/vpr.out vtr_ALM/{}/vpr_pipe.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_ALM/{}/report_timing_pipe.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   print("ALM and FLAIC 300 channel width on original benchmark")
   os.system('./run_vtr_flow.py  vtr_FLAIC/{}/{}.abc.blif  FLAIC_com.xml  -start vpr --route_chan_width 300'.format(i,i))  
   os.system('mv temp/vpr.out vtr_FLAIC/{}/vpr.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_FLAIC/{}/report_timing.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  vtr_ALM/{}/{}.abc.blif  ALM_com.xml  -start vpr --route_chan_width 300'.format(i,i))
   os.system('mv temp/vpr.out vtr_ALM/{}/vpr.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_ALM/{}/report_timing.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   
   print("ALM and FLAIC auto channel width on original benchmark")   
   os.system('./run_vtr_flow.py  vtr_FLAIC/{}/{}.abc.blif  FLAIC_com.xml  -start vpr '.format(i,i)) 
   os.system('mv temp/vpr.out vtr_FLAIC/{}/vpr_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_FLAIC/{}/report_timing_auto.setup.rpt'.format(i))
   os.system('rm -r temp') 
   os.system('./run_vtr_flow.py  vtr_ALM/{}/{}.abc.blif  ALM_com.xml  -start vpr '.format(i,i))
   os.system('mv temp/vpr.out vtr_ALM/{}/vpr_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt vtr_ALM/{}/report_timing_auto.setup.rpt'.format(i))
   os.system('rm -r temp')
print("KOIOS")
for i in benchmark_list1:  
   print("ALM and FLAIC auto channel width on pipeline benchmark")
   os.system('./run_vtr_flow.py  koios_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr '.format(i,i))  
   os.system('mv temp/vpr.out koios_FLAIC/{}/vpr_pipe_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_FLAIC/{}/report_timing_pipe_auto.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  koios_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr '.format(i,i))  
   os.system('mv temp/vpr.out koios_ALM/{}/vpr_pipe_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_ALM/{}/report_timing_pipe_auto.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   print("ALM and FLAIC 300 channel width on pipeline benchmark")
   os.system('./run_vtr_flow.py  koios_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr --route_chan_width 300'.format(i,i))  
   os.system('mv temp/vpr.out koios_FLAIC/{}/vpr_pipe.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_FLAIC/{}/report_timing_pipe.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  koios_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr --route_chan_width 300'.format(i,i))
   os.system('mv temp/vpr.out koios_ALM/{}/vpr_pipe.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_ALM/{}/report_timing_pipe.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   print("ALM and FLAIC 300 channel width on original benchmark")
   os.system('./run_vtr_flow.py  koios_FLAIC/{}/{}.abc.blif  FLAIC_com.xml  -start vpr --route_chan_width 300'.format(i,i))  
   os.system('mv temp/vpr.out koios_FLAIC/{}/vpr.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_FLAIC/{}/report_timing.setup.rpt'.format(i))
   os.system('rm -r temp')
   os.system('./run_vtr_flow.py  koios_ALM/{}/{}.abc.blif  ALM_com.xml  -start vpr --route_chan_width 300'.format(i,i))
   os.system('mv temp/vpr.out koios_ALM/{}/vpr.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_ALM/{}/report_timing.setup.rpt'.format(i))
   os.system('rm -r temp')
   
   
   print("ALM and FLAIC auto channel width on original benchmark")   
   os.system('./run_vtr_flow.py  koios_FLAIC/{}/{}.abc.blif  FLAIC_com.xml  -start vpr '.format(i,i)) 
   os.system('mv temp/vpr.out koios_FLAIC/{}/vpr_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_FLAIC/{}/report_timing_auto.setup.rpt'.format(i))
   os.system('rm -r temp') 
   os.system('./run_vtr_flow.py  koios_ALM/{}/{}.abc.blif  ALM_com.xml  -start vpr '.format(i,i))
   os.system('mv temp/vpr.out koios_ALM/{}/vpr_auto.out'.format(i))
   os.system('mv temp/report_timing.setup.rpt koios_ALM/{}/report_timing_auto.setup.rpt'.format(i))
   os.system('rm -r temp')

