#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x3c003c01U, 0x40004001U, 0x38003801U, 0x3c013c02U, 0x3bff3c00U, 0x44004401U, 0x3c013c01U, 0x3c003c00U, 0x3e003e01U, 0x3c003c01U, 0x40004001U, 0x38003801U, 0x3c013c02U, 0x3bff3c00U, 0x44004401U, 0x3c013c01U};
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
