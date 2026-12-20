// PAR-2 after one checkpoint. Calculate all caps from the observed sites.
// folded=0 scans the original four quotas; folded=1 uses two exchanges.
// folded=2 tests minimum total loss per (p,q,e,r), retaining all ties needed for optimality.
// 64-bit integer ticks for the released data. All candidate indices are zero-based.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <numeric>
#include <vector>
using namespace std;
using I=int64_t;
struct Site {I t,cut,lead; int side,n[2];};
struct List {
    vector<I> pref;
    int size()const{return int(pref.size())-1;}
    void append(I x){pref.push_back(pref.back()+x);}
    I sum(int k)const{return pref[k];}
    I last(int k)const{return pref.back()-pref[size()-k];}
    int count(int k)const{return k*(size()-k);}
    I value(int k,int step)const{
        if(step==count(k))return last(k);
        int d=size()-k, back=step/d, front=k-back-1, pos=front+step%d;
        return sum(front)+pref[pos+1]-pref[pos]+last(back);
    }
};
constexpr int stride=9;
extern "C" void solve_fold(int m,const I* vals,int ns,const I* sites,I ell,I H,I base,
                           int folded,I* out,const char* filename){
    vector<I> cols[2];
    for(int k=0;k<m;k++)cols[vals[2*k+1]].push_back(vals[2*k]);
    for(auto& x:cols)sort(x.begin(),x.end());
    vector<Site> ev(ns);
    vector<int> order(ns);
    for(int i=0;i<ns;i++){
        auto p=sites+4*i;
        ev[i]={p[0],p[0]-p[1],p[2],int(p[3]),{0,0}};
        for(int k:{0,1})ev[i].n[k]=upper_bound(cols[k].begin(),cols[k].end(),ev[i].cut)-cols[k].begin();
        order[i]=i;
    }
    stable_sort(order.begin(),order.end(),[&](int i,int j){return ev[i].lead>ev[j].lead;});
    using Row=array<I,12>;
    vector<vector<Row>> pending(m+1);
    vector<I> pa(m+1),pb(m+1),yr(m+1);
    vector<int> sc(m+1),tc(m+1);
    for(int ip:order){
        const auto& p=ev[ip];
        int s=p.side,na=p.n[s],nb=p.n[1-s];
        const auto& a=cols[s]; const auto& b=cols[1-s];
        int la=int(a.size())-na,lb=int(b.size())-nb;
        I dp=2*p.t-ell;
        List A{{0}},B{{0}};
        for(int k=na-1;k>=0;k--)A.append(2*p.t-a[k]);
        for(int k=0;k<nb;k++)B.append(b[k]-ell);
        int ne=0,nr=0;
        while(ne<na+lb && p.lead-A.sum(min(na,ne+1))-dp*max(0,ne+1-na)>base)++ne;
        while(nr<la+nb && p.lead-B.sum(max(0,nr+1-la))>base)++nr;
        for(int iq:order){
            const auto& q=ev[iq];
            if(iq<=ip || s==q.side)continue;
            I dq=(q.cut==H? H:2*q.t)-ell;
            int mid=q.n[s]-na,tail=int(b.size())-q.n[1-s];
            for(int k=1;k<=la;k++)pa[k]=pa[k-1]+(k<=mid?a[na+k-1]-ell:dq);
            for(int k=1;k<=lb;k++)pb[k]=pb[k-1]+(k<=tail?0:dq+ell-b[b.size()-k]);
            // Merge each class in second-loss order. Prefer A on ties.
            int cheap=mid;
            if(folded==2)while(cheap>0 && a[na+cheap-1]-ell>=dq)--cheap;
            int zeros=0;
            while(zeros<lb && pb[zeros+1]==0)++zeros;
            A.pref.resize(na+1);
            if(folded)for(int k=0;k<zeros;k++)A.append(dp);
            int u=0,v=0;
            for(int e=1;e<=ne;e++){
                I ay=u==na?INT64_MAX:a[u]-ell;
                I by=v==lb?INT64_MAX:pb[v+1]-pb[v];
                if(ay<=by) ++u;else ++v;
                sc[e]=max(0,v-zeros);
            }
            u=v=0;
            int top=0;
            for(int r=1;r<=nr;r++){
                I ay=u==la?INT64_MAX:pa[u+1]-pa[u];
                I by=v==nb?INT64_MAX:dq+ell-b[nb-1-v];
                yr[r]=yr[r-1]+min(ay,by);
                if(q.lead-yr[r]<=base)break;
                if(ay<=by)++u;else ++v;
                tc[r]=v;
                top=r;
            }
            for(int e=0;e<=ne;e++){
                I total=p.lead+q.lead-e*dp;
                if(total<2*(base+1))break;
                I first=p.lead-A.sum(min(na,e))-dp*max(0,e-na);
                const int lastY=folded==2?max(0,e-A.size()):(folded?sc[e]:min(lb,e));
                for(int r=0;r<=top;r++){
                    int h=e+r;
                    I cap=min({first-B.sum(max(0,r-la)),q.lead-yr[r],(total-yr[r])/2});
                    if(cap<=base)break;
                    auto z=out+stride*h;
                    z[0]=max(z[0],cap);
                    if(sc[e] || tc[r])z[3]=max(z[3],cap);
                    const int j0=max(0,r-la),j1=folded==2?min(tc[r],max(0,r-cheap)):(folded?tc[r]:min(r,nb));
                    int start=max(0,e-A.size());
                    assert(start<=lastY && j0<=j1);
                    // Capacity-feasible splits before incumbent pruning.
                    ++z[4]; z[5]+=I(min(e,lb)-max(0,e-na)+1)*(min(r,nb)-j0+1);
                    z[6]+=I(lastY-start+1)*(j1-j0+1);
                    if(cap<=z[2])continue;
                    for(int lambda=start;lambda<=lastY;lambda++){
                        int k=e-lambda;
                        I f=p.lead-lambda*dp;
                        I g0=q.lead-k*dp-(folded?pb[zeros+lambda]:pb[lambda]);
                        // For either mode adding B-early and A-late losses
                        // can only worsen both bounds.
                        if(f-A.sum(k)<=z[2] || g0+A.last(k)<=z[2])continue;
                        for(int j=j0;j<=j1;j++){
                            ++z[7];
                            I g=g0-j*dq-pa[r-j];
                            I M=A.sum(k)+B.sum(j),N=A.last(k)+B.last(j);
                            I ceiling=min({f-M,g+N,(f+g)/2});
                            if(ceiling<=z[2])continue;
                            ++z[8];
                            z[1]=max(z[1],ceiling);
                            int len=A.count(k),end=len+B.count(j);
                            auto w=[&](int t){return A.value(k,min(t,len))+B.value(j,max(0,t-len));};
                            auto score=[&](I x){return min(f-x,g+x);};
                            I local=max(score(M),score(N));
                            if(local<ceiling){
                                int l=0,t=end;
                                while(l<t){
                                    int d=l+(t-l)/2;
                                    if(2*w(d)<f-g)l=d+1;else t=d;
                                }
                                local=max(local,score(w(l)));
                                if(l)local=max(local,score(w(l-1)));
                            }
                            assert(local<=ceiling && ceiling<=cap);
                            z[2]=max(z[2],local);
                            if(filename && ceiling>z[2])
                                pending[h].push_back({h,ceiling,ip,iq,k,j,folded?zeros:0,f,g,M,N,lambda});
                        }
                    }
                }
            }
        }
    }
    if(filename){
        FILE* fp=fopen(filename,"wb");
        if(!fp){perror("open residuals");abort();}
        for(int h=0;h<=m;h++)
            for(auto& row:pending[h])if(row[1]>out[stride*h+2])
                if(fwrite(row.data(),sizeof(I),row.size(),fp)!=row.size()){
                    perror("write residuals");abort();
                }
        if(fclose(fp)){perror("close residuals");abort();}
    }
}
