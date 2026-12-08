#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x00000000U, 0xffffffffU, 0xffffffffU, 0xfffffffeU, 0xfffffff6U, 0xfffffff5U, 0xfffffff4U, 0xfffffff3U, 0xffffffecU, 0xffffffebU, 0xffffffe9U, 0xffffffe9U, 0xffffffe2U, 0x0000001fU, 0xffffffe0U, 0xffffffdfU};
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
