import os
import re
import sys
def join_continued_lines(lines):
	joined_lines=[]
	buffer = ""
	for line in lines:
		stripped = line.rstrip()
		if stripped.endswith("\\"):
			buffer += stripped[:-1] + " "
		else:
			buffer += stripped
			joined_lines.append(buffer)
			buffer = ""
	if buffer:
		joined_lines.append(buffer)
	
	return joined_lines
def process_blif(blif_lines):
	blif_lines=join_continued_lines(blif_lines)
	inputs=set()
	outputs=set()
	latch_outputs=set()
	latch_inputs=set()
	new_latches=set()
	subckt_output_latches=set()
	subckt_input_latches=set()
	clk_name=""
	
	flagIn=1
	flagO=1
	for line in blif_lines:
		stripped=line.strip()
		if stripped.startswith(".inputs") and flagIn==1:
			parts=stripped.split()
			inputs.update(parts[1:])
			flagIn=0
		#elif stripped.startswith(".outputs") and flagO==1:
		#	parts = stripped.split()
		#	outputs.update(parts[1:])
		#	flagO=0
		elif stripped.startswith(".latch"):
			parts= stripped.split()
			if len(parts)>=2:
				latch_outputs.add(parts[2])
				latch_inputs.add(parts[1])
				clk_name=parts[4]
		
	inputs.remove(clk_name)
	latch_outputs.add("unconn")
	latch_outputs.add("vcc")
	latch_outputs.add("gnd")
	new_lines=[]
	for line in blif_lines:
		stripped=line.strip()
		if stripped.startswith(".inputs") or stripped.startswith(".outputs"):
			new_lines.append(line)
		elif stripped.startswith(".subckt adder"):
			parts = line.split()
			header= parts[0]
			model = parts[1]
			new_parts=[header, model]
			pin_pairs = parts[2:]
			for idx, p in enumerate(pin_pairs):
				if "=" not in p:
					new_parts.append(p)
					continue
				pin,net=p.split("=")

				if pin == "sumout":
					if net in latch_inputs:
						new_parts.append(f"{pin}={net}") 
					else:
						tmp_net = f"{net}_tmp"
						new_parts.append(f"{pin}={tmp_net}")
						subckt_output_latches.add(net)
				elif pin == 'cin' or pin =='cout' :
					new_parts.append(f"{pin}={net}")
				else:
					if net in latch_outputs:
						new_parts.append(f"{pin}={net}")
					else:
						new_parts.append(f"{pin}={net}_latch")
						subckt_input_latches.add(net)
			new_lines.append(" ".join(new_parts))
		elif stripped.startswith(".subckt multiply"):
			stripped=stripped+f" clk={clk_name}"
			new_lines.append(stripped)
		elif stripped.startswith(".inputs a[0]"):
			stripped=stripped+" clk"
			new_lines.append(stripped)
		else:
			new_line = line
			for i in inputs:
				new_line=re.sub(rf'\b{i}\b',f"{i}_latch",new_line)
			#for o in outputs:
				#new_line=re.sub(rf'\b{o}\b',f"{o}_latch",new_line)
			new_lines.append(new_line)
	for i in sorted(inputs):
		new_latches.add(f".latch {i} {i}_latch re {clk_name} 0")
	#for o in sorted(outputs):
	#	new_latches.add(f".latch {o}_latch {o} re {clk_name} 0")
	for net in subckt_output_latches:
		new_latches.add(f".latch {net}_tmp {net} re {clk_name} 0")
	for net in subckt_input_latches:
		new_latches.add(f".latch {net} {net}_latch re {clk_name} 0")
	
	pos=0
	for i in range(len(new_lines)):
		if new_lines[i].startswith(".latch"):
			pos=i
			break


	for latches in new_latches:
		new_lines.insert(pos,latches)
	return "\n".join(new_lines)


	


#'arm_core','bgm','blob_merge','boundtop','LU32PEEng','LU64PEEng','LU8PEEng'
#benchmark_list=['adder','bar','div','log2','max','multiplier','sin','sqrt','square','arbiter','cavlc','ctrl','dec','i2c','int2float','mem_ctrl','priority','router','voter']
#benchmark_list=['alu4','apex2','apex4','bigkey','clma','des','diffeq','dsip','elliptic','ex5p','ex2020','frisc','misex3','pdc','s298','s38427','s38584.2','seq','spla','tseng']
benchmark_list=['arm_core','bgm','blob_merge','boundtop','ch_intrinsics','diffeq1','diffeq2','LU32PEEng','LU64PEEng','LU8PEEng','mcml','mkDelayWorker32B','mkPktMerge','mkSMAdapter4B','raygentop','sha','or1200','spree','stereovision0','stereovision1','stereovision2','stereovision3']
benchmark_list1=['attention_layer','bnn','bwave_like.fixed.large','bwave_like.fixed.small','bwave_like.float.small','clstm_like.small','conv_layer','conv_layer_hls','dla_like.small','dnnweaver','eltwise_layer','gemm_layer','lenet','lstm','reduction_layer','robot_rl','softmax','spmv','tpu_like.large.ws','tpu_like.small.ws','tpu_like.large.os','tpu_like.small.os']
#benchmark_list=['ASHL','ASHR','RoundShift','SCMP','SignedCeil','SSat','UCMP','USat']
#'clstm_like.large','clstm_like.medium','dla_like.large','dla_like.medium'
#chan2_list=[282,246,222,84,62,98,76,268,334,392,270,40,38,250,284,250,296,240,208,226,260,90]
#chan_list=[int(i*2.3) for i in chan2_list]

if __name__=="__main__":
	for i in benchmark_list: 
    
    #os.system('./yosys/yosys -p "read_verilog /home/xfcao/op_verilog_2_cxf/No_reg/{}.v ; proc; opt; techmap; write_blif /home/xfcao/op_verilog_2_cxf/No_reg/{}.blif;" '.format(i,i))
    #os.system('./run_vtr_flow.py /home/xfcao/abc/parmys_vtr/{}.parmys.blif  k8.xml  -start abc -end abc '.format(i))
    #os.system('../abc/abc -c "read /home/xfcao/op_verilog_2_cxf/No_reg/{}.blif; dsd_load /home/xfcao/dslut.dsd; strash; dch; if -k -K 8; ps; write_blif /home/xfcao/op_verilog_2_cxf/No_reg/{}.abc_2slut.blif;"'.format(i,i))
    #os.system('mv temp vtr_alm/{}'.format(i))
   # os.system('cp vtr_alm/{}/{}.abc_pre.blif vtr_alm_prepack/'.format(i,i))
   #if chan_list[i]%2!=0:
   	#chan_list[i] = chan_list[i]+2
   
		os.system('./run_vtr_flow.py  vtr_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr --route_chan_width 300'.format(i,i))
		
		os.system('mv temp/vpr.out vtr_ALM/{}/vpr_pipe.out'.format(i))
		os.system('mv temp/vpr_stdout.log vtr_ALM/{}/vpr_stdout_pipe.log'.format(i))
		os.system('mv temp/report_timing.setup.rpt vtr_ALM/{}/report_timing_pipe.setup.rpt'.format(i))
		os.system('rm -r temp')
		
		
		os.system('./run_vtr_flow.py  vtr_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr --route_chan_width 300'.format(i,i))
		
		os.system('mv temp/vpr.out vtr_FLAIC/{}/vpr_pipe.out'.format(i))
		os.system('mv temp/vpr_stdout.log vtr_FLAIC/{}/vpr_stdout_pipe.log'.format(i))
		os.system('mv temp/report_timing.setup.rpt vtr_FLAIC/{}/report_timing_pipe.setup.rpt'.format(i))
		os.system('rm -r temp')
	'''
	for i in benchmark_list:
		with open('vtr_ALM/{}/{}.abc.blif'.format(i,i),'r') as f:
			blif_lines=f.readlines()
		result=process_blif(blif_lines)
		with open('vtr_ALM/{}/{}.abc_pipe.blif'.format(i,i),"w") as f:
			f.write(result)
		print(i,"done")
		with open('vtr_FLAIC/{}/{}.abc.blif'.format(i,i),'r') as f:
			blif_lines=f.readlines()
		result=process_blif(blif_lines)
		with open('vtr_FLAIC/{}/{}.abc_pipe.blif'.format(i,i),"w") as f:
			f.write(result)
		print(i,"FLAIC done")
	'''
	for i in benchmark_list1:
		with open('koios_ALM/{}/{}.abc.blif'.format(i,i),'r') as f:
			blif_lines=f.readlines()
		result=process_blif(blif_lines)
		with open('koios_ALM/{}/{}.abc_pipe.blif'.format(i,i),"w") as f:
			f.write(result)
		print(i,"done")

		os.system('./run_vtr_flow.py  koios_ALM/{}/{}.abc_pipe.blif  ALM.xml  -start vpr --route_chan_width 300'.format(i,i))
		
		os.system('mv temp/vpr.out koios_ALM/{}/vpr_pipe.out'.format(i))
		os.system('mv temp/vpr_stdout.log koios_ALM/{}/vpr_stdout_pipe.log'.format(i))
		os.system('mv temp/report_timing.setup.rpt koios_ALM/{}/report_timing_pipe.setup.rpt'.format(i))
		os.system('rm -r temp')



		with open('koios_FLAIC/{}/{}.abc.blif'.format(i,i),'r') as f:
			blif_lines=f.readlines()
		result=process_blif(blif_lines)
		with open('koios_FLAIC/{}/{}.abc_pipe.blif'.format(i,i),"w") as f:
			f.write(result)
		print(i,"FLAIC done")
		os.system('./run_vtr_flow.py  koios_FLAIC/{}/{}.abc_pipe.blif  FLAIC.xml  -start vpr --route_chan_width 300'.format(i,i))
		
		os.system('mv temp/vpr.out koios_FLAIC/{}/vpr_pipe.out'.format(i))
		os.system('mv temp/vpr_stdout.log koios_FLAIC/{}/vpr_stdout_pipe.log'.format(i))
		os.system('mv temp/report_timing.setup.rpt koios_FLAIC/{}/report_timing_pipe.setup.rpt'.format(i))
		os.system('rm -r temp')

   #os.system('./run_vtr_flow.py  ../benchmarks/verilog/koios/{}.v  inten.xml  -end abc '.format(i))
  
   #os.system('mv temp koios/{}'.format(i))   
		
		
		
  # os.system('mv  koios/{}/parmys.out koios_FLAIC/{}/    '.format(i,i))
   
   
   #os.system('./run_vtr_flow.py  ../benchmarks/verilog/{}.v deep_frac.xml  '.format(i))
   #os.system('mv temp/vpr.out deep_frac/{}_vpr.out'.format(i))
   
	
	