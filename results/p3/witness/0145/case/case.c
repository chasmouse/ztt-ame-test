#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x3f000000U, 0x3fc00000U, 0x40200000U, 0x40600000U, 0x40900000U, 0x40b00000U, 0x40d00000U, 0x40e00000U, 0xbf000000U, 0xbfc00000U, 0xc0200000U, 0xc0600000U, 0xc0900000U, 0xc0b00000U, 0xc0d00000U, 0xc1700000U};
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
    errors += check_words("m8", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
