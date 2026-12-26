extern "C" void _start() {
    volatile unsigned *const regs = reinterpret_cast<volatile unsigned *>(0x1000);
    unsigned next=regs[0]+150;
    for (;;) {
        if (int(regs[0]-next)>=0) {
            regs[1] += 3;
            regs[2] ^= 2;
            next+=150;
        }
    }
}
