// Read-only Linux diagnostics. No line requests or output ioctls.
#define _GNU_SOURCE
#include <fcntl.h>
#include <glob.h>
#include <linux/gpio.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/statvfs.h>
#include <unistd.h>

static int chips(int verbose) {
    glob_t paths={0};
    if(glob("/dev/gpiochip[0-9]*",0,NULL,&paths)) {
        puts("No Linux GPIO controllers visible");
        globfree(&paths);
        return 1;
    }
    int partial=0;
    for(size_t i=0;i<paths.gl_pathc;i++){
        const char *path=paths.gl_pathv[i];
        int fd=open(path,O_RDONLY|O_CLOEXEC);
        struct gpiochip_info chip={0};
        if(fd<0 || ioctl(fd,GPIO_GET_CHIPINFO_IOCTL,&chip)<0){
            printf("%s unavailable\n",path);
            if(fd>=0)close(fd);
            partial=1;continue;
        }
        unsigned used=0,missing=0;
        for(unsigned j=0;j<chip.lines;j++){
            struct gpio_v2_line_info line={.offset=j};
            if(ioctl(fd,GPIO_V2_GET_LINEINFO_IOCTL,&line)<0){
                missing++;continue;
            }
            int busy=(line.flags&GPIO_V2_LINE_FLAG_USED)!=0;
            used+=busy;
            if(verbose)printf("%.32s/%u  %s  %s  %.32s  %.32s\n",chip.name,j,
                line.flags&GPIO_V2_LINE_FLAG_OUTPUT?"output":line.flags&GPIO_V2_LINE_FLAG_INPUT?"input":"unknown",
                busy?"in use":"unclaimed",line.name,line.consumer);
        }
        printf("%.32s · %.32s · %u lines · %u used · %u unreadable\n",chip.name,chip.label,chip.lines,used,missing);
        if(missing)partial=1;
        close(fd);
    }
    globfree(&paths);
    return partial;
}
static int text(const char* file,char* out,size_t n){
    FILE* f=fopen(file,"r");
    if(!f)return 0;
    int ok=fgets(out,n,f)!=NULL;
    fclose(f);
    if(ok)out[strcspn(out,"\r\n")]=0;
    return ok && out[0];
}
static int health(void){
    int partial=0;
    struct statvfs s;
    if(statvfs("/home/arduino",&s)==0){
        printf("Home · %llu MiB available / %llu MiB total\n",
          (unsigned long long)s.f_bavail*s.f_frsize/1048576,
          (unsigned long long)s.f_blocks*s.f_frsize/1048576);
    }else{puts("Home storage unavailable");partial=1;}
    glob_t zones={0};
    if(glob("/sys/class/thermal/thermal_zone[0-9]*",0,NULL,&zones)){
        puts("Temperature unavailable");partial=1;
    }
    for(size_t i=0;i<zones.gl_pathc;i++){
        char path[512],name[128],value[64],extra;
        long mc;
        snprintf(path,sizeof path,"%s/type",zones.gl_pathv[i]);
        if(!text(path,name,sizeof name))snprintf(name,sizeof name,"%s",strrchr(zones.gl_pathv[i],'/')+1);
        snprintf(path,sizeof path,"%s/temp",zones.gl_pathv[i]);
        if(text(path,value,sizeof value)&&sscanf(value,"%ld%c",&mc,&extra)==1)
            printf("%s · %.1f °C\n",name,mc/1000.);
        else{printf("%s · unavailable\n",name);partial=1;}
    }
    globfree(&zones);
    return partial;
}
int main(int argc,char **argv){
    if(argc!=2 || (strcmp(argv[1],"health") && strcmp(argv[1],"lines"))){
        fputs("Usage: domino-inspect health|lines\n",stderr);return 2;
    }
    char model[128];
    if(!text("/proc/device-tree/model",model,sizeof model)||strcmp(model,"Arduino UnoQ")){
        fputs("UNO Q identity unavailable\n",stderr);return 3;
    }
    int lines=!strcmp(argv[1],"lines");
    printf("%s · Linux %s\n",model, lines?"GPIO metadata":"health");
    int partial=lines?0:health();
    partial|=chips(lines);
    if(partial)puts("Partial readback");
    return partial;
}
