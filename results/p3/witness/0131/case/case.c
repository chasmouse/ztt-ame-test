#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0xdf5f8000U, 0xdf5f5e7eU, 0x3c981824U, 0x1e363dbcU, 0xb838be3eU, 0xc040c141U, 0xba3ac444U, 0x4630bd3dU, 0x24201849U, 0x211e3bbcU, 0x3ab53323U, 0xd22f2fb0U, 0xb4dc44abU, 0x57be264dU, 0x3980c72fU, 0xda42a9d1U};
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
    errors += check_words("m3", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
