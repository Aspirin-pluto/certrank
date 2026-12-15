/* POSIX one-shot wall alarms. This code is loaded only in a single-threaded
   solver child. The handler uses async-signal-safe operations only. */
#define _POSIX_C_SOURCE 200809L
#include <signal.h>
#include <stdint.h>
#include <unistd.h>
#include <time.h>
#include <sys/time.h>
#include <errno.h>
#include <string.h>

static volatile sig_atomic_t stage=0;
static int64_t started, waiting, horizon;
static int64_t now_ns(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)) _exit(92);
    return ((int64_t)t.tv_sec)*1000000000LL+t.tv_nsec;
}
static void arm(int64_t ns){
    struct itimerval timer={{0,0},{0,0}};
    int64_t us=(ns+999)/1000;
    timer.it_value.tv_sec=us/1000000;
    timer.it_value.tv_usec=us%1000000;
    if(setitimer(ITIMER_REAL,&timer,NULL)) _exit(91);
}
static void notify(char c,int64_t value){
    if(write(1,&c,1)!=1 || write(1,&value,sizeof(value))!=sizeof(value)) _exit(93);
}
static void alarm_event(int sig){
    int saved_errno=errno;
    if(stage!=0){
        int64_t t=now_ns();
        int64_t elapsed=t-started-waiting;
        if(elapsed>=horizon){notify('H',elapsed);_exit(0);}
        if(stage==1){
            notify('P',elapsed);
            char ch;
            if(read(0,&ch,1)!=1 || ch!='G')_exit(94);
            waiting=now_ns()-t;
            stage=2;
        }
        arm(horizon-elapsed);
    }
    errno=saved_errno;
}
void begin_call(int64_t first,int64_t end){
    struct sigaction sa;
    memset(&sa,0,sizeof(sa));
    sa.sa_handler=alarm_event;sigemptyset(&sa.sa_mask);
    if(sigaction(SIGALRM,&sa,NULL))_exit(95);
    horizon=end;waiting=0;stage=(first<end)?1:2;
    started=now_ns();arm(first);
}
int64_t finish_call(void){
    stage=0;
    int64_t t=now_ns()-started-waiting;
    arm(0);
    return t;
}
