// All strict margins at a fixed checkpoint. Inputs are integer site totals.
#include <algorithm>
#include <vector>
#include <array>
#include <cstdio>
#include <cstdint>
#include <cassert>
#include <numeric>
using I=std::int64_t;
using namespace std;
struct Site {I t,cut,g; int side,na,nb;};
struct Times {
    vector<I> a,p;
    void init() {sort(a.begin(),a.end());p={0};for(I t:a)p.push_back(p.back()+t);}
    int rank(I t)const{return upper_bound(a.begin(),a.end(),t)-a.begin();}
    I sum(int z,int end)const{return p[end]-p[z];}
    I gap(int n)const{I d=0;for(int i=1;i<n;i++)d=max(d,a[i]-a[i-1]);return d;}
};
constexpr int W=11;
extern "C" void frontier(int m,const I* vals,int n,const I* sites,I ell,I H,I F,I *out,I* ops, const char* exact_path) {
    vector<vector<array<I,9>>> candidates(m+1);
    Times col[2];
    for(int i=0;i<m;i++)col[vals[2*i+1]].a.push_back(vals[2*i]);
    for(auto &s:col)s.init();
    vector<Site> ps;
    for(int i=0;i<n;i++){
        auto z=sites+i*4;
        assert(z[0]-z[1]>=ell);
        ps.push_back({z[0],z[0]-z[1],z[2],int(z[3]),col[0].rank(z[0]-z[1]),col[1].rank(z[0]-z[1])});
    }
    vector<int> order(n);iota(order.begin(),order.end(),0);
    stable_sort(order.begin(),order.end(),[&](int a,int b){return ps[a].g>ps[b].g;});
    vector<I> best(m+2,F);
    vector<I> xe(m+1),xr(m+1),yr(m+1),ma(m+1),Ma(m+1),mb(m+1),Mb(m+1),ya(m+1),yb(m+1);
    for(int pass=0;pass<2;pass++){
      for(int ip:order){
        auto p=ps[ip];auto &a=col[p.side];auto &b=col[1-p.side];
        int na=p.side?p.nb:p.na,nb=p.side?p.na:p.nb;
        int la=int(a.a.size())-na,lb=int(b.a.size())-nb;
        I C=2*p.t-ell;
        I da=a.gap(na),db=b.gap(nb);
        for(int i=1;i<=na;i++){
            ma[i]=2*p.t*i-a.sum(na-i,na);
            Ma[i]=2*p.t*i-a.p[i];
        }
        for(int j=1;j<=nb;j++){
            mb[j]=b.p[j]-j*ell;
            Mb[j]=b.sum(nb-j,nb)-j*ell;
        }
        int emax=0,rmax=0;
        for(int i=1;i<=na+lb;i++){
            xe[i]=ma[min(na,i)]+C*max(0,i-na);
            if(p.g-xe[i]<=F)break;
            emax=i;
        }
        for(int i=1;i<=nb+la;i++){
            xr[i]=mb[max(0,i-la)];
            if(p.g-xr[i]<=F)break;
            rmax=i;
        }
        for(int iq:order){
            if(iq<=ip || ps[iq].side==p.side)continue;
            const auto &q=ps[iq];
            int aq=p.side?q.nb:q.na,bq=p.side?q.na:q.nb;
            int mid=aq-na,tail=int(b.a.size())-bq;
            const bool end=q.cut==H;
            I D=(end?H:2*q.t)-ell;
            int top=0;
            // Merge A's post-p losses with the descending B-through-p times.
            int u=0,v=0;
            for(int r=1;r<=rmax;r++){
                I ya1=u==la?INT64_MAX:(u<mid?a.a[na+u]-ell:D);
                I yb1=v==nb?INT64_MAX:D+ell-b.a[nb-v-1];
                yr[r]=yr[r-1]+min(ya1,yb1);
                if(q.g-yr[r]<=F)break;
                if(ya1<=yb1)u++;else v++;
                top=r;
            }
            if(pass){
                for(int i=1;i<=min(top,la);i++)ya[i]=i<=mid?a.sum(na,na+i)-ell*i:ya[mid]+(i-mid)*D;
                for(int i=1;i<=min(emax,lb);i++)yb[i]=i<=tail?0:(D+ell)*(i-tail)-b.sum(bq-i+tail,bq);
            }
            for(int e=0;e<=emax;e++){
                I a1=p.g-xe[e],sum=p.g+q.g-e*C;
                if(sum<=2*F+1)break;
                I hi=min({a1,q.g,sum/2});
                if(hi<=(pass&&exact_path?F:best[e+top+1]))continue;
                for(int r=top;r>=0;r--){
                    int h=e+r;
                    if(hi<=(pass&&exact_path?F:best[h+1]))break;
                    I cap=min({a1-xr[r],q.g-yr[r],(sum-yr[r])/2});
                    if(!pass){
                        if(cap>best[h])best[h]=cap;
                        continue;
                    }
                    if(!exact_path && (cap<=best[h+1] || best[h]<=best[h+1]))continue;
                    auto z=out+W*h;
                    I threshold=exact_path?max(F,z[1]):best[h+1];
                    if(cap<=threshold || cap<=z[1])continue;
                    ops[0]++;
                    for(int i=max(0,e-lb);i<=min(e,na);i++){
                        int beta=e-i;
                        I f=p.g-beta*C, g=q.g-i*C-yb[beta];
                        if(f-ma[i]<=threshold || g+Ma[i]<=threshold)continue;
                        for(int j=max(0,r-la);j<=min(r,nb);j++){
                            int alpha=r-j;
                            I M=ma[i]+mb[j], N=Ma[i]+Mb[j], l=g-j*D-ya[alpha];
                            I ceiling=min({f-M,l+N,(f+l)/2});
                            if(ceiling<=threshold)continue;
                            ops[1]++;
                            I delta=max((i>0&&i<na)?da:0,(j>0&&j<nb)?db:0);
                            I ex=max(min(f-M,l+M),min(f-N,l+N));
                            I wide=min(ceiling,(f+l+1-delta)/2);
                            I cross=max(ex,wide);
                            z[1]=max(z[1],ex);z[2]=max(z[2],cross);z[3]=max(z[3],ceiling);
                            // A single free choice is decidable by binary search.
                            // The test below also accepts one omitted index.
                            int eff=min(i,na-i)+min(j,nb-j);
                            I single=ex;
                            if(eff==1){
                                int s=(i>0&&i<na)?0:1;
                                int cnt=s?j:i, len=s?nb:na;
                                auto value=[&](int pos){
                                    I w;
                                    if(cnt==1)w=s?b.a[pos]-b.a[0]:a.a[len-1]-a.a[len-1-pos];
                                    else w=s?b.a[len-1]-b.a[len-1-pos]:a.a[pos]-a.a[0];
                                    return M+w;
                                };
                                int low=0,high=len;
                                while(low<high){
                                    int j0=(low+high)/2;
                                    if(2*value(j0)<f-l)low=j0+1;
                                    else high=j0;
                                }
                                for(int j0=max(0,low-1);j0<=min(len-1,low);j0++){
                                    I w=value(j0);single=max(single,min(f-w,l+w));
                                }
                            }
                            z[4]=max(z[4],single);
                            if(exact_path && ceiling>max(z[4],z[2]))
                                candidates[h].push_back({ceiling,ip,iq,i,j,f,l,M,N});
                            if(cross>z[5]){
                                z[5]=cross;z[6]=ip;z[7]=iq;z[8]=e;z[9]=i;z[10]=j;
                            }
                        }
                    }
                }
            }
        }
      }
      if(!pass)for(int h=m;h>=0;h--){best[h]=max(best[h],best[h+1]);out[W*h]=best[h];}
    }
    if(exact_path){
        FILE* stream=fopen(exact_path,"wb");assert(stream);
        for(int h=0;h<=m;h++){
            I minval=max({F,out[h*W+2],out[h*W+4]});
            for(const auto &t:candidates[h])if(t[0]>minval){
                I hh=h;fwrite(&hh,sizeof(I),1,stream);
                fwrite(t.data(),sizeof(I),9,stream);
            }
        }
        fclose(stream);
    }
}
