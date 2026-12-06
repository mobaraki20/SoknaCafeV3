// Native SDK translation of the independent LAN scope. QA plan only:
// no FwpmFilterAdd/Delete, no profile changes and no listener changes.
// Keep the existing firewall backend until the new backend has native acceptance.
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <initguid.h>
#include <fwpmu.h>
#include <netlistmgr.h>
#include <array>
#include <vector>
#include <iostream>
#include <memory>
#include <algorithm>
#include "LanScope.hpp"
#pragma comment(lib,"fwpuclnt.lib")
#pragma comment(lib,"rpcrt4.lib")

namespace sokna::lan {
static const GUID scopeSublayer={0xf491b9f4,0x4984,0x4ab6,{0x81,0xd1,0x91,0x9d,0xc0,0x4e,0x57,0xa2}};
struct Rule {
    FWPM_FILTER0 filter{};
    std::vector<FWPM_FILTER_CONDITION0> conditions;
    UINT64 weight{},adapter{};
    FWP_V4_ADDR_AND_MASK subnet{};
    Rule()=default;
    Rule(const Rule&)=delete;
    Rule& operator=(const Rule&)=delete;
    FWPM_FILTER_CONDITION0& add(const GUID& field, FWP_DATA_TYPE type, FWP_MATCH_TYPE match=FWP_MATCH_EQUAL) {
        FWPM_FILTER_CONDITION0 c{};
        c.fieldKey=field;c.matchType=match;c.conditionValue.type=type;
        conditions.push_back(c);return conditions.back();
    }
    void base(const Scope& s, FWP_BYTE_BLOB& app, bool v6, bool permit, UINT64 priority) {
        weight=priority;adapter=s.adapter;subnet={s.network,mask(s.prefix)};
        filter.displayData.name=const_cast<wchar_t*>(L"SOKNA LAN scoped policy");
        filter.flags=FWPM_FILTER_FLAG_PERSISTENT;
        filter.layerKey=v6?FWPM_LAYER_ALE_AUTH_RECV_ACCEPT_V6:FWPM_LAYER_ALE_AUTH_RECV_ACCEPT_V4;
        filter.subLayerKey=scopeSublayer;
        filter.weight.type=FWP_UINT64;filter.weight.uint64=&weight;
        filter.action.type=permit?FWP_ACTION_PERMIT:FWP_ACTION_BLOCK;
        // Permit stays soft; other security providers may still deny.
        add(FWPM_CONDITION_ALE_APP_ID,FWP_BYTE_BLOB_TYPE).conditionValue.byteBlob=&app;
        add(FWPM_CONDITION_IP_LOCAL_PORT,FWP_UINT16).conditionValue.uint16=s.port;
        add(FWPM_CONDITION_IP_PROTOCOL,FWP_UINT8).conditionValue.uint8=IPPROTO_TCP;
    }
    void loopback() {
        add(FWPM_CONDITION_FLAGS,FWP_UINT32,FWP_MATCH_FLAGS_ALL_SET).conditionValue.uint32=FWP_CONDITION_FLAG_IS_LOOPBACK;
    }
    void privateScope() {
        add(FWPM_CONDITION_IP_LOCAL_ADDRESS,FWP_V4_ADDR_MASK).conditionValue.v4AddrMask=&subnet;
        add(FWPM_CONDITION_IP_REMOTE_ADDRESS,FWP_V4_ADDR_MASK).conditionValue.v4AddrMask=&subnet;
        add(FWPM_CONDITION_IP_LOCAL_INTERFACE,FWP_UINT64).conditionValue.uint64=&adapter;
        add(FWPM_CONDITION_IP_ARRIVAL_INTERFACE,FWP_UINT64).conditionValue.uint64=&adapter;
        add(FWPM_CONDITION_ORIGINAL_PROFILE_ID,FWP_UINT32).conditionValue.uint32=NLM_NETWORK_CATEGORY_PRIVATE;
        add(FWPM_CONDITION_CURRENT_PROFILE_ID,FWP_UINT32).conditionValue.uint32=NLM_NETWORK_CATEGORY_PRIVATE;
    }
    void seal() {
        filter.numFilterConditions=static_cast<UINT32>(conditions.size());
        filter.filterCondition=conditions.data();
    }
};
using Plan=std::array<Rule,5>;
static std::unique_ptr<Plan> build(const Scope& s,FWP_BYTE_BLOB& app) {
    if(!valid(s)||!app.size||!app.data)throw std::invalid_argument("invalid scope or application identity");
    auto p=std::make_unique<Plan>();
    (*p)[0].base(s,app,false,true,300);(*p)[0].loopback();
    (*p)[1].base(s,app,false,true,200);(*p)[1].privateScope();
    (*p)[2].base(s,app,false,false,100);
    (*p)[3].base(s,app,true,true,300);(*p)[3].loopback();
    (*p)[4].base(s,app,true,false,100);
    for(auto& rule:*p)rule.seal();
    return p;
}
static bool fieldAvailable(const FWPM_LAYER0& layer,const GUID& field) {
    for(UINT32 i=0;i<layer.numFields;i++)
        if(layer.field[i].fieldKey && IsEqualGUID(*layer.field[i].fieldKey,field))return true;
    return false;
}
static void checkLayer(HANDLE engine,const Rule& rule) {
    FWPM_LAYER0* layer=nullptr;
    DWORD status=FwpmLayerGetByKey0(engine,&rule.filter.layerKey,&layer);
    if(status!=ERROR_SUCCESS||!layer)throw std::runtime_error("layer lookup failed: "+std::to_string(status));
    bool ok=std::all_of(rule.conditions.begin(),rule.conditions.end(),[&](const auto& c){return fieldAvailable(*layer,c.fieldKey);});
    FwpmFreeMemory0(reinterpret_cast<void**>(&layer));
    if(!ok)throw std::runtime_error("required native layer field unavailable");
}
}
int wmain() {
    using namespace sokna::lan;
    HANDLE engine=nullptr;
    FWP_BYTE_BLOB* id=nullptr;
    try {
        wchar_t self[32768]{};
        DWORD len=GetModuleFileNameW(nullptr,self,32768);
        if(!len||len>=32768)throw std::runtime_error("application identity path");
        DWORD status=FwpmGetAppIdFromFileName0(self,&id);
        if(status!=ERROR_SUCCESS||!id)throw std::runtime_error("application identity: "+std::to_string(status));
        const Scope sample{0xc0a80100u,24,17,18080};
        auto plan=build(sample,*id);
        // Read-only native capability observation; does not add filters,
        // change firewall policy, activate LAN or require a peer connection.
        status=FwpmEngineOpen0(nullptr,RPC_C_AUTHN_WINNT,nullptr,nullptr,&engine);
        if(status!=ERROR_SUCCESS)throw std::runtime_error("BFE unavailable: "+std::to_string(status));
        for(auto& rule:*plan)checkLayer(engine,rule);
        if((*plan)[1].filter.numFilterConditions!=9 ||
           (*plan)[2].filter.action.type!=FWP_ACTION_BLOCK ||
           (*plan)[4].filter.action.type!=FWP_ACTION_BLOCK ||
           ((*plan)[1].filter.flags&FWPM_FILTER_FLAG_CLEAR_ACTION_RIGHT)!=0)
            throw std::runtime_error("filter plan invariant");
        std::cout<<"{\"status\":\"PASS_NATIVE_READONLY_PLAN\",\"rules\":5,\"native_filter_applied\":false,\"native_lan\":false,\"production_authorized\":false}\n";
        FwpmEngineClose0(engine);FwpmFreeMemory0(reinterpret_cast<void**>(&id));return 0;
    } catch(const std::exception& e) {
        if(engine)FwpmEngineClose0(engine);
        if(id)FwpmFreeMemory0(reinterpret_cast<void**>(&id));
        std::cerr<<e.what()<<"\n";return 1;
    }
}
