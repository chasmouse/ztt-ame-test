#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0xc44341beU, 0x48c84646U, 0x4a4ac949U, 0xcc4c4bcbU, 0x1b140d06U, 0x37302922U, 0x534c453eU, 0x6f68615aU, 0x1e171009U, 0x3a332c25U, 0x564f4841U, 0x726b645dU, 0x211a130cU, 0x3d362f28U, 0x59524b44U, 0x756e6760U};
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
    errors += check_words("m8", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
