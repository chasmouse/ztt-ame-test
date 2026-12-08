#include "case_checks.h"
const uint64_t ztt_expected_mcause = 0x2ULL;
int verify_generated(void)
{
    int status = ztt_generated();
    if (status != 0) { fprintf(stderr, "UNRESOLVED case setup\n"); return status; }
    int errors = 0;
    fprintf(stderr, "FAIL expected trap did not occur\n");
    errors += 1;
    if (!errors) fprintf(stderr, "PASS case\n");
    return errors ? 1 : 0;
}
