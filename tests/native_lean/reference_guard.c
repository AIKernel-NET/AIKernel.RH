/* Satisfy the unused Lean FFI wrappers without linking the C implementation.
 * These are NOT numerical fallbacks. Any call terminates the reference process.
 * Signatures match the Lean-generated wrappers, including their Unit results. */
#include <stddef.h>
#include <stdint.h>

/* Lean's Windows C toolchain ships compiler headers, but no stdio.h/stdlib.h.
 * This is the standard C exit ABI, supplied by the runtime's existing C library. */
extern _Noreturn void exit(int status);

typedef struct lean_object lean_object;

static void reject_native_call(void) {
    exit(97);
}

uint64_t get_interference_energy(uint64_t n) {
    (void)n; reject_native_call(); return 0;
}
lean_object* get_interference_energy_batch(size_t input, size_t output, size_t count) {
    (void)input; (void)output; (void)count; reject_native_call(); return NULL;
}
uint8_t get_phase(uint64_t n) {
    (void)n; reject_native_call(); return 0;
}
uint64_t get_phase_residue(uint64_t n) {
    (void)n; reject_native_call(); return 0;
}
lean_object* get_interference_detail(uint64_t n, size_t phase, size_t energy, size_t residue) {
    (void)n; (void)phase; (void)energy; (void)residue; reject_native_call(); return NULL;
}
lean_object* search_stable_points(uint64_t start, uint64_t stop, size_t output, size_t count) {
    (void)start; (void)stop; (void)output; (void)count; reject_native_call(); return NULL;
}
uint64_t get_phase_difference(uint64_t a, uint64_t b) {
    (void)a; (void)b; reject_native_call(); return 0;
}
uint64_t estimate_period(uint64_t n) {
    (void)n; reject_native_call(); return 0;
}
lean_object* map_to_phase(size_t input, size_t output, size_t count) {
    (void)input; (void)output; (void)count; reject_native_call(); return NULL;
}
