// Restrict the hidden solved runs to a contiguous window inside each group.
// At a split slide A first, then B. The unfinished groups use their cheapest y.
// Independent of the four-quota scan in fold.cpp.
#include <algorithm>
#include <cstdint>
#include <vector>
using namespace std;
using I=int64_t;
struct List {
    vector<I> v{0};
    int n()const{return int(v.size())-1;}
    void add(I t){v.push_back(v.back()+t);}
    I sum(int start,int k)const{return v[start+k]-v[start];}
    I lo(int k)const{return v[k];}
    I hi(int k)const{return sum(n()-k,k);}
};
extern "C" void wins(I p,I H,I ell,I F,I G,int a,const I *A,int b,const I *B,int stop,I *out){
    List x,y,z,w;
    for(int t=a-1;t>=0;t--)if(A[t]<=p)x.add(2*p-A[t]);
    for(int t=0;t<b;t++)if(B[t]<=p)y.add(B[t]-ell);
    for(int t=0;t<a;t++)if(A[t]>p)z.add(A[t]-ell);
    for(int t=b-1;t>=0;t--)if(B[t]>p)w.add(H-B[t]);
    const I d=2*p-ell, D=H-ell;
    for(int h=0;h<=stop;h++){
        I *row=out+8*h;row[0]=row[1]=-(I(1)<<60);
        for(int i=0;i<=min(x.n(),h);i++){
            if(F-x.lo(i)<row[1])break;
            for(int j=max(0,h-i-z.n()-w.n());j<=min(y.n(),h-i);j++){
                I M=x.lo(i)+y.lo(j),N=x.hi(i)+y.hi(j);
                if(F-M<row[1])break;
                for(int t=max(0,h-i-j-z.n());t<=min(w.n(),h-i-j);t++){
                    int u=h-i-j-t;
                    I f=F-t*d,g=G-i*d-j*D-z.lo(u)-w.lo(t);
                    if(f-M<row[1])break;
                    I cap=min({f-M,g+N,(f+g)/2});
                    row[0]=max(row[0],cap);
                    if(cap<=row[1])continue;
                    int L=i?x.n()-i:0,R=j?y.n()-j:0;
                    auto sum=[&](int k){return x.sum(min(k,L),i)+y.sum(max(k-L,0),j);};
                    int left=0,right=L+R;
                    while(left<right){
                        int mid=(left+right)/2;
                        if(2*sum(mid)<f-g)left=mid+1;else right=mid;
                    }
                    for(int k=max(0,left-1);k<=left;k++){
                        I v=sum(k),score=min(f-v,g+v);
                        if(score>row[1]){
                            row[1]=score;row[2]=i;row[3]=j;row[4]=u;row[5]=t;
                            row[6]=min(k,L);row[7]=max(k-L,0);
                        }
                    }
                }
            }
        }
    }
}
