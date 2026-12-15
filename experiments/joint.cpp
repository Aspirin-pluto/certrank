// Unit-cost two-witness decision. Inputs here are <=800 items of <=5e9 ticks.
// No floating-point feasibility tests. Each failed bound prunes all k-subsets.
#include <algorithm>
#include <chrono>
#include <vector>
#include <numeric>
#include <cstdint>
using namespace std;
using I=int64_t;
using Wide=__int128;
using Clock=chrono::steady_clock;
struct Item {I x,y;int id; Wide score;};
struct Search {
    vector<int> sol;
    int64_t calls=0;
    Clock::time_point until;
    bool find(vector<Item> v,int k,I a,I b){
        if(((calls++)&127)==0 && Clock::now()>until)throw 1;
        if(k<0 || k>(int)v.size())return false;
        if(!k)return a<=0 && b<=0;
        I lx=0,ly=0,rx=0,ry=0;
        vector<char> left(1000,0);
        int split=-1;
        for(int d=0;d<22;d++){
            I ax=d==0?1:d==1?0:ry-ly, ay=d==0?0:d==1?1:lx-rx;
            if(ax<0||ay<0||(!ax&&!ay))break;
            for(auto &s:v)s.score=Wide(ax)*s.x+Wide(ay)*s.y;
            if(k<(int)v.size())nth_element(v.begin(),v.begin()+k,v.end(),
                [](const Item &s,const Item &t){return s.score>t.score;});
            I x=0,y=0;
            for(int i=0;i<k;i++){x+=v[i].x;y+=v[i].y;}
            if(x>=a && y>=b){
                for(int i=0;i<k;i++)sol.push_back(v[i].id);
                return true;
            }
            if(Wide(ax)*(x-a)+Wide(ay)*(y-b)<0)return false;
            if(d>=2 && k<(int)v.size() && v.size()>8){
                // Exact reduced-cost fixing. Replacing even the cheapest selected
                // score by a low enough outsider would make the bound fail.
                Wide slack=Wide(ax)*(x-a)+Wide(ay)*(y-b);
                Wide threshold=v[k].score, low=v[0].score;
                for(int h=1;h<k;h++)low=min(low,v[h].score);
                int fix=0;
                for(int h=0;h<k;h++)if(v[h].score>threshold+slack)fix++;
                for(int h=k;h<(int)v.size();h++)if(v[h].score<low-slack)fix++;
                if(fix>=(int)v.size()/3){
                    vector<Item> rest;
                    vector<int> forced;
                    for(int h=0;h<(int)v.size();h++){
                        auto z=v[h];
                        if(h<k && z.score>threshold+slack){
                            a-=z.x;b-=z.y;forced.push_back(z.id);
                        }else if(h<k || z.score>=low-slack)rest.push_back(z);
                    }
                    if(!find(rest,k-int(forced.size()),a,b))return false;
                    sol.insert(sol.end(),forced.begin(),forced.end());
                    return true;
                }
            }
            if(x>=a){
                if(d>=2 && x==lx && y==ly)break;
                lx=x;ly=y;
                fill(left.begin(),left.end(),0);
                for(int i=0;i<k;i++)left[v[i].id]=1;
            } else {
                if(d>=2 && x==rx && y==ry)break;
                rx=x;ry=y;
                for(int i=0;i<k;i++)if(!left[v[i].id]){split=v[i].id;break;}
            }
        }
        if(split<0)split=v.back().id;
        auto it=find_if(v.begin(),v.end(),[&](auto &s){return s.id==split;});
        Item z=*it;
        *it=v.back();v.pop_back();
        if(find(v,k-1,a-z.x,b-z.y)){sol.push_back(z.id);return true;}
        // If this branch excludes z, any solution using a dominated item
        // could have used z in its place and would have been found above.
        v.erase(remove_if(v.begin(),v.end(),[&](auto &s){return z.x>=s.x && z.y>=s.y;}),v.end());
        return find(v,k,a,b);
    }
};
extern "C" int solve(int m,int n,int r,I* X,I* Y,I* a,I* b,I* ka,I* kb,
                    int best,I* result,I* counts,int ms){
    Search s;
    s.until=Clock::now()+chrono::milliseconds(ms);
    int pairs=0;
    struct Pair {int i,j,key;};
    vector<Pair> order;
    for(int i=0;i<n;i++)for(int j=0;j<r;j++)if(max(ka[i],kb[j])<best)
        order.push_back({i,j,int(ka[i]+kb[j])});
    sort(order.begin(),order.end(),[](Pair x,Pair y){return x.key<y.key;});
    try{
        for(auto p:order){
            int i=p.i,j=p.j,lo=max(ka[i],kb[j]);
            if(lo>=best)continue;
            pairs++;
            vector<Item> items;
            for(int t=0;t<m;t++)items.push_back({X[i*m+t],Y[j*m+t],t,0});
            int k=best-1;
            while(lo<best){
                s.sol.clear();
                if(s.find(items,k,a[i],b[j])){
                    best=k;
                    copy(s.sol.begin(),s.sol.end(),result);
                }else lo=k+1;
                k=(best+lo)/2;
            }
        }
        counts[2]=1;
    }catch(int){counts[2]=0;}
    counts[0]=pairs;counts[1]=s.calls;
    return best;
}
