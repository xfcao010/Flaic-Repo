
#include "c_wrapper.h"


map<int, vector<int>> CutFanout;
int hashadd(int NodeId, int CutFanoutId){
	assert(CutFanoutId>=NodeId);
	vector<int> CutFanouts;
	auto it = CutFanout.find(NodeId);
	if (it != CutFanout.end()){
		CutFanouts = it->second;
		if (find(CutFanouts.begin(), CutFanouts.end(), CutFanoutId) != CutFanouts.end())
		{	//cout<< "NodeId,CutFanoutId" << NodeId<<" "<<CutFanoutId<< endl;
			//cout<<NodeId
			//cout<<"1"<<endl;
			return 1;
		}
		else{
			CutFanouts.push_back( CutFanoutId);
			CutFanout[NodeId] = CutFanouts;
			//cout<< "NodeId,CutFanoutId" << NodeId<<" "<<CutFanoutId<< endl;
			//cout<<"2"<<endl;
			return 1;
		}
	}
	else{
		CutFanouts.push_back( CutFanoutId);
		CutFanout[NodeId] = CutFanouts;
		//cout<< "NodeId,CutFanoutId" << NodeId<<" "<<CutFanoutId<< endl;
		//cout<<"3"<<endl;
		return 1;
	}
	
}
int hashdel(int NodeId, int CutFanoutId){
	assert(CutFanoutId>=NodeId);
	vector<int> CutFanouts;
	auto it = CutFanout.find(NodeId);
	assert(it != CutFanout.end());
	
	CutFanouts = it->second;
	//cout<<"node,"<<endl;
	//cout<<NodeId<<endl;
	
	assert(find(CutFanouts.begin(), CutFanouts.end(), CutFanoutId) != CutFanouts.end());
	CutFanouts.erase(remove(CutFanouts.begin(), CutFanouts.end(), CutFanoutId));
	CutFanout[NodeId] = CutFanouts;
	return 1;
	
	
}
int hashprint(){
	for(auto it= CutFanout.begin(); it!=CutFanout.end(); it++){
		cout<<"Id"<< it->first<<endl;
		cout<<"cuts ";
		for(auto it2= it->second.begin(); it2!=it->second.end();it2++){
			cout<<*it2<<" ";
		}
		cout<<endl;
	}
	return 1;
}

int LutAreaCost(If_Man_t * p, If_Cut_t * pCut, int nLimit){
	
	If_Obj_t * pLeaf;
	int i;
	
	
	int mergedCut=0;
	
	If_CutForEachLeaf(p, pCut, pLeaf,i)
	{
		int LeafId = pLeaf->Id;
		vector<int> Fanouts = CutFanout[LeafId];
	
		for(auto it = Fanouts.begin(); it!=Fanouts.end(); it++)
		{	If_Cut_t * pCut0 = If_ObjCutBest( If_ManObj(p, *it));
			if(pCut0->nLeaves<6){
				if (pCut0->Delay-pCut->Delay >= 2.0 || pCut0->Delay-pCut->Delay <=-2.0)
				{}
				else
				{
				mergedCut += isTwoCutCanMerge(If_ObjCutBest( If_ManObj(p, *it)), pCut, nLimit);
				
				}
			}
			
		}
		
	} 
	return mergedCut;
	
}
int hashclear(){
	CutFanout.clear();
	return 0;
}
int import_match_result(If_DsdMan_t* pDsdMan, char* fileName)
{
	//ylog("Now in import_match_result()!\n");
	//ylog("pDsdMan: %p\n", pDsdMan);
	//ylog("fileName: %s\n", fileName);
	set_all_obj_mark(pDsdMan);

	if(strcmp(fileName, "all") == 0)
	{
		cout << "clear all obj mark" << endl;
		clear_all_obj_mark(pDsdMan);
		return 0;
	}
	//char line[100];
	string buf;
	unsigned int matchInfo;
	ifstream ifile;
	ifile.open(fileName, ios::in);
	//ifile.getline(line, 100);
	//cout << line << endl;
	bool flagBeg = false;
	int objId;
	while(!ifile.eof())
	{
		ifile >> buf;
		//cout << buf << endl;
		if(buf == "Matching")
		{
			ifile >> buf;
			//cout << buf << endl;
			if(buf == "==========")
			{
				//cout << "flagBeg turns to True" << endl;
				flagBeg = true;
				break;
			}
		}
	}

	if(flagBeg)
	{
		while(!ifile.eof())
		{
			ifile >> objId;
			ifile >> matchInfo; //input "1" or "2"
			clear_one_obj_mark(pDsdMan, objId);
			set_obj_match_info(pDsdMan, objId, matchInfo);
			
			//set_obj_match_info(pDsdMan, objId, matchInfo);
			
			//cout << "objId = " << objId << "\t" ;
			//cout << "matchInfo = " << matchInfo << "\t" << endl;
		}
	}
	else
		cout << "File Format Error!" << endl;
	ifile.close();
	//cout << "import match result done!" << endl;
	//print_Dsd_result(pDsdMan);
	printf("matchResFile: %s imported\n",fileName);
	return 0;
}







extern "C" int ymc_import_match_result_wrapper(If_DsdMan_t* pDsdMan, char* fileName)
{
	import_match_result(pDsdMan, fileName);
	return 0;
}
extern "C" int hashaddWrapper(int NodeId, int CutFanoutId)
{
	return hashadd(NodeId, CutFanoutId);
	
}
extern "C" int hashdelWrapper(int NodeId, int CutFanoutId)
{
	return hashdel(NodeId, CutFanoutId);
	
}
extern "C" int hashprintWrapper()
{
	return hashprint();
	
}
extern "C" int LutAreaCostWrapper(If_Man_t * p, If_Cut_t * pCut, int nLimit)
{
 	return LutAreaCost( p,  pCut,  nLimit);
}
extern "C" int hashclearWrapper(){
	return hashclear();
}
