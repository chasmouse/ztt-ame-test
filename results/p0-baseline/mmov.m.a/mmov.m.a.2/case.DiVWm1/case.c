#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x000000c8U, 0x000000c9U, 0x000000caU, 0x000000cbU, 0x000000ccU, 0x000000cdU, 0x000000ceU, 0x000000cfU, 0x000000d0U, 0x000000d1U, 0x000000d2U, 0x000000d3U, 0x000000d4U, 0x000000d5U, 0x000000d6U, 0x000000d7U};
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("amestatus", state_1, 0x0ULL);
    errors += check_words("m0", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
