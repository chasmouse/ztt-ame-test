#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x80000000U, 0xfc007c00U, 0x7e007e00U, 0xfc007c00U, 0x00000000U, 0x3c008000U, 0x3c00bc00U, 0x00103555U, 0xbe003e00U, 0xb8003800U, 0xc1004100U, 0xc0004000U, 0xc4004400U, 0xba003a00U, 0xbd003d00U, 0x46003000U};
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
    errors += check_state("amefflags", state_2, 0x17ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m4", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
