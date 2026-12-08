#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_1;
extern uint64_t state_2;
extern uint64_t state_3;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x7f4a8118U, 0xfe94fd2dU, 0x7ddf7942U, 0xfd29f557U, 0x7c74716cU, 0xfbbeed81U, 0x7b096996U, 0xfa53e5abU, 0x799e61c0U, 0xf8e8ddd5U, 0x783359eaU, 0xf77dd5ffU, 0x76c85214U, 0xf612ce29U, 0x755d4a3eU, 0xf4a7c653U};
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("amestatus", state_1, 0x1ULL);
    errors += check_state("amefflags", state_2, 0x0ULL);
    errors += check_state("amexsat", state_3, 0x0ULL);
    errors += check_words("m8", output_0, want_0, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
