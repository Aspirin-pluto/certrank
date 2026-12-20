# When minimum total loss preserves the frontier

Use a single checkpoint and PAR-2. Each late solve has a time in $[\ell,H]$.
Fix ordered sites $p<q$ at or after the event $\ell$, with $A$ the intended
winner at $p$ and $B$ at $q$. At a left limit, a run exactly at its site is
unfinished. Write $c_z(t)=t$ for a completed run and $2z$ otherwise.
Set $D_p=2p-\ell$ and $D_q=c_q(H)-\ell$. In particular $D_q$ is $2q-\ell$
at or before $H^-$ and $H-\ell$ at the event $H$.

For one omitted run let $(x,y)$ be the losses in the guaranteed total leads
at the two sites. Class $E$ comprises completed $A$ and unfinished $B$ runs
at $p$. Class $R$ comprises the remaining late solves. Fix omission quotas
$e,r$ in the two classes. A point is nondominated if no attainable pair
weakly lowers both losses and strictly lowers at least one. Call the
minimum-total restriction safe if retaining all ties for minimum $x+y$
preserves every nondominated pair at these sites and counts. This is
equivalent to preserving feasibility for every pair of loss allowances.
Indeed the allowances equal to a lost nondominated pair distinguish the
two feasible sets. Safety is sufficient for equality of the two optimal
margin ceilings at specified leads. Equality of those particular ceilings
alone is weaker.

## Two categories in each class

Use categories $C,D$ separately within each class. In the table, $u$ is a
time completed by $p$ and $v$ is a time unfinished then. Put
$w=c_q(H)-c_q(v)\ge 0$. The endpoint formula for each loss gives the
following classification.

| Class | Category | Run | $x$ | $y$ | $x+y$ |
|---|---|---|---|---|---|
| $E$ | $C$ | $A$ at $u$ | $2p-u$ | $u-\ell$ | $D_p$ |
| $E$ | $C$ | $B$ at $v$ with $w=0$ | $D_p$ | $0$ | $D_p$ |
| $E$ | $D$ | $B$ at $v$ with $w>0$ | $D_p$ | $w$ | $D_p+w$ |
| $R$ | $C$ | $A$ at $v$ with $w>0$ | $0$ | $D_q-w$ | $D_q-w$ |
| $R$ | $D$ | $A$ at $v$ with $w=0$ | $0$ | $D_q$ | $D_q$ |
| $R$ | $D$ | $B$ at $u$ | $u-\ell$ | $c_q(H)-u$ | $D_q$ |

Thus every $C$ entry has strictly smaller total and weakly smaller $x$
than every $D$ entry in the same class. In $E$, category $C$ has constant
total and $D$ has constant $x$. In $R$ their roles reverse. Including
the zero-$w$ runs in the indicated constant-total categories keeps all
ties, including solves exactly at $H$.

## Fixed-count criterion

For a class with quota $k$, set $a=|C|$ and $l=(k-a)_+$. Mark its $k$
smallest $y$ values, preferring $C$ on ties. Let $u_*$ count marked
$D$ entries. Write $(l_E,u_E)$ and $(l_R,u_R)$ for the two resulting
pairs of bounds.

**Claim.** At most $(u_E-l_E+1)(u_R-l_R+1)$ fixed-total cases cover all
nondominated pairs. The minimum-total restriction is safe if and only if
$u_E=l_E$ and $u_R=l_R$.

**Proof.** The number of chosen $D$ entries is at least $l$. If it exceeds
$u_*$, there is an unmarked chosen $D$ and a marked unchosen $C$. Swapping
them weakly reduces both losses and strictly reduces the total. Thus only
counts from $l$ through $u_*$ need consideration. At fixed counts take the
smallest $y$ values in the category with constant $x$. All other choices
there are dominated or give identical loss pairs. The other category has
constant total. This proves the product bound.

Minimum total in each class requires exactly $l$ entries of $D$, since any
extra $D$ can be exchanged for an unused $C$ of strictly smaller total.
With these counts, the smallest $y$ entries in the constant-$x$ category
attain minimum total. Therefore singleton ranges suffice for safety.

Conversely, every subset attaining minimum $y$ in its class contains at
least $u_*$ entries of $D$. This follows by taking all entries below the
cutoff and filling its tie group with as many $C$ entries as possible.
Hence if $u_*>l$ in either class, the sum of the two minimum $y$ values
is strictly below the $y$ of every minimum-total choice. The smallest $x$
among choices at that minimum $y$ gives a lost nondominated pair. This
proves necessity. $\square$

For a version without marking, sort $y_C,y_D$ increasingly within each
category, with one-based indices. Failure in a class is equivalent to
$$
 y_C[\min(k,a)]>y_D[l+1],
$$
where failure is false if either entry does not exist. Indeed these are
the last chosen $C$ and the first unchosen $D$ when taking the smallest
$y$ values subject to the minimum-total counts. A strict inversion is
exactly what permits a lower $y$ by changing categories. If both categories
are nonempty, the bad quotas form the integer interval
$$
 \left[1+\#\{i:y_C[i]\le\min y_D\},\quad
 a+\#\{j:y_D[j]<\max y_C\}-1\right].
$$
This follows by splitting at $k=a$. With either category empty the bad
set is empty. In the $(e,r)$ grid each bad interval rules out a strip for
universal safety. Projecting each strip onto $h=e+r$ extends its upper
end by the size of the opposite class. If both projections are nonempty,
they intersect, since each starts no later than its own class size and
ends no earlier than the other class size. Hence the values of $h$ admitting
at least one unsafe cell also form an interval, possibly empty.

## A test using just the two solve times

At or before $H^-$, every $C$ entry has weakly smaller $y$ than every $D$
entry in its class. In $E$ the two sides are bounded above by $p-\ell$
and below by $q$, respectively. In $R$ they are bounded above by $q-\ell$
and below by $q$, respectively. Thus minimum total is safe at all quotas.

At $q=H$, minimum total is safe **at every pair of quotas** if and only if
there is no pair of late solves on opposite solvers with $u$ completed by
$p$, $v$ unfinished at $p$, $v<H$ and
$$
 u+v>H+\ell.
$$
In $E$ a strict inversion requires $u-\ell>H-v$, with $A$ at $u$ and $B$
at $v$. In $R$ it requires $v-\ell>H-u$, with the solvers interchanged.
The zero-$w$ entries cannot give an inversion. If an inversion exists,
choose $k=|C|$ in that class and zero in the other, so that exchanging the
two inverted entries lowers $y$ strictly. Without an inversion every
quota passes the fixed-count test. It suffices to test the largest eligible
$u$ and $v$ for each orientation. In particular $p=H^-$ is safe, since
there can be no such $v<H$.

For $p$ before the event $\ell$ every late solve is unfinished under
every allowed completion, so $x=0$ for every run. Minimum total is then
safe directly, without the displayed classification. If $\ell=H$ the
uncertain intervals are singletons. Neither situation occurs as a
two-evidence problem in the joint domain.

## A failure even after optimising the sites and counts

Take $a=c=1$, $\ell=2$, $H=6$, $n=3$, $A=(4,4,\infty)$ and $B=(5,5,5)$.
All five solves are late. The gap favouring $A$ is zero before $4$,
$4z-8$ on $[4,5)$ and $7-2z$ on $[5,6]$. Neither win is public.
Every candidate earlier win lies in $[4,5)$, where all five records lie
in $E$. With one omission, hiding an $A$ solve leaves an earlier lead
$2p-4$, and hiding a $B$ solve leaves $2p-6$. Both are largest at $5^-$.

At $(5^-,6)$ the observed leads are $12,5$. Hiding an $A$ solve loses
$(6,2)$ and leaves $(6,3)$. Hiding a $B$ solve loses $(8,1)$ and leaves
$(4,4)$. At every eligible $p$ the two total losses at $q=6$ are $2p-2$
and $2p-1$, respectively. Hence the minimum-total restriction always
selects $A$. For every $5\le q<6$ hiding an $A$ solve leaves a second
lead at most $3$, and hiding a $B$ solve leaves $-2$. Thus optimising
over both sites and all counts still gives ceilings of $3$ under the
restriction and $4$ without it, in both Horizon and Free. Two omissions
erase the earlier win, since each costs at least $2p-4$. At a strict
margin of one second per instance the respective disclosure minima are
five and four.

The accompanying independent enumeration uses standard Python only.
It checks every subset and every quota on small sorted time grids and
additional seeded random logs, including ties and exact-$H$ solves.

## From a lost frontier point to a linear disclosure penalty

For every integer $s\ge 1$ take $a=c=1$, $\ell=2$, $H=6$, $n=30s$ and
$\varepsilon=1$. Solver $A$ solves $20s$ instances at 4 and fails on the remaining $10s$.
Solver $B$ solves all $30s$ at 5. There are $m=50s$ late times. Neither win is public.
Even the observed table has an $A$ win only for $4\le p<5$ and a $B$ win only for
$5\le q\le6$. The observed leads agree at $6^-$ and $6$.

Omit $i$ times of $A$ and $b$ of $B$. All omissions belong to $E_p$. The
guaranteed early lead is $(20s-i)(2p-4)-b(2p-2)$. Whenever positive, it has
positive slope, so strict feasibility can be tested at $5^-$. At the final event
the two strict inequalities become
$$
6i+8b<90s,\qquad 2i+b<20s .
$$
Adding twice the second to the first gives $10(i+b)<130s$.
The choice $(7s,6s-1)$ attains $13s-1$ omissions. Hence $37s+1$ disclosures
suffice and are necessary. At $H$, hiding an $A$ costs $2p-2$ in total and
hiding a $B$ costs $2p-1$. Every feasible list hides fewer than $20s$ times,
so minimising total loss for its counts selects only $A$. This forces $i<10s$.
At $5\le q<6$, the full second lead is $(20q-70)s\le50s$ and every omission
costs at least 2 in that lead. Thus $i+b<10s$ there too. Hiding $10s-1$ times
of $A$ works both at the left limit and at $H$ and minimises total loss there.

It follows that the minimum-total restriction costs exactly $3s=3m/50$ extra
records for both Horizon and Free. Fixing the second comparison to the limiting
site $H^-$ instead of $H$ costs the same $3s$ records even with unrestricted
selection. The equal scores at the two sites refer to the observed table,
not to arbitrary hidden completions. Strict wins at both left limits persist
for sufficiently close ordinary budgets. With one block per solver the mixed
optimum in this example is attainable. The construction separates the
minimum-total restriction, not the two-block comparator.

[Independent check](check_scaling.py) · [output](scaling.txt)
