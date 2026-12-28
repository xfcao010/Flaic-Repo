
#pragma once
#include <iostream>
#include <fstream>
#include <cstdio>
#include <vector>
#include <map>
#include <algorithm>
#include <memory>
extern "C" {
#include "base/abc/abc.h"
#include "map/if/if.h"
#include <sys/time.h>
extern Abc_Ntk_t * Abc_NtkIf(Abc_Ntk_t * pNtk, If_Par_t * pPars);
}
#ifdef USE_METIS
#include <metis.h>
#endif



extern "C" {
extern int set_all_obj_mark(If_DsdMan_t* pMan);
extern int clear_all_obj_mark(If_DsdMan_t* pMan);
extern void clear_one_obj_mark(If_DsdMan_t* pMan, int iObjId);
extern void set_obj_match_info(If_DsdMan_t* pMan, int iObjId, unsigned int matchInfo);
extern void print_Dsd_result(If_DsdMan_t* pMan);
extern int             isTwoCutCanMerge( If_Cut_t * pCut0, If_Cut_t * pCut1, int Limit );
}

using namespace std;



int import_match_result(If_DsdMan_t* pDsdMan, char* fileName);

















//for namespace



