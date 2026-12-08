#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_2;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x000003e8U, 0x000003e9U, 0x000003eaU, 0x000003ebU, 0x000003ecU, 0x000003edU, 0x000003eeU, 0xdeadbeefU, 0x000003f0U, 0x000003f1U, 0x000003f2U, 0x000003f3U, 0x000003f4U, 0x000003f5U, 0x000003f6U, 0x000003f7U};
extern uint32_t buffer_0[];
static const uint32_t want_1[] = {0x000003e8U, 0x000003e9U, 0x000003eaU, 0x000003ebU, 0x000003ecU, 0x000003edU, 0x000003eeU, 0x000003efU, 0x000003f0U, 0x000003f1U, 0x000003f2U, 0x000003f3U, 0x000003f4U, 0x000003f5U, 0x000003f6U, 0x000003f7U};
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("amestatus", state_2, 0x0ULL);
    errors += check_words("m0", output_0, want_0, 16);
    errors += check_words("init", buffer_0, want_1, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
