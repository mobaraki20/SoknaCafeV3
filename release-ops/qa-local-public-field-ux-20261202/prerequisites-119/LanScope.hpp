#pragma once
#include <cstdint>
#include <stdexcept>
#include <string>

namespace sokna::lan {
// No firewall profile enable flags enter the policy. Trust is the explicitly
// approved Private adapter + canonical IPv4 subnet, not a DHCP lease address.
enum class Profile : uint8_t { Unknown, Public, Private, Domain };
enum class Decision : uint8_t { Unrelated, LeaveToOtherPolicy, Deny };
struct Scope { uint32_t network; uint8_t prefix; uint64_t adapter; uint16_t port; };
struct Flow {
    bool ownedApache, tcp, ipv4, loopback;
    uint16_t port;
    uint32_t local, remote;
    uint64_t localAdapter, arrivalAdapter;
    Profile profile, originalProfile;
};
constexpr uint32_t mask(unsigned prefix) noexcept {
    return prefix == 0 ? 0u : prefix >= 32 ? 0xffffffffu : 0xffffffffu << (32-prefix);
}
constexpr bool privateAddress(uint32_t n) noexcept {
    return (n & 0xff000000u) == 0x0a000000u ||
           (n & 0xfff00000u) == 0xac100000u ||
           (n & 0xffff0000u) == 0xc0a80000u;
}
constexpr bool valid(Scope s) noexcept {
    return s.prefix >= 16 && s.prefix <= 30 && s.adapter != 0 &&
        s.port >= 1024 && s.port != 3306 &&
        (s.network & mask(s.prefix)) == s.network && privateAddress(s.network) &&
        privateAddress(s.network | ~mask(s.prefix));
}
constexpr bool contains(Scope s, uint32_t ip) noexcept {
    return valid(s) && (ip & mask(s.prefix)) == s.network;
}
// LeaveToOtherPolicy is intentionally not an unconditional Allow: an existing
// organizational/Windows Firewall deny must remain effective.
constexpr Decision evaluate(Scope s, Flow f) noexcept {
    if (!f.ownedApache || !f.tcp || f.port != s.port) return Decision::Unrelated;
    if (f.loopback) return Decision::LeaveToOtherPolicy;
    if (!valid(s) || !f.ipv4 || f.profile != Profile::Private || f.originalProfile != Profile::Private ||
        f.localAdapter != s.adapter || f.arrivalAdapter != s.adapter ||
        !contains(s,f.local) || !contains(s,f.remote)) return Decision::Deny;
    return Decision::LeaveToOtherPolicy;
}
}
