#include "LanScope.hpp"
#include <iostream>
using namespace sokna::lan;
int main() {
    const Scope s{0xc0a80100u,24,17,18080};
    const Flow base{true,true,true,false,18080,0xc0a80105u,0xc0a80142u,17,17,Profile::Private,Profile::Private};
    int total=0;
    auto check=[&](Scope scope,Flow f,Decision expected){++total;if(evaluate(scope,f)!=expected)throw std::runtime_error("case "+std::to_string(total));};
    check(s,base,Decision::LeaveToOtherPolicy);
    for(auto profile:{Profile::Unknown,Profile::Public,Profile::Domain}){auto f=base;f.profile=profile;check(s,f,Decision::Deny);f=base;f.originalProfile=profile;check(s,f,Decision::Deny);}
    for(auto adapter:{0ull,18ull}){auto f=base;f.localAdapter=adapter;check(s,f,Decision::Deny);f=base;f.arrivalAdapter=adapter;check(s,f,Decision::Deny);}
    for(auto ip:{0u,0xc0a80201u,0x08080808u}){auto f=base;f.remote=ip;check(s,f,Decision::Deny);f=base;f.local=ip;check(s,f,Decision::Deny);}
    for(uint32_t ip=1;ip<255;++ip){auto f=base;f.local=s.network|ip;check(s,f,Decision::LeaveToOtherPolicy);}
    auto f=base;f.ipv4=false;check(s,f,Decision::Deny);f.loopback=true;check(s,f,Decision::LeaveToOtherPolicy);
    f=base;f.port=18081;check(s,f,Decision::Unrelated);f=base;f.ownedApache=false;check(s,f,Decision::Unrelated);f=base;f.tcp=false;check(s,f,Decision::Unrelated);
    for(auto bad:{Scope{0xc0a80101u,24,17,18080},Scope{0x08080800u,24,17,18080},Scope{0xc0a80100u,31,17,18080},Scope{0xc0a80100u,24,0,18080}})check(bad,base,Decision::Deny);
    std::cout<<"{\"status\":\"PASS_PURE_POLICY\",\"checks\":"<<total<<",\"native_filter_applied\":false,\"production_authorized\":false}\n";
}
