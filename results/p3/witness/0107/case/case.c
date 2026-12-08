#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_4;
extern uint64_t state_5;
extern uint64_t state_6;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x00000000U, 0x00000000U, 0x000001c0U, 0xfffffe40U, 0x00000000U, 0x00000180U, 0x000001c0U, 0xfffffe40U, 0x00000001U, 0x00000001U, 0xffffffffU, 0x00000001U, 0xffffffffU, 0x00000001U, 0x00000001U, 0x00000001U};
extern uint32_t output_1[];
static const uint32_t want_1[] = {0x00000001U, 0xffffffffU, 0x00000001U, 0xffffffffU, 0x00000003U, 0xfffffffdU, 0x00000002U, 0xfffffffeU, 0x00000004U, 0xfffffffcU, 0x00000001U, 0xffffffffU, 0x00000001U, 0xffffffffU, 0x00000001U, 0x00000006U};
extern uint32_t output_2[];
static const uint32_t want_2[] = {0x0000000aU, 0x00000001U, 0x00000001U, 0x00000001U, 0xffffffffU, 0x00000001U, 0x00000001U, 0x00000001U, 0x00000001U, 0x00000001U, 0xffffffffU, 0x00000001U, 0xffffffffU, 0x00000001U, 0x00000001U, 0xffffffccU};
extern uint32_t output_3[];
static const uint32_t want_3[] = {0xffffffffU, 0x00000003U, 0xffffff00U, 0xffffffffU, 0x00000014U, 0x00000001U, 0xffffffffU, 0x00000068U, 0x00000001U, 0xfffffff9U, 0x00000000U, 0x00000001U, 0xffffffd8U, 0xffffffffU, 0x00000003U, 0xffffff30U};
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("amestatus", state_4, 0x0ULL);
    errors += check_state("amefflags", state_5, 0x11ULL);
    errors += check_state("amexsat", state_6, 0x0ULL);
    errors += check_words("m3", output_0, want_0, 16);
    errors += check_words("m4", output_1, want_1, 16);
    errors += check_words("m5", output_2, want_2, 16);
    errors += check_words("m6", output_3, want_3, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
