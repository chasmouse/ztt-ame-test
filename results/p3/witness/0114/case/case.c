#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x00000000U, 0x001f1f00U, 0xe2d2f0e1U, 0x60e1f0c4U, 0xe000000aU, 0xf0f00000U, 0x0f07f000U, 0x000400f0U, 0x0f00f04fU, 0x02f00000U, 0x0600f00fU, 0x08f01f00U, 0xf000a00fU, 0x00ff8f00U, 0xf00f000cU, 0x00e00f0eU};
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
    errors += check_state("amefflags", state_2, 0x11ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m4", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
