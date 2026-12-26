// No SDK. 0x1000 is the virtual millisecond counter.
void _start(void) {
    volatile unsigned *const regs = (volatile unsigned *)0x1000;
    unsigned next = regs[0]+100;
    for (;;) {
        if ((int)(regs[0]-next)>=0) {
            regs[1] += 1;
            regs[2] ^= 1;
            next += 100;
        }
    }
}
