// Native SDK translation and owned transaction backend. QA entrypoint is
// read-only: it does not call replaceOwnedPolicy or change the listener.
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
static const GUID scopeProvider={0x81680cfa,0xd887,0x4b5e,{0x85,0xf2,0xf6,0x2d,0xa6,0x57,0x91,0x3a}};
static GUID ownedFilterKey(size_t i) {
    return GUID{0xc122b586,0x6ab5,0x4c46,{0xa1,0x04,0x9f,0x45,0x63,0x2d,0x11,static_cast<unsigned char>(i+1)}};
}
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
    for(size_t i=0;i<p->size();++i){auto& rule=(*p)[i];rule.filter.filterKey=ownedFilterKey(i);rule.filter.providerKey=const_cast<GUID*>(&scopeProvider);rule.seal();}
    return p;
}
// Full descriptor comparison is used for readback and expected-old admission.
// Never replace a rule solely because its name resembles a SOKNA rule.
static bool sameValue(const FWP_CONDITION_VALUE0& a,const FWP_CONDITION_VALUE0& b) {
    if(a.type!=b.type)return false;
    switch(a.type){
      case FWP_UINT8:return a.uint8==b.uint8;
      case FWP_UINT16:return a.uint16==b.uint16;
      case FWP_UINT32:return a.uint32==b.uint32;
      case FWP_UINT64:return a.uint64&&b.uint64&&*a.uint64==*b.uint64;
      case FWP_BYTE_BLOB_TYPE:return a.byteBlob&&b.byteBlob&&a.byteBlob->data&&b.byteBlob->data&&a.byteBlob->size==b.byteBlob->size&&std::equal(a.byteBlob->data,a.byteBlob->data+a.byteBlob->size,b.byteBlob->data);
      case FWP_V4_ADDR_MASK:return a.v4AddrMask&&b.v4AddrMask&&a.v4AddrMask->addr==b.v4AddrMask->addr&&a.v4AddrMask->mask==b.v4AddrMask->mask;
      default:return false;
    }
}
static bool sameFilter(const FWPM_FILTER0& a,const FWPM_FILTER0& b) {
    if(!IsEqualGUID(a.filterKey,b.filterKey)||!a.providerKey||!b.providerKey||!IsEqualGUID(*a.providerKey,*b.providerKey)||
       !IsEqualGUID(a.layerKey,b.layerKey)||!IsEqualGUID(a.subLayerKey,b.subLayerKey)||
       a.flags!=b.flags||a.action.type!=b.action.type||a.weight.type!=FWP_UINT64||b.weight.type!=FWP_UINT64||
       !a.weight.uint64||!b.weight.uint64||*a.weight.uint64!=*b.weight.uint64||
       a.numFilterConditions!=b.numFilterConditions||!a.filterCondition||!b.filterCondition)return false;
    for(UINT32 i=0;i<a.numFilterConditions;i++){
        const auto& c=a.filterCondition[i];unsigned matches=0;
        for(UINT32 j=0;j<b.numFilterConditions;j++){
            const auto& d=b.filterCondition[j];
            if(IsEqualGUID(c.fieldKey,d.fieldKey)&&c.matchType==d.matchType&&sameValue(c.conditionValue,d.conditionValue))++matches;
        }
        if(matches!=1)return false;
    }
    return true;
}
static void check(DWORD code,const char* operation){
    if(code!=ERROR_SUCCESS)throw std::runtime_error(std::string(operation)+": "+std::to_string(code));
}
static constexpr wchar_t providerName[]=L"SOKNA Local LAN scoped protection";
static constexpr wchar_t sublayerName[]=L"SOKNA Local LAN scoped protection v1";
static void ensureOwnedObjects(HANDLE engine,bool create) {
    FWPM_PROVIDER0* provider=nullptr;
    DWORD status=FwpmProviderGetByKey0(engine,&scopeProvider,&provider);
    if(status==static_cast<DWORD>(FWP_E_PROVIDER_NOT_FOUND)&&create){
        FWPM_PROVIDER0 p{};p.providerKey=scopeProvider;p.displayData.name=const_cast<wchar_t*>(providerName);p.flags=FWPM_PROVIDER_FLAG_PERSISTENT;
        check(FwpmProviderAdd0(engine,&p,nullptr),"create owned provider");
        status=FwpmProviderGetByKey0(engine,&scopeProvider,&provider);
    }
    check(status,"owned provider lookup");
    bool validProvider=provider&&provider->displayData.name&&std::wstring(provider->displayData.name)==providerName&&provider->flags==FWPM_PROVIDER_FLAG_PERSISTENT&&!provider->serviceName;
    FwpmFreeMemory0(reinterpret_cast<void**>(&provider));
    if(!validProvider)throw std::runtime_error("provider ownership mismatch");
    FWPM_SUBLAYER0* layer=nullptr;
    status=FwpmSubLayerGetByKey0(engine,&scopeSublayer,&layer);
    if(status==static_cast<DWORD>(FWP_E_SUBLAYER_NOT_FOUND)&&create){
        FWPM_SUBLAYER0 l{};l.subLayerKey=scopeSublayer;l.displayData.name=const_cast<wchar_t*>(sublayerName);
        l.flags=FWPM_SUBLAYER_FLAG_PERSISTENT;l.providerKey=const_cast<GUID*>(&scopeProvider);l.weight=0x100;
        check(FwpmSubLayerAdd0(engine,&l,nullptr),"create owned sublayer");
        status=FwpmSubLayerGetByKey0(engine,&scopeSublayer,&layer);
    }
    check(status,"owned sublayer lookup");
    bool validLayer=layer&&layer->providerKey&&IsEqualGUID(*layer->providerKey,scopeProvider)&&layer->displayData.name&&
        std::wstring(layer->displayData.name)==sublayerName&&layer->flags==FWPM_SUBLAYER_FLAG_PERSISTENT&&layer->weight==0x100;
    FwpmFreeMemory0(reinterpret_cast<void**>(&layer));
    if(!validLayer)throw std::runtime_error("sublayer ownership mismatch");
}
static void verifySet(HANDLE engine,const Plan* expected) {
    // Reject unexpected filters in the owned sublayer, not just missing keys.
    // No filter from an unrelated provider/sublayer is removed or altered.
    HANDLE enumeration=nullptr;
    check(FwpmFilterCreateEnumHandle0(engine,nullptr,&enumeration),"enumerate WFP");
    size_t seen=0;
    try{
        while(true){
            FWPM_FILTER0** rows=nullptr;UINT32 count=0;
            DWORD code=FwpmFilterEnum0(engine,enumeration,64,&rows,&count);
            if(code!=ERROR_SUCCESS){if(rows)FwpmFreeMemory0(reinterpret_cast<void**>(&rows));check(code,"filter enumeration");}
            bool mismatch=false;
            for(UINT32 i=0;i<count;i++){
                const auto& r=*rows[i];
                if(!IsEqualGUID(r.subLayerKey,scopeSublayer))continue;
                ++seen;
                if(!expected||std::none_of(expected->begin(),expected->end(),[&](const Rule& e){return sameFilter(r,e.filter);}))mismatch=true;
            }
            if(rows)FwpmFreeMemory0(reinterpret_cast<void**>(&rows));
            if(mismatch)throw std::runtime_error("unexpected or mismatched owned sublayer filter");
            if(count==0)break;
        }
    }catch(...){FwpmFilterDestroyEnumHandle0(engine,enumeration);throw;}
    check(FwpmFilterDestroyEnumHandle0(engine,enumeration),"close filter enumeration");
    if(seen!=(expected?expected->size():0))throw std::runtime_error("incomplete filter set");
    // Also reject a fixed key appearing in a different owner/sublayer.
    for(size_t i=0;i<5;i++){
        auto key=ownedFilterKey(i);FWPM_FILTER0* row=nullptr;
        DWORD status=FwpmFilterGetByKey0(engine,&key,&row);
        if(!expected){
            if(row)FwpmFreeMemory0(reinterpret_cast<void**>(&row));
            if(status!=static_cast<DWORD>(FWP_E_FILTER_NOT_FOUND))throw std::runtime_error("unexpected fixed filter key");
        }else{
            check(status,"owned filter lookup");
            bool equal=row&&sameFilter(*row,(*expected)[i].filter);
            FwpmFreeMemory0(reinterpret_cast<void**>(&row));
            if(!equal)throw std::runtime_error("owned filter readback mismatch");
        }
    }
}
// The caller must own the existing Apache service and hold the existing LAN
// operation lock, with Apache stopped and a verified loopback-safe config.
// This source-only backend is not called by the QA executable or Prerequisites
// until the startup/dependency and effective transport tests are authorized.
void replaceOwnedPolicy(HANDLE engine,const Plan* previous,const Plan* target) {
    if(!engine||(!previous&&!target))throw std::invalid_argument("invalid policy transaction");
    check(FwpmTransactionBegin0(engine,0),"begin policy transaction");
    bool committed=false;
    try{
        verifySet(engine,previous);
        ensureOwnedObjects(engine,previous==nullptr);
        if(previous)for(const auto& r:*previous)check(FwpmFilterDeleteByKey0(engine,&r.filter.filterKey),"remove exact previous filter");
        if(target)for(const auto& r:*target)check(FwpmFilterAdd0(engine,&r.filter,nullptr,nullptr),"add exact target filter");
        verifySet(engine,target);
        check(FwpmTransactionCommit0(engine),"commit policy transaction");committed=true;
    }catch(...){if(!committed)FwpmTransactionAbort0(engine);throw;}
    // Caller keeps Apache loopback-only if post-commit verification fails.
    verifySet(engine,target);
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
        auto same=build(sample,*id);
        auto different=build(Scope{0xc0a80200u,24,17,18080},*id);
        for(size_t i=0;i<plan->size();i++)if(!sameFilter((*plan)[i].filter,(*same)[i].filter))throw std::runtime_error("descriptor parity");
        if(sameFilter((*plan)[1].filter,(*different)[1].filter))throw std::runtime_error("scope drift not detected");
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
