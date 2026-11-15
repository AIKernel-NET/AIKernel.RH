/* Test-only negative control: the real source with one wrong exported result.
 * Never built unless AIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS is explicitly enabled. */
#define get_interference_energy rh2_original_interference_energy
#include "../../native/AIKernel_RH/aikernel_rh.c"
#undef get_interference_energy

AIKERNEL_RH_API uint64_t get_interference_energy(uint64_t n) {
    return rh2_original_interference_energy(n) + (n == 4u ? 1u : 0u);
}
