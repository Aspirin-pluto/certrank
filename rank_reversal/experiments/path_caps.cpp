// One monotone exchange path for each site pair and integral split.
// The two-count pruning inequalities are those of frontier.cpp.
// All input times, losses and total lead thresholds are integer ticks.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <numeric>
#include <vector>

using namespace std;
using I = int64_t;

struct Site {
    I time,cut,lead;
    int first;
    int through[2];
};

struct Ordered {
    vector<I> a,pref;
    void sort_times(){
        sort(a.begin(),a.end());
        pref={0};
        for(I x:a)pref.push_back(pref.back()+x);
    }
    I sum(int l,int r) const {return pref[r]-pref[l];}
};

// Prefix sums of an ascending list of first losses. Every path state
// consists of a prefix, a pivot and a suffix, or the final suffix.
struct Path {
    int n;
    I gap=0;
    vector<I> p;
    Path(const Ordered& col,int len,I origin,int sign):n(len),p(len+1){
        I last=0;
        for(int r=0;r<n;r++){
            I x=origin+sign*col.a[sign<0?n-1-r:r];
            if(r)gap=max(gap,x-last);
            p[r+1]=p[r]+x;
            last=x;
        }
    }
    I suffix(int k)const{return p[n]-p[n-k];}
    int steps(int k)const{return k*(n-k);}
    I value(int k,int t)const{
        assert(0<=t && t<=steps(k));
        if(t==steps(k))return suffix(k);
        const int d=t/(n-k),r=t%(n-k),a=k-1-d;
        return p[a]+p[a+r+1]-p[a+r]+suffix(d);
    }
};

extern "C" void path_caps(int m,const I* runs,int n,const I* events,I ell,I H,I F,I* output){
    constexpr int stride=11;
    Ordered col[2];
    for(int i=0;i<m;i++)col[runs[2*i+1]].a.push_back(runs[2*i]);
    for(auto &s:col)s.sort_times();
    vector<Site> sites(n);
    vector<int> order(n);
    iota(order.begin(),order.end(),0);
    for(int r=0;r<n;r++){
        const I* e=events+4*r;
        auto &p=sites[r];
        p={e[0],e[0]-e[1],e[2],int(e[3]),{0,0}};
        assert(p.cut>=ell && p.lead>F);
        for(int s:{0,1})
            p.through[s]=upper_bound(col[s].a.begin(),col[s].a.end(),p.cut)-col[s].a.begin();
    }
    stable_sort(order.begin(),order.end(),[&](int i,int j){return sites[i].lead>sites[j].lead;});
    vector<I> X(m+1),Y(m+1),U(m+1),V(m+1);
    for(int ip:order){
        auto &p=sites[ip];
        const int s=p.first;
        auto &a=col[s];auto &b=col[1-s];
        const int na=p.through[s],nb=p.through[1-s];
        const int la=int(a.a.size())-na,lb=int(b.a.size())-nb;
        const I Dp=2*p.time-ell;
        Path A(a,na,2*p.time,-1),B(b,nb,-ell,1);
        // Minimum first loss for e records in E_p and r in R_p.
        int ne=0,nr=0;
        while(ne<na+lb && p.lead-A.p[min(na,ne+1)]-Dp*max(0,ne+1-na)>F)ne++;
        while(nr<nb+la && p.lead-B.p[max(0,nr+1-la)]>F)nr++;
        for(int r=1;r<=nr;r++)X[r]=B.p[max(0,r-la)];
        for(int iq:order){
            auto &q=sites[iq];
            if(iq<=ip||q.first==s)continue;
            const I Dq=(q.cut==H?H:2*q.time)-ell;
            const int mid=q.through[s]-na,tail=int(b.a.size())-q.through[1-s];
            // Cheapest second losses on groups unfinished at p.
            for(int k=1;k<=min(nr,la);k++)U[k]=U[k-1]+(k<=mid?a.a[na+k-1]-ell:Dq);
            for(int k=1;k<=min(ne,lb);k++)V[k]=V[k-1]+(k<=tail?0:Dq+ell-b.a[b.a.size()-k]);
            // Merge the R_p second losses.
            int top=0,u=0,v=0;
            while(top<nr){
                I xa=u==la?INT64_MAX:U[u+1]-U[u];
                I xb=v==nb?INT64_MAX:Dq+ell-b.a[nb-1-v];
                Y[top+1]=Y[top]+min(xa,xb);
                if(q.lead-Y[top+1]<=F)break;
                if(xa<=xb)u++;else v++;
                top++;
            }
            for(int e=0;e<=ne;e++){
                const I first=p.lead-A.p[min(e,na)]-Dp*max(0,e-na);
                const I sum=p.lead+q.lead-e*Dp;
                if(sum<2*(F+1))break;
                for(int r=top;r>=0;r--){
                    I* z=output+stride*(e+r);
                    // C, baseline, path, I, extreme, witness (p,q,i,j,beta,t).
                    const I count=min({first-X[r],q.lead-Y[r],(sum-Y[r])/2});
                    if(count<=F)continue;
                    z[0]=max(z[0],count);
                    if(count<=z[4])continue;
                    for(int i=max(0,e-lb);i<=min(na,e);i++){
                        const int beta=e-i;
                        const I f=p.lead-beta*Dp,g0=q.lead-i*Dp-V[beta];
                        if(f-A.p[i]<=z[4]||g0+A.suffix(i)<=z[4])continue;
                        for(int j=max(0,r-la);j<=min(nb,r);j++){
                            const I M=A.p[i]+B.p[j],N=A.suffix(i)+B.suffix(j);
                            const I g=g0-j*Dq-U[r-j];
                            const I bound=min({f-M,g+N,(f+g)/2});
                            if(bound<=z[4])continue;
                            assert(bound<=count);
                            z[3]=max(z[3],bound);
                            const int len=A.steps(i),end=len+B.steps(j);
                            auto value=[&](int t){return A.value(i,min(t,len))+B.value(j,max(0,t-len));};
                            auto score=[&](I w){return min(f-w,g+w);};
                            const I extreme=max(score(M),score(N));
                            const I gap=max(A.steps(i)?A.gap:0,B.steps(j)?B.gap:0);
                            const I wide=max(extreme,min(bound,(f+g+1-gap)/2));
                            z[4]=max(z[4],extreme);
                            z[1]=max(z[1],wide);
                            if(bound<=z[2] && bound<=z[1])continue;
                            int lo=0,hi=end;
                            while(lo<hi){
                                int mid=(lo+hi)/2;
                                if(2*value(mid)<f-g)lo=mid+1;
                                else hi=mid;
                            }
                            int t=lo;
                            if(t && score(value(t-1))>score(value(t)))t--;
                            const I candidate=score(value(t));
                            assert(wide<=candidate && candidate<=bound);
                            if(min(i,na-i)+min(j,nb-j)==1)z[1]=max(z[1],candidate);
                            if(candidate>z[2]){
                                z[2]=candidate;
                                z[5]=ip;z[6]=iq;z[7]=i;z[8]=j;z[9]=beta;z[10]=t;
                            }
                        }
                    }
                }
            }
        }
    }
}
