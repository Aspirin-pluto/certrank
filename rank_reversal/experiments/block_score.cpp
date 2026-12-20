// Maximise the smaller of two leads at one fixed total number of omissions.
// Prefix sums permit a monotone crossing search for each allocation of h.
#include <algorithm>
#include <cstdint>
#include <vector>
using I=int64_t;
using std::min; using std::max;
extern "C" I blocks(I ell,I H,int n,const I *a,int m,const I *b,int ns,const I *sites,int h,I last,I *win){
    std::vector<I> x(n+1),y(n+1),z(m+1),w(m+1);
    for(int i=0;i<n;++i)y[i+1]=y[i]+a[i]-ell;
    for(int i=0;i<m;++i)w[i+1]=w[i]+H-b[i];
    I best=-(I(1)<<60);
    for(int t=0;t<ns;++t){
        I p=sites[t*3],cut=p-sites[t*3+1],first=sites[t*3+2];
        if(first<=best)continue;
        for(int i=0;i<n;++i)x[i+1]=x[i]+(a[i]<=cut?2*p-a[i]:0);
        for(int i=0;i<m;++i)z[i+1]=z[i]+(b[i]<=cut?b[i]:2*p)-ell;
        for(int i=max(0,h-m);i<=min(n,h);++i){
            int j=h-i;
            if(first-x[n]+x[n-i]-z[j]<=best || last-y[i]-w[m]+w[m-j]<=best)continue;
            int u=0;
            for(int s=0;s<=n-i;++s){
                I A=first-x[s+i]+x[s],B=last-y[s+i]+y[s];
                if(B-w[m]+w[m-j]<=best)break;
                while(u<=m-j && A-z[u+j]+z[u] > B-w[u+j]+w[u]) ++u;
                for(int v=max(0,u-1);v<=min(u,m-j);++v){
                    I q=min(A-z[v+j]+z[v],B-w[v+j]+w[v]);
                    if(q>best){
                        best=q;win[0]=t;win[1]=s;win[2]=i;win[3]=v;win[4]=j;
                    }
                }
            }
        }
    }
    return best;
}
