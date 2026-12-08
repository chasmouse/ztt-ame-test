#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x80000000U, 0xff807f80U, 0x7fc07fc0U, 0xff7f7f7fU, 0x00010080U, 0x3f808001U, 0x3f81bf80U, 0x35803eabU, 0xbfc03fc0U, 0xbf003f00U, 0xc0204020U, 0xc0004000U, 0xc0804080U, 0xbf403f40U, 0xbfa03fa0U, 0x40c03e00U};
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
    errors += check_state("amefflags", state_2, 0x10ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m3", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
