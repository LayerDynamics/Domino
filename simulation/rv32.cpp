// Little-endian RV32I bench processor. All addresses are guest offsets.
// Flash starts at 0, 1 KiB RAM at 0x800. No host pointers or system calls.
using U=unsigned;
using I=int;
static_assert(sizeof(U)==4 && sizeof(I)==4,"RV32 requires 32-bit words");
static U sx(U bits,U sign){return (bits^sign)-sign;}
extern "C" U rv_run(const U *rom,U words,U *ram,U *r,U *pc,U *io,U budget){
 for(U i=0;i<budget;++i){
    if((*pc&3)||*pc/4>=words)return 1;
    U ins=rom[*pc/4],op=ins&127,d=ins>>7&31,f=ins>>12&7;
    U a=r[ins>>15&31],b=r[ins>>20&31],h=ins>>25;
    U next=*pc+4,out=0,imm=sx(ins>>20,2048);
    switch(op){
    case 0x37:out=ins&0xfffff000;break;
    case 0x17:out=*pc+(ins&0xfffff000);break;
    case 0x6f:out=next;next=*pc+sx(((ins>>31)<<20)|(ins&0xff000)|((ins>>9)&2048)|((ins>>20)&2046),1<<20);break;
    case 0x67:if(f)return 2;out=next;next=(a+imm)&~1u;break;
    case 0x63:{
        bool take;
        switch(f){
          case 0:take=a==b;break;case 1:take=a!=b;break;
          case 4:take=I(a)<I(b);break;case 5:take=I(a)>=I(b);break;
          case 6:take=a<b;break;case 7:take=a>=b;break;default:return 2;
        }
        if(take)next=*pc+sx(((ins>>31)<<12)|((ins<<4)&2048)|((ins>>20)&2016)|(d&30),4096);
        d=0;break;
    }
    case 3:case 0x23:{
        bool write=op==0x23;
        if((write&&f>2)||f==3||f>5)return 2;
        U addr=a+(write?sx((h<<5)|d,2048):imm);
        U width=1u<<(f&3),shift=(addr&3)*8,mask=width==4?~0u:(1u<<(width*8))-1;
        if(addr&(width-1))return 3;
        U value;
        if(addr>=0x800&&addr<0xc00){
            U &slot=ram[(addr-0x800)/4];value=slot;
            if(write)slot=(slot&~(mask<<shift))|((b&mask)<<shift);
        }else if(!write&&addr/4<words)value=rom[addr/4];
        else if(addr>=4096&&addr<4116&&width==4){
            U k=(addr-4096)/4;value=io[k];
            if(write){
                if(k!=1&&k!=2)return 4;
                if(k==2&&io[2]!=b)io[5]++;
                io[k]=b;
            }
        }else return 4;
        if(write)d=0;
        else{out=(value>>shift)&mask;if(f<2)out=sx(out,1u<<(width*8-1));}
        break;
    }
    case 0x13:case 0x33:{
        if(op==0x13)b=imm;
        if((op==0x33||f==1||f==5)&&h!=0&&!(h==32&&(f==5||(op==0x33&&f==0))))return 2;
        switch(f){
          case 0:out=op==0x33&&h?a-b:a+b;break;
          case 1:out=a<<(b&31);break;
          case 2:out=I(a)<I(b);break;case 3:out=a<b;break;
          case 4:out=a^b;break;
          case 5:out=h?U(I(a)>>(b&31)):a>>(b&31);break;
          case 6:out=a|b;break;case 7:out=a&b;break;
        }
        break;
    }
    case 0x0f:if(f)return 2;d=0;break;
    default:return 2;
    }
    if(d)r[d]=out;
    *pc=next;
 }
 return 0;
}
