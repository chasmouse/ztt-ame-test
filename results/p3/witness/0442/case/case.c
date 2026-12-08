#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0xffffffffffffffffULL;
extern uint32_t ztt_initial_status;
extern uint64_t state_2;
extern uint32_t output_0[];
static const uint32_t want_0[] = {0x00000001U, 0x00100000U, 0x00009e37U, 0x80600000U, 0x00013c6fU, 0x00b00000U, 0x0001daa5U, 0x81000000U, 0x000278ddU, 0x01500000U, 0x00031713U, 0x81a00000U, 0x0003b54bU, 0x01f00000U, 0x00045381U, 0x82400000U};
extern uint32_t output_1[];
static const uint32_t want_1[] = {0x0004f1b9U, 0x02900000U, 0x00058fefU, 0x82e00000U, 0x00062e27U, 0x03300000U, 0x0006cc5dU, 0x83800000U, 0x00076a95U, 0x03d00000U, 0x000808cbU, 0x84200000U, 0x0008a703U, 0x04700000U, 0x00094539U, 0x84c00000U};
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    if (ztt_initial_status != 0x0U) {
        fprintf(stderr, "UNRESOLVED initial amestatus=0x%08x\n", ztt_initial_status);
        return 2;
    }
    int errors = 0;
    errors += check_state("amestatus", state_2, 0x0ULL);
    errors += check_words("m8", output_0, want_0, 16);
    errors += check_words("m9", output_1, want_1, 16);
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
