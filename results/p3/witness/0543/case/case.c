#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_0;
extern uint64_t state_1;
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("a1", state_0, 0xff00000000000000ULL);
    errors += check_state("amestatus", state_1, 0x0ULL);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
