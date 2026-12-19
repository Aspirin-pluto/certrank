// Integer feasibility oracle for hidden-record counts. Only successful leaf searches
// return q record IDs. Nonleaf tests reject a rectangle or lead to a subdivision.
// Each row starts with a budget for hidden losses, followed by m nonnegative losses.
// Columns are immutable record IDs. A feasible set leaves exactly q items hidden.
// Input bounds are checked by the caller. Requires a compiler supporting __int128.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <utility>
#include <vector>
using I = int64_t;
using Big = __int128;
using namespace std;
struct Cell { I a,b,v; int id; };
static constexpr I D = I(1) << 22;
static bool ordercost(const Cell& i,const Cell& j){return i.v < j.v || (i.v==j.v && i.id < j.id);}
// A negative result proves infeasibility. A positive result in a relaxed rectangle
// only means that the rectangle should be split. At leaves the search is exact.
static bool search(vector<Cell> t, int q, I u, I v, bool leaf, long long& steps, int *ids=nullptr) {
    if (u<0 || v<0 || int(t.size()) < q) return false;
    if (q==0) return true;
    if (++steps > 4000000) throw 1; // report UNKNOWN if the work limit is exceeded
    int n=t.size();
    if (n==q) {
        if(ids)for (int j=0;j<q;j++) ids[j]=t[j].id;
        for (auto h:t) {u-=h.a; v-=h.b;}
        return u>=0 && v>=0;
    }
    // Every feasible q-set fits every nonnegative mixture of the two bounds.
    I lo=0,hi=D,chosen=0;
    Big best=Big(1)<<100;
    auto cut=[&](I w) {
        for(auto &x:t) x.v = w*x.a + (D-w)*x.b;
        nth_element(t.begin(),t.begin()+q,t.end(),ordercost);
    };
    while(lo<=hi) {
        I w=(lo+hi)/2; cut(w);
        I x=u, y=v;
        for(int z=0;z<q;++z){x-=t[z].a;y-=t[z].b;}
        if(x>=0 && y>=0){
            if(ids)for (int j=0;j<q;j++) ids[j]=t[j].id;
            return true;
        }
        Big slack=Big(x)*w + Big(y)*(D-w);
        if(slack < 0) return false;
        if(slack < best) {best=slack;chosen=w;}
        if(x < 0) lo=w+1; else hi=w-1;
    }
    if (!leaf) return true;
    cut(chosen);
    I in=0, out=t[q].v;
    for (int z=0;z<q;z++) in=max(in,t[z].v);
    // Bound the smallest possible exchange cost for omitting or inserting each record.
    vector<Cell> rem; rem.reserve(n);
    int k=q;
    for(int z=0;z<n;z++){
        auto h=t[z];
        if(z<q && out-h.v>best){
            if(ids)ids[q-k]=h.id;
            u-=h.a;v-=h.b;--k;
        }
        else if(z<q || h.v-in<=best) rem.push_back(h);
    }
    if (u<0 || v<0 || int(rem.size())<k) return false;
    if(k==0) return true;
    if(ids)ids+=q-k;
    // Select a pivot. Reduce equal points by considering an order on identical copies.
    auto it=max_element(rem.begin(),rem.end(),[](auto a,auto b){
        auto x=abs(a.a-a.b),y=abs(b.a-b.b);
        return x<y || (x==y && a.id>b.id);
    });
    Cell p=*it; rem.erase(it);
    vector<Cell> inc,exc;
    int need=k-1; I r=u-p.a,s=v-p.b;
    if(ids)ids[0]=p.id;
    for(auto h:rem){
        if (h.a<=p.a && h.b<=p.b && (h.a<p.a || h.b<p.b)){
            if(ids && need>0)ids[k-need]=h.id;
            r-=h.a;s-=h.b;--need;
        }else inc.push_back(h);
        if(h.a<p.a || h.b<p.b) exc.push_back(h);
    }
    // A feasible set may be chosen with minimum total a+b. If it includes
    // pivot p it must include all strict predecessors; if not it can avoid
    // all successors, preferring p among identical copies.
    if(need>=0 && search(std::move(inc),need,r,s,true,steps,ids?ids+k-need:nullptr))return true;
    return search(std::move(exc),k,u,v,true,steps,ids);
}
extern "C" int possible(int m,int q,const I* a,int na,const I* b,int nb,long long *steps, int *ids){
    *steps=0;
    if(na==0 || nb==0)return 0;
    long long calls=0;
    auto rec=[&](auto& self,int l,int r,int i,int j)->bool{
        std::vector<Cell> t(m);
        for(int z=0;z<m;z++) t[z]={a[l*(m+1)+1+z],b[i*(m+1)+1+z],0,z};
        bool leaf=(l==r && i==j);
        // The inputs are ordered by increasing margins and coordinatewise losses.
        if(!search(std::move(t),q,a[r*(m+1)],b[j*(m+1)],leaf,calls,leaf?ids:nullptr))return false;
        if(leaf)return true;
        if(r-l>=j-i){
            int k=(l+r)/2;
            return self(self,l,k,i,j)||self(self,k+1,r,i,j);
        }
        int k=(i+j)/2;
        return self(self,l,r,i,k)||self(self,l,r,k+1,j);
    };
    try {
        int ans=rec(rec,0,na-1,0,nb-1);
        *steps=calls;
        return ans;
    }catch(...){*steps=calls;return -1;}
}
