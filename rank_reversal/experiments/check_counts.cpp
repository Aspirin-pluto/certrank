// Direct lower-bound verifier. Enumerate all chronological pairs and every
// admissible integer count. No greedy construction, breakpoint test or solver.
#include <vector>
#include <algorithm>
#include <numeric>
using I=long long;
using namespace std;
struct Site { I t, left, slack; int side; vector<I> loss; vector<int> ord; };
extern "C" I count_check(int m, I* times, I* solver, int ns, I* data, int h, I low, I H){
    vector<Site> sites;
    for(int i=0;i<ns;i++){
        I *row=data+4*i;
        Site a{row[0],row[1],row[2],int(row[3]),{},{}};
        if(a.t-a.left<low) return -2;
        auto cost=[&](I t){return (t<=a.t-a.left)?t:2*a.t;};
        for(int j=0;j<m;j++)
            a.loss.push_back(solver[j]==a.side?cost(H)-cost(times[j]):cost(times[j])-cost(low));
        a.ord.resize(m);
        iota(a.ord.begin(),a.ord.end(),0);
        sort(a.ord.begin(),a.ord.end(),[&](int j,int k){return a.loss[j]<a.loss[k];});
        sites.push_back(move(a));
    }
    I tested=0;
    for(int i=0;i<ns;i++){
        auto &p=sites[i];
        vector<char> E(m);
        vector<I> xe(1,0),xr(1,0);
        for(int j:p.ord){
            E[j]=((p.side==solver[j])==(times[j]<=p.t-p.left));
            auto &z=E[j]?xe:xr;
            z.push_back(z.back()+p.loss[j]);
        }
        vector<int> valid;
        for(int e=0;e<=h;e++)
            if(e<int(xe.size()) && h-e<int(xr.size()) && xe[e]+xr[h-e]<=p.slack) valid.push_back(e);
        vector<I> yr(h+1);
        for(int k=i+1;k<ns;k++){
            auto &q=sites[k];
            if(p.side==q.side) continue;
            tested++;
            if(valid.empty()) continue;
            int need=h-valid.front(),num=0;
            if(need) for(int j:q.ord) if(!E[j]){
                yr[num+1]=yr[num]+q.loss[j]; num++;
                if(num==need || yr[num]>q.slack) break;
            }
            for(int e:valid) if(h-e<=num && yr[h-e]+max(0LL,e*(2*p.t-low)-p.slack)<=q.slack) return -1;
        }
    }
    return tested;
}
