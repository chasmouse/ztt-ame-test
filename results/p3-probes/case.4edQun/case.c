#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x9a370401U, 0xc2a52c6fU, 0xeb1354ddU, 0x9b81054bU, 0xc3ef2db9U, 0xe85d5627U, 0x98cb0695U, 0xc1392f03U, 0xe9a75771U, 0x9a1507dfU, 0xc2832c4dU, 0xeaf154bbU, 0x9b5f0529U, 0xc3cd2d97U, 0xe83b5605U, 0x98a90673U};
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
    errors += check_words("m3", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
