// Virtual DC motor, first-order speed response with a 150 ms time constant.
// Integrate shaft position in encoder counts using trapezoidal integration.
extern "C" void advance(double *rpm, double *counts, int duty, unsigned ms) {
    while(ms) {
        unsigned dt=ms>10?10:ms;
        double next=*rpm+(1.8*duty-*rpm)*dt/(150.0+dt);
        *counts+=(*rpm+next)*0.5*dt*1024.0/60000.0;
        *rpm=next;
        ms-=dt;
    }
}
extern "C" double interpolate(double start,double end,double fraction) {
    return start+(end-start)*fraction*fraction*(3-2*fraction);
}
