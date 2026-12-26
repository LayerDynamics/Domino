#include <stdio.h>
#include <unistd.h>
int main() {
    for (unsigned long i = 0; ; ++i) {
        printf("C++ %lu\n", i);
        fflush(stdout);
        sleep(1);
    }
}
