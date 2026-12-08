#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x3e003800U, 0xb8004100U, 0xc100be00U, 0xc3004300U, 0x38023dffU, 0xc10140ffU, 0xbc003c00U, 0xba003400U, 0xc4804480U, 0xc7804780U, 0xb7fc37fcU, 0xbc023c02U, 0x40ff3dffU, 0xbdff37ffU, 0x3e013801U, 0x3c013c01U};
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
    errors += check_state("amefflags", state_2, 0x1ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m7", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
