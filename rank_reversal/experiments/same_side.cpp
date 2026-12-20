// Both blocks on the same solver. x is decreasing, y increasing in this order.
// For each split the crossing for the right block moves only to the left.
#include <vector>
#include <cstdint>
#include <algorithm>
using namespace std;
using I=int64_t;
extern "C" I same(int n,I *x,I *y,I F,I G,int h,I best,I*out){
    if(h+1>n)return best;
    vector<I>a(n+1),b(n+1);
    for(int i=0;i<n;i++){a[i+1]=a[i]+x[i];b[i+1]=b[i]+y[i];}
    for(int i=1;i<h;i++){
        int j=h-i,v=n-j;
        for(int r=0;r<=n-h-1;r++){
            I f=F-a[r+i]+a[r],g=G-b[r+i]+b[r];
            int first=r+i+1;
            if(g-b[first+j]+b[first]<=best)break;
            if(f-a[n]+a[n-j]<=best)continue;
            v=max(first,v);
            while(v>first && f-a[v+j-1]+a[v-1]>=g-b[v+j-1]+b[v-1])--v;
            for(int k=max(first,v-1);k<=v;k++){
                I z=min(f-a[k+j]+a[k],g-b[k+j]+b[k]);
                if(z>best){
                    best=z;out[0]=r;out[1]=i;out[2]=k;out[3]=j;
                }
            }
        }
    }
    return best;
}
