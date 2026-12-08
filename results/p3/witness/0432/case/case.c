#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x955fb709U, 0xc11be33dU, 0xf54fa769U, 0xb10bd32dU, 0xe53f9759U, 0xa16bc31dU, 0xd52ff749U, 0x915bb30dU, 0xc51fe739U, 0xf14ba36dU, 0xb50fd729U, 0xe13b935dU, 0xa56fc719U, 0xd12bf34dU, 0x955fb709U, 0xc11be33dU};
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
