// Search a fixed four-way split by the number of blocks. Within each
// solved group visit records in decreasing time, starting next to the cut.
#include <cstdint>
#include <algorithm>
#include <vector>
#include <numeric>
using namespace std;
using I=int64_t;
struct Side {
    int n,k,join;I *x;
    vector<I> cum,gcds;
    Side(int len,int take,int near,I *p):n(len),k(take),join(near),x(p),cum(n+1),gcds(n+1){
        for(int i=0;i<n;i++)cum[i+1]=cum[i]+x[i];
        for(int i=n-2;i>=0;i--)gcds[i]=gcd(gcds[i+1],x[i]-x[i+1]);
    }
    I sum(int pos,int m){return cum[pos+m]-cum[pos];}
    I low(int pos,int m){return min(sum(pos,m),sum(n-m,m));}
    I high(int pos,int m){return max(sum(pos,m),sum(n-m,m));}
};
struct Search{
    Side a,b; I l,u; int best,*out; vector<int> stack;
    void go(int s,int pos,int k,int prev,I w,int cost){
        if(cost>=best)return;
        auto &g=s==0?a:b;
        if(!k){
            if(!s){go(1,0,b.k,b.join,w,cost);return;}
            if(l<=w&&w<=u){
                best=cost;
                copy(stack.begin(),stack.end(),out);
            }
            return;
        }
        I bottom=w+g.low(pos,k)+(s?0:b.low(0,b.k)),top=w+g.high(pos,k)+(s?0:b.high(0,b.k));
        if(bottom>u||top<l)return;
        I delta=gcd(g.gcds[pos],(!s && b.k)?b.gcds[0]:I(0));
        if(delta&&bottom<l&&bottom+((l-bottom+delta-1)/delta)*delta>u)return;
        int must=(!s&&b.k&&!b.join);
        if(cost+(!prev)+must>=best)return;
        for(int j=pos;j<=g.n-k;j++){
            int c=cost+(j!=pos||!prev);
            if(c+must>=best)break;
            stack.push_back(j);
            go(s,j+1,k-1,1,w+g.x[j],c);
            stack.pop_back();
        }
    }
};
extern "C" int choose(int n,int i,int ca,I*x,int m,int j,int cb,I*y,I l,I u,int best,int*out){
    Search f{Side(n,i,ca,x),Side(m,j,cb,y),l,u,best,out,{}};
    f.go(0,0,i,ca,0,0);
    return f.best;
}
