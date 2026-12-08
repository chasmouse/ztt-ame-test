#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x7c007c00U, 0x7c007c00U, 0x7c007c00U, 0x7c007c00U, 0x7c007c00U, 0x7c007c00U, 0x7c007c00U, 0x6c027c00U, 0x7c006c03U, 0x00007c00U, 0xfc003c00U, 0xfc00fc00U, 0xfc00fc00U, 0xfc00fc00U, 0xfc00fc00U, 0xfc00fc00U};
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
    errors += check_state("amefflags", state_2, 0x5ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m13", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
