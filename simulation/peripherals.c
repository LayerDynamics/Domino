// 12-bit ADC with a 3.3 V reference and edge-aligned virtual PWM.
unsigned adc(unsigned mv) { return (mv * 4095u + 1650u) / 3300u; }
unsigned pwm(unsigned hz, unsigned duty, unsigned us) {
    unsigned phase = (unsigned)(((unsigned long long)us * hz) % 1000000u);
    return phase < duty * 10000u;
}
// Weighted centroid of bright pixels in a monochrome frame.
unsigned centroid(const unsigned char *pixels, unsigned width, unsigned height,
                  unsigned threshold, double *x, double *y) {
    unsigned n = 0;
    double sx=0, sy=0, sum=0;
    for(unsigned i=0; i<width*height; ++i) {
        unsigned v=pixels[i];
        if(v && v>=threshold) {
            sx+=v*(i%width); sy+=v*(i/width); sum+=v; ++n;
        }
    }
    if(n) { *x=sx/sum; *y=sy/sum; }
    return n;
}

// Input capture with a 100 MHz virtual timer. Count transitions and integrate
// high intervals over four complete cycles. No access to duty or frequency.
int capture_edges(const unsigned char *samples, unsigned n, unsigned *ticks,
                  unsigned *high, unsigned *cycles) {
    if (n < 2) return 0;
    unsigned start=0, seen=0, sum=0;
    *ticks=*high=*cycles=0;
    for (unsigned i=1;i<n;i++) {
        if (!samples[i-1] && samples[i]) {
            if (seen) {
                *ticks+=i-start;
                *high+=sum;
                if (++*cycles==4) return 1;
            }
            seen=1;
            start=i;
            sum=0;
        }
        if (seen) sum+=samples[i]!=0;
    }
    return 0;
}
unsigned pwm_at_tick(unsigned hz, unsigned duty, unsigned long long tick) {
    return (tick*hz)%100000000u < duty*1000000u;
}
