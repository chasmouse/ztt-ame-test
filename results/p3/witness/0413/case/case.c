#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x01020101U, 0x01040103U, 0x01060105U, 0x01080107U, 0x010a0109U, 0x010c010bU, 0x010e010dU, 0x0110010fU, 0x80000000U, 0xff807f80U, 0x7fc07fc0U, 0xff807f80U, 0x00000080U, 0x3f808000U, 0x3f80bf80U, 0x35803eabU};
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
    errors += check_words("m8", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
